#!/usr/bin/env python3
"""The plant bay's building shell: blockwork and insulated panel walls, portal frames, a corrugated roof deck with
open-web joists and skylights, lamp fixtures, roll-up dock doors, zone signs and
column ID plates (distinct features at 0.5-5 m).

Run:   scripts/build_assets.sh (all), or: uv run --with numpy --with pillow --with usd-core python -I assets/build_shell.py [sh_asset ...]
Writes assets/out/sh_*.usda with build_assets' writer (no colliders).  Layout: scripts/shell_scenery.py.

Room: x -10.33..9.41, y -12.2..18.0, roof skin at 9.0 m; lamp fixtures 8.52-8.96 m at x {-6.77, -1.92, 3.13, 7.61},
y {-7.39, 0.17, 7.47, 16.29} (their lights are in assets/build_stage.py); roof girders 8.15-8.6 m at y -9..15.
sh_roof_*, sh_wall_liner are world-coordinate meshes placed at the origin; signs and plates stand on their mount point
with the front toward +X.  Builders work in millimetres.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_assets as BA  # noqa: E402
from build_assets import MB, box  # noqa: E402

X0, X1, Y0, Y1, ZC = -10330.0, 9410.0, -12200.0, 18000.0, 9000.0
LAMP_X = (-6770.0, -1920.0, 3130.0, 7610.0)
LAMP_Y = (-7390.0, 170.0, 7470.0, 16290.0)

for _n, _c, _r, _m, _e in (
        ("sh_deck", (0.66, 0.67, 0.66), 0.35, 0.8, (0.025, 0.025, 0.025)),
        ("sh_joist", (0.55, 0.56, 0.57), 0.55, 0.3, None),
        ("sh_liner", (0.78, 0.79, 0.80), 0.45, 0.1, None),
        ("sh_liner_joint", (0.38, 0.39, 0.40), 0.6, 0.0, None),
        ("sh_skylight", (0.80, 0.84, 0.88), 0.1, 0.0, (0.42, 0.45, 0.48)),
        ("sh_door_slat", (0.60, 0.62, 0.63), 0.4, 0.7, None),
        ("sh_sign_green", (0.02, 0.33, 0.16), 0.45, 0.0, None),
        ("sh_block", (0.80, 0.80, 0.78), 0.8, 0.0, None),
        ("sh_steel", (0.36, 0.42, 0.48), 0.5, 0.3, None),
        ("sh_skin", (0.30, 0.31, 0.32), 0.7, 0.2, None),
        ("sh_lamp_body", (0.85, 0.86, 0.87), 0.4, 0.3, None)):
    spec = dict(c=_c, r=_r, m=_m)
    if _e:
        spec["e"] = _e
    BA.MATS.setdefault(_n, spec)
BA.FAMILY_OF.update({"sh_block": "block", "sh_steel": "paint", "sh_skin": "steelsheet", "sh_lamp_body": "paint",
                     "sh_deck": "steelsheet", "sh_joist": "paint", "sh_liner": "paint",
                     "sh_door_slat": "steelsheet", "sh_sign_green": "paint"})


def b(mb, mat, lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    mb.add(mat, box((lo + hi) / 2, hi - lo), 10)


# --------------------------------------------------------------------------- 5-row block font, variable width
FONT = {
    "A": ("01110", "10001", "11111", "10001", "10001"), "B": ("11110", "10001", "11110", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "01111"), "D": ("11110", "10001", "10001", "10001", "11110"),
    "E": ("1111", "1000", "1110", "1000", "1111"), "F": ("1111", "1000", "1110", "1000", "1000"),
    "G": ("01111", "10000", "10011", "10001", "01111"), "H": ("10001", "10001", "11111", "10001", "10001"),
    "I": ("111", "010", "010", "010", "111"), "K": ("10001", "10010", "11100", "10010", "10001"),
    "L": ("1000", "1000", "1000", "1000", "1111"), "M": ("10001", "11011", "10101", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001"), "O": ("01110", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "11110", "10000", "10000"), "R": ("11110", "10001", "11110", "10010", "10001"),
    "S": ("01111", "10000", "01110", "00001", "11110"), "T": ("11111", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "01110"), "Y": ("10001", "01010", "00100", "00100", "00100"),
    "Z": ("11111", "00010", "00100", "01000", "11111"), "-": ("000", "000", "111", "000", "000"),
    " ": ("00", "00", "00", "00", "00"),
    "0": ("111", "101", "101", "101", "111"), "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"), "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"), "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"), "7": ("111", "001", "010", "010", "010"),
    "8": ("111", "101", "111", "101", "111"), "9": ("111", "101", "111", "001", "111"),
}


def text_width(s, px):
    return (sum(len(FONT[c][0]) + 1 for c in s) - 1) * px


def text(mb, mat, s, x, yc, zc, px):
    """Raised block text on the plane x (proud by 2 mm toward +X), centred on (yc, zc), read from the +X side."""
    u = yc - text_width(s, px) / 2
    for ch in s:
        rows = FONT[ch]
        w = len(rows[0])
        for r, bits in enumerate(rows):
            c = 0
            while c < w:
                if bits[c] == "0":
                    c += 1
                    continue
                e = c
                while e < w and bits[e] == "1":
                    e += 1
                z1 = zc + (2.5 - r) * px
                b(mb, mat, (x, u + c * px, z1 - px), (x + 2, u + e * px, z1))
                c = e
        u += (w + 1) * px


# --------------------------------------------------------------------------- roof
def roof_deck():
    """Trapezoidal steel deck (ribs along y, 200 mm pitch, 38 mm deep) facing down, just under the roof skin."""
    xs, zs = [], []
    x = X0
    while x < X1:
        for dx, dz in ((0, 0), (40, 0), (70, 38), (130, 38), (160, 0)):
            xs.append(x + dx)
            zs.append(ZC - 30 - dz)
        x += 200
    xs, zs = np.array(xs + [X1]), np.array(zs + [ZC - 30])
    n = len(xs)
    V = np.concatenate([np.stack([xs, np.full(n, Y0), zs], 1), np.stack([xs, np.full(n, Y1), zs], 1)])
    F = []
    for i in range(n - 1):
        a, bb, c, d = i, i + 1, n + i + 1, n + i
        F += [(a, c, bb), (a, d, c)]  # wound to face -Z (seen from below)
    mb = MB()
    mb.add("sh_deck", (V, np.array(F)), 20)
    return mb


def _clear(v, centres, half):
    return all(abs(v - c) > half for c in centres)


def roof_joists():
    """Open-web steel joists along y every 1.5 m in x (skipping the lamp lines), 8.62-8.93 m."""
    mb = MB()
    top, bot = ZC - 80, ZC - 380
    x = X0 + 750
    while x < X1 - 300:
        if _clear(x, LAMP_X, 650):
            b(mb, "sh_joist", (x - 30, Y0, top - 40), (x + 30, Y1, top))
            b(mb, "sh_joist", (x - 25, Y0 + 300, bot), (x + 25, Y1 - 300, bot + 35))
            y, up = Y0 + 300, True
            while y < Y1 - 900:
                z0, z1 = (bot + 35, top - 40) if up else (top - 40, bot + 35)
                mb.add("sh_joist", BA.cylinder((x, y, z0), (x, y + 600, z1), 11, n=5, caps=False), 40)
                y, up = y + 600, not up
        x += 1500
    return mb


def skylights():
    """Diffusing skylight panels (1.2 x 3.0 m) in the bays between lamp lines, with a dark frame."""
    mb = MB()
    for x in (-4350.0, 600.0, 5370.0):
        for y in (-10300.0, -3700.0, 3800.0, 11900.0):
            b(mb, "sh_skylight", (x - 600, y - 1500, ZC - 75), (x + 600, y + 1500, ZC - 70))
            for lo, hi in (((x - 650, y - 1550), (x + 650, y - 1500)), ((x - 650, y + 1500), (x + 650, y + 1550)),
                           ((x - 650, y - 1500), (x - 600, y + 1500)), ((x + 600, y - 1500), (x + 650, y + 1500))):
                b(mb, "paint_darkgrey", (*lo, ZC - 90), (*hi, ZC - 40))
    return mb


# --------------------------------------------------------------------------- structure
COLUMN_Y = (-9000.0, -3000.0, 3000.0, 9000.0, 15000.0)
GIRDER_Z = (8150.0, 8600.0)
LAMP_Z = 8523.5  # light plane (the fixture diffuser)


def walls():
    """Opaque building envelope: painted blockwork 0-3 m on the inner faces, an exterior skin 200 mm thick to the roof
    skin, so no outside light leaks in."""
    mb = MB()
    T = 200.0
    for lo, hi in (((X0 - T, Y0 - T), (X0, Y1 + T)), ((X1, Y0 - T), (X1 + T, Y1 + T)),
                   ((X0, Y0 - T), (X1, Y0)), ((X0, Y1), (X1, Y1 + T))):
        b(mb, "sh_block", (*lo, 0.0), (*hi, 3000.0))
        b(mb, "sh_skin", (*lo, 3000.0), (*hi, ZC + 100))
    return mb


def i_beam(mb, mat, p0, p1, depth, flange, axis):
    """I-section between p0 and p1 (axis 'x', 'y' or 'z'), web 10 mm, flanges 15 mm."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    if axis == "z":
        x, y = p0[0], p0[1]
        b(mb, mat, (x - depth / 2, y - flange / 2, p0[2]), (x - depth / 2 + 15, y + flange / 2, p1[2]))
        b(mb, mat, (x + depth / 2 - 15, y - flange / 2, p0[2]), (x + depth / 2, y + flange / 2, p1[2]))
        b(mb, mat, (x - depth / 2, y - 5, p0[2]), (x + depth / 2, y + 5, p1[2]))
    else:
        z0, z1 = p0[2], p0[2] + depth
        if axis == "x":
            y = p0[1]
            b(mb, mat, (p0[0], y - flange / 2, z0), (p1[0], y + flange / 2, z0 + 15))
            b(mb, mat, (p0[0], y - flange / 2, z1 - 15), (p1[0], y + flange / 2, z1))
            b(mb, mat, (p0[0], y - 5, z0), (p1[0], y + 5, z1))
        else:
            x = p0[0]
            b(mb, mat, (x - flange / 2, p0[1], z0), (x + flange / 2, p1[1], z0 + 15))
            b(mb, mat, (x - flange / 2, p0[1], z1 - 15), (x + flange / 2, p1[1], z1))
            b(mb, mat, (x - 5, p0[1], z0), (x + 5, p1[1], z1))


def columns_girders():
    """Portal frames at y -9..15 m: wall columns (300 mm H, flanges on the wall line) and roof girders under the joists,
    plus eaves beams along both side walls."""
    mb = MB()
    for y in COLUMN_Y:
        for x in (X0 + 150, X1 - 150):
            i_beam(mb, "sh_steel", (x, y, 0), (x, y, GIRDER_Z[1]), 300, 300, "z")
            b(mb, "sh_steel", (x - 200, y - 200, 0), (x + 200, y + 200, 20))  # base plate
        i_beam(mb, "sh_steel", (X0, y, GIRDER_Z[0]), (X1, y, GIRDER_Z[0]), GIRDER_Z[1] - GIRDER_Z[0], 200, "x")
    for x in (X0 + 150, X1 - 150):
        i_beam(mb, "sh_steel", (x, Y0, GIRDER_Z[1] - 300), (x, Y1, GIRDER_Z[1] - 300), 300, 150, "y")
    return mb


def lamps():
    """Linear LED high-bay fixtures (2.0 x 0.28 m diffuser along y) on drop rods; the lights are in the stage."""
    mb = MB()
    for x in LAMP_X:
        for y in LAMP_Y:
            b(mb, "sh_lamp_body", (x - 160, y - 1050, LAMP_Z + 2), (x + 160, y + 1050, LAMP_Z + 90))
            b(mb, "led_emit", (x - 140, y - 1000, LAMP_Z), (x + 140, y + 1000, LAMP_Z + 2))
            for dy in (-800, 800):
                mb.add("steel_zinc", BA.cylinder((x, y + dy, LAMP_Z + 90), (x, y + dy, ZC - 40), 5, n=6, caps=False), 40)
    return mb


def roof_skin():
    """Outer roof over the deck: blocks the outside light from above."""
    mb = MB()
    b(mb, "sh_skin", (X0 - 200, Y0 - 200, ZC), (X1 + 200, Y1 + 200, ZC + 100))
    return mb


# --------------------------------------------------------------------------- walls
def wall_liner():
    """Insulated metal wall panels (1 m courses, dark joints) on the walls from 3.0 to 9.0 m, 30 mm proud."""
    mb = MB()
    t, z0, z1 = 20.0, 3000.0, ZC - 40
    walls = (((X0 + 10, Y0), (X0 + 10 + t, Y1)), ((X1 - 10 - t, Y0), (X1 - 10, Y1)),
             ((X0, Y0 + 10), (X1, Y0 + 10 + t)), ((X0, Y1 - 10 - t), (X1, Y1 - 10)))
    for (ax, ay), (bx, by) in walls:
        b(mb, "sh_liner", (ax, ay, z0), (bx, by, z1))
        inward = (1 if ax < 0 and bx - ax < 100 else -1 if bx - ax < 100 else 0,
                  1 if ay < 0 and by - ay < 100 else -1 if by - ay < 100 else 0)
        z = z0
        while z < z1:
            jx0, jx1 = (ax, bx) if inward[0] == 0 else ((bx, bx + 4) if inward[0] > 0 else (ax - 4, ax))
            jy0, jy1 = (ay, by) if inward[1] == 0 else ((by, by + 4) if inward[1] > 0 else (ay - 4, ay))
            b(mb, "sh_liner_joint", (jx0, jy0, z), (jx1, jy1, z + 14))
            z += 1000
    return mb


def dock_door():
    """3.0 x 3.6 m roll-up dock door on its wall face (front toward +X): slats, guides, hood, seal, signal, label."""
    mb = MB()
    W, H = 1500.0, 3600.0
    z = 0.0
    while z < H:
        b(mb, "sh_door_slat", (0, -W, z), (40, W, z + 70))
        b(mb, "sh_liner_joint", (40, -W, z + 66), (44, W, z + 75))
        z += 75
    b(mb, "paint_darkgrey", (0, -W - 120, 0), (120, -W, H + 100))
    b(mb, "paint_darkgrey", (0, W, 0), (120, W + 120, H + 100))
    b(mb, "sh_door_slat", (0, -W - 150, H + 100), (450, W + 150, H + 600))
    for y0, y1 in ((-W - 420, -W - 120), (W + 120, W + 420)):
        b(mb, "rubber_black", (0, y0, 0), (260, y1, H + 200))
        for zz in range(0, int(H), 500):
            b(mb, "paint_yellow", (0, y0 - 1, zz), (262, y1 + 1, zz + 250))
    for i, y in enumerate((-W - 700, W + 700)):
        b(mb, "paint_yellow", (0, y - 180, 0), (360, y + 180, 900))
        b(mb, "paint_black", (361, y - 180, 300), (362, y + 180, 600))
    b(mb, "paint_darkgrey", (0, W + 500, 1600), (90, W + 700, 2100))
    b(mb, "lamp_red", (90, W + 540, 1880), (110, W + 660, 2060))
    b(mb, "lamp_green", (90, W + 540, 1640), (110, W + 660, 1820))
    return mb


def big_sign(label, sub=None, bg="paint_blue"):
    """Wall sign, front toward +X, mount point = centre of its back."""
    mb = MB()
    px = 110.0
    w = max(text_width(label, px), text_width(sub, 60.0) if sub else 0) / 2 + 300
    h = 520.0 if sub is None else 1100.0
    b(mb, bg, (0, -w, -h / 2), (25, w, h / 2))
    text(mb, "label_white", label, 25, 0, h / 2 - 330 if sub else 0, px)
    if sub:
        text(mb, "label_white", sub, 25, 0, -h / 2 + 200, 60.0)
    return mb


def column_plate(label):
    """Yellow column ID plate, 500 x 700 mm, front toward +X, mount point = centre of its back."""
    mb = MB()
    b(mb, "paint_yellow", (0, -250, -350), (15, 250, 350))
    b(mb, "paint_black", (15, -230, -330), (16, 230, 330))
    b(mb, "paint_yellow", (16, -210, -310), (17, 210, 310))
    text(mb, "paint_black", label, 17, 0, 0, 55.0)
    return mb


COLUMN_LABELS = [f"{r}{i}" for r in "AC" for i in range(1, 6)]
SIGNS = {
    "sh_sign_zone_a": lambda: big_sign("ZONE A", "MOULDING"),
    "sh_sign_zone_b": lambda: big_sign("ZONE B", "PACKING"),
    "sh_sign_zone_c": lambda: big_sign("ZONE C", "SHIPPING"),
    "sh_sign_zone_d": lambda: big_sign("ZONE D", "TOOL ROOM"),
    "sh_sign_dock_1": lambda: big_sign("DOCK 1"),
    "sh_sign_dock_2": lambda: big_sign("DOCK 2"),
    "sh_sign_safety": lambda: big_sign("213 DAYS", "NO LOST TIME", bg="sh_sign_green"),
}
ASSETS = {
    "sh_walls": walls,
    "sh_columns_girders": columns_girders,
    "sh_lamps": lamps,
    "sh_roof_skin": roof_skin,
    "sh_roof_deck": roof_deck,
    "sh_roof_joists": roof_joists,
    "sh_skylights": skylights,
    "sh_wall_liner": wall_liner,
    "sh_dock_door": dock_door,
    **SIGNS,
    **{f"sh_plate_{c.lower()}": (lambda c=c: column_plate(c)) for c in COLUMN_LABELS},
}


def build(names=None):
    unknown = set(names or ()) - set(ASSETS)
    if unknown:
        raise SystemExit(f"unknown asset(s): {sorted(unknown)}")
    BA.OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in ASSETS.items():
        if names and name not in names:
            continue
        path = BA.write_usd(name, fn(), "Building-shell detail from assets/build_shell.py.")
        row = BA.check(path, False)
        print(f"{name:20s} {row['tris']:6d} tris  bbox_m {row['bbox_min_m']} .. {row['bbox_max_m']}", flush=True)


if __name__ == "__main__":
    build(sys.argv[1:] or None)
