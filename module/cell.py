"""Moulding cell for the speaker-cover packing task (viam-labs:isaac-sim world). Viam inline Python module.

Runs on its own: the press shot cycle (platen, part take-out with 8 suction cups), the belt that carries each shot to
the lane nests (held when a lane's queue is full), the OEE screen, tray swaps into the pallet bin, the pallet swap,
and crane mould changes on request. Watches the parts and books each one once when it comes to rest: packed,
packed_bad, scrapped_ok, scrapped_wrong or lost.

DoCommand (each reply has "ok" and "reason"):
  status | score | oee                state, booked outcomes, OEE
  start | stop                       auto shot cycle on/off (on at startup when attribute auto is true)
  shot                               one shot now (ignores the belt-full hold)
  label                              labeler trigger: labels the part held B-side down on the pad (one pad, both lanes)
  mould_change                       swap the mould set with the one in the rack (runs in the background)
  reset                              world reset and fresh state
  test_fill_tray {"lane", "count"}   test helper: seat `count` labelled good pool parts in the lane's tray
"""
import asyncio
import json
import math
import os
import time
from typing import ClassVar, Mapping, Sequence, Tuple

from typing_extensions import Self
from viam.components.arm import Arm, JointPositions
from viam.components.generic import Generic as GenericComponent
from viam.components.gripper import Gripper
from viam.proto.app.robot import ComponentConfig
from viam.proto.common import ResourceName
from viam.resource.base import ResourceBase
from viam.resource.easy_resource import EasyResource
from viam.resource.types import Model, ModelFamily
from viam.services.generic import Generic
from viam.utils import ValueTypes, struct_to_dict

LANES = ("L", "R")
SIGN = {"L": 1, "R": -1}
SHOT = 4                    # parts per lane per shot
QUEUE_X0, QUEUE_PITCH = 1000.0, 200.0
PART_HALF_LEN = 92.8        # mm, long side / 2 (origin at the B face, centred)
Q_BELT = [0.7071068, 0, 0, 0.7071068]


def qmul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return (w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2)


def qrot(q, v):
    w, x, y, z = q
    p = qmul(qmul((w, x, y, z), (0.0, *v)), (w, -x, -y, -z))
    return p[1:]


def angle(u, v):
    d = sum(a * b for a, b in zip(u, v)) / (math.sqrt(sum(a * a for a in u)) * math.sqrt(sum(b * b for b in v)) or 1.0)
    return math.degrees(math.acos(max(-1.0, min(1.0, d))))


def seat_quat(lane):
    """Seated: long side (local x) up, B face (local -z) outboard (+y for L, -y for R)."""
    s = 0.5
    return [s, -s, -s, -s] if lane == "R" else [s, s, -s, s]


class Cell(Generic, EasyResource):
    # Replaced by the inline module's own class name and MODEL line (scripts/inline_source.py).
    MODEL: ClassVar[Model] = Model(ModelFamily("<namespace>", "<module-name>"), "machine-tending-cell")

    @classmethod
    def validate_config(cls, config: ComponentConfig) -> Tuple[Sequence[str], Sequence[str]]:
        a = struct_to_dict(config.attributes)
        req = [a.get("world", "sim-world"), a.get("takeout", "part-takeout"),
               *[f"cup-{ln.lower()}{k}" for ln in LANES for k in range(SHOT)]]
        return req, ["crane-bridge", "crane-trolley", "crane-hoist"]

    @classmethod
    def new(cls, config: ComponentConfig, dependencies: Mapping[ResourceName, ResourceBase]) -> Self:
        self = super().new(config, dependencies)
        self.lock = asyncio.Lock()
        self.belt_lock = asyncio.Lock()
        self.path = os.path.join(os.environ.get("VIAM_MODULE_DATA", "."), "cell_state.json")
        self.press_task = self.watch_task = self.job = None
        self.reconfigure(config, dependencies)
        self.state = self._load()
        self.running = bool(self.cfg.get("auto", True))
        self.watch_task = asyncio.get_event_loop().create_task(self._watch())
        return self

    def reconfigure(self, config: ComponentConfig, dependencies: Mapping[ResourceName, ResourceBase]):
        a = self.cfg = struct_to_dict(config.attributes)
        self.world = dependencies[GenericComponent.get_resource_name(a.get("world", "sim-world"))]
        self.takeout = dependencies[Arm.get_resource_name(a.get("takeout", "part-takeout"))]
        self.cups = {ln: [dependencies[Gripper.get_resource_name(f"cup-{ln.lower()}{k}")] for k in range(SHOT)] for ln in LANES}
        self.crane = {k: dependencies.get(Arm.get_resource_name(f"crane-{k}")) for k in ("bridge", "trolley", "hoist")}
        self.press, self.belt, self.pallet = dict(a.get("press", {})), dict(a.get("belt", {})), dict(a.get("pallet", {}))
        self.oee_cfg, self.bins = dict(a.get("oee", {})), dict(a.get("bins", {}))
        self.pool = {ln: list(a.get("pool", {}).get(ln, [])) for ln in LANES}      # part names per lane, feed order
        self.truth = {ln: dict(a.get("defects", {}).get(ln, {})) for ln in LANES}  # name -> "flash" | "clip"
        self.nest = {ln: list(v) for ln, v in dict(a.get("nest", {})).items()}     # [x, y, top] mm
        self.pad = list(a.get("label_pad", [440.0, 0.0, 800.0]))
        self.tray = dict(a.get("tray", {}))  # {"floor": mm, "row_x0", "row", "slot", "rows", "slots", "y0"}
        for k in ("rows", "slots"):  # config numbers arrive as floats
            self.tray[k] = int(self.tray.get(k, 4 if k == "rows" else 10))
        self.park = dict(a.get("park", {}))  # lane -> [x, y] m, the pool grid outside the building
        self.trays_per_pallet = int(self.pallet.get("trays", 12))

    async def close(self):
        for t in (self.watch_task, self.press_task, self.job):
            if t is not None:
                t.cancel()

    # ---- state ----
    def _fresh(self):
        return {"next": {ln: 0 for ln in LANES}, "queue": {ln: [] for ln in LANES}, "nest": {ln: None for ln in LANES},
                "play": [], "labelled": [], "booked": {}, "tray": {ln: [] for ln in LANES}, "pallet": [],
                "pallets": 0, "shots": 0, "mould": "m1", "open": 0.0, "hold": False, "t0": time.time(),
                "down_s": 0.0, "down_at": None, "parked": {ln: 0 for ln in LANES}}

    def _load(self):
        try:
            with open(self.path) as f:
                s = json.load(f)
            return {**self._fresh(), **s}
        except Exception:
            return self._fresh()

    def _save(self):
        try:
            with open(self.path, "w") as f:
                json.dump(self.state, f)
        except Exception as e:  # noqa: BLE001
            self.logger.warning(f"state not saved: {e}")

    # ---- sim helpers ----
    async def _w(self, cmd, timeout=30):
        task = asyncio.ensure_future(self.world.do_command(cmd))
        done, _ = await asyncio.wait({task}, timeout=timeout)
        if not done:
            task.cancel()
            raise TimeoutError(f"sim-world {cmd.get('command')}: no reply")
        return task.result()

    async def _set(self, prop, pos, q=(1, 0, 0, 0)):
        await self._w({"command": "set_prop_pose", "prop": prop, "position": list(pos), "orientation_wxyz": list(q)})

    async def _pose(self, prop):
        r = await self._w({"command": "get_prop_pose", "prop": prop})
        p = r.get("pose", r)
        return [c * 1000 for c in p["position"]], list(p.get("orientation_wxyz", [1, 0, 0, 0]))

    async def _tk(self, name):
        task = asyncio.ensure_future(self.takeout.move_to_joint_positions(JointPositions(values=list(self.press["joints"][name]))))
        await asyncio.wait_for(task, 60)

    # ---- press and belt ----
    def _next_parts(self, lane, n):
        k, pool = self.state["next"][lane], self.pool[lane]
        out = []
        for j in range(len(pool)):
            if len(out) >= n:
                break
            nm = pool[(k + j) % len(pool)]
            if nm in self.state["booked"] or nm in self.state["play"] or nm in self.state["queue"][lane] or nm == self.state["nest"][lane]:
                continue
            out.append(nm)
        return out

    async def _platen(self, frac):
        pl = self.press["platen"]
        x0, y0, z0 = pl["closed"]
        now, n = float(self.state["open"]), max(1, int(pl.get("steps", 10)))
        mc = self.press.get("mould")
        for k in range(1, n + 1):
            f = now + (frac - now) * k / n
            dx = f * float(pl["stroke_mm"]) / 1000
            await self._set(pl["prop"], (x0 - dx, y0, z0))
            if mc:
                cx, cy, cz = mc["closed"]
                await self._set(mc["sets"][self.state["mould"]]["b"], (cx - dx, cy, cz))
            await asyncio.sleep(float(pl.get("step_s", 0.1)))
        self.state["open"] = frac
        if not self.state.get("core_shown"):  # the core supports stay put (the closed mould hides them)
            for c in self.press.get("core_props", []):
                await self._set(c["prop"], c["pos"])
            self.state["core_shown"] = True

    async def _shot(self):
        """One shot: cool, open, take-out in, parts onto the core, grab, out, close, set down at the belt drops,
        then the belt carries each lane's batch to the back of its queue."""
        batch = {ln: self._next_parts(ln, SHOT) for ln in LANES}
        await asyncio.sleep(float(self.press.get("cool_s", 20.0)))
        await self._tk("home")
        await self._platen(1.0)
        await self._tk("down")
        await self._tk("in")
        for ln in LANES:
            for k, nm in enumerate(batch[ln]):
                await self._set(nm, self.press["core"][ln][k], self.press["q_core"])
        await asyncio.gather(*[self.cups[ln][k].grab() for ln in LANES for k in range(len(batch[ln]))])
        await self._tk("down")
        await self._tk("home")
        await asyncio.gather(self._platen(0.0), self._tk("out"))
        await self._tk("flat")
        await self._tk("belt")
        for ln in LANES:
            for c in self.cups[ln]:
                await c.open()
        await asyncio.sleep(0.3)
        await self._tk("flat")
        async with self.belt_lock:
            for ln in LANES:
                await self._carry(ln, batch[ln])
            self.state["shots"] += 1
            self._save()
        await self._tk("home")

    async def _carry(self, lane, names):
        """Belt: the batch rides from the drop points to the next free queue slots."""
        y = self.nest[lane][1]
        top = float(self.belt.get("top", 769.0))
        drops = sorted(float(v) for v in self.belt.get("drop_xs", [3000.0]))[:len(names)]
        q0 = len(self.state["queue"][lane])
        ends = [QUEUE_X0 + (q0 + k) * QUEUE_PITCH for k in range(len(names))]
        if not names:
            return
        n = max(1, int(max(d - e for d, e in zip(drops, ends)) / float(self.belt.get("step_mm", 100))))
        for st in range(n + 1):
            for nm, d, e in zip(names, drops, ends):
                await self._set(nm, ((d + (e - d) * st / n) / 1000, y / 1000, (top + 2) / 1000), Q_BELT)
            if st < n:
                await asyncio.sleep(float(self.belt.get("step_s", 0.05)))
        self.state["queue"][lane] += names
        for nm in names:
            self.state["next"][lane] = (self.pool[lane].index(nm) + 1) % len(self.pool[lane])

    async def _advance(self, lane):
        """The nest is empty: the queue moves up one slot and the front part stops on the nest."""
        q = self.state["queue"][lane]
        if not q:
            return
        x, y, top = self.nest[lane]
        btop = float(self.belt.get("top", 769.0))
        async with self.belt_lock:
            nm = q.pop(0)
            for k in range(4):
                xk = QUEUE_X0 + (x - QUEUE_X0) * k / 3
                await self._set(nm, (xk / 1000, y / 1000, ((top if k == 3 else btop) + 2) / 1000), Q_BELT)
                await asyncio.sleep(float(self.belt.get("step_s", 0.05)))
            self.state["nest"][lane] = nm
            for k, other in enumerate(q):
                await self._set(other, ((QUEUE_X0 + k * QUEUE_PITCH) / 1000, y / 1000, (btop + 2) / 1000), Q_BELT)
            self._save()

    def _room(self):
        """Belt-full interlock: the next shot only when both queues hold at most one batch."""
        return all(len(self.state["queue"][ln]) <= SHOT for ln in LANES)

    async def _press_bg(self):
        try:
            await self._shot()
            if not self.state["hold"]:
                self._down(False)  # a good shot ends a fault's down period (not a mould change's)
        except Exception as e:  # noqa: BLE001
            self.logger.error(f"shot: {e}")
            self._down(True)

    # ---- watching and booking ----
    def _down(self, on):
        s, t = self.state, time.time()
        if on and s["down_at"] is None:
            s["down_at"] = t
        elif not on and s["down_at"] is not None:
            s["down_s"] += t - s["down_at"]
            s["down_at"] = None

    async def _watch(self):
        last = {}
        while True:
            try:
                await asyncio.sleep(float(self.cfg.get("watch_s", 1.0)))
                s = self.state
                for ln in LANES:  # a part that left the nest is in play; an empty nest gets the next part
                    nm = s["nest"][ln]
                    if nm:
                        p, _ = await self._pose(nm)
                        x, y, top = self.nest[ln]
                        if math.hypot(p[0] - x, p[1] - y) > 50 or p[2] > top + 60:
                            s["nest"][ln] = None
                            s["play"].append(nm)
                    if s["nest"][ln] is None and s["queue"][ln]:
                        await self._advance(ln)
                for nm in list(s["play"]):
                    p, q = await self._pose(nm)
                    prev = last.get(nm)
                    last[nm] = (p, q)
                    if prev and max(abs(a - b) for a, b in zip(p, prev[0])) < 2.0 and angle(qrot(q, (1, 0, 0)), qrot(prev[1], (1, 0, 0))) < 2.0:
                        out = self._classify(nm, p, q)
                        if out:
                            self._book(nm, out, p)
                            last.pop(nm, None)
                            s.setdefault("unbooked", {}).pop(nm, None)
                        else:  # at rest where no rule applies (held still, on the pad, on the belt)
                            s.setdefault("unbooked", {})[nm] = [round(v) for v in p]
                    else:
                        s.setdefault("unbooked", {}).pop(nm, None)
                t = self.press_task
                held = s["hold"] or not self._room()
                if self.running and not held and (t is None or t.done()):
                    self.press_task = asyncio.ensure_future(self._press_bg())
                for ln in LANES:
                    if len(s["tray"][ln]) >= self.tray.get("rows", 4) * self.tray.get("slots", 10) and not self.lock.locked():
                        self.job = asyncio.ensure_future(self._locked(self._swap_tray, ln))
                if len(s["pallet"]) >= self.trays_per_pallet and not self.lock.locked():
                    self.job = asyncio.ensure_future(self._locked(self._swap_pallet))
                await self._display()
                self._save()
            except asyncio.CancelledError:
                return
            except Exception as e:  # noqa: BLE001
                self.logger.warning(f"watch: {str(e)[:160]}")

    def _lane_of(self, nm):
        return next((ln for ln in LANES if nm in self.pool[ln]), "L")

    def _seat(self, lane, idx):
        """Reference seat of pocket idx: origin position (mm) and orientation."""
        t = self.tray
        row, k = divmod(idx, t.get("slots", 10))
        slot = t.get("slots", 10) - 1 - k
        y = SIGN[lane] * (t.get("y0", 560.0) + (slot + 0.5) * t.get("slot", 32.0)) + SIGN[lane] * t.get("b_off", 9.0)
        return (t.get("row_x0", 360.0) - row * t.get("row", 137.0), y, t.get("floor", 847.0) + PART_HALF_LEN), seat_quat(lane)

    def _pocket(self, lane, p):
        """Nearest pocket index of lane's tray to origin p, if p is inside the tray's pocket volume."""
        t = self.tray
        best = None
        for idx in range(t.get("rows", 4) * t.get("slots", 10)):
            (sx, sy, sz), _ = self._seat(lane, idx)
            d = (abs(p[0] - sx), abs(p[1] - sy))
            if d[0] <= 60 and d[1] <= 25 and sz - 20 <= p[2] <= sz + 25 and (best is None or sum(d) < best[1]):
                best = (idx, sum(d))
        return None if best is None else best[0]

    def _in_box(self, p, b):
        return all(abs(p[i] - b["center"][i]) <= b["dims"][i] / 2 for i in range(3))

    def _classify(self, nm, p, q):
        lane, defect = self._lane_of(nm), self.truth[self._lane_of(nm)].get(nm, "")
        for tl in LANES:
            idx = self._pocket(tl, p)
            if idx is None:
                continue
            up = angle(qrot(q, (1, 0, 0)), (0, 0, 1))
            tilt_ok = min(up, 180 - up) <= float(self.cfg.get("tilt_deg", 20))
            b_ok = angle(qrot(q, (0, 0, -1)), (0, SIGN[tl], 0)) <= float(self.cfg.get("face_deg", 30))
            good = not defect and tl == lane and nm in self.state["labelled"] and tilt_ok and b_ok
            return {"outcome": "packed" if good else "packed_bad", "tray": tl, "pocket": idx}
        for bn, b in self.bins.items():
            if self._in_box(p, b):
                ok = (b["kind"] == "regrind" and defect == "flash") or (b["kind"] == "qc_hold" and defect == "clip")
                return {"outcome": "scrapped_ok" if ok else "scrapped_wrong", "bin": bn}
        on_line = any(abs(p[1] - self.nest[ln][1]) < 120 and 500 < p[0] < 3300 for ln in LANES) and p[2] > 700
        if p[2] < 300 and not on_line:
            return {"outcome": "lost"}
        return None  # at rest somewhere else (held still, on the belt, on the pad): not booked yet

    def _book(self, nm, out, p):
        s = self.state
        s["booked"][nm] = {**out, "defect": self.truth[self._lane_of(nm)].get(nm, ""), "at": [round(v) for v in p],
                           "t": round(time.time() - s["t0"], 1)}
        if nm in s["play"]:
            s["play"].remove(nm)
        if out.get("tray"):
            s["tray"][out["tray"]].append(nm)
        tot = s.setdefault("totals", {})
        tot[out["outcome"]] = tot.get(out["outcome"], 0) + 1
        self.logger.info(f"booked {nm}: {out}")

    # ---- trays, pallet, display ----
    async def _locked(self, fn, *a):
        async with self.lock:
            return await fn(*a)

    async def _to_pool(self, lane, names):
        """Shipped or scrapped parts go back to the pool grid outside the building and to the pool."""
        px, py = self.park[lane]
        for nm in names:
            k = self.state["parked"][lane] = (self.state["parked"][lane] + 1) % 120
            r, c = divmod(k, 8)
            await self._set(nm, (px - r * 0.25, py + SIGN[lane] * c * 0.22, 0.001))
            self.state["booked"].pop(nm, None)
            if nm in self.state["labelled"]:
                self.state["labelled"].remove(nm)

    async def _swap_tray(self, lane):
        s = self.state
        names = list(s["tray"][lane])
        slots = self.pallet.get("slots", [])
        if len(s["pallet"]) >= min(len(slots), self.trays_per_pallet):
            return {"ok": False, "reason": "pallet full"}
        used = sum(1 for t in s["pallet"] if t.startswith(f"tray_full_{lane}_"))
        tray = f"tray_full_{lane}_{used:02d}"
        sl = slots[len(s["pallet"])]
        bad = sum(1 for n in names if n in s["booked"] and s["booked"][n]["outcome"] == "packed_bad")
        await self._to_pool(lane, names + [n for n, b in list(s["booked"].items()) if b.get("bin") or b["outcome"] == "lost"])
        await self._set(tray, sl[:3], sl[3:7])
        s["pallet"].append(tray)
        s.setdefault("trays_done", []).append({"lane": lane, "tray": tray, "bad": bad})
        s["tray"][lane] = []
        self._save()
        return {"ok": True, "reason": "", "tray": tray, "pallet_trays": len(s["pallet"])}

    async def _swap_pallet(self):
        s, lab = self.state, self.pallet.get("label")
        if lab:
            await self._set(lab["prop"], lab["pose"][:3], lab["pose"][3:7])
        await asyncio.sleep(float(self.pallet.get("dwell_s", 20)))
        for t in s["pallet"] + ([lab["prop"]] if lab else []):
            await self._set(t, self.pallet.get("park", [0.0, 0.0, -3.0]))
        n = len(s["pallet"])
        s["pallet"], s["pallets"] = [], s["pallets"] + 1
        self._save()
        return {"ok": True, "reason": "", "trays": n, "pallets": s["pallets"]}

    def oee(self):
        s, t = self.state, time.time()
        elapsed = max(1.0, t - s["t0"])
        down = s["down_s"] + ((t - s["down_at"]) if s["down_at"] is not None else 0.0)
        avail = max(1.0, elapsed - down)
        tot = s.get("totals", {})  # every booking since the last reset (shipped trays included)
        n = int(sum(tot.values()))
        good = int(tot.get("packed", 0))
        a, p = avail / elapsed, min(1.0, float(self.oee_cfg.get("ideal_s", 40.0)) * n / avail)
        q = good / n if n else 1.0
        return {"availability": round(a, 4), "performance": round(p, 4), "quality": round(q, 4),
                "oee": round(a * p * q, 4), "booked": n, "packed": good, "elapsed_s": round(elapsed),
                "down_s": round(down), "pallets": s["pallets"]}

    async def _display(self):
        bars = self.oee_cfg.get("bars", {})
        if not bars:
            return
        e, s, cap = self.oee(), self.state, self.tray.get("rows", 4) * self.tray.get("slots", 10)
        vals = {"oee": e["oee"], "availability": e["availability"], "performance": e["performance"], "quality": e["quality"],
                "tray_L": len(s["tray"]["L"]) / cap, "tray_R": len(s["tray"]["R"]) / cap,
                "pallet": len(s["pallet"]) / max(1, self.trays_per_pallet)}
        shown = getattr(self, "shown", {})
        for row, b in bars.items():
            v = round(max(0.0, min(1.0, float(vals.get(row, 0.0)))), 3)
            if shown.get(row) == v:
                continue  # unchanged bars cost no sim calls
            shown[row] = v
            await self._set(b["prop"], [p0 + (p1 - p0) * v for p0, p1 in zip(b["p0"], b["p1"])], b["q"])
        self.shown = shown

    # ---- verbs ----
    async def _label(self, lane):
        x, y, z = self.pad
        for nm in self.state["play"] + [n for n in (self.state["nest"].get(ln) for ln in LANES) if n]:
            p, q = await self._pose(nm)
            if math.hypot(p[0] - x, p[1] - y) <= 40 and -2 <= p[2] - z <= 15 and angle(qrot(q, (0, 0, -1)), (0, 0, -1)) <= 20:
                if nm not in self.state["labelled"]:
                    self.state["labelled"].append(nm)
                return {"ok": True, "reason": "", "part": nm}
        return {"ok": False, "reason": "no part B-side down on the pad"}

    async def _test_fill(self, lane, count):
        """Test helper: seat labelled good parts from the pool; booking still decides what they count as."""
        s, placed = self.state, []
        cand = [n for n in self.pool[lane] if not self.truth[lane].get(n) and n not in s["booked"] and n not in s["play"]
                and n not in s["queue"][lane] and n != s["nest"][lane]]
        start = len(s["tray"][lane])
        for k, nm in enumerate(cand[:count]):
            (sx, sy, sz), q = self._seat(lane, start + k)
            await self._set(nm, (sx / 1000, sy / 1000, sz / 1000), q)
            s["labelled"].append(nm)
            s["play"].append(nm)
            placed.append(nm)
        return {"ok": True, "reason": "", "placed": len(placed)}

    # ---- crane ----
    async def _crane_j(self):
        b, t, h = [(await self.crane[k].get_joint_positions()).values for k in ("bridge", "trolley", "hoist")]
        return float(b[0]), float(t[0]), -sum(float(v) for v in h)

    def _hook(self, j):
        c = self.press["mould"]["crane"]
        return c["runway_x0"] + j[1] / 1000, j[0] / 1000, c["hook_top_z"] - j[2] / 1000

    async def _crane(self, axis, target, load=None):
        """One crane axis (bridge y m, trolley world x m, hook z m); props in `load` follow the hook."""
        c = self.press["mould"]["crane"]
        if axis == "bridge":
            drive, vals = self.crane["bridge"], [target * 1000]
        elif axis == "trolley":
            drive, vals = self.crane["trolley"], [(target - c["runway_x0"]) * 1000]
        else:
            drive, vals = self.crane["hoist"], [-(c["hook_top_z"] - target) * 1000 / c["stages"]] * int(c["stages"])
        mv = asyncio.ensure_future(drive.move_to_joint_positions(JointPositions(values=vals)))
        while True:
            if load:
                h = self._hook(await self._crane_j())
                for prop, off in load.items():
                    await self._set(prop, (h[0] + off[0], h[1] + off[1], h[2] + off[2]))
            if mv.done():
                break
            await asyncio.sleep(0.1)
        await mv

    async def _crane_to(self, x, y, z, load=None):
        c = self.press["mould"]["crane"]
        await self._crane("hoist", c["carry_z"], load)
        if abs(self._hook(await self._crane_j())[1] - y) > 0.05:  # long travel only along the crane lane
            await self._crane("trolley", c["lane_x"], load)
            await self._crane("bridge", y, load)
        await self._crane("trolley", x, load)
        await self._crane("hoist", z, load)

    async def _mould_change(self):
        """Hold the press, strap the mould, crane it to its rack spot, bring the other set, set it, resume."""
        mc, s = self.press.get("mould"), self.state
        if not mc or any(v is None for v in self.crane.values()):
            return {"ok": False, "reason": "no crane or mould config"}
        s["hold"] = True
        self._down(True)
        try:
            if self.press_task is not None and not self.press_task.done():
                await asyncio.wait_for(asyncio.shield(self.press_task), 240)
            cur = s["mould"]
            nxt = "m2" if cur == "m1" else "m1"
            off, (cx, cy, cz), strap, dwell = float(mc["hook_above_centre"]), mc["closed"], mc["strap"], float(mc.get("dwell_s", 4))
            await self._tk("out")
            await self._platen(0.0)
            await self._set(strap, (cx, cy, cz))
            await asyncio.sleep(dwell)
            await self._crane_to(cx, cy, cz + off)
            await asyncio.sleep(dwell)
            load = {mc["sets"][cur]["a"]: (0, 0, -off), mc["sets"][cur]["b"]: (0, 0, -off), strap: (0, 0, -off)}
            rx, ry, rz = mc["rack"][cur]
            await self._crane_to(rx, ry, rz + off, load)
            await asyncio.sleep(dwell)
            nx, ny, nz = mc["rack"][nxt]
            await self._crane_to(nx, ny, nz + off)
            await asyncio.sleep(dwell)
            await self._set(strap, (nx, ny, nz))
            load = {mc["sets"][nxt]["a"]: (0, 0, -off), mc["sets"][nxt]["b"]: (0, 0, -off), strap: (0, 0, -off)}
            await self._crane_to(cx, cy, cz + off, load)
            await asyncio.sleep(dwell)
            await self._set(strap, self.press.get("hide", [-8.0, 0.0, -3.0]))
            await self._crane_to(mc["park"][0], mc["park"][1], mc["crane"]["carry_z"])
            s["mould"], s["hold"] = nxt, False
            s["changes"] = int(s.get("changes", 0)) + 1
            self._down(False)
            self._save()
            await self._tk("home")
            return {"ok": True, "reason": "", "mould": nxt, "changes": s["changes"]}
        finally:
            if s["hold"]:  # a failed change must not leave the press held
                s["hold"] = False
                self._down(False)
                self._save()

    async def do_command(self, command: Mapping[str, ValueTypes], *, timeout=None, **kwargs) -> Mapping[str, ValueTypes]:
        cmd = command.get("command", "status")
        lane = str(command.get("lane", "L")).upper()
        s = self.state
        if cmd == "status":
            return {"ok": True, "reason": "", "running": self.running, "holding": "mould change" if s["hold"] else
                    ("belt full" if not self._room() else ""), "nest": s["nest"], "queue": {ln: len(s["queue"][ln]) for ln in LANES},
                    "in_play": s["play"], "tray": {ln: len(s["tray"][ln]) for ln in LANES}, "pallet_trays": len(s["pallet"]),
                    "pallets": s["pallets"], "shots": s["shots"], "mould": s["mould"], "busy": self.lock.locked()}
        if cmd == "score":
            # totals: every booking since the last reset; parts: bookings still in the cell (shipped trays and
            # emptied bins return their parts to the pool)
            return {"ok": True, "reason": "", "totals": s.get("totals", {}), "parts": s["booked"],
                    "unbooked": s.get("unbooked", {}), "trays_done": s.get("trays_done", [])}
        if cmd == "oee":
            return {"ok": True, "reason": "", **self.oee()}
        if cmd in ("start", "stop"):
            self.running = cmd == "start"
            return {"ok": True, "reason": ""}
        if cmd == "shot":
            self.press_task = asyncio.ensure_future(self._press_bg())
            return {"ok": True, "reason": "", "started": "shot"}
        if cmd == "label":
            return await self._label(lane)
        if cmd == "test_fill_tray":
            return await self._test_fill(lane, int(command.get("count", 40)))
        if cmd == "mould_change":
            if self.lock.locked():
                return {"ok": False, "reason": "busy"}
            self.job = asyncio.ensure_future(self._locked(self._mould_change))
            return {"ok": True, "reason": "", "started": "mould_change"}
        if cmd == "reset":
            await self._w({"command": "reset"}, 120)
            self.state = self._fresh()
            self.shown = {}
            self._save()
            return {"ok": True, "reason": ""}
        return {"ok": False, "reason": f"unknown command {cmd}"}
