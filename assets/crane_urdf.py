"""20 t top-running double-girder bridge crane on its own runway columns (docs/TAKEOUT_CRANE_PLAN.md section 3).

One URDF articulation, fixed root = the west runway rail top at world (RUNWAY_X[0], 0, RAIL_Z):
  crane_base (columns, runway girders, rails, bus bar, end stops, column guards; colliders on the columns)
  -> cr_bridge (prismatic +Y: bridge centreline y, world)       bridge girders, end trucks, walkway, signs
  -> cr_trolley (prismatic +X: from the west rail)              trolley frame, hoist drum, motor, festoon
  -> cr_h1..cr_h5 (prismatic -Z, each a fifth of the lift)      wire-rope segments (telescope like the rope)
  -> hook block, spreader bar and chain slings (the sling eyes hang SLING_M below the hook link origin)
Hook link origin at its highest = HOOK_TOP_Z. Writes assets/out/crane_20t.urdf.
"""
from pathlib import Path

RUNWAY_X = (-4.0, 8.8)           # runway rail lines (world x)
COLUMN_Y = (-11.5, -5.0, 2.5, 9.5, 16.5)
RAIL_Z = 6.5                     # rail top
SPAN = RUNWAY_X[1] - RUNWAY_X[0]
BRIDGE_Y = (-10.8, 15.8)         # bridge centreline travel (end stops at the end columns)
TROLLEY_X = (1.2, SPAN - 1.2)    # trolley centre, from the west rail
HOOK_TOP_Z = 6.0                 # hook link origin at full lift
STAGES = 5
STAGE_M = 1.1                    # each hoist stage's travel: 5.5 m of hook travel
SLING_M = 1.15                   # hook link origin to the sling eyes (spreader + chains)

YEL, DARK, GREY, STEEL, RED, BLACK, BLUE, WHITE = ("0.96 0.73 0.04 1", "0.14 0.14 0.15 1", "0.5 0.52 0.55 1",
                                                    "0.62 0.63 0.64 1", "0.8 0.1 0.08 1", "0.04 0.04 0.04 1",
                                                    "0.1 0.3 0.75 1", "0.92 0.92 0.92 1")


_MATS: dict = {}


def _mat(rgba):
    """A URDF-level named material for this colour (Isaac's URDF importer applies those, not inline colours)."""
    return _MATS.setdefault(rgba, f"mat{len(_MATS)}")


def _materials():
    return "".join(f'<material name="{n}"><color rgba="{c}"/></material>' for c, n in _MATS.items())


def box(xyz, size, rgba, name):
    return (f'<visual name="{name}"><origin xyz="{xyz[0]:.4f} {xyz[1]:.4f} {xyz[2]:.4f}"/><geometry><box size="{size[0]:.4f} '
            f'{size[1]:.4f} {size[2]:.4f}"/></geometry><material name="{_mat(rgba)}"/></visual>')


def cbox(xyz, size, name):
    return (f'<collision name="{name}"><origin xyz="{xyz[0]:.4f} {xyz[1]:.4f} {xyz[2]:.4f}"/><geometry><box size="{size[0]:.4f} '
            f'{size[1]:.4f} {size[2]:.4f}"/></geometry></collision>')


def cyl(xyz, rpy, r, length, rgba, name):
    return (f'<visual name="{name}"><origin xyz="{xyz[0]:.4f} {xyz[1]:.4f} {xyz[2]:.4f}" rpy="{rpy[0]} {rpy[1]} {rpy[2]}"/>'
            f'<geometry><cylinder radius="{r}" length="{length:.4f}"/></geometry><material name="{_mat(rgba)}"/></visual>')


def inertial(m):
    i = max(m * 0.05, 1e-2)
    return f'<inertial><mass value="{m}"/><inertia ixx="{i}" iyy="{i}" izz="{i}" ixy="0" ixz="0" iyz="0"/></inertial>'


def link(name, mass, parts):
    return f'<link name="{name}">{inertial(mass)}{"".join(parts)}</link>'


def joint(name, kind, parent, child, xyz, axis, lim, effort=1e6, vel=2.0):
    return (f'<joint name="{name}" type="{kind}"><parent link="{parent}"/><child link="{child}"/>'
            f'<origin xyz="{xyz[0]} {xyz[1]} {xyz[2]}"/><axis xyz="{axis}"/>'
            f'<limit lower="{lim[0]}" upper="{lim[1]}" effort="{effort}" velocity="{vel}"/></joint>')


def base_parts():
    p = []
    y0, y1 = COLUMN_Y[0], COLUMN_Y[-1]
    ym, L = (y0 + y1) / 2, y1 - y0 + 0.6
    gz = -0.38  # runway girder centre below the rail top
    for side, xr in (("w", 0.0), ("e", SPAN)):
        p += [box((xr, ym, gz), (0.32, L, 0.62), YEL, f"runway_{side}"),
              box((xr, ym, -0.035), (0.07, L, 0.07), STEEL, f"rail_{side}"),
              box((xr, y0 - 0.25, 0.1), (0.4, 0.15, 0.3), RED, f"stop0_{side}"),
              box((xr, y1 + 0.25, 0.1), (0.4, 0.15, 0.3), RED, f"stop1_{side}")]
        for k, y in enumerate(COLUMN_Y):
            h = RAIL_Z - 0.69
            p += [box((xr, y, -RAIL_Z + h / 2), (0.40, 0.40, h), YEL, f"col_{side}{k}"),
                  box((xr, y, -RAIL_Z + 0.02), (0.6, 0.6, 0.04), DARK, f"colfoot_{side}{k}"),
                  box((xr, y, -0.72), (0.5, 0.9, 0.06), DARK, f"colcap_{side}{k}"),
                  # column guard: yellow/black wrapped post protector, 1.2 m
                  box((xr, y, -RAIL_Z + 0.6), (0.52, 0.52, 1.2), YEL, f"guard_{side}{k}"),
                  *[box((xr, y, -RAIL_Z + 0.15 + 0.3 * j), (0.53, 0.53, 0.1), BLACK, f"guardband_{side}{k}{j}") for j in range(4)],
                  cbox((xr, y, -RAIL_Z + h / 2), (0.52, 0.52, h), f"ccol_{side}{k}")]
    # conductor bus bar on the east runway (crane power), on brackets
    p += [box((SPAN + 0.28, ym, -0.15), (0.06, L, 0.12), DARK, "busbar"),
          box((SPAN + 0.28, ym, -0.07), (0.02, L, 0.02), RED, "busbar_cover")]
    return p


def bridge_parts():
    gy, gz, gh = 0.8, 0.62, 1.0  # girders at y +/-gy, centre gz above the rail top
    p = []
    for k, s in enumerate((-1, 1)):
        p += [box((SPAN / 2, s * gy, gz), (SPAN + 0.4, 0.46, gh), YEL, f"girder{k}"),
              box((SPAN / 2, s * gy, gz + gh / 2 + 0.03), (SPAN - 0.6, 0.06, 0.06), STEEL, f"trolley_rail{k}"),
              # capacity sign on each girder face
              box((SPAN / 2, s * (gy + 0.236), gz), (1.6, 0.01, 0.55), WHITE, f"sign{k}"),
              box((SPAN / 2, s * (gy + 0.241), gz + 0.05), (1.2, 0.01, 0.25), BLACK, f"sign_txt{k}")]
    for side, xr in (("w", 0.0), ("e", SPAN)):  # end trucks with wheel housings
        p += [box((xr, 0, 0.32), (0.55, 3.4, 0.55), YEL, f"truck_{side}"),
              *[cyl((xr, s * 1.35, 0.15), (0, 1.5708, 0), 0.22, 0.5, DARK, f"wheel_{side}{k}") for k, s in enumerate((-1, 1))],
              box((xr, -1.75, 0.3), (0.5, 0.1, 0.4), RED, f"buffer_{side}0"),
              box((xr, 1.75, 0.3), (0.5, 0.1, 0.4), RED, f"buffer_{side}1"),
              cyl((xr + (0.45 if side == "w" else -0.45), 1.2, 0.55), (0, 1.5708, 0), 0.16, 0.45, DARK, f"drive_{side}")]
    # walkway with handrail along the +y girder, and the amber travel light + horn at mid span
    p += [box((SPAN / 2, gy + 0.62, gz - 0.45), (SPAN - 0.8, 0.75, 0.04), GREY, "walkway"),
          box((SPAN / 2, gy + 0.98, gz + 0.05), (SPAN - 0.8, 0.04, 0.04), YEL, "handrail"),
          box((SPAN / 2, gy + 0.98, gz - 0.2), (SPAN - 0.8, 0.03, 0.03), YEL, "midrail"),
          cyl((SPAN / 2 - 1.2, -gy - 0.28, gz - 0.55), (0, 0, 0), 0.09, 0.16, "0.98 0.6 0.05 1", "travel_light"),
          box((SPAN / 2 + 1.2, -gy - 0.28, gz - 0.55), (0.18, 0.12, 0.12), DARK, "horn"),
          box((0.8, gy + 0.62, gz - 0.2), (0.6, 0.5, 0.5), GREY, "control_panel")]
    return p


def trolley_parts():
    tz = 1.15 + 0.03  # trolley frame bottom = girder top
    p = [box((0, 0, tz + 0.25), (2.1, 2.1, 0.5), YEL, "trolley_frame"),
         cyl((0, 0, tz + 0.65), (0, 1.5708, 0), 0.30, 1.5, GREY, "drum"),  # top 8.63 m, under the 8.8 m roof beams
         box((0.95, 0.55, tz + 0.75), (0.5, 0.5, 0.45), BLUE, "hoist_motor"),
         box((0.95, -0.55, tz + 0.75), (0.5, 0.5, 0.45), DARK, "gearbox"),
         box((-0.95, 0, tz + 0.7), (0.3, 1.2, 0.5), GREY, "control_cabinet"),
         box((-0.95, 0.62, tz + 1.0), (0.12, 0.12, 0.12), RED, "limit_switch"),
         box((0.0, -0.95, tz + 0.55), (0.6, 0.18, 0.3), DARK, "overload_limiter"),
         # festoon cable loops hanging along the bridge from the trolley
         *[box((-0.4 - 0.55 * k, -1.25, tz + 0.15), (0.06, 0.06, 0.5 - 0.06 * k), BLACK, f"festoon{k}") for k in range(5)]]
    # the rope leaves the drum through the frame: the top rope segment sits in the hoist stages below
    return p


def stage_parts(k):
    # stage k's rope segment: two falls, from this stage's origin up one stage travel plus overlap
    top = STAGE_M + 0.15 + (1.0 if k == 1 else 0.0)  # the top segment reaches up into the trolley toward the drum
    return [cyl((0, s * 0.11, top / 2), (0, 0, 0), 0.012, top, DARK, f"rope{k}_{j}") for j, s in enumerate((-1, 1))]


def hook_parts():
    sl = SLING_M
    return [box((0, 0, -0.2), (0.34, 0.46, 0.4), YEL, "hook_block"),
            cyl((0, 0, -0.2), (1.5708, 0, 0), 0.17, 0.30, DARK, "sheave"),
            box((0, 0, -0.48), (0.08, 0.08, 0.16), STEEL, "hook_shank"),
            box((0, 0, -0.62), (0.22, 0.07, 0.12), STEEL, "hook"),
            box((0, 0, -0.58), (0.02, 0.09, 0.05), RED, "hook_latch"),
            # spreader bar under the hook, then two chain slings to the mould's eye bolts
            box((0, 0, -0.78), (0.08, 0.9, 0.12), YEL, "spreader"),
            *[box((0, s * 0.38, -0.78 - (sl - 0.78) / 2), (0.03, 0.03, sl - 0.78), STEEL, f"chain{j}")
              for j, s in enumerate((-1, 1))],
            *[box((0, s * 0.38, -sl + 0.02), (0.06, 0.03, 0.06), RED, f"shackle{j}") for j, s in enumerate((-1, 1))]]


def build() -> str:
    parts = [link("crane_base", 5000.0, base_parts()),
             link("cr_bridge", 2000.0, bridge_parts()),
             link("cr_trolley", 500.0, trolley_parts())]
    joints = [joint("cr_bridge", "prismatic", "crane_base", "cr_bridge", (0, 0, 0), "0 1 0", BRIDGE_Y),
              joint("cr_trolley", "prismatic", "cr_bridge", "cr_trolley", (0, 0, 0), "1 0 0", TROLLEY_X)]
    parent, z0 = "cr_trolley", HOOK_TOP_Z - RAIL_Z  # first stage origin at the hook's top position
    for k in range(1, STAGES + 1):
        name = f"cr_h{k}"
        parts.append(link(name, 20.0, stage_parts(k)))
        joints.append(joint(name, "prismatic", parent, name, (0, 0, z0 if k == 1 else 0.0), "0 0 1", (-STAGE_M, 0.0)))
        parent = name
    parts.append(link("cr_hook", 300.0, hook_parts()))
    joints.append(joint("cr_hook_fix", "fixed", parent, "cr_hook", (0, 0, 0), "0 0 1", (0, 0)).replace(
        '<axis xyz="0 0 1"/><limit lower="0" upper="0" effort="1000000.0" velocity="2.0"/>', ""))
    body = "".join(parts + joints)
    return '<?xml version="1.0"?>\n<robot name="crane_20t">' + _materials() + body + "</robot>\n"


def hook_world(bridge_y, trolley_x, lift):
    """World position of the hook link origin; lift = total lowered (m, >= 0)."""
    return (RUNWAY_X[0] + trolley_x, bridge_y, HOOK_TOP_Z - lift)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "out" / "crane_20t.urdf"
    out.write_text(build())
    print(out)
