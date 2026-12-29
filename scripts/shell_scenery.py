"""Building-shell detail placement (assets/build_shell.py): roof deck, joists, skylights, wall liner, dock doors,
zone signs and column ID plates.  Wall faces: liner inner faces at x -10.30 / 9.38 and y -12.17 / 17.97."""
from __future__ import annotations

WEST, EAST, SOUTH, NORTH = -10.295, 9.375, -12.165, 17.965
COLUMN_Y = (-9.0, -3.0, 3.0, 9.0, 15.0)


def shell_scenery(usd, cell) -> list[dict]:
    props: list[dict] = []

    def put(name, asset, x, y, z=0.0, yaw=0.0):
        props.append(usd(name, cell(f"{asset}.usda"), (x, y, z), yaw, fixed=True))

    for a in ("sh_walls", "sh_columns_girders", "sh_lamps", "sh_roof_skin", "sh_roof_deck", "sh_roof_joists",
              "sh_skylights", "sh_wall_liner"):
        put(a, a, 0.0, 0.0)
    put("sh_dock_door_1", "sh_dock_door", 5.4, NORTH, yaw=-90)
    put("sh_dock_door_2", "sh_dock_door", 6.3, SOUTH, yaw=90)
    put("sh_sign_dock_1", "sh_sign_dock_1", 5.4, NORTH, 4.75, -90)
    put("sh_sign_dock_2", "sh_sign_dock_2", 6.3, SOUTH, 4.75, 90)
    put("sh_sign_zone_a", "sh_sign_zone_a", WEST, 3.0, 5.0, 0)
    put("sh_sign_safety", "sh_sign_safety", WEST, -6.0, 5.0, 0)
    put("sh_sign_zone_b", "sh_sign_zone_b", EAST, 3.0, 5.0, 180)
    put("sh_sign_zone_c", "sh_sign_zone_c", -3.0, NORTH, 5.0, -90)
    put("sh_sign_zone_d", "sh_sign_zone_d", -4.0, SOUTH, 5.0, 90)
    for i, y in enumerate(COLUMN_Y, 1):  # beside each wall column, 3.6 m up
        put(f"sh_plate_a{i}", f"sh_plate_a{i}", WEST, y + 0.6, 3.6, 0)
        put(f"sh_plate_c{i}", f"sh_plate_c{i}", EAST, y - 0.6, 3.6, 180)
    return props
