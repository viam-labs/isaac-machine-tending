"""Layout of the static plant scenery around the cells (assets: assets/build_plant.py).

scripts/build_config.py calls plant_scenery(usd, cell).  Stdlib only.
World metres, Z up.  Every prop front is +X, so yaw 180 faces west (towards the main aisle).

Aisle (x -8.7..-3.05): forklift lane x -8.65..-5.05 (two-way, split at
x -6.6 like the forklift agent's loop), guard rail x -4.90, walkway x -4.8..-3.6.
Static props stay clear of the sweeps of the moving agents (build_config.AGENTS): walker-2 reaches x -3.1.  The west crane
columns (x -4.0, guard 0.52 m) stand inside the walkway; people pass them on the rail side.
"""
from __future__ import annotations

RAIL_X = -4.90
# rail runs (y start, asset length mm); the gaps are the crossings at y -7.5, 0 and 7.5
# none north of y 6 or south of y -6: the pallet-jack walker turns round at y 10 and the forklift at both ends
RAILS = ((-6.0, 4500), (1.5, 4500))
CELL_Y = (-7.5, 0.0, 7.5)  # door, speaker, glove-box cell centre lines
PRESS_ID = {-7.5: "07", 0.0: "08", 7.5: "09"}
BRIDGE_X = 1.55  # over the clamp end: the mould crane (x >= 2.4) and the take-out (x >= 2.6) stay clear
SIGN_DY, SIGN_TOP_Z = -1.5, 4.39


def plant_scenery(usd, cell) -> list[dict]:
    props: list[dict] = []
    count: dict[str, int] = {}

    def put(asset, x, y, yaw=0.0, z=0.0):
        n = count[asset] = count.get(asset, 0) + 1
        props.append(usd(f"{asset}_{n:02d}", cell(f"{asset}.usda"), (x, y, z), yaw, fixed=True))

    # floor paint (world coordinates, no colliders)
    for a in ("pl_paint_lane", "pl_paint_walkway", "pl_paint_staging"):
        put(a, 0.0, 0.0, z=0.001)

    for y0, mm in RAILS:
        put(f"pl_rail_{mm}", RAIL_X, y0)
    for y in (-6.2, -1.3, 1.3, 6.2, 8.8):  # rail ends at the crossings
        put("pl_bollard", RAIL_X, y)
    for y in (-6.05, -1.45, 1.45, 6.05, 8.95):  # lane corners (none inside the forklift's turns)
        put("pl_bollard", -8.72, y)
    for y in (-8.0, 4.6):
        put("pl_mirror", -2.7, y, 180.0)

    # second rack row: one bay on the west wall south of the forklift's turn
    # (y -3.8..12.5), two bays along the north wall behind the staging lanes
    put("pl_rack_1bay", -9.52, -6.1)
    put("pl_rack_2bay", 0.1, 17.2, 90.0)
    put("pl_bollard", -9.12, -4.55)

    # safety and housekeeping: speaker cell entrance (west of its fence at x -3.05)
    put("pl_estop", -2.80, -1.35, 180.0)
    put("pl_extinguisher", -2.7, -3.45, 180.0)
    put("pl_first_aid", -2.85, 3.8, 180.0)
    put("pl_eyewash", -2.40, 4.3, 180.0)
    put("pl_spill_kit", -2.40, 5.4, 180.0)
    put("pl_shadow_board", -1.70, 3.4, 180.0)
    for kind, y in (("trash", -4.1), ("recycle", -4.85), ("regrind", -5.6)):
        put(f"pl_bin_{kind}", -2.50, y, 180.0)
    # glove-box cell entrance
    put("pl_estop", -2.90, 5.8, 180.0)
    put("pl_extinguisher", -2.7, 9.2, 180.0)
    put("pl_shadow_board", -1.40, 10.2, 180.0)
    for kind, y in (("trash", 8.9), ("recycle", 9.65), ("regrind", 10.4)):
        put(f"pl_bin_{kind}", -2.10, y, 180.0)
    # door-panel cell entrance
    put("pl_estop", -2.90, -9.2, 180.0)
    put("pl_extinguisher", -2.7, -6.5, 180.0)
    put("pl_first_aid", -2.60, -9.9, 180.0)
    put("pl_spill_kit", -2.50, -10.9, 180.0)
    put("pl_shadow_board", -1.60, -4.8, 180.0)
    for kind, y in (("trash", -8.9), ("recycle", -9.65), ("regrind", -10.4)):
        put(f"pl_bin_{kind}", -1.50, y, 180.0)

    # exit signs on the walls (south y -12.0, north y 17.8, east x 9.21)
    for x in (-6.8, 3.0):
        put("pl_exit_sign", x, -11.99, 90.0, 2.6)
    for x in (-7.6, 2.0):
        put("pl_exit_sign", x, 17.79, -90.0, 2.6)
    put("pl_exit_sign", 9.20, 0.5, 180.0, 2.6)

    # east strip: services between the crane columns, extinguishers at the building columns
    put("pl_chiller", 8.62, -7.8, 180.0)
    put("pl_cabinet", 8.73, -1.0, 180.0)
    put("pl_compressor", 8.62, 5.6, 180.0)
    put("pl_cabinet", 8.73, 12.2, 180.0)
    for y in (-9.0, -3.0, 15.0):
        put("pl_extinguisher", 8.96, y, 180.0)

    # north end: stretch-wrapped pallets, gaylords and stainless plates in two marked lanes
    for y, row in ((12.0, ("gaylord_pallet", "wrapped_pallet", "gaylord_pallet", "wrapped_pallet_tan", "plate_pallet")),
                   (15.1, ("wrapped_pallet", "plate_pallet", "gaylord_pallet", "wrapped_pallet_tan", "wrapped_pallet"))):
        for k, kind in enumerate(row):
            put(f"pl_{kind}", -1.7 + 1.35 * k, y, 180.0 if k % 2 else 0.0)

    # utility bridge and ID sign per press
    for c in CELL_Y:
        put("pl_utility_bridge", BRIDGE_X, c)
        put(f"pl_sign_imm{PRESS_ID[c]}", BRIDGE_X, c + SIGN_DY, z=SIGN_TOP_Z)
    return props
