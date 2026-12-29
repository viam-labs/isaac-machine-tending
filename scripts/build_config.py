"""Generate machine.json: the speaker-cover moulding cell for the viam-labs:isaac-sim module.

    python3 scripts/build_config.py                     # write machine.json (placeholders for your org and modules)
    python3 scripts/build_config.py --check             # fail if machine.json is stale
    python3 scripts/build_config.py --cell-module NS:NAME --traffic-module NS:NAME --file-org ORG -o my.json

Units: config frames in mm, Isaac props in m. World +x runs from the packing area at the belt end toward the press.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODULE = {"type": "registry", "name": "isaac-sim", "module_id": "viam-labs:isaac-sim", "version": "0.0.8",
          "first_run_timeout": "2h0m0s"}
SCENE_FILE = ("machine-tending-scene", "0.0.4")  # one archive File: USDs, URDFs, textures (scripts/build_assets.sh)
P = {"cell": "<CELL_MODULE_ID>", "traffic": "<TRAFFIC_MODULE_ID>", "file_org": "<FILE_ORG_ID>"}  # module ids: namespace:name
SEED = 7  # defect draw; change with --seed


GREY, BELT, STEEL, FABRIC, PRESENTER = (0.5, 0.5, 0.52), (0.12, 0.12, 0.13), (0.6, 0.62, 0.65), (0.15, 0.2, 0.35), (0.9, 0.85, 0.2)


RENDER = {}  # default RTX ("performance" turns glass black and metal dull)
RENDER_DT = 1 / 30  # render loop 30 Hz (physics 60 Hz)


def world(props, **extra) -> dict:
    return {"name": "sim-world", "api": "rdk:component:generic", "model": "viam-labs:isaac-sim:world",
            "attributes": {"headless": True, "livestream": False, "world_state_store": "world-state",
                           "camera_idle_sec": 2, "real_time": True, "physics_dt": 1 / 60, "rendering_dt": RENDER_DT, **RENDER, **extra, "props": props}}




def cell(file: str) -> str:
    return "${packages.archive.%s}/%s" % (SCENE_FILE[0], file)


def usd(name, path, pos_m, yaw_deg=0.0, scale=None, **kw) -> dict:
    p = {"name": name, "type": "usd", "usd_path": path, "position": [round(v, 5) for v in pos_m], "world_state": False,
         **kw}
    if yaw_deg:
        h = math.radians(yaw_deg) / 2
        p["orientation_wxyz"] = [round(math.cos(h), 7), 0, 0, round(math.sin(h), 7)]
    if scale:
        p["scale"] = list(scale)
    return p


def box_ob(label, center_mm, dims_mm) -> dict:
    return {"label": label, "center": [round(v, 1) for v in center_mm], "dims": [round(v, 1) for v in dims_mm]}


SPK_PART_MM = (120.0, 190.0, 18.0)  # on the nest: x, y (long side), thickness
CONV_X0_MM, CONV_TOP_MM, CONV_HALF_W_MM = 550.0, 769.0, 410.0  # belt_conveyor_spk: flat belt from x0 along +x
BELT_L_MM, BELT_GUIDE_Y_MM, BELT_GUIDE_TOP_MM = 3400.0, 377.5, 799.0  # SPK: belt_conveyor_spk_short (plant cells keep 4.9 m)
SPK_NEST_X_MM, SPK_LANE_Y_MM, SPK_NEST_TOP_MM = 620.0, 220.0, 775.0
PRESENTER_MM = (440.0, 0.0, 800.0)
# rejects: flash parts go into a regrind bin through its funnel; clip defects go through
# the slotted lid of a red QC-hold tote ahead of each cart (regrind_bin_spk / qc_hold_tote_stand, origin floor centre)
SCRAP_MM = {"L": (430.0, 260.0, 750.0), "R": (430.0, -260.0, 750.0)}  # funnel mouth centre, top z 
HOLD_MM = {"L": (560.0, 555.0, 850.0), "R": (560.0, -555.0, 850.0)}  # lid opening centre, lid top z 
# pocket_cart_speaker (assets/build_assets.py): openings rows at local x -0.2945 + k*0.137, slots at y -0.144 +
# j*0.032, pocket floor 0.847 m. Yawed 180 (push handle away from the conveyor) and placed so row 0 sits at
# x = 360 mm and the innermost slot at |y| = 576 mm, matching the cell module's tray attribute.
SPK_CART_ORIGIN_M = {"L": (0.0655, 0.720), "R": (0.0655, -0.720)}
SPK_ROW_X0_MM, SPK_BIN_Y0_MM, SPK_BIN_FLOOR_MM = 360.0, 560.0, 847.0
SPK_ROW_MM, SPK_SLOT_MM, SPK_ROWS, SPK_SLOTS = 137.0, 32.0, 4, 10
# moulding machine turned 90 deg: its axis runs along x beside the belt, operator side (-y) to the aisle. The
# part take-out on the fixed platen (local x 0.985) traverses out over the belt and sets each L/R pair down at
# x 4.80, y +/-0.22 (cup frame 0.435 behind the pillar, at the mould's parting line).
IMM_ORIGIN_M, IMM_YAW = (4.25, -1.55), 0.0
TAKEOUT_M = (IMM_ORIGIN_M[0] + 0.985, IMM_ORIGIN_M[1])
BELT_DROP_X_MM = (TAKEOUT_M[0] - 0.435) * 1000
# behind the packing area: auto-pack pallet bin for full trays, tray/pallet labeler, mid-height fence 10 ft (3.05 m)
# behind the packing area with a 2 m pallet-jack gate, OEE screen inside the fence corner facing the cell
PALLET_BIN_M = (-1.60, 0.0)
FENCE_X_M = -3.05
OEE_M, OEE_YAW = (-2.70, -2.20), 28.0
# the SPK machine is turned so its clamp end faces the packing area (imm_spk_rh, mirrored
# in x: mould at local x -0.552, clamp end -2.15, injection end +2.40, operator side -y). A top-entry part take-out
# on the fixed platen's flange seat (machine-local x -0.125; imm_takeout_spk cups at pillar-local (+0.435, 1.23 / 1.67,
# 0.95)) sets each L/R pair A-side up at x 3.71. The belt runs 3.4 m inside a 2 m mesh cage; it leaves the cage
# through an 850 mm tunnel hood at x 1.0.
SPK_IMM_M = (3.40, -1.45)
SPK_TAKEOUT_M = (SPK_IMM_M[0] - 0.125, SPK_IMM_M[1])
SPK_DROP_X_MM = (SPK_TAKEOUT_M[0] + 0.435) * 1000
# 8-cavity mould (4 L + 4 R per shot): the take-out's 8-cup tool has cups at pillar-local x 15/195/375/555 mm
SPK_DROP_XS_MM = [round((SPK_TAKEOUT_M[0] + dx) * 1000, 1) for dx in (0.015, 0.195, 0.375, 0.555)]
CAGE_Y_M, CAGE_X0_M, CAGE_X1_M = 1.50, 1.0, 4.05  # ~1.0 m walkway inside the cage beside the belt
TUNNEL_X0_M, TUNNEL_HALF_W_M, TUNNEL_TOP_M = 1.0, 0.455, 0.895
SPK_POOL = 60  # per lane: a tray of 40 plus queue and rejects; parts recycle after a tray swap
SPK_PARK_M = {"L": (-12.4, 1.0), "R": (-12.4, -1.0)}  # behind the west wall, out of the main aisle 


def _loop(x_up, x_down, y0, y1, r=1.1, n=6):
    """A closed forklift loop: north at x_up, a rounded U-turn, south at x_down, a rounded U-turn."""
    cx, rr = (x_up + x_down) / 2, abs(x_down - x_up) / 2
    top = [(cx - rr * math.cos(math.pi * k / n) * (1 if x_up < x_down else -1), y1 + rr * math.sin(math.pi * k / n))
           for k in range(n + 1)]
    bot = [(cx + rr * math.cos(math.pi * k / n) * (1 if x_up < x_down else -1), y0 - rr * math.sin(math.pi * k / n))
           for k in range(n + 1)]
    return [[round(x, 3), round(y, 3)] for x, y in top + bot]


# plant traffic (module/traffic.py): planar x/y/yaw joint chains (assets/agents_urdf.py) on waypoint loops in the west
# main aisle, one timed joint move per leg (teleporting props cost ~5.5 ms of sim loop a call)
AGENTS = [
    {"name": "forklift", "path": _loop(-7.6, -5.6, -9.5, 15.0), "speed": 1.8, "turn_dps": 40,
     "dwell": {"6": 8, "13": 6}, "urdf": "agent_forklift"},
    {"name": "walker-1", "path": [[-3.4, -9.0], [-3.4, 15.0]], "speed": 1.2, "turn_dps": 120, "dwell": {"1": 5},
     "urdf": "agent_ped"},
    {"name": "walker-2", "path": [[-4.5, 14.0], [-4.5, -7.5], [-3.3, -7.5]], "speed": 1.0, "turn_dps": 120,
     "dwell": {"2": 12}, "urdf": "agent_ped"},
    # the pallet-jack walker: in from the aisle to the speaker cell gate and back (the pump unit leads, toward -X)
    {"name": "pallet-jack", "path": [[FENCE_X_M - 0.9, 0.0], [-4.5, 0.0], [-4.5, 10.0], [-4.5, 0.0]], "speed": 0.8,
     "turn_dps": 60, "dwell": {"0": 25, "2": 15}, "urdf": "agent_jack"},
]


def agent_components() -> list[dict]:
    """One `arm` component per agent: joints ag_x, ag_y (mm, world) and ag_yaw (deg); max_joint_deg_s is the agent's speed
    (1 deg/s = 17.45 mm/s), so it also caps the turn rate. This is only how the traffic module moves them."""
    out = []
    for a in AGENTS:
        x, y = a["path"][0]
        out.append({"name": a["name"], "api": "rdk:component:arm", "model": "viam-labs:isaac-sim:arm",
                    "attributes": {"world": "sim-world", "prim_path": f"/World/traffic_{a['name'].replace('-', '_')}", "move_timeout_sec": 120,
                                   "usd_path": "${packages.archive.%s}/%s.urdf" % (SCENE_FILE[0], a["urdf"]),
                                   "urdf_fix_base": True, "position": [0.0, 0.0, 0.0],
                                   "joint_names": ["ag_x", "ag_y", "ag_yaw"],
                                   "end_effector_prim": f"/World/traffic_{a['name'].replace('-', '_')}/ag_body",
                                   "initial_joint_positions_deg": [x * 1000, y * 1000, 0.0],
                                   "max_joint_deg_s": round(a["speed"] * 1000 / 17.4533, 2)}})
    return out
VIEW_CAMS = {  # name: (position mm, target m); every camera renders while it is read
    "view-iso": ((-2600, 3400, 3000), [1.2, 0.0, 0.7]),
    "view-aisle": ((-9300, -11300, 4200), [-3.5, 3.0, 0.6]),
    "view-roof": ((-2000, -9000, 1700), [1.0, 6.0, 7.5]),
    "view-oee": ((-920, -1255, 1850), [-2.7, -2.2, 1.85]),
    "view-press": ((2700, 3400, 4700), [2.9, -0.9, 1.6]),
    "view-crane": ((-2500, -9500, 6200), [4.5, 4.0, 2.2]),
    "view-belt": ((1500, 1100, 1400), [0.55, 0.0, 0.8]),
    "view-parts": ((250, -250, 1150), [0.66, 0.0, 0.78]),  # close-up from the packing side: nests and parts
}


PLANT_CELLS = {  # name: (cell centre y m, part USD, box USD, parts on the belt (x m, dy m, yaw deg))
    "glove": (7.5, "glove_box_door.usda", "pocket_box_glove.usda", [(0.75, -0.22, 90.0), (0.75, 0.22, 90.0), (1.6, 0.0, 90.0)]),
    "door": (-7.5, "door_panel_L.usda", "pocket_box_door.usda", [(1.05, 0.0, 90.0), (2.4, 0.0, 90.0)]),
}


def plant_cells() -> list[dict]:
    """The glove-box and door-panel lines, static layout: moulding machine, part take-out, belt with parts, pocket
    pallet boxes either side of the belt end."""
    props = []
    for name, (yc, part_usd, box_usd, belt) in PLANT_CELLS.items():
        props += [usd(f"{name}_conveyor", cell("belt_conveyor_spk.usda"), (CONV_X0_MM / 1000, yc, 0), fixed=True),
                  usd(f"{name}_imm", cell("injection_moulding_machine.usda"), (IMM_ORIGIN_M[0], yc + IMM_ORIGIN_M[1], 0), IMM_YAW),
                  usd(f"{name}_takeout", cell("imm_part_takeout.usda"), (TAKEOUT_M[0], yc + TAKEOUT_M[1], 0)),
                  usd(f"{name}_box_L", cell(box_usd), (0.0, yc + 1.15, 0)),
                  usd(f"{name}_box_R", cell(box_usd), (0.0, yc - 1.15, 0)),
                  usd(f"{name}_operator", cell("mannequin_hivis.usda"), (4.6, yc - 2.9, 0), 90.0),
                  tape(f"{name}_tape_back", (-0.95, yc - 1.9), 3.8, 90.0),
                  tape(f"{name}_tape_L", (-0.95, yc + 1.9), 3.6, 0.0),
                  tape(f"{name}_tape_R", (-0.95, yc - 1.9), 3.6, 0.0),
                  tape(f"{name}_tape_operator", (0.8, yc - 3.6), 7.5, 0.0)]
        for k, (x, dy, yaw) in enumerate(belt):
            props.append(usd(f"{name}_part_{k}", cell(part_usd), (CONV_X0_MM / 1000 + x, yc + dy, CONV_TOP_MM / 1000 + 0.001), yaw))
    return props


def cart_pockets() -> list[dict]:
    """Physical pocket floors and low slot dividers in each speaker-cover cart (the fabric pockets in the cart USD
    are visual only, so a released part would fall through). Dividers stop 40 mm above the floor so the tool body
    (beside the part, inner slots still empty) clears them; parts stand 190 mm tall."""
    fabric = [0.11, 0.17, 0.4]
    props = []
    for lane, sgn in (("L", 1), ("R", -1)):
        y0, y1 = SPK_BIN_Y0_MM, SPK_BIN_Y0_MM + SPK_SLOTS * SPK_SLOT_MM
        for r in range(SPK_ROWS):
            x = SPK_ROW_X0_MM - r * SPK_ROW_MM
            props.append({"name": f"cart{lane}_floor{r}", "type": "cube", "fixed": True, "size": 1,
                          "scale": [0.13, (y1 - y0) / 1000, 0.006],
                          "position": [x / 1000, sgn * (y0 + y1) / 2000, (SPK_BIN_FLOOR_MM - 3) / 1000],
                          "color": fabric, "world_state": False})
            # outer wall: a part released in the outermost slot tipped over the 40 mm divider and off the cart
            props.append({"name": f"cart{lane}_wall{r}", "type": "cube", "fixed": True, "size": 1,
                          "scale": [0.13, 0.004, 0.16],
                          "position": [x / 1000, sgn * (y1 + 3) / 1000, (SPK_BIN_FLOOR_MM + 80) / 1000],
                          "color": fabric, "world_state": False})
            for j in range(SPK_SLOTS + 1):
                props.append({"name": f"cart{lane}_div{r}_{j}", "type": "cube", "fixed": True, "size": 1,
                              "scale": [0.13, 0.002, 0.04],
                              "position": [x / 1000, sgn * (y0 + j * SPK_SLOT_MM) / 1000, (SPK_BIN_FLOOR_MM + 20) / 1000],
                              "color": fabric, "world_state": False})
    return props


# ---- interface numbers from assets/build_assets.py (auto_pack_bin, oee_display); see its docstrings ----
BIN_SLOTS_LOCAL = [((x, 0.0, z), 90.0) for z in (0.150, 0.366, 0.582, 0.798) for x in (-0.368, 0.0, 0.368)]  # tray origins, fill order
OEE_ROWS = [("oee", "oee_bar_green", -0.080, 2.060), ("availability", "oee_bar_green", -0.080, 1.970),
            ("performance", "oee_bar_green", -0.080, 1.880), ("quality", "oee_bar_green", -0.080, 1.790),
            ("tray_L", "oee_bar_blue", -0.080, 1.695), ("tray_R", "oee_bar_blue", -0.080, 1.628),
            ("pallet", "oee_bar_amber", -0.080, 1.561)]  # (row, bar file, window left y, window centre z) in oee_display
OEE_BAR_X, OEE_W, OEE_HIDE = 0.106, 0.5, 0.02  # an empty bar parks OEE_HIDE further left so no sliver shows
TRAYS_PER_LANE = 12
HIDE_M = [-8.0, 0.0, -3.0]  # under the floor, out of sight


def quat_yaw(deg):
    h = math.radians(deg) / 2
    return [round(math.cos(h), 7), 0.0, 0.0, round(math.sin(h), 7)]


def bin_slots():
    """World [x, y, z, qw, qx, qy, qz] of each tray slot in the pallet bin (the bin is not yawed)."""
    return [[round(PALLET_BIN_M[0] + x, 4), round(PALLET_BIN_M[1] + y, 4), round(z, 4), *quat_yaw(yaw)]
            for (x, y, z), yaw in BIN_SLOTS_LOCAL]


PALLET_LABEL = ("pallet_label", [PALLET_BIN_M[0] - 0.2, PALLET_BIN_M[1] + 0.502, 0.72])


def tray_and_pallet_props() -> list[dict]:
    """Full-tray props the cell moves into the pallet bin (12 per lane, hidden under the floor) and the pallet
    label the tray labeler applies to the bin's +y face when the pallet is full."""
    props = []
    for lane in ("L", "R"):
        for k in range(TRAYS_PER_LANE):
            props.append(usd(f"tray_full_{lane}_{k:02d}", cell(f"speaker_tray_full_{lane}.usda"), HIDE_M, fixed=True))
    props.append({"name": PALLET_LABEL[0], "type": "cube", "fixed": True, "size": 1, "scale": [0.15, 0.002, 0.10],
                  "position": HIDE_M, "color": [0.93, 0.93, 0.9], "world_state": False})
    return props


def oee_bar_poses():
    """{row: {"prop", "p0", "p1", "q"}}: a bar's origin (its +y end) at value 0 and 1, world frame."""
    a = math.radians(OEE_YAW)
    def w(x, y, z):
        return [round(OEE_M[0] + x * math.cos(a) - y * math.sin(a), 4), round(OEE_M[1] + x * math.sin(a) + y * math.cos(a), 4),
                round(z, 4)]
    return {row: {"prop": f"oee_bar_{row}", "p0": w(OEE_BAR_X, yl - OEE_HIDE, z), "p1": w(OEE_BAR_X, yl + OEE_W, z), "q": quat_yaw(OEE_YAW)}
            for row, _f, yl, z in OEE_ROWS}


def oee_props() -> list[dict]:
    bars = oee_bar_poses()
    return [usd(f"oee_bar_{row}", cell(f"{f}.usda"), bars[row]["p0"], OEE_YAW, fixed=True) for row, f, _y, _z in OEE_ROWS]


def tape(name, start_m, length_m, yaw_deg) -> dict:
    return usd(name, cell("floor_tape_yellow_5m.usda"), (start_m[0], start_m[1], 0.001), yaw_deg,
               scale=[length_m / 5.0, 1, 1])


# part take-out as an articulation (assets/takeout_urdf.py): base origin =
# tilt centre at home, over the flange seat with the vertical on the clamp side; 8 weld-backend cups on tk_cup_frame
TAKEOUT_ART = True
TAKEOUT_BASE_M = (SPK_IMM_M[0] - 0.125, SPK_IMM_M[1], 2.85)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets"))
import takeout_urdf  # noqa: E402


def takeout_components() -> list[dict]:
    comps = [{"name": "part-takeout", "api": "rdk:component:arm", "model": "viam-labs:isaac-sim:arm",
              "attributes": {"world": "sim-world", "usd_path": "${packages.archive.%s}/takeout_spk.urdf" % SCENE_FILE[0], "prim_path": "/World/part_takeout",
                             "urdf_fix_base": True, "position": list(TAKEOUT_BASE_M),
                             "joint_names": ["tk_traverse", "tk_kick", "tk_vert1", "tk_vertical", "tk_tilt"],
                             "end_effector_prim": "/World/part_takeout/tk_cup_frame", "move_timeout_sec": 120,
                             "max_joint_deg_s": 86.0, "max_joint_deg_s2": 300.0}}]  # 86 deg/s = 1.5 m/s on the slides
    for name, lane, k, pos in takeout_urdf.cup_mounts():
        comps.append({"name": name, "api": "rdk:component:gripper", "model": "viam-labs:isaac-sim:gripper",
                      "depends_on": ["part-takeout"],
                      "attributes": {"world": "sim-world", "arm": "part-takeout", "asset": "suction",
                                     "parent_prim": "/World/part_takeout/tk_cup_frame", "local_position": pos,
                                     "local_orientation_rpy_deg": [180, 0, 0], "cup_radius_m": 0.02,
                                     "cup_height_m": 0.02, "reach_m": 0.03, "suction_backend": "weld"}})
    return comps


# press cycle geometry (cell attribute "press"; module/cell.py _shot). Joints: traverse mm, kick mm,
# vertical mm, tilt deg (89.99 = cups facing the core, 0 = cups down).
PRESS_STROKE_MM = 450.0  # moving platen opening: the core face (closed at the parting plane, machine-local -0.552) to -1.002
MOULD_Z_M = 1.5
CORE_X_M = SPK_IMM_M[0] - 0.552 - 0.45  # core face with the mould open
TK_TILT_X_M = TAKEOUT_BASE_M[0] + takeout_urdf.VERT_X
TK_TIP_M = -(takeout_urdf.CUP_MOUNT_Z - 0.02)  # tilt centre to cup tip
TK_TRAVERSE_MM = round((0.0 - TAKEOUT_BASE_M[1]) * 1000, 1)  # over the belt centreline (lanes at +/-0.22)
TK_KICK_MM = round((CORE_X_M + 0.018 + 0.003 - (TK_TILT_X_M - TK_TIP_M)) * 1000, 1)
TK_BELT_MM = round((CONV_TOP_MM / 1000 + 0.018 + 0.003 + TK_TIP_M - TAKEOUT_BASE_M[2]) * 1000, 1)
TK_DOWN_MM = round((MOULD_Z_M - TAKEOUT_BASE_M[2]) * 1000, 1)
def _tk(tr, kick, vert, tilt):  # the telescopic vertical splits its travel over its two stages
    return [tr, kick, round(vert / 2, 1), round(vert / 2, 1), tilt]


TK_JOINTS = {"home": _tk(0.0, 0.0, 0.0, 89.99), "down": _tk(0.0, 0.0, TK_DOWN_MM, 89.99),
             "in": _tk(0.0, TK_KICK_MM, TK_DOWN_MM, 89.99), "out": _tk(TK_TRAVERSE_MM, 0.0, 0.0, 89.99),
             "flat": _tk(TK_TRAVERSE_MM, 0.0, 0.0, 0.0), "belt": _tk(TK_TRAVERSE_MM, 0.0, TK_BELT_MM, 0.0)}
TK_DROP_XS_MM = [round((TK_TILT_X_M + cx) * 1000, 1) for cx in takeout_urdf.CUP_X]
CORE_POS = {lane: [[round(CORE_X_M + 0.0005, 4), round(SPK_IMM_M[1] + cy, 4), round(MOULD_Z_M - cx + 0.0002, 4)]
                   for cx in takeout_urdf.CUP_X] for lane, cy in takeout_urdf.CUP_Y.items()}


def core_props_pos() -> list[dict]:
    out = [{"prop": "mould_core_face", "pos": [CORE_X_M - 0.005, SPK_IMM_M[1], MOULD_Z_M]}]
    for lane, cy in takeout_urdf.CUP_Y.items():
        for k, cx in enumerate(takeout_urdf.CUP_X):
            out.append({"prop": f"mould_ledge_{lane}{k}", "pos": [CORE_X_M + 0.011, SPK_IMM_M[1] + cy, MOULD_Z_M - cx - 0.06 - 0.0045]})
    return out


# overhead crane (assets/crane_urdf.py) and the speaker moulds it changes; the URDF ships in the scene File
import crane_urdf  # noqa: E402
MOULD_CLOSED_M = (round(SPK_IMM_M[0] - 0.552, 4), SPK_IMM_M[1], MOULD_Z_M)
MOULD_STAND_M = (7.4, 14.6)  # staging stand (mould_rack) under the crane lane
MOULD_SPOT = {"m1": [MOULD_STAND_M[0], MOULD_STAND_M[1] - 0.65, 0.655],
              "m2": [MOULD_STAND_M[0], MOULD_STAND_M[1] + 0.65, 0.655]}
CRANE_LANE_X = 7.4
CRANE_PARK = (CRANE_LANE_X, 12.0)
HOOK_ABOVE_MOULD = 0.42 + crane_urdf.SLING_M  # mould centre to hook link origin with the slings on the eye bolts


def crane_components() -> list[dict]:
    """Three `arm` components on one articulation (each its own speed): bridge 40 m/min, trolley 20 m/min, hoist 8 m/min over
    five stages."""
    j = crane_urdf
    common = {"world": "sim-world", "prim_path": "/World/crane", "move_timeout_sec": 240}
    bridge = {"name": "crane-bridge", "api": "rdk:component:arm", "model": "viam-labs:isaac-sim:arm",
              "attributes": {**common, "usd_path": "${packages.archive.%s}/crane_20t.urdf" % SCENE_FILE[0],
                             "urdf_fix_base": True, "position": [j.RUNWAY_X[0], 0.0, j.RAIL_Z],
                             "joint_names": ["cr_bridge"], "end_effector_prim": "/World/crane/cr_bridge",
                             "initial_joint_positions_deg": [CRANE_PARK[1] * 1000], "max_joint_deg_s": 38.2}}
    trolley = {"name": "crane-trolley", "api": "rdk:component:arm", "model": "viam-labs:isaac-sim:arm",
               "depends_on": ["crane-bridge"],
               "attributes": {**common, "joint_names": ["cr_trolley"], "end_effector_prim": "/World/crane/cr_trolley",
                              "initial_joint_positions_deg": [(CRANE_PARK[0] - j.RUNWAY_X[0]) * 1000], "max_joint_deg_s": 19.1}}
    hoist = {"name": "crane-hoist", "api": "rdk:component:arm", "model": "viam-labs:isaac-sim:arm",
             "depends_on": ["crane-bridge"],
             "attributes": {**common, "joint_names": [f"cr_h{k}" for k in range(1, j.STAGES + 1)],
                            "end_effector_prim": "/World/crane/cr_hook",
                            "initial_joint_positions_deg": [0.0] * j.STAGES, "max_joint_deg_s": 1.53}}
    return [bridge, trolley, hoist]


def mould_props() -> list[dict]:
    m2 = MOULD_SPOT["m2"]
    return [usd("mould1_a", cell("mould_spk_a.usda"), MOULD_CLOSED_M, fixed=True),
            usd("mould1_b", cell("mould_spk_b.usda"), MOULD_CLOSED_M, fixed=True),
            usd("mould2_a", cell("mould_spk2_a.usda"), tuple(m2), fixed=True),
            usd("mould2_b", cell("mould_spk2_b.usda"), tuple(m2), fixed=True),
            usd("mould_strap", cell("mould_strap.usda"), tuple(HIDE_M), fixed=True),
            usd("mould_rack", cell("mould_rack.usda"), (*MOULD_STAND_M, 0.0), fixed=True)]


def press_attrs() -> dict:
    return {"platen": {"prop": "imm_platen", "closed": [SPK_IMM_M[0], SPK_IMM_M[1], 0.0], "stroke_mm": PRESS_STROKE_MM,
                       "steps": 6, "step_s": 0.15},
            "joints": TK_JOINTS, "core": CORE_POS, "q_core": [0.5, 0.5, 0.5, 0.5], "core_props": core_props_pos(),
            "hide": list(HIDE_M), "cool_s": 20.0,
            "mould": {"closed": list(MOULD_CLOSED_M), "sets": {"m1": {"a": "mould1_a", "b": "mould1_b"},
                                                                 "m2": {"a": "mould2_a", "b": "mould2_b"}},
                      "rack": MOULD_SPOT, "strap": "mould_strap", "hook_above_centre": HOOK_ABOVE_MOULD,
                      "park": list(CRANE_PARK), "dwell_s": 4,
                      "crane": {"runway_x0": crane_urdf.RUNWAY_X[0], "hook_top_z": crane_urdf.HOOK_TOP_Z,
                                "stages": crane_urdf.STAGES, "carry_z": 5.6, "lane_x": CRANE_LANE_X}}}

def scene(seed: int = SEED) -> dict:
    """The speaker-cover moulding cell in the plant bay: press with part take-out, caged belt to two nests, labeler,
    two 40-pocket trays on roll carts, regrind bins and QC-hold totes, pallet bin, OEE screen, crane bay, two more
    press lines as static layout, plant traffic."""
    props = [
        usd("conveyor", cell("belt_conveyor_spk_short.usda"), (CONV_X0_MM / 1000, 0, 0), fixed=True),
        usd("imm", cell("imm_spk_rh.usda"), (*SPK_IMM_M, 0)),
        # belt cage: +y run (door, then panel), far end, packing-end stub; the tunnel hood is the packing-end wall
        usd("cage_door", cell("guard_fence_door_w1000.usda"), (CAGE_X0_M + 0.5, CAGE_Y_M, 0), fixed=True),
        usd("cage_side", cell("guard_fence_panel_w1400.usda"), (CAGE_X0_M + 1.0 + 0.7, CAGE_Y_M, 0), fixed=True),
        usd("cage_side2", cell("guard_fence_panel_w650.usda"), (CAGE_X0_M + 2.4 + 0.325, CAGE_Y_M, 0), fixed=True),
        usd("cage_end", cell("guard_fence_panel_w1400.usda"), (CAGE_X1_M, CAGE_Y_M - 0.70, 0), 90.0, fixed=True),
        usd("cage_end2", cell("guard_fence_panel_w740.usda"), (CAGE_X1_M, CAGE_Y_M - 1.40 - 0.37, 0), 90.0, fixed=True),
        usd("cage_stub", cell("guard_fence_panel_w1045.usda"), (CAGE_X0_M, (TUNNEL_HALF_W_M + CAGE_Y_M) / 2, 0), 90.0, fixed=True),
        usd("tunnel", cell("tunnel_guard_spk.usda"), (TUNNEL_X0_M, 0, 0), fixed=True),
        usd("scanner", cell("safety_scanner_post.usda"), (0.95, 1.15, 0), 180.0),
        usd("tcu", cell("mould_temp_controller.usda"), (6.3, -0.85, 0), 90.0),
        usd("loader", cell("hopper_loader.usda"), (6.35, -2.1, 0)),
        usd("gaylord", cell("resin_gaylord.usda"), (7.1, -0.9, 0)),
        usd("instructions", cell("work_instruction_board.usda"), (-2.7, 2.2, 0), -28.0),
        usd("labeler", cell("print_apply_labeler.usda"), (PRESENTER_MM[0] / 1000, 0, 0), fixed=True),
        usd("pallet_bin", cell("auto_pack_bin.usda"), (*PALLET_BIN_M, 0), fixed=True),
        usd("tray_labeler", cell("tray_labeler.usda"), (PALLET_BIN_M[0], 0.95, 0), -90.0),
        usd("gate", cell("mid_fence_gate.usda"), (FENCE_X_M, 0, 0), 90.0),
        *[usd(f"fence_{k}", cell("mid_fence_panel.usda"), (FENCE_X_M, y, 0), 90.0)
          for k, y in enumerate((-2.5, -1.5, 1.5, 2.5))],
        usd("oee_screen", cell("oee_display.usda"), (*OEE_M, 0), OEE_YAW),
        usd("cart_L", cell("pocket_cart_speaker.usda"), (*SPK_CART_ORIGIN_M["L"], 0), 180.0),
        usd("cart_R", cell("pocket_cart_speaker.usda"), (*SPK_CART_ORIGIN_M["R"], 0), 180.0),
        usd("operator", cell("mannequin_hivis.usda"), (4.6, -2.9, 0), 90.0),
    ]
    # the open mould's core (B half, moving side): a face the ejected parts sit against and a ledge under each
    # cavity, so a part waits on the core for the take-out cups as it does after the ejector stroke
    if TAKEOUT_ART:
        props.append(usd("imm_platen", cell("imm_spk_platen.usda"), (*SPK_IMM_M, 0), fixed=True))
        for c in core_props_pos():  # spawned out of sight; the press service shows them while the mould is open
            face = c["prop"] == "mould_core_face"
            props.append({"name": c["prop"], "type": "cube", "fixed": True, "size": 1,
                          "scale": [0.01, 0.75, 0.80] if face else [0.022, 0.10, 0.008], "color": [0.18, 0.19, 0.2],
                          "world_state": False, "position": list(HIDE_M)})
    # mesh header over the tunnel hood (closes the packing-end wall above it, up to the 2 m guard line)
    props.append(usd("tunnel_header", cell("tunnel_header_mesh.usda"), (TUNNEL_X0_M, 0, TUNNEL_TOP_M), 90.0, fixed=True))
    # nest plates, regrind bins (flash scrap), QC-hold totes (clip defects)
    for lane, y in (("L", SPK_LANE_Y_MM), ("R", -SPK_LANE_Y_MM)):
        props.append({"name": f"nest_{lane}", "type": "cube", "fixed": True, "size": 1, "scale": [0.16, 0.22, 0.006],
                      "position": [SPK_NEST_X_MM / 1000, y / 1000, (SPK_NEST_TOP_MM - 3) / 1000],
                      "color": [0.15, 0.16, 0.18], "world_state": False})
    props += tray_and_pallet_props() + oee_props() + (mould_props() if TAKEOUT_ART else [])
    # crane travel lane (yellow chevron band) and the red keep-clear box at the mould stand
    props += [tape("tape_crane_lane_w", (CRANE_LANE_X - 0.6, -2.6), 18.5, 90.0), tape("tape_crane_lane_e", (CRANE_LANE_X + 0.6, -2.6), 18.5, 90.0)]
    for lane in ("L", "R"):
        props.append(usd(f"regrind_{lane}", cell("regrind_bin_spk.usda"), (SCRAP_MM[lane][0] / 1000, SCRAP_MM[lane][1] / 1000, 0), fixed=True))
        props.append(usd(f"qc_hold_{lane}", cell("qc_hold_tote_stand.usda"), (HOLD_MM[lane][0] / 1000, HOLD_MM[lane][1] / 1000, 0), fixed=True))
    # floor markings: work area and aisles
    props += [tape("tape_cell_back", (-2.45, -1.35), 2.7, 90.0), tape("tape_cell_L", (-2.45, 1.35), 3.35, 0.0),
              tape("tape_cell_R", (-2.45, -1.35), 3.3, 0.0), tape("tape_operator", (0.8, -3.6), 7.5, 0.0),
              usd("walk_0", cell("floor_tape_green_5m.usda"), (0.8, -2.6, 0.001), 0.0, scale=[7.5 / 5.0, 1, 1]),
              tape("tape_aisle_L", (-3.0, 2.6), 8.0, 0.0), tape("tape_aisle_R", (-3.0, -3.6), 3.8, 0.0)]
    props += plant_cells() + cart_pockets()
    try:  # static plant scenery (aisles, safety and housekeeping props): scripts/plant_scenery.py
        from plant_scenery import plant_scenery
        props += plant_scenery(usd, cell)
    except ImportError:
        pass
    props.append(usd("floor_concrete", cell("floor_concrete.usda"), (0.0, 0.0, 0.0004), fixed=True))  # baked CC0 concrete
    from shell_scenery import shell_scenery  # roof deck, wall liner, docks, signs: assets/build_shell.py
    props += shell_scenery(usd, cell)
    props.append({"name": "pool_floor", "type": "cube", "fixed": True, "size": 1, "scale": [5.2, 6.0, 0.02],
                  "position": [-13.0, 0.0, -0.01], "color": [0.3, 0.3, 0.3], "world_state": False})
    # pool: 60 parts per lane parked outside the west wall; the cell feeds, books and recycles them
    defects = draw_defects(seed)
    for lane in ("L", "R"):
        px0, py0 = SPK_PARK_M[lane]
        sgn = 1 if lane == "L" else -1
        for i in range(SPK_POOL):
            r, c = divmod(i, 8)
            nm = f"spk{lane}_{i:02d}"
            f = {"flash": "_b", "clip": "_c"}.get(defects[lane].get(nm, ""), "_a")
            props.append(usd(nm, cell(f"speaker_cover_{lane}{f}.usda"), (px0 - r * 0.25, py0 + sgn * c * 0.22, 0.001), mass=0.08))
    cams = [{"name": n, "api": "rdk:component:camera", "model": "viam-labs:isaac-sim:camera",
             "frame": {"parent": "world", "translation": dict(zip("xyz", p))},
             "attributes": {"world": "sim-world", "target": t, "width": 1280, "height": 720}}
            for n, (p, t) in VIEW_CAMS.items()]
    comps = [world(props, usd_stage=cell("plant_stage.usda")), *cams, *takeout_components(), *crane_components(),
             *agent_components()]
    return {
        "modules": [MODULE,
                    {"type": "registry", "name": "machine-tending-cell", "module_id": P["cell"], "version": "latest"},
                    {"type": "registry", "name": "plant-traffic", "module_id": P["traffic"], "version": "latest"}],
        "packages": [{"name": SCENE_FILE[0], "package": f"{P['file_org']}/{SCENE_FILE[0]}", "type": "archive",
                      "version": SCENE_FILE[1]}],
        "components": comps,
        "services": [{"name": "world-state", "api": "rdk:service:world_state_store", "model": "rdk:builtin:builtin"},
                     {"name": "traffic", "api": "rdk:service:generic", "model": f"{P['traffic']}:plant-traffic",
                      "attributes": {"agents": [{**{k: v for k, v in a.items() if k != "urdf"}, "arm": a["name"]}
                                                for a in AGENTS]}},
                     {"name": "cell", "api": "rdk:service:generic", "model": f"{P['cell']}:machine-tending-cell",
                      "attributes": cell_attrs(defects, seed)}],
    }


def draw_defects(seed: int) -> dict:
    """About 1 part in 16 is defective: flash 2/3, missing clips 1/3. Seeded, so machine.json stays stable."""
    import random
    rng = random.Random(seed)
    out = {}
    for lane in ("L", "R"):
        out[lane] = {}
        for i in range(SPK_POOL):
            r = rng.random()
            if r < 0.042:
                out[lane][f"spk{lane}_{i:02d}"] = "flash"
            elif r < 0.063:
                out[lane][f"spk{lane}_{i:02d}"] = "clip"
    return out


def cell_attrs(defects: dict, seed: int) -> dict:
    def box(c_mm, d_mm):
        return {"center": [round(v, 1) for v in c_mm], "dims": [round(v, 1) for v in d_mm]}
    bins = {}
    for lane in ("L", "R"):  # inner volumes (origin of a resting part), floor to rim: regrind bin, tote on its stand
        bins[f"regrind_{lane}"] = {"kind": "regrind", **box((SCRAP_MM[lane][0], SCRAP_MM[lane][1], 350.0), (200.0, 260.0, 800.0))}
        bins[f"qc_hold_{lane}"] = {"kind": "qc_hold", **box((HOLD_MM[lane][0], HOLD_MM[lane][1], 700.0), (180.0, 260.0, 400.0))}
    return {"seed": seed, "auto": True, "watch_s": 1.0,
            "pool": {ln: [f"spk{ln}_{i:02d}" for i in range(SPK_POOL)] for ln in ("L", "R")},
            "defects": defects, "bins": bins,
            "nest": {ln: [SPK_NEST_X_MM, s * SPK_LANE_Y_MM, SPK_NEST_TOP_MM] for ln, s in (("L", 1), ("R", -1))},
            "label_pad": list(PRESENTER_MM),
            "tray": {"floor": SPK_BIN_FLOOR_MM, "row_x0": SPK_ROW_X0_MM, "row": SPK_ROW_MM, "slot": SPK_SLOT_MM,
                     "rows": SPK_ROWS, "slots": SPK_SLOTS, "y0": SPK_BIN_Y0_MM, "b_off": 9.0},
            "park": {ln: list(v) for ln, v in SPK_PARK_M.items()},
            "belt": {"drop_xs": TK_DROP_XS_MM, "step_mm": 300, "step_s": 0.15, "top": CONV_TOP_MM},
            "press": press_attrs(),
            "pallet": {"slots": bin_slots(), "park": HIDE_M, "trays": TRAYS_PER_LANE,
                       "label": {"prop": PALLET_LABEL[0], "pose": PALLET_LABEL[1] + [1, 0, 0, 0]}, "dwell_s": 20},
            "oee": {"ideal_s": 40.0, "bars": oee_bar_poses()}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="fail if machine.json is stale")
    ap.add_argument("--cell-module", help="module id of the machine-tending-cell inline module")
    ap.add_argument("--traffic-module", help="module id of the plant-traffic inline module")
    ap.add_argument("--file-org", help="org id that holds the machine-tending-scene File")
    ap.add_argument("--seed", type=int, default=SEED, help="defect draw")
    ap.add_argument("-o", "--out", default="machine.json")
    a = ap.parse_args()
    for k, v in (("cell", a.cell_module), ("traffic", a.traffic_module), ("file_org", a.file_org)):
        if v and not a.check:
            P[k] = v
    text = json.dumps(scene(a.seed), indent=2) + "\n"
    if not a.check and a.out != "machine.json" and "<" in "".join(P.values()):
        return print("missing --cell-module, --traffic-module or --file-org: the output would keep placeholders") or 2
    path = (ROOT / a.out) if a.out == "machine.json" else Path(a.out).resolve()  # -o: relative to the current directory
    if a.check:
        if not path.exists() or path.read_text() != text:
            print(f"stale: {a.out}")
            return 1
        return 0
    path.write_text(text)
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
