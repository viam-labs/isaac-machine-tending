"""Top-entry part take-out for the speaker press as a URDF articulation (docs/TAKEOUT_CRANE_PLAN.md section 2).

Chain: base (beam on the fixed platen's flange seat) -> tk_traverse (prismatic +Y, toward the belt) -> tk_kick
(prismatic X, along the machine axis) -> tk_vertical (prismatic Z, down) -> tk_tilt (revolute about Y) -> cup frame.
tk_vert1 and tk_vertical are the two stages of a telescopic vertical
(each half the stroke). At tk_tilt 0 the 8 cups face down (belt); at +90 deg they face -X (the core half, B-side, of the open mould).
Base origin = tilt centre at home (all joints 0). Writes assets/out/takeout_spk.urdf.

Visuals are primitives; collisions only on the cup frame plate (the module adds each cup's own collider).
"""
from pathlib import Path

VERT_X = -0.45          # vertical on the clamp side of the beam (m, from the beam's seat)
CUP_X = (-0.27, -0.09, 0.09, 0.27)   # cup frame, tilt 0: along X once flipped down
CUP_Y = {"L": 0.22, "R": -0.22}
CUP_MOUNT_Z = -0.15    # cup mount below the tilt centre (cups 20 mm long: tip at -0.17)
TRAVERSE_M, KICK_M, VERTICAL_M = (0.0, 1.50), (-0.45, 0.10), (-1.95, 0.0)

YELLOW, GREY, DARK, BLUE = "0.95 0.72 0.05 1", "0.62 0.64 0.67 1", "0.12 0.12 0.13 1", "0.1 0.25 0.6 1"
ALU, BLACK, RED, AMBER, GREEN = "0.78 0.79 0.8 1", "0.05 0.05 0.05 1", "0.85 0.08 0.06 1", "0.95 0.6 0.05 1", "0.1 0.7 0.2 1"
V_HALF = VERTICAL_M[0] / 2  # telescopic vertical: two stages, each half the stroke


_MATS: dict = {}


def _mat(rgba):
    """A URDF-level named material for this colour (Isaac's URDF importer applies those, not inline colours)."""
    return _MATS.setdefault(rgba, f"mat{len(_MATS)}")


def _materials():
    return "".join(f'<material name="{n}"><color rgba="{c}"/></material>' for c, n in _MATS.items())


def box(xyz, size, rgba, name):
    return (f'<visual name="{name}"><origin xyz="{xyz[0]} {xyz[1]} {xyz[2]}"/><geometry><box size="{size[0]} {size[1]} {size[2]}"/>'
            f'</geometry><material name="{_mat(rgba)}"/></visual>')


def cyl(xyz, rpy, r, length, rgba, name):
    return (f'<visual name="{name}"><origin xyz="{xyz[0]} {xyz[1]} {xyz[2]}" rpy="{rpy[0]} {rpy[1]} {rpy[2]}"/><geometry>'
            f'<cylinder radius="{r}" length="{length}"/></geometry><material name="{_mat(rgba)}"/></visual>')


def inertial(m):
    i = max(m * 0.02, 1e-3)
    return f'<inertial><mass value="{m}"/><inertia ixx="{i}" iyy="{i}" izz="{i}" ixy="0" ixz="0" iyz="0"/></inertial>'


def link(name, mass, visuals, collision=""):
    return f'<link name="{name}">{inertial(mass)}{"".join(visuals)}{collision}</link>'


def joint(name, kind, parent, child, xyz, axis, lim, effort, vel):
    lo, hi = lim
    return (f'<joint name="{name}" type="{kind}"><parent link="{parent}"/><child link="{child}"/>'
            f'<origin xyz="{xyz[0]} {xyz[1]} {xyz[2]}"/><axis xyz="{axis}"/>'
            f'<limit lower="{lo}" upper="{hi}" effort="{effort}" velocity="{vel}"/></joint>')


def build() -> str:
    bz = 0.25            # traverse beam centre above the tilt's home height
    seat = -0.775        # flange seat on the fixed platen, below the tilt's home height
    y0, y1 = -0.45, 1.80  # beam ends
    L = y1 - y0
    ym = (y0 + y1) / 2
    pi2 = 1.5707963
    base = [
        # mounting pillar on the platen flange, with its foot plate
        box((0, -0.15, (seat + bz) / 2), (0.22, 0.26, bz - seat), YELLOW, "pillar"),
        box((0, -0.15, seat + 0.015), (0.34, 0.40, 0.03), DARK, "pillar_foot"),
        # traverse beam: box section, linear rail and rack on top, end caps, cable-chain tray on the clamp side
        box((0, ym, bz), (0.22, L, 0.22), YELLOW, "beam"),
        box((0, ym, bz + 0.12), (0.10, L, 0.02), ALU, "rail"),
        box((0.075, ym, bz + 0.12), (0.02, L, 0.03), DARK, "rack"),
        box((0, y0 - 0.01, bz), (0.24, 0.02, 0.24), DARK, "cap0"),
        box((0, y1 + 0.01, bz), (0.24, 0.02, 0.24), DARK, "cap1"),
        box((-0.16, ym + 0.2, bz + 0.05), (0.10, L - 0.4, 0.02), ALU, "chain_tray"),
        box((-0.16, ym - 0.1, bz + 0.09), (0.08, (L - 0.4) / 2, 0.06), BLACK, "chain_lower"),
        # stack light and controller box at the pillar
        cyl((0.16, -0.15, bz + 0.20), (0, 0, 0), 0.025, 0.25, DARK, "stack_pole"),
        cyl((0.16, -0.15, bz + 0.35), (0, 0, 0), 0.035, 0.05, RED, "stack_red"),
        cyl((0.16, -0.15, bz + 0.40), (0, 0, 0), 0.035, 0.05, AMBER, "stack_amber"),
        cyl((0.16, -0.15, bz + 0.45), (0, 0, 0), 0.035, 0.05, GREEN, "stack_green"),
        box((0.0, -0.36, bz - 0.25), (0.30, 0.14, 0.40), GREY, "controller"),
    ]
    carriage = [
        box((0, 0, bz + 0.02), (0.36, 0.34, 0.34), YELLOW, "carriage"),
        cyl((0.12, 0, bz + 0.25), (0, 0, 0), 0.06, 0.18, BLACK, "traverse_servo"),
        box((-0.16, 0.0, bz + 0.14), (0.08, 0.30, 0.10), BLACK, "chain_upper"),
    ]
    kick = [
        box((VERT_X / 2, 0, bz - 0.20), (abs(VERT_X) + 0.25, 0.20, 0.14), YELLOW, "kick_beam"),
        box((VERT_X, 0, bz - 0.05), (0.26, 0.26, 0.36), YELLOW, "vertical_head"),
        cyl((VERT_X + 0.16, 0, bz + 0.10), (0, pi2, 0), 0.05, 0.14, BLACK, "vertical_servo"),
        cyl((0.10, 0, bz - 0.20), (0, pi2, 0), 0.045, 0.12, BLACK, "kick_servo"),
    ]
    # outer stage of the vertical: rides half the stroke; tube 1.15 m from just below its origin upward
    vert1 = [box((0, 0, 0.55), (0.15, 0.15, 1.15), GREY, "outer_tube"),
             box((0, 0, -0.02), (0.18, 0.18, 0.05), DARK, "outer_collar")]
    # inner stage: origin at the tilt; tube up 1.1 m inside the outer one
    stage2 = [box((0, 0, 0.60), (0.11, 0.11, 1.10), ALU, "inner_tube"),
           box((0, 0, 0.05), (0.16, 0.14, 0.12), DARK, "tilt_housing"),
           cyl((0, 0, 0.0), (pi2, 0, 0), 0.05, 0.20, BLACK, "rotary_actuator")]
    frame = [box((0, 0, -0.06), (0.10, 0.10, 0.06), DARK, "tilt_flange"),
            box((0, 0, -0.10), (0.66, 0.05, 0.04), ALU, "spine")]
    frame += [box((x, 0, -0.115), (0.04, 0.56, 0.04), ALU, f"cup_bar{k}") for k, x in enumerate(CUP_X)]
    frame += [box((0, sy * 0.24, -0.10), (0.66, 0.03, 0.03), ALU, f"rail{k}") for k, sy in enumerate((-1, 1))]
    frame += [box((0, 0, -0.07), (0.20, 0.12, 0.05), BLUE, "vacuum_manifold")]
    parts = [
        link("tk_base", 200.0, base),
        link("tk_carriage", 30.0, carriage),
        link("tk_kick", 15.0, kick),
        link("tk_vert1", 6.0, vert1),
        link("tk_vert2", 6.0, stage2),
        link("tk_cup_frame", 4.0, frame,
             '<collision><origin xyz="0 0 -0.11"/><geometry><box size="0.70 0.60 0.05"/></geometry></collision>'),
        joint("tk_traverse", "prismatic", "tk_base", "tk_carriage", (0, 0, 0), "0 1 0", TRAVERSE_M, 4000, 4.0),
        joint("tk_kick", "prismatic", "tk_carriage", "tk_kick", (0, 0, 0), "1 0 0", KICK_M, 3000, 2.0),
        joint("tk_vert1", "prismatic", "tk_kick", "tk_vert1", (VERT_X, 0, 0), "0 0 1", (V_HALF, 0.0), 4000, 3.0),
        joint("tk_vertical", "prismatic", "tk_vert1", "tk_vert2", (0, 0, 0), "0 0 1", (V_HALF, 0.0), 4000, 3.0),
        joint("tk_tilt", "revolute", "tk_vert2", "tk_cup_frame", (0, 0, 0), "0 1 0", (0.0, 1.5707963), 500, 3.0),
    ]
    body = "".join(parts)
    return '<?xml version="1.0"?>\n<robot name="takeout_spk">' + _materials() + body + "</robot>\n"


def cup_mounts():
    """(name, lane, k, local_position m) for the 8 cups on tk_cup_frame; tool +Z = cup frame -Z (roll 180)."""
    return [(f"cup-{lane.lower()}{k}", lane, k, [x, CUP_Y[lane], CUP_MOUNT_Z]) for lane in ("L", "R") for k, x in enumerate(CUP_X)]


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "out" / "takeout_spk.urdf"
    out.write_text(build())
    print(out)
