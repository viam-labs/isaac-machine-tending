"""Plant traffic (forklift, pallet-jack walker, walkers) for the moulding-cell sim. Viam inline Python module.

Each agent is a planar joint chain driven through the `arm` API (joints ag_x, ag_y in mm and ag_yaw in deg;
assets/agents_urdf.py); that is only how this module moves it. It follows a closed
waypoint loop: dwell, turn in place, then one timed joint move per leg. The `arm` component's max_joint_deg_s sets its speed.
Teleporting props with set_prop_pose instead cost ~5.5 ms of sim loop per call, which costs real time.

Attributes:
  agents: [{"name", "arm", "path": [[x, y], ...] (m, closed), "dwell": {"<waypoint index>": s}}]
DoCommand: {"command": "status"} | {"command": "pause"} | {"command": "resume"}
"""
import asyncio
import math
from typing import ClassVar, Mapping, Optional, Sequence, Tuple

from typing_extensions import Self
from viam.components.arm import Arm, JointPositions
from viam.proto.app.robot import ComponentConfig
from viam.proto.common import ResourceName
from viam.resource.base import ResourceBase
from viam.resource.easy_resource import EasyResource
from viam.resource.types import Model, ModelFamily
from viam.services.generic import Generic
from viam.utils import ValueTypes, struct_to_dict


class Traffic(Generic, EasyResource):
    # Replaced by the inline module's own class name and MODEL line (scripts/inline_source.py).
    MODEL: ClassVar[Model] = Model(ModelFamily("<namespace>", "<module-name>"), "plant-traffic")

    @classmethod
    def validate_config(cls, config: ComponentConfig) -> Tuple[Sequence[str], Sequence[str]]:
        attrs = struct_to_dict(config.attributes)
        if not attrs.get("agents"):
            raise ValueError("attribute 'agents' is required")
        return [str(a["arm"]) for a in attrs["agents"]], []

    @classmethod
    def new(cls, config: ComponentConfig, dependencies: Mapping[ResourceName, ResourceBase]) -> Self:
        self = super().new(config, dependencies)
        attrs = struct_to_dict(config.attributes)
        self.agents = attrs["agents"]
        self.arms = {a["name"]: dependencies[Arm.get_resource_name(str(a["arm"]))] for a in self.agents}
        self.go = asyncio.Event()
        self.go.set()
        self.legs = {a["name"]: 0 for a in self.agents}
        self.errors = {a["name"]: "" for a in self.agents}
        loop = asyncio.get_event_loop()
        self.tasks = [loop.create_task(self._run(a)) for a in self.agents]  # EasyResource.new: no reconfigure call
        return self

    async def _to(self, arm, x, y, yaw):
        await self.go.wait()
        await asyncio.wait_for(arm.move_to_joint_positions(JointPositions(values=[x * 1000.0, y * 1000.0, yaw])), 180)

    async def _run(self, a):
        arm, pts = self.arms[a["name"]], [tuple(p) for p in a["path"]]
        dwell = {int(k): float(s) for k, s in (a.get("dwell") or {}).items()}
        n = len(pts)
        while True:
            try:
                cur = (await arm.get_joint_positions()).values
                yaw = float(cur[2])
                await self._to(arm, pts[0][0], pts[0][1], yaw)  # back onto the loop after a restart or reset
                while True:
                    for i in range(n):
                        a_, b = pts[i], pts[(i + 1) % n]
                        if dwell.get(i):
                            await asyncio.sleep(dwell[i])
                        h = math.degrees(math.atan2(b[1] - a_[1], b[0] - a_[0]))
                        yaw += math.remainder(h - yaw, 360.0)  # shortest turn, unwrapped
                        if abs(yaw) > 3000:
                            yaw = math.remainder(yaw, 360.0)
                        await self._to(arm, a_[0], a_[1], yaw)
                        await self._to(arm, b[0], b[1], yaw)
                        self.legs[a["name"]] += 1
            except asyncio.CancelledError:
                raise
            except Exception as e:  # noqa: BLE001  (a world reset or a module restart: wait, then rejoin the loop)
                self.errors[a["name"]] = str(e)[:200]
                await asyncio.sleep(5.0)

    async def do_command(self, command: Mapping[str, ValueTypes], *, timeout: Optional[float] = None, **kwargs):
        cmd = command.get("command", "status")
        if cmd == "pause":
            self.go.clear()
        elif cmd == "resume":
            self.go.set()
        return {"ok": True, "paused": not self.go.is_set(), "legs": self.legs, "errors": self.errors}

    async def close(self):
        for t in self.tasks:
            t.cancel()
