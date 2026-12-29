#!/usr/bin/env python3
"""Static plant scenery around the machine-tending cells (aisle paint, guard rail, safety and housekeeping props,
services on the east strip, pallet racking, utility bridges).  Layout: scripts/plant_scenery.py.

Run:   scripts/build_assets.sh (all), or: uv run --with numpy --with pillow --with usd-core python -I assets/build_plant.py [pl_asset ...]
Uses build_assets' mesh builder and writer: assets/out/pl_*.usda, static guide-box colliders only.  Does not touch
assets/out/manifest.json; prints triangle counts.

Props stand on their floor centre with the front toward +X.  pl_paint_* are in world coordinates (place at the
origin, no collider).  Builders work in millimetres.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_assets as BA  # noqa: E402
from build_assets import MB, box, box_between, cylinder, extrude_convex, rot_z, sphere, tube  # noqa: E402

for _n, _c, _r, _m in (("pl_wrap", (0.50, 0.57, 0.62), 0.18, 0.0), ("pl_wrap_tan", (0.45, 0.38, 0.27), 0.18, 0.0),
                       ("pl_stainless", (0.70, 0.71, 0.72), 0.22, 1.0), ("pl_safety_green", (0.01, 0.36, 0.14), 0.45, 0.0),
                       ("pl_recycle_blue", (0.02, 0.17, 0.55), 0.45, 0.0), ("pl_regrind_grey", (0.35, 0.36, 0.38), 0.6, 0.0),
                       ("pl_cabinet", (0.55, 0.57, 0.56), 0.45, 0.2), ("pl_mirror", (0.85, 0.87, 0.90), 0.04, 1.0)):
    BA.MATS.setdefault(_n, dict(c=_c, r=_r, m=_m))


def b(mb, mat, lo, hi):
    """Axis-aligned 12-triangle box from corner to corner."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    mb.add(mat, box((lo + hi) / 2, hi - lo), 10)


def cyl(mb, mat, p0, p1, r, n=10, r1=None):
    mb.add(mat, cylinder(p0, p1, r, n=n, r1=r1), 40)


# --------------------------------------------------------------------------- block lettering (5 rows x 3 columns)
FONT = {
    "I": ("111", "010", "010", "010", "111"), "M": ("10001", "11011", "10101", "10001", "10001"),
    "E": ("111", "100", "110", "100", "111"), "X": ("101", "101", "010", "101", "101"),
    "T": ("111", "010", "010", "010", "010"), "-": ("000", "000", "111", "000", "000"),
    "0": ("111", "101", "101", "101", "111"), "7": ("111", "001", "010", "010", "010"),
    "8": ("111", "101", "111", "101", "111"), "9": ("111", "101", "111", "001", "111"),
}


def text(mb, mat, s, x, zc, px, face=1):
    """Text in the YZ plane at x, centred on y 0, readable from the +X side (face=1) or the -X side (face=-1)."""
    width = (sum(len(FONT[ch][0]) + 1 for ch in s) - 1) * px
    u = -width / 2
    for ch in s:
        w = len(FONT[ch][0])
        for row, bits in enumerate(FONT[ch]):
            c = 0
            while c < w:
                if bits[c] == "0":
                    c += 1
                    continue
                e = c
                while e < w and bits[e] == "1":
                    e += 1
                z1 = zc + (2.5 - row) * px
                y0, y1 = sorted((face * (u + c * px), face * (u + e * px)))
                b(mb, mat, (x - 1, y0, z1 - px), (x + 1, y1, z1))
                c = e
        u += (w + 1) * px


# --------------------------------------------------------------------------- floor paint (world coordinates)
AISLE_Y = (-11700.0, 17500.0)
CROSSINGS_Y = (-7500.0, 0.0, 7500.0)
LANE_EDGES_X = (-8600.0, -5100.0)
LANE_CENTRE_X = -6600.0
WALK_EDGES_X = (-4750.0, -3650.0)
FIGURE_X = -4500.0


def figure(mb, x, y, mat):
    """Walking figure on the floor, heading +Y, about 0.7 m long."""
    def limb(p0, p1, w):
        mb.add(mat, box_between((x + p0[0], y + p0[1], 0.6), (x + p1[0], y + p1[1], 0.6), w, 1.2), 0)
    mb.add(mat, extrude_convex([(x + 70 * math.cos(a), y + 280 + 70 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)], 0, 1.2), 0)
    limb((0, 190), (0, -30), 100)
    limb((0, -20), (110, -310), 60)
    limb((0, -20), (-90, -160), 60)
    limb((-90, -160), (-90, -320), 60)
    limb((0, 150), (140, 20), 45)
    limb((0, 150), (-130, 40), 45)


def paint_lane():
    mb = MB()
    y0, y1 = AISLE_Y
    for x in LANE_EDGES_X:
        b(mb, "tape_yellow", (x - 50, y0, 0), (x + 50, y1, 1))
    y = y0 + 300
    while y + 1000 < y1:
        if all(y + 1000 < c - 1500 or y > c + 1500 for c in CROSSINGS_Y):
            b(mb, "tape_yellow", (LANE_CENTRE_X - 50, y, 0), (LANE_CENTRE_X + 50, y + 1000, 1))
        y += 2000
    for c in CROSSINGS_Y:  # zebra: bars along the direction of travel of the pedestrian (x), stacked along y
        for k in range(4):
            yk = c - 1050 + 600 * k
            b(mb, "paint_white", (LANE_EDGES_X[0] + 100, yk, 0), (LANE_EDGES_X[1] - 100, yk + 300, 1))
    return mb


def paint_walkway():
    mb = MB()
    y0, y1 = AISLE_Y
    for x in WALK_EDGES_X:
        b(mb, "tape_green", (x - 50, y0, 0), (x + 50, y1, 1))
    for y in (-10500, -9300, -5800, -3300, 3600, 5600, 10800, 13800):
        figure(mb, FIGURE_X, y, "tape_green")
    return mb


def paint_staging():
    """White outline of the gaylord staging lanes at the north end."""
    mb = MB()
    for y0, y1 in ((11100, 12900), (14200, 16000)):
        for y in (y0, y1):
            b(mb, "paint_white", (-2600, y - 40, 0), (4600, y + 40, 1))
        for x in (-2600, 4600):
            b(mb, "paint_white", (x - 40, y0 + 40, 0), (x + 40, y1 - 40, 1))
    return mb


# --------------------------------------------------------------------------- guard rail, bollards, mirrors
def rail(length):
    """Double guard rail along +Y from y 0, 1.1 m high, posts about every 1.5 m."""
    mb = MB()
    n = max(1, math.ceil(length / 1500 - 1e-6))
    for k in range(n + 1):
        y = 40 + (length - 80) * k / n
        cyl(mb, "paint_yellow", (0, y, 0), (0, y, 1100), 38)
        b(mb, "paint_black", (-75, y - 40, 0), (75, y + 40, 10))
    for z in (550, 1070):
        cyl(mb, "paint_yellow", (0, 40, z), (0, length - 40, z), 30)
    mb.solid((-40, 0, 0), (40, length, 1110))
    return mb


def bollard():
    mb = MB()
    cyl(mb, "paint_yellow", (0, 0, 0), (0, 0, 1000), 55, 12)
    for z in (760, 880):
        cyl(mb, "paint_black", (0, 0, z), (0, 0, z + 60), 57, 12)
    mb.add("paint_yellow", sphere((0, 0, 1000), 55, n=12, upper_only=True), 40)
    mb.solid((-57, -57, 0), (57, 57, 1055))
    return mb


def mirror():
    """Convex safety mirror on a post, dish facing +X at 2.2 m."""
    mb = MB()
    b(mb, "paint_darkgrey", (-60, -60, 0), (60, 60, 12))
    cyl(mb, "paint_yellow", (0, 0, 0), (0, 0, 2450), 30)
    cyl(mb, "paint_orange", (20, 0, 2200), (55, 0, 2200), 340, 24)
    V, F = sphere((0, 0, 0), 300, n=20, scale=(1, 1, 0.3), upper_only=True)
    R = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)  # +Z -> +X
    mb.add("pl_mirror", (V @ R.T + np.array([56.0, 0, 2200]), F), 60)
    mb.solid((-60, -60, 0), (60, 60, 1900))
    return mb


# --------------------------------------------------------------------------- safety stations
def stand(mb, w, h, board, depth=40):
    """Free-standing or wall-backed board: two legs and a panel; front face at x = depth/2."""
    for s in (-1, 1):
        b(mb, "steel_powder_grey", (-20, s * (w / 2 - 40) - 20, 0), (20, s * (w / 2 - 40) + 20, h))
        b(mb, "steel_powder_grey", (-120, s * (w / 2 - 40) - 25, 0), (120, s * (w / 2 - 40) + 25, 15))
    b(mb, board, (20, -w / 2, 700), (depth, w / 2, h))


def estop_post():
    mb = MB()
    b(mb, "paint_black", (-100, -100, 0), (100, 100, 15))
    b(mb, "paint_yellow", (-50, -50, 15), (50, 50, 1000))
    b(mb, "paint_yellow", (-75, -75, 1000), (75, 75, 1160))
    cyl(mb, "paint_black", (75, 0, 1080), (83, 0, 1080), 55, 16)
    cyl(mb, "button_red", (83, 0, 1080), (110, 0, 1080), 22, 12)
    cyl(mb, "button_red", (110, 0, 1080), (135, 0, 1080), 42, 16)
    mb.solid((-100, -100, 0), (135, 100, 1160))
    return mb


def extinguisher():
    mb = MB()
    stand(mb, 450, 1900, "paint_red")
    cyl(mb, "brake_red", (135, 0, 350), (135, 0, 830), 85, 16)
    mb.add("brake_red", sphere((135, 0, 830), 85, n=16, scale=(1, 1, 0.6), upper_only=True), 40)
    cyl(mb, "paint_black", (135, 0, 870), (135, 0, 940), 28)
    b(mb, "paint_black", (120, -15, 930), (210, 15, 950))
    mb.add("rubber_black", tube([(135, 30, 920), (150, 110, 860), (170, 100, 560)], 14, n=8), 50)
    b(mb, "label_white", (219, -55, 520), (222, 55, 680))
    b(mb, "steel_powder_grey", (40, -110, 320), (230, 110, 350))
    b(mb, "paint_red", (20, -150, 1450), (46, 150, 1750))  # sign: white flame pictogram
    b(mb, "label_white", (46, -50, 1500), (48, 50, 1610))
    mb.add("label_white", extrude_convex([(1610, -50), (1610, 50), (1710, 0)], 46, 48,
                                         R=np.array([[0, 0, 1], [0, 1, 0], [1, 0, 0]], float)), 0)
    mb.solid((-120, -230, 0), (230, 230, 1900))
    return mb


def eyewash():
    mb = MB()
    cyl(mb, "steel_zinc", (0, 0, 0), (0, 0, 15), 160, 16)
    cyl(mb, "paint_yellow", (0, 0, 15), (0, 0, 1000), 35)
    cyl(mb, "pl_safety_green", (110, 0, 960), (110, 0, 1060), 90, 16, r1=190)
    b(mb, "pl_safety_green", (0, -30, 940), (110, 30, 970))
    for y in (-60, 60):
        cyl(mb, "paint_yellow", (110, y, 1060), (110, y, 1100), 22)
    cyl(mb, "steel_zinc", (0, 0, 1000), (0, 0, 2100), 22)
    b(mb, "pl_safety_green", (10, -180, 1750), (30, 180, 2100))
    b(mb, "label_white", (30, -35, 1810), (32, 35, 2040))
    b(mb, "label_white", (30, -115, 1890), (32, 115, 1960))
    mb.solid((-160, -190, 0), (300, 190, 1100))
    mb.solid((-35, -35, 1100), (35, 35, 2100))
    return mb


def first_aid():
    mb = MB()
    stand(mb, 560, 1750, "paint_white")
    b(mb, "pl_safety_green", (40, -210, 1050), (170, 210, 1420))
    b(mb, "label_white", (170, -35, 1140), (173, 35, 1330))
    b(mb, "label_white", (170, -95, 1200), (173, 95, 1270))
    mb.solid((-120, -280, 0), (173, 280, 1750))
    return mb


def spill_kit():
    """Yellow wheeled spill-kit bin with lid and label."""
    mb = MB()
    b(mb, "paint_yellow", (-350, -500, 100), (350, 500, 850))
    b(mb, "paint_black", (-380, -530, 850), (380, 530, 920))
    for x in (-270, 270):
        for y in (-420, 420):
            cyl(mb, "rubber_black", (x, y - 30, 75), (x, y + 30, 75), 75, 12)
    b(mb, "label_white", (350, -250, 420), (353, 250, 680))
    b(mb, "paint_red", (353, -220, 580), (355, 220, 640))
    b(mb, "paint_black", (353, -180, 470), (355, 180, 500))
    mb.solid((-380, -530, 0), (380, 530, 920))
    return mb


def waste_bin(body):
    """Lidded 240 L-style bin."""
    mb = MB()
    V, F = box((0, 0, 530), (1, 1, 1))
    top = V[:, 2] > 530
    V = np.c_[np.where(top, np.sign(V[:, 0]) * 320, np.sign(V[:, 0]) * 250),
              np.where(top, np.sign(V[:, 1]) * 290, np.sign(V[:, 1]) * 240), np.where(top, 1000.0, 80.0)]
    mb.add(body, (V, F), 10)
    b(mb, body, (-340, -310, 1000), (340, 310, 1060))
    b(mb, "paint_black", (-360, -250, 1010), (-340, 250, 1040))
    for y in (-270, 270):
        cyl(mb, "rubber_black", (-260, y - 30, 100), (-260, y + 30, 100), 100, 12)
    b(mb, "label_white", (290, -110, 640), (312, 110, 820))
    mb.solid((-360, -320, 0), (340, 320, 1060))
    return mb


def shadow_board():
    """5S shadow board: white panel, black tool silhouettes behind the hung tools."""
    mb = MB()
    stand(mb, 1200, 1900, "paint_white", depth=45)
    b(mb, "pl_recycle_blue", (45, -600, 1800), (47, 600, 1900))
    # broom, squeegee, dustpan, brush, shovel
    for y, mat, head_w, head_h, grip in ((-460, "paint_red", 260, 110, 900), (-190, "pl_recycle_blue", 240, 50, 900),
                                         (60, "paint_red", 200, 220, 450), (290, "pl_recycle_blue", 80, 260, 250),
                                         (480, "paint_red", 180, 260, 780)):
        z0 = 1680 - grip - head_h
        b(mb, "paint_black", (45, y - 28, z0 + head_h - 25), (47, y + 28, 1705))
        b(mb, "paint_black", (45, y - head_w / 2 - 25, z0 - 25), (47, y + head_w / 2 + 25, z0 + head_h + 25))
        cyl(mb, "wood", (62, y, z0 + head_h), (62, y, 1680), 14, 8)
        b(mb, mat, (47, y - head_w / 2, z0), (80, y + head_w / 2, z0 + head_h))
        b(mb, "steel_zinc", (45, y - 10, 1670), (85, y + 10, 1690))
    mb.solid((-120, -600, 0), (120, 600, 1900))
    return mb


def exit_sign():
    """Wall sign, back face at x 0, centre at z 0."""
    mb = MB()
    b(mb, "pl_safety_green", (0, -330, -130), (30, 330, 130))
    text(mb, "label_white", "EXIT", 31, 0, 36)
    return mb


# --------------------------------------------------------------------------- services (east strip)
def cabinet():
    """Three-door electrical cabinet line, 2400 wide x 600 deep x 2100."""
    mb = MB()
    b(mb, "paint_darkgrey", (-300, -1200, 0), (300, 1200, 100))
    for k, y in enumerate((-800, 0, 800)):
        b(mb, "pl_cabinet", (-300, y - 397, 100), (290, y + 397, 2100))
        b(mb, "pl_cabinet", (290, y - 385, 130), (300, y + 385, 2070))
        b(mb, "paint_black", (300, y + 290, 1050), (325, y + 320, 1250))
        b(mb, "paint_yellow", (300, y - 80, 1500), (302, y + 80, 1640))
        for j, mat in enumerate(("button_green", "lamp_amber", "button_red")):
            cyl(mb, mat, (300, y - 90 + 90 * j, 1800), (320, y - 90 + 90 * j, 1800), 24, 10)
        for z in range(250, 520, 60):
            b(mb, "paint_darkgrey", (300, y - 250, z), (302, y + 250, z + 20))
    b(mb, "steel_zinc", (-200, -1200, 2100), (50, 1200, 2200))
    mb.solid((-300, -1200, 0), (325, 1200, 2200))
    return mb


def chiller():
    mb = MB()
    b(mb, "paint_darkgrey", (-450, -900, 0), (450, 900, 150))
    b(mb, "paint_offwhite", (-440, -890, 150), (440, 890, 1500))
    for z in range(300, 1350, 90):
        b(mb, "mesh_dark", (440, -820, z), (448, 100, z + 40))
    b(mb, "hmi_screen", (440, 400, 1100), (445, 700, 1300))
    for y in (-450, 450):
        cyl(mb, "paint_black", (0, y, 1500), (0, y, 1580), 340, 20)
        cyl(mb, "steel_zinc", (0, y, 1580), (0, y, 1590), 70, 10)
        for a in range(4):
            R = rot_z(a * math.pi / 4)
            mb.add("mesh_dark", box((0, y, 1590), (660, 14, 8), R=R), 0)
    for y, mat in ((-700, "paint_blue"), (-540, "paint_red")):
        cyl(mb, mat, (440, y, 250), (520, y, 250), 50)
        cyl(mb, mat, (520, y, 250), (520, y, 0), 50)
    mb.solid((-450, -900, 0), (450, 900, 1600))
    return mb


def compressor():
    """Screw compressor cabinet with a vertical air receiver."""
    mb = MB()
    b(mb, "paint_darkgrey", (-400, -900, 0), (400, 200, 120))
    b(mb, "paint_blue", (-390, -890, 120), (390, 190, 1400))
    for z in range(300, 900, 80):
        b(mb, "mesh_dark", (390, -800, z), (398, -250, z + 35))
    b(mb, "paint_offwhite", (390, -150, 950), (400, 120, 1250))
    b(mb, "hmi_screen", (400, -100, 1080), (403, 70, 1200))
    cyl(mb, "button_red", (400, -20, 1010), (430, -20, 1010), 35)
    cyl(mb, "paint_offwhite", (0, 580, 300), (0, 580, 1600), 300, 20)
    mb.add("paint_offwhite", sphere((0, 580, 1600), 300, n=20, scale=(1, 1, 0.45), upper_only=True), 40)
    cyl(mb, "paint_offwhite", (0, 580, 180), (0, 580, 300), 160, 20, r1=300)
    for x, y in ((-180, 450), (180, 450), (0, 800)):
        b(mb, "paint_darkgrey", (x - 30, y - 30, 0), (x + 30, y + 30, 300))
    mb.add("steel_zinc", tube([(0, -300, 1400), (0, -300, 1850), (0, 580, 1850), (0, 580, 1730)], 40, n=10), 50)
    cyl(mb, "label_white", (300, 580, 1300), (315, 580, 1300), 60, 12)
    mb.solid((-400, -900, 0), (400, 200, 1440))
    mb.solid((-300, 280, 0), (315, 880, 1890))
    return mb


# --------------------------------------------------------------------------- racking and staging
def pallet(mb, x, y, z, w=1000.0, d=1200.0):
    """Wooden pallet, w along X, d along Y, 144 high."""
    for yy in (y - d / 2 + 50, y, y + d / 2 - 50):
        b(mb, "wood", (x - w / 2, yy - 50, z + 22), (x + w / 2, yy + 50, z + 122))
    for xx in (x - w / 2 + 60, x, x + w / 2 - 60):
        b(mb, "wood", (xx - 60, y - d / 2, z + 122), (xx + 60, y + d / 2, z + 144))
        b(mb, "wood", (xx - 60, y - d / 2, z), (xx + 60, y + d / 2, z + 22))


def wrapped(mb, x, y, z, w, d, h, mat="pl_wrap"):
    """Stretch-wrapped carton stack: film with two darker bands and a label on +X."""
    b(mb, mat, (x - w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z + h))
    for f in (0.34, 0.67):
        b(mb, "cardboard", (x - w / 2 - 2, y - d / 2 - 2, z + h * f - 8), (x + w / 2 + 2, y + d / 2 + 2, z + h * f + 8))
    b(mb, "label_white", (x + w / 2, y - 150, z + h / 2 - 70), (x + w / 2 + 3, y + 90, z + h / 2 + 70))


def pallet_rack(bays):
    """Selective rack along Y: blue uprights, orange beams, two pallets per bay per level (floor + 2 beam levels)."""
    mb = MB()
    bay, depth, height = 2700.0, 1000.0, 4400.0
    y0 = -bays * bay / 2
    for k in range(bays + 1):
        y = y0 + k * bay
        yy = min(max(y, y0 + 45), -y0 - 45)
        for x in (-depth / 2 + 45, depth / 2 - 45):
            b(mb, "paint_blue", (x - 45, yy - 45, 0), (x + 45, yy + 45, height))
            mb.solid((x - 45, yy - 45, 0), (x + 45, yy + 45, height))
        for z in (300, 1700, 3100, 4300):
            b(mb, "paint_blue", (-depth / 2 + 90, yy - 15, z), (depth / 2 - 90, yy + 15, z + 40))
    rng = np.random.default_rng(3 + bays)
    for k in range(bays):
        ya = y0 + k * bay
        for level, z in enumerate((0.0, 1520.0, 2980.0)):
            if level:
                for x in (-depth / 2 + 45, depth / 2 - 45):
                    b(mb, "paint_orange", (x - 25, ya + 45, z - 110), (x + 25, ya + bay - 45, z))
                mb.solid((-depth / 2, ya, z - 110), (depth / 2, ya + bay, z))
            for yc in (ya + 700, ya + 2000):
                pallet(mb, 0, yc, z, 960, 1150)
                h = float(rng.uniform(700, 1150))
                wrapped(mb, 0, yc, z + 144, 900, 1080, h, "pl_wrap" if rng.random() < 0.6 else "pl_wrap_tan")
                mb.solid((-depth / 2, yc - 575, z), (depth / 2, yc + 575, z + 144 + h))
    return mb


def wrapped_pallet(h, mat):
    mb = MB()
    pallet(mb, 0, 0, 0)
    wrapped(mb, 0, 0, 144, 960, 1150, h, mat)
    mb.solid((-500, -600, 0), (500, 600, 144 + h))
    return mb


def gaylord_pallet():
    """Square gaylord box on a pallet, strapped, with label."""
    mb = MB()
    pallet(mb, 0, 0, 0, 1100, 1200)
    b(mb, "cardboard", (-520, -560, 144), (520, 560, 1100))
    b(mb, "wood", (-535, -575, 1100), (535, 575, 1140))
    for y in (-300, 300):
        b(mb, "paint_darkgrey", (-537, y - 15, 144), (537, y + 15, 1142))
    b(mb, "label_white", (520, -160, 560), (523, 160, 780))
    for i, w in enumerate((240, 190, 220)):
        b(mb, "paint_black", (523, -130, 730 - 50 * i), (524, -130 + w, 750 - 50 * i))
    mb.solid((-550, -600, 0), (550, 600, 1142))
    return mb


def plate_pallet():
    """Stainless plates stacked on a pallet, slightly offset, plus three upright in a rack behind."""
    mb = MB()
    pallet(mb, 0, 0, 0, 1100, 1300)
    z = 144.0
    for k, (dx, dy) in enumerate(((0, 0), (20, -15), (-15, 25), (10, 10), (-25, -20), (5, 30))):
        b(mb, "pl_stainless", (-260 + dx, -600 + dy, z), (500 + dx, 600 + dy, z + 25))
        z += 40
        b(mb, "wood", (-260, -500, z - 15), (500, -440, z))
        b(mb, "wood", (-260, 440, z - 15), (500, 500, z))
    for x in (-500, -420, -340):
        b(mb, "pl_stainless", (x, -550, 144), (x + 20, 550, 900))
    for y in (-600, 580):
        b(mb, "paint_blue", (-530, y, 144), (-300, y + 20, 500))
    mb.solid((-550, -650, 0), (550, 650, 900))
    return mb


# --------------------------------------------------------------------------- utility bridge and press signs
BRIDGE_POSTS_Y = (-2900.0, 2350.0)


def utility_bridge():
    """Two posts (y -2.9 / +2.35 from the cell centre line) carrying a ladder cable tray and three pipes at 4.3-4.75 m."""
    mb = MB()
    y0, y1 = BRIDGE_POSTS_Y
    for y in (y0, y1):
        b(mb, "paint_darkgrey", (-150, y - 150, 0), (150, y + 150, 20))
        b(mb, "steel_powder_grey", (-60, y - 60, 20), (60, y + 60, 4300))
        b(mb, "paint_yellow", (-80, y - 80, 20), (80, y + 80, 1100))
        b(mb, "steel_powder_grey", (-300, y - 50, 4300), (300, y + 50, 4380))
        mb.solid((-80, y - 80, 0), (80, y + 80, 4300))
    for x in (-270, -30):  # tray side rails and rungs
        b(mb, "steel_zinc", (x, y0 - 100, 4380), (x + 20, y1 + 100, 4460))
    for y in np.arange(y0, y1 + 1, 350):
        b(mb, "steel_zinc", (-250, y - 20, 4390), (-30, y + 20, 4405))
    for x, mat in ((-210, "rubber_black"), (-150, "rubber_black"), (-90, "paint_orange")):
        b(mb, mat, (x, y0 - 100, 4405), (x + 45, y1 + 100, 4440))
    for x, r, mat in ((70, 55, "paint_blue"), (185, 55, "pl_safety_green"), (275, 30, "paint_red")):
        cyl(mb, mat, (x, y0 - 100, 4380 + r), (x, y1 + 100, 4380 + r), r, 12)
    for y, x, mat in ((-2500, 70, "paint_blue"), (-400, 185, "pl_safety_green")):  # drops toward the press, clear of the sign
        cyl(mb, mat, (x, y, 4380), (x, y, 3000), 30)
    mb.solid((-300, y0 - 100, 4300), (330, y1 + 100, 4490))
    return mb


def press_sign(label):
    """Hanging press ID sign, readable from both sides; origin at the top of its drop rods."""
    mb = MB()
    for y in (-500, 500):
        cyl(mb, "steel_zinc", (0, y, -250), (0, y, 0), 8, 6)
    b(mb, "paint_blue", (-15, -650, -650), (15, 650, -250))
    for face in (1, -1):
        text(mb, "label_white", label, face * 16, -450, 45, face)
    return mb


def forklift_truck():
    """Counterbalance forklift, 2.5 t class: forks toward +X, origin on the floor under the front axle."""
    mb = MB()
    for y in (-480, 480):  # drive wheels (front) and steer wheels (rear)
        cyl(mb, "rubber_black", (0, y - 110, 320), (0, y + 110, 320), 320, n=20)
        cyl(mb, "steel_zinc", (0, y - 112, 320), (0, y + 112, 320), 150, n=12)
        cyl(mb, "rubber_black", (-1250, y - 90, 250), (-1250, y + 90, 250), 250, n=18)
        cyl(mb, "steel_zinc", (-1250, y - 92, 250), (-1250, y + 92, 250), 110, n=10)
    b(mb, "paint_orange", (-1550, -560, 250), (300, 560, 900))  # truck body
    b(mb, "paint_darkgrey", (-1750, -570, 200), (-1350, 570, 1150))  # counterweight
    b(mb, "paint_black", (-1350, -480, 900), (-200, 480, 930))  # floor plate
    b(mb, "paint_orange", (-200, -560, 900), (300, 560, 1150))  # cowl
    b(mb, "paint_black", (-950, -260, 930), (-550, 260, 1050))  # seat
    b(mb, "paint_black", (-1000, -260, 1050), (-930, 260, 1500))  # backrest
    cyl(mb, "paint_black", (-120, 0, 1150), (-280, 0, 1420), 20, n=6)  # steering column
    cyl(mb, "paint_black", (-300, -170, 1440), (-300, 170, 1440), 160, n=16, r1=160)
    for x in (-1250, 180):  # overhead guard posts and roof
        for y in (-500, 500):
            b(mb, "paint_black", (x - 40, y - 40, 900), (x + 40, y + 40, 2150))
    b(mb, "paint_black", (-1300, -540, 2150), (230, 540, 2200))
    for k in range(6):
        y = -400 + k * 160
        b(mb, "paint_darkgrey", (-1250, y - 15, 2120), (180, y + 15, 2150))
    cyl(mb, "lamp_amber", (-1100, 0, 2200), (-1100, 0, 2300), 60, n=12)  # beacon
    for y in (-380, 380):  # mast channels and lift cylinders
        b(mb, "paint_darkgrey", (380, y - 60, 120), (470, y + 60, 2250))
        cyl(mb, "steel_chrome" if "steel_chrome" in BA.MATS else "steel_zinc", (420, y * 0.6, 150), (420, y * 0.6, 1600), 35, n=10)
    for z in (300, 1250, 2200):
        b(mb, "paint_darkgrey", (380, -440, z - 40), (470, 440, z + 40))
    b(mb, "paint_darkgrey", (470, -560, 120), (530, 560, 560))  # carriage
    for y in range(-520, 540, 130):  # load backrest
        b(mb, "paint_darkgrey", (480, y - 12, 560), (520, y + 12, 1150))
    b(mb, "paint_darkgrey", (480, -560, 1110), (520, 560, 1150))
    for y in (-300, 300):  # forks
        b(mb, "steel_machined" if "steel_machined" in BA.MATS else "steel_zinc", (530, y - 50, 60), (580, y + 50, 560))
        b(mb, "steel_machined" if "steel_machined" in BA.MATS else "steel_zinc", (530, y - 50, 60), (1750, y + 50, 105))
    b(mb, "lamp_amber", (290, -520, 950), (305, -440, 1010))  # head lamps
    b(mb, "lamp_amber", (290, 440, 950), (305, 520, 1010))
    b(mb, "lamp_red", (-1755, -500, 950), (-1750, -420, 1010))
    b(mb, "lamp_red", (-1755, 420, 950), (-1750, 500, 1010))
    return mb


ASSETS = {
    "pl_forklift": forklift_truck,
    "pl_paint_lane": paint_lane,
    "pl_paint_walkway": paint_walkway,
    "pl_paint_staging": paint_staging,
    "pl_rail_4500": lambda: rail(4500),
    "pl_bollard": bollard,
    "pl_mirror": mirror,
    "pl_estop": estop_post,
    "pl_extinguisher": extinguisher,
    "pl_eyewash": eyewash,
    "pl_first_aid": first_aid,
    "pl_spill_kit": spill_kit,
    "pl_bin_trash": lambda: waste_bin("paint_darkgrey"),
    "pl_bin_recycle": lambda: waste_bin("pl_recycle_blue"),
    "pl_bin_regrind": lambda: waste_bin("pl_regrind_grey"),
    "pl_shadow_board": shadow_board,
    "pl_exit_sign": exit_sign,
    "pl_cabinet": cabinet,
    "pl_chiller": chiller,
    "pl_compressor": compressor,
    "pl_rack_2bay": lambda: pallet_rack(2),
    "pl_rack_1bay": lambda: pallet_rack(1),
    "pl_wrapped_pallet": lambda: wrapped_pallet(1200, "pl_wrap"),
    "pl_wrapped_pallet_tan": lambda: wrapped_pallet(850, "pl_wrap_tan"),
    "pl_gaylord_pallet": gaylord_pallet,
    "pl_plate_pallet": plate_pallet,
    "pl_utility_bridge": utility_bridge,
    "pl_sign_imm07": lambda: press_sign("IMM-07"),
    "pl_sign_imm08": lambda: press_sign("IMM-08"),
    "pl_sign_imm09": lambda: press_sign("IMM-09"),
}


def build(names=None):
    unknown = set(names or ()) - set(ASSETS)
    if unknown:
        raise SystemExit(f"unknown asset(s): {sorted(unknown)}")
    BA.OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, fn in ASSETS.items():
        if names and name not in names:
            continue
        path = BA.write_usd(name, fn(), "Static plant scenery from assets/build_plant.py; front toward +X.")
        row = BA.check(path, False)
        limit = 5000 if "rack_" in name else 2000
        flag = "" if row["tris"] < limit else "  OVER BUDGET"
        rows.append(row)
        print(f"{name:24s} {row['tris']:5d} tris  bbox_m {row['bbox_min_m']} .. {row['bbox_max_m']}  "
              f"colliders={row.get('static_colliders', 0)}{flag}", flush=True)
    return rows


if __name__ == "__main__":
    build(sys.argv[1:] or None)
