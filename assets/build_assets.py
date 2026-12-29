#!/usr/bin/env python3
"""Procedural USD assets for the automotive machine-tending cell.

Run:   scripts/build_assets.sh (all), or: uv run --with numpy --with pillow --with usd-core python -I assets/build_assets.py [asset ...]
Writes .usda files (no references; textured panels use assets/out/textures/) to assets/out/,
re-opens every file to check it, and prints a table of sizes, bounding boxes,
collider sizes and masses (also written to assets/out/manifest.json).

Stage: metersPerUnit = 1, upAxis = Z.  Every file has one root Xform as its
default prim, a Looks scope of UsdPreviewSurface materials and a Geom scope
with one triangle mesh per material (subdivisionScheme none, vertex normals).
Builders work in millimetres; the writer converts to metres.

Origins and axes (bounding boxes in mm are the measured values from the build):

| asset                         | origin                                                  | axes                                        | bbox x*y*z mm       |
|-------------------------------|---------------------------------------------------------|---------------------------------------------|---------------------|
| speaker_cover_L_a / _R_a      | footprint centre (XY), Z = 0 at the lowest point (B side)| +Z = A side (show face), +X = long edge     | 186 x 120 x 18      |
| speaker_cover_L_b / _c        | same as speaker_cover_L_a                                | same                                        | flash: 186 x 126 x 18|
| glove_box_door                | footprint centre, Z = 0 at the lowest point              | +Z = A side, hinge knuckles on the -Y edge  | 420 x 262 x 60      |
| door_panel_L                  | footprint centre, Z = 0 at the lowest point              | +Z = A side, +X = rear, +Y = up in the car  | 900 x 600 x 110     |
| pocket_box_door / _glove      | floor centre                                             | X = long side (1200), Y = 1000, Z up        | 1200 x 1000 x H     |
| pocket_cart_speaker           | floor centre (wheel contact plane)                       | push handle at +X, pockets towards -X       | 868 x 615 x 1060    |
| injection_moulding_machine    | floor centre of the footprint                            | +X = clamp end, -Y = operator side          | 6500 x 1831 x 2300  |
| highbay_light_round           | top of the hanging hook (fixture hangs to -Z)            | emissive diffuser faces -Z                  | 402 x 402 x 254     |
| linear_led_1200               | top centre of the housing (fixture hangs to -Z)          | long axis X, emissive strip faces -Z        | 1202 x 82 x 73      |
| floor_tape_yellow_5m          | strip start, centre line, floor                          | strip runs along +X, 50 mm wide, 1 mm thick | 5000 x 50 x 1       |
| hazard_tape_2m                | strip start, centre line, floor                          | strip runs along +X                         | 2000 x 50 x 1       |
| guard_fence_panel             | floor centre between the posts                           | panel in the XZ plane, faces +/-Y           | 1210 x 150 x 2006   |
| mannequin_hivis               | floor, midway between the feet                           | faces +X, 1.75 m tall                       | 300 x 614 x 1746    |
| speaker_roll_cart             | as pocket_cart_speaker, deck at z 827, no tray           | push handle at +X                           | 868 x 615 x 1060    |
| speaker_tray_empty/_full_L/_R | bottom centre (underside of the feet)                    | rows along X, label end +X                  | 617 x 356 x 216     |
| belt_conveyor_spk             | floor, belt centre line at the pick end                  | runs +X, belt top z 769                     | 4920 x 820 x 799    |
| imm_part_takeout             | floor below the mounting pillar                          | traverse +Y, cups at (-435, 1550, 950)      | see manifest        |
| auto_pack_bin                 | floor centre                                             | drop door on +Y, inner floor z 150          | 1200 x 1000 x 1180  |
| print_apply_labeler           | floor centre                                             | pad top z 800                               | 300 x 300 x 800     |
| tray_labeler                  | floor centre                                             | applicator toward +X                        | 873 x 556 x 1600    |
| mid_fence_panel / _gate       | floor centre                                             | in the XZ plane                             | 1000 / 2000 x 150 x 1200 |
| oee_display                   | floor centre of the pedestal                             | screen faces +X, bar plane x 106            | 620 x 1240 x 2210   |
| oee_bar_green/_blue/_amber    | centre of the bar's +Y end                               | extends to -Y                               | 4 x 500 x 38        |
| pallet_jack                   | floor, midway between the fork tips                      | pump unit toward -X                         | 1477 x 540 x 1267   |
| imm_spk_rh                    | fixed-platen floor point                                | -X clamp, +X injection, -Y operator         | 4550 x 1738 x 2300  |
| imm_takeout_spk               | floor below the mounting pillar                         | traverse +Y, 8 cups x 15..555, y 1230/1670, z 950 | 847 x 2723 x 2108   |
| belt_conveyor_spk_short       | floor, belt centre line at the pick end                 | runs +X, belt top z 769                     | 3420 x 820 x 799    |
| guard_fence_panel_w1400/1270/1045/740/650/300 | floor centre                                            | in the XZ plane                             | N x 150 x 2006      |
| guard_fence_door_w1000        | floor centre                                            | in the XZ plane, outside -Y, latch +X       | 1000 x 161 x 2006   |
| tunnel_guard_spk              | floor, centre line, station end                         | runs +X, opening |y|<420, z to 889          | 850 x 910 x 895     |
| safety_scanner_post           | floor centre                                            | window faces +X                             | 150 x 150 x 450     |
| regrind_bin_spk               | floor centre                                            | mouth top z 750, plate -X                   | 300 x 260 x 750     |
| qc_hold_tote_stand            | floor centre                                            | lid z 850, opening 150 x 230, plate -X      | 220 x 300 x 893     |
| mould_temp_controller         | floor centre                                            | controls +X, hoses -X                       | 771 x 400 x 900     |
| hopper_loader                 | floor below the can axis                                | hose runs +X                                | 712 x 376 x 900     |
| resin_gaylord                 | floor centre of the pallet                              | label -Y, wand hose +X                      | 1263 x 1150 x 1478  |
| floor_tape_green_5m           | strip start, centre line, floor                         | runs +X                                     | 5000 x 50 x 1       |
| work_instruction_board        | floor centre                                            | board face +X                               | 500 x 914 x 1700    |

Parts are the only assets with physics: the root prim carries RigidBodyAPI and
MassAPI (mass in kg) and a child `Collider` (UsdGeom.Cube, size 1, scaled and
translated to the visual bounding box, purpose guide, CollisionAPI).  Visual
meshes never carry physics schemas.  Conveyor, bin, trays, fences, OEE
pedestal and the small labeler carry static colliders (guide cubes Collider_NN,
CollisionAPI only, no rigid body).  Part roots also carry
`float machineTending:aFaceTopZ` (metres, highest A-side point).
Containers carry `float3[] machineTending:pocketOpenings` (centre of each pocket
opening at the hem top, metres) and `float machineTending:pocketDepth`.
The moulding machine carries `float3 machineTending:chuteOutlet` and
`float3 machineTending:mouldCentre`.

Pocket fit (measured, see manifest.json): pocket_box_door pockets are ~96 x 419 mm clear
(112 x 456 pitch) and pocket_box_glove ~208 x 191 mm (224 x 228 pitch); neither holds its part
at the requested rows x cols.  Verified fits (part upright, long edge across the pocket):
door panel: rows=1, cols=7, cols_along="y" -> 116 x 1075 clear; glove box door (900 high box):
rows=2, cols=10, cols_along="y" -> 76 x 519 clear.  pocket_cart_speaker: 24 x 121 clear for an
18 x 120 edge (1 mm margin on the 120 side).

Parametric builders: speaker_cover(side, flash, missing_clips), glove_box_door(),
door_panel(), pocket_box(name, outer, rows, cols, pocket_depth_mm, open_front,
cols_along), speaker_tray(covers), roll_cart(footprint, deck_z), belt_conveyor(length), aisle_tape(length, width,
mat), hazard_tape(length), moulding_machine(short), part_takeout(frame), fence_panel(width, height, mesh, cut).

imm_spk_rh carries `machineTending:mouldCentre` (no chute).
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from pathlib import Path

import numpy as np
from pxr import Gf, Kind, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade, Vt

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
MM = 0.001
MAX_BYTES = 16 * 1024 * 1024  # faceVarying UVs roughly double a mesh-heavy asset

# --------------------------------------------------------------------------- materials
MATS = {
    "pp_black": dict(c=(0.030, 0.032, 0.035), r=0.6),
    "pp_hole": dict(c=(0.003, 0.003, 0.004), r=0.95),
    "pp_flash": dict(c=(0.36, 0.36, 0.37), r=0.5),
    "fabric_blue": dict(c=(0.045, 0.16, 0.48), r=0.93, double=True),
    "fabric_hem": dict(c=(0.030, 0.10, 0.32), r=0.95, double=True),
    "pp_sleeve_grey": dict(c=(0.43, 0.45, 0.46), r=0.55),
    "pallet_black": dict(c=(0.028, 0.028, 0.030), r=0.7),
    "aluminium": dict(c=(0.80, 0.81, 0.83), r=0.32, m=1.0),
    "rivet": dict(c=(0.75, 0.75, 0.77), r=0.28, m=1.0),
    "label_white": dict(c=(0.86, 0.86, 0.83), r=0.6),
    "steel_powder_grey": dict(c=(0.42, 0.44, 0.47), r=0.5),
    "steel_zinc": dict(c=(0.72, 0.73, 0.75), r=0.35, m=1.0),
    "rubber_black": dict(c=(0.018, 0.018, 0.018), r=0.85),
    "brake_red": dict(c=(0.62, 0.05, 0.04), r=0.5),
    "paint_offwhite": dict(c=(0.80, 0.80, 0.77), r=0.45),
    "paint_darkgrey": dict(c=(0.13, 0.14, 0.15), r=0.5),
    "paint_black": dict(c=(0.02, 0.02, 0.022), r=0.6),
    "paint_yellow": dict(c=(0.95, 0.68, 0.02), r=0.45),
    "steel_machined": dict(c=(0.56, 0.57, 0.59), r=0.28, m=1.0),
    "chrome": dict(c=(0.86, 0.87, 0.89), r=0.12, m=1.0),
    "heater_band": dict(c=(0.36, 0.31, 0.27), r=0.45, m=0.8),
    "glass": dict(c=(0.72, 0.80, 0.84), r=0.05, opacity=0.3, double=True),
    "hmi_screen": dict(c=(0.01, 0.02, 0.05), r=0.2, e=(0.05, 0.18, 0.55)),
    "button_green": dict(c=(0.05, 0.55, 0.12), r=0.35),
    "button_red": dict(c=(0.75, 0.04, 0.03), r=0.35),
    "button_white": dict(c=(0.85, 0.85, 0.85), r=0.35),
    "led_emit": dict(c=(1.0, 1.0, 1.0), r=0.5, e=(1.0, 0.97, 0.90)),
    "heatsink": dict(c=(0.22, 0.23, 0.25), r=0.4, m=0.7),
    "paint_white": dict(c=(0.88, 0.88, 0.87), r=0.4),
    "tape_yellow": dict(c=(0.95, 0.74, 0.04), r=0.55),
    "tape_black": dict(c=(0.02, 0.02, 0.02), r=0.55),
    "mesh_dark": dict(c=(0.06, 0.06, 0.07), r=0.5, m=0.3),
    "hivis": dict(c=(0.78, 0.95, 0.08), r=0.7),
    "reflective": dict(c=(0.72, 0.74, 0.74), r=0.3, m=0.5),
    "cloth_navy": dict(c=(0.05, 0.07, 0.14), r=0.9),
    "skin": dict(c=(0.62, 0.48, 0.40), r=0.6),
    "glove_grey": dict(c=(0.25, 0.25, 0.27), r=0.8),
    "hardhat_white": dict(c=(0.90, 0.90, 0.88), r=0.35),
    "belt_rubber": dict(c=(0.028, 0.032, 0.030), r=0.78),
    "paint_orange": dict(c=(0.90, 0.27, 0.01), r=0.42),
    "paint_red": dict(c=(0.58, 0.03, 0.025), r=0.4),
    "paint_blue": dict(c=(0.03, 0.12, 0.36), r=0.45),
    "bin_plastic": dict(c=(0.045, 0.085, 0.16), r=0.55),
    "bin_rib": dict(c=(0.060, 0.11, 0.20), r=0.5),
    "lamp_green": dict(c=(0.05, 0.6, 0.15), r=0.3, e=(0.03, 0.75, 0.12)),
    "lamp_amber": dict(c=(0.55, 0.30, 0.02), r=0.3),
    "lamp_red": dict(c=(0.45, 0.03, 0.02), r=0.3),
    "bar_green": dict(c=(0.02, 0.10, 0.03), r=0.6, e=(0.03, 0.72, 0.16)),
    "bar_blue": dict(c=(0.02, 0.05, 0.12), r=0.6, e=(0.03, 0.30, 0.90)),
    "bar_amber": dict(c=(0.12, 0.07, 0.01), r=0.6, e=(0.95, 0.50, 0.02)),
    "screen_line": dict(c=(0.2, 0.2, 0.2), r=0.6, e=(0.85, 0.85, 0.85)),
    "lamp_green_dim": dict(c=(0.04, 0.45, 0.12), r=0.3, e=(0.01, 0.18, 0.03)),
    "tape_green": dict(c=(0.02, 0.42, 0.13), r=0.55),
    "cardboard": dict(c=(0.36, 0.23, 0.11), r=0.9),
    "wood": dict(c=(0.42, 0.29, 0.14), r=0.85),
    "resin_pellets": dict(c=(0.72, 0.72, 0.68), r=0.7),
}

# --------------------------------------------------------------------------- mesh basics


def _tri_quads(Q):
    Q = np.asarray(Q, np.int64).reshape(-1, 4)
    return np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])


def face_normals(V, F):
    return np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])


def orient_outward(V, F, center):
    """Flip faces of a convex solid so they point away from `center`."""
    F = F.copy()
    n = face_normals(V, F)
    flip = (n * (V[F].mean(1) - center)).sum(1) < 0
    F[flip] = F[flip][:, ::-1]
    return F


def quads_facing(V, Q, expected):
    """Triangulate quads, flipping any whose normal disagrees with `expected`."""
    Q = np.asarray(Q, np.int64).reshape(-1, 4).copy()
    expected = np.broadcast_to(np.asarray(expected, float), (len(Q), 3))
    n = np.cross(V[Q[:, 1]] - V[Q[:, 0]], V[Q[:, 2]] - V[Q[:, 0]])
    n2 = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 0]])
    flip = ((n + n2) * expected).sum(1) < 0
    Q[flip] = Q[flip][:, ::-1]
    return _tri_quads(Q)


def xform(V, R=None, t=(0, 0, 0)):
    V = np.asarray(V, float)
    if R is not None:
        V = V @ np.asarray(R, float).T
    return V + np.asarray(t, float)


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def frame_from_axis(d):
    """Rotation whose third column is unit vector d."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    h = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(h, d)
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    return np.stack([u, v, d], 1)


_BOX_Q = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]


def box(c, s, R=None, bevel=0.0):
    """Box of size s centred on c (optionally rotated by R, chamfered by `bevel`)."""
    h = np.asarray(s, float) / 2
    if bevel <= 0:
        V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * h
        F = orient_outward(V, _tri_quads(_BOX_Q), np.zeros(3))
    else:
        b = min(bevel, *(h * 0.49))
        V = []
        for ix in (0, 1):
            for iy in (0, 1):
                for iz in (0, 1):
                    sg = np.array([ix, iy, iz]) * 2 - 1.0
                    for a in range(3):
                        p = sg * (h - b)
                        p[a] = sg[a] * h[a]
                        V.append(p)
        V = np.array(V)

        def vid(idx, a):
            return (4 * idx[0] + 2 * idx[1] + idx[2]) * 3 + a

        Q = []
        for a in range(3):
            u, v = (a + 1) % 3, (a + 2) % 3
            for s_ in (0, 1):
                q = []
                for iu, iv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    idx = [0, 0, 0]
                    idx[a], idx[u], idx[v] = s_, iu, iv
                    q.append(vid(idx, a))
                Q.append(q)
        for e in range(3):
            u, v = (e + 1) % 3, (e + 2) % 3
            for iu in (0, 1):
                for iv in (0, 1):
                    def ci(ie):
                        idx = [0, 0, 0]
                        idx[e], idx[u], idx[v] = ie, iu, iv
                        return idx
                    Q.append([vid(ci(0), u), vid(ci(1), u), vid(ci(1), v), vid(ci(0), v)])
        T = [[vid([ix, iy, iz], 0), vid([ix, iy, iz], 1), vid([ix, iy, iz], 2)]
             for ix in (0, 1) for iy in (0, 1) for iz in (0, 1)]
        F = orient_outward(V, np.concatenate([_tri_quads(Q), np.array(T)]), np.zeros(3))
    if R is not None and np.linalg.det(R) < 0:
        F = F[:, ::-1].copy()
    return xform(V, R, c), F


def box_between(p0, p1, w, h, up=(0, 0, 1), bevel=0.0):
    """Box whose long axis runs from p0 to p1, cross-section w (side) x h (up)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    x = d / L
    z = np.asarray(up, float)
    z = z - x * (z @ x)
    if np.linalg.norm(z) < 1e-9:
        z = frame_from_axis(x)[:, 0]
    z /= np.linalg.norm(z)
    y = np.cross(z, x)
    return box((p0 + p1) / 2, (L, w, h), R=np.stack([x, y, z], 1), bevel=bevel)


def tube(P, r, n=20, caps=True, closed=False):
    """Circle swept along polyline P (radius scalar or per point)."""
    P = np.asarray(P, float)
    m = len(P)
    r = np.broadcast_to(np.asarray(r, float), (m,))
    if closed:
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    u = frame_from_axis(T[0])[:, 0]
    U = []
    for i in range(m):
        u = u - T[i] * (u @ T[i])
        u /= np.linalg.norm(u)
        U.append(u.copy())
    U = np.array(U)
    W = np.cross(T, U)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = (P[:, None, :] + r[:, None, None] * (np.cos(a)[None, :, None] * U[:, None, :]
                                                + np.sin(a)[None, :, None] * W[:, None, :])).reshape(-1, 3)
    Q = []
    rng = m if closed else m - 1
    for i in range(rng):
        i2 = (i + 1) % m
        for k in range(n):
            k2 = (k + 1) % n
            Q.append([i * n + k, i * n + k2, i2 * n + k2, i2 * n + k])
    F = [_tri_quads(Q)]
    if caps and not closed:
        c0, c1 = len(V), len(V) + 1
        V = np.vstack([V, P[0], P[-1]])
        k = np.arange(n)
        F.append(np.stack([np.full(n, c0), (k + 1) % n, k], 1))
        F.append(np.stack([np.full(n, c1), (m - 1) * n + k, (m - 1) * n + (k + 1) % n], 1))
    return V, np.concatenate(F)


def cylinder(p0, p1, r, n=24, r1=None, caps=True):
    r1 = r if r1 is None else r1
    return tube([p0, p1], [r, r1], n=n, caps=caps)


def sphere(c, r, n=16, scale=(1, 1, 1), upper_only=False):
    th = np.linspace(0, np.pi / 2 if upper_only else np.pi, (n // 2 if upper_only else n) + 1)
    ph = np.linspace(0, 2 * np.pi, 2 * n, endpoint=False)
    V = [[0, 0, 1.0]]
    for t in th[1:-1] if not upper_only else th[1:]:
        for p in ph:
            V.append([math.sin(t) * math.cos(p), math.sin(t) * math.sin(p), math.cos(t)])
    V.append([0, 0, 0.0] if upper_only else [0, 0, -1.0])
    V = np.array(V)
    nr = len(th) - 2 if not upper_only else len(th) - 1
    m = 2 * n
    F = []
    for k in range(m):
        F.append([0, 1 + k, 1 + (k + 1) % m])
    for i in range(nr - 1):
        for k in range(m):
            a, b = 1 + i * m + k, 1 + i * m + (k + 1) % m
            F += [[a, a + m, b + m], [a, b + m, b]]
    last = len(V) - 1
    base = 1 + (nr - 1) * m
    for k in range(m):
        F.append([last, base + (k + 1) % m, base + k])
    F = orient_outward(V, np.array(F), np.array([0, 0, 0.3 if upper_only else 0.0]))
    return V * r * np.asarray(scale, float) + np.asarray(c, float), F


def capsule(p0, p1, r, n=18):
    parts = [cylinder(p0, p1, r, n=n, caps=False), sphere(p0, r, n=n), sphere(p1, r, n=n)]
    return merge(parts)


def extrude_convex(poly, z0, z1, R=None, t=(0, 0, 0)):
    """Prism of a convex 2-D polygon from local z0 to z1."""
    P = np.asarray(poly, float)
    n = len(P)
    V = np.vstack([np.c_[P, np.full(n, z0)], np.c_[P, np.full(n, z1)]])
    F = []
    for k in range(1, n - 1):
        F += [[0, k, k + 1], [n, n + k, n + k + 1]]
    for k in range(n):
        k2 = (k + 1) % n
        F += [[k, k2, n + k2], [k, n + k2, n + k]]
    F = orient_outward(V, np.array(F), V.mean(0))
    if R is not None and np.linalg.det(R) < 0:
        F = F[:, ::-1].copy()
    return xform(V, R, t), F


def disc_field(C, r, nseg=8, up=True):
    """Many small flat discs (fans) centred on C (N,3), facing +Z (or -Z)."""
    C = np.asarray(C, float).reshape(-1, 3)
    N = len(C)
    a = np.linspace(0, 2 * np.pi, nseg, endpoint=False) + np.pi / nseg
    ring = np.stack([np.cos(a), np.sin(a), np.zeros(nseg)], 1) * r
    V = np.concatenate([C[:, None, :], C[:, None, :] + ring[None]], 1).reshape(-1, 3)
    k = np.arange(nseg)
    f = np.stack([np.zeros(nseg, int), 1 + k, 1 + (k + 1) % nseg], 1)
    if not up:
        f = f[:, ::-1]
    F = (f[None] + (np.arange(N) * (nseg + 1))[:, None, None]).reshape(-1, 3)
    return V, F


def merge(pieces):
    Vs, Fs, off = [], [], 0
    for V, F in pieces:
        Vs.append(np.asarray(V, float))
        Fs.append(np.asarray(F, np.int64) + off)
        off += len(V)
    return np.vstack(Vs), np.vstack(Fs)


def auto_smooth(V, F, angle_deg):
    """Split vertices at creases sharper than angle_deg; return V, F, vertex normals."""
    V = np.asarray(V, float)
    F = np.asarray(F, np.int64)
    fn = face_normals(V, F)
    ln = np.linalg.norm(fn, axis=1)
    keep = ln > 1e-10
    F, fn, ln = F[keep], fn[keep], ln[keep]
    fu = fn / ln[:, None]
    cv = F.ravel()
    cf = np.repeat(np.arange(len(F)), 3)
    order = np.argsort(cv, kind="stable")
    scv, scf = cv[order], cf[order]
    acc = fn[scf].copy()
    cos_t = math.cos(math.radians(max(angle_deg, 0.5)))
    off = 1
    while off < len(scv):
        same = scv[off:] == scv[:-off]
        if not same.any():
            break
        i = np.nonzero(same)[0]
        j = i + off
        ok = (fu[scf[i]] * fu[scf[j]]).sum(1) > cos_t
        i, j = i[ok], j[ok]
        acc[i] += fn[scf[j]]
        acc[j] += fn[scf[i]]
        off += 1
    cn = np.empty_like(acc)
    cn[order] = acc
    cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-12)
    q = np.round(cn * 40).astype(np.int64)
    key = np.c_[cv, q]
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return V[cv[idx]], inv.reshape(-1, 3), cn[idx]


class MB:
    """Mesh builder: pieces grouped by material, each with its crease angle."""

    def __init__(self):
        self.parts: dict[str, list] = {}
        self.static: list = []  # (lo, hi) collider boxes, mm: CollisionAPI only, no rigid body
        self.textured: list = []  # flat textured meshes: dict(name, V, Q, uv, png)

    def solid(self, lo, hi):
        self.static.append((np.asarray(lo, float), np.asarray(hi, float)))
        return self

    def add(self, mat, VF, angle=30.0):
        assert mat in MATS, mat
        V, F = VF
        self.parts.setdefault(mat, []).append([np.asarray(V, float), np.asarray(F, np.int64), angle])
        return self

    def extend(self, other):
        for mat, pcs in other.parts.items():
            for V, F, a in pcs:
                self.add(mat, (V.copy(), F.copy()), a)

    def transform(self, fn, flip=False):
        for pcs in self.parts.values():
            for p in pcs:
                p[0] = fn(p[0])
                if flip:
                    p[1] = p[1][:, ::-1].copy()

    def translate(self, t):
        self.transform(lambda V: V + np.asarray(t, float))

    def bounds(self):
        allv = np.vstack([p[0] for pcs in self.parts.values() for p in pcs])
        return allv.min(0), allv.max(0)


def signed_volume(V, F):
    """Positive for a closed mesh wound outward."""
    V = np.asarray(V, float)
    P = V[np.asarray(F)] - V.mean(0)
    return float((P[:, 0] * np.cross(P[:, 1], P[:, 2])).sum() / 6)


def mirror_x(mb):
    """Mirror the visual meshes in X, keeping the winding of every piece (add colliders afterwards)."""
    assert not mb.static and not mb.textured
    before = [signed_volume(p[0], p[1]) for pcs in mb.parts.values() for p in pcs]
    mb.transform(lambda V: V * np.array([-1.0, 1.0, 1.0]), flip=True)
    after = [signed_volume(p[0], p[1]) for pcs in mb.parts.values() for p in pcs]
    assert np.allclose(before, after, rtol=1e-6, atol=1e-3), "mirrored winding changed"


# --------------------------------------------------------------------------- 2-D helpers


def ccw(P):
    P = np.asarray(P, float)
    a = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return P if a > 0 else P[::-1].copy()


def round_corners(P, r, n=8):
    P = np.asarray(P, float)
    out = []
    m = len(P)
    for i in range(m):
        a, b, c = P[i - 1], P[i], P[(i + 1) % m]
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
        d1, d2 = min(r, la / 2), min(r, lc / 2)
        p1 = b + (a - b) / la * d1
        p2 = b + (c - b) / lc * d2
        for t in np.linspace(0, 1, n):
            out.append((1 - t) ** 2 * p1 + 2 * (1 - t) * t * b + t ** 2 * p2)
    return np.array(out)


def resample(P, step, closed=True):
    P = np.asarray(P, float)
    Q = np.vstack([P, P[:1]]) if closed else P
    seg = np.linalg.norm(np.diff(Q, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    n = max(int(s[-1] / step), 8)
    t = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.c_[np.interp(t, s, Q[:, 0]), np.interp(t, s, Q[:, 1])]


def pip(pts, P):
    pts = np.asarray(pts, float).reshape(-1, 2)
    A, B = P, np.roll(P, -1, 0)
    out = np.zeros(len(pts), bool)
    for s in range(0, len(pts), 4000):
        x = pts[s:s + 4000, 0][:, None]
        y = pts[s:s + 4000, 1][:, None]
        cond = (A[None, :, 1] > y) != (B[None, :, 1] > y)
        dy = B[None, :, 1] - A[None, :, 1]
        dy = np.where(np.abs(dy) < 1e-12, 1e-12, dy)
        xi = A[None, :, 0] + (y - A[None, :, 1]) * (B[None, :, 0] - A[None, :, 0]) / dy
        out[s:s + 4000] = (cond & (x < xi)).sum(1) % 2 == 1
    return out


def seg_nearest(pts, P):
    """Distance, nearest point and unit tangent on closed polyline P for each point."""
    pts = np.asarray(pts, float).reshape(-1, 2)
    A = P
    AB = np.roll(P, -1, 0) - A
    L2 = np.maximum((AB ** 2).sum(1), 1e-12)
    d = np.empty(len(pts))
    Qn = np.empty((len(pts), 2))
    Tn = np.empty((len(pts), 2))
    for s in range(0, len(pts), 3000):
        p = pts[s:s + 3000]
        AP = p[:, None, :] - A[None]
        t = np.clip((AP * AB[None]).sum(2) / L2[None], 0, 1)
        Q = A[None] + t[..., None] * AB[None]
        d2 = ((p[:, None, :] - Q) ** 2).sum(2)
        k = d2.argmin(1)
        r = np.arange(len(p))
        d[s:s + 3000] = np.sqrt(d2[r, k])
        Qn[s:s + 3000] = Q[r, k]
        Tn[s:s + 3000] = AB[k] / np.sqrt(L2[k])[:, None]
    return d, Qn, Tn


def smoothstep(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def sd_rrect(x, y, cx, cy, hx, hy, r):
    qx = np.abs(x - cx) - (hx - r)
    qy = np.abs(y - cy) - (hy - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def rrect_poly(cx, cy, hx, hy, r, n=8):
    P = np.array([[cx - hx, cy - hy], [cx + hx, cy - hy], [cx + hx, cy + hy], [cx - hx, cy + hy]])
    return ccw(round_corners(P, r, n))


def hex_points(xmin, xmax, ymin, ymax, pitch):
    pts = []
    row = 0
    y = ymin
    while y <= ymax:
        off = (pitch / 2) if row % 2 else 0
        x = np.arange(xmin + off, xmax, pitch)
        pts.append(np.c_[x, np.full(len(x), y)])
        y += pitch * math.sqrt(3) / 2
        row += 1
    return np.vstack(pts)


def strip(P, half, zb, zt):
    """Closed wall along 2-D polyline P with per-sample bottom zb and top zt."""
    P = np.asarray(P, float)
    m = len(P)
    zb = np.broadcast_to(np.asarray(zb, float), (m,))
    zt = np.broadcast_to(np.asarray(zt, float), (m,))
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    left = np.c_[-d[:, 1], d[:, 0]]
    L, R = P + left * half, P - left * half
    V = np.stack([np.c_[L, zb], np.c_[R, zb], np.c_[R, zt], np.c_[L, zt]], 1).reshape(-1, 3)
    Q, E = [], []
    l3 = np.c_[left, np.zeros(m)]
    d3 = np.c_[d, np.zeros(m)]
    for i in range(m - 1):
        a, b = 4 * i, 4 * (i + 1)
        Q += [[a + 0, b + 0, b + 3, a + 3], [a + 1, a + 2, b + 2, b + 1],
              [a + 3, b + 3, b + 2, a + 2], [a + 0, a + 1, b + 1, b + 0]]
        E += [l3[i], -l3[i], [0, 0, 1], [0, 0, -1]]
    Q += [[0, 3, 2, 1], [4 * (m - 1) + 0, 4 * (m - 1) + 1, 4 * (m - 1) + 2, 4 * (m - 1) + 3]]
    E += [-d3[0], d3[-1]]
    return V, quads_facing(V, Q, np.array(E))


def inside_runs(p0, p1, outer, holes, inset, step=2.0):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    n = int(np.linalg.norm(p1 - p0) / step) + 2
    pts = p0 + np.linspace(0, 1, n)[:, None] * (p1 - p0)
    ok = pip(pts, outer) & (seg_nearest(pts, outer)[0] > inset)
    for h in holes:
        ok &= ~pip(pts, h) & (seg_nearest(pts, h)[0] > inset)
    runs, i = [], 0
    while i < n:
        if ok[i]:
            j = i
            while j + 1 < n and ok[j + 1]:
                j += 1
            if j - i >= 3:
                runs.append(pts[i:j + 1])
            i = j + 1
        else:
            i += 1
    return runs


# --------------------------------------------------------------------------- moulded shell


def shell(outer, holes, top_fn, thick, skirt_z, res, skirt_t=2.0):
    """Moulded shell: A surface z=top_fn(x,y) over a masked grid, thickness `thick`,
    an outer skirt wall down to skirt_z, through-holes for `holes`."""
    outer = ccw(outer)
    holes = [ccw(h) for h in holes]
    lo, hi = outer.min(0) - res, outer.max(0) + res
    xs = np.arange(lo[0], hi[0] + res, res)
    ys = np.arange(lo[1], hi[1] + res, res)
    nx, ny = len(xs), len(ys)
    GX, GY = np.meshgrid(xs, ys, indexing="ij")
    P2 = np.c_[GX.ravel(), GY.ravel()]
    cx, cy = np.meshgrid((xs[:-1] + xs[1:]) / 2, (ys[:-1] + ys[1:]) / 2, indexing="ij")
    cc = np.c_[cx.ravel(), cy.ravel()]
    keep = pip(cc, outer)
    for h in holes:
        keep &= ~pip(cc, h)
    ii, jj = np.divmod(np.nonzero(keep)[0], ny - 1)
    v00 = ii * ny + jj
    v10 = (ii + 1) * ny + jj
    v11 = (ii + 1) * ny + jj + 1
    v01 = ii * ny + jj + 1
    F = np.concatenate([np.stack([v00, v10, v11], 1), np.stack([v00, v11, v01], 1)])
    NV = nx * ny
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    key = E[:, 0] * NV + E[:, 1]
    rkey = E[:, 1] * NV + E[:, 0]
    BE = E[~np.isin(key, rkey)]
    bv = np.unique(BE)
    polys = [outer] + holes
    best_d = np.full(len(bv), np.inf)
    best_q = np.zeros((len(bv), 2))
    cls = np.zeros(NV, int)
    bcls = np.zeros(len(bv), int)
    for k, poly in enumerate(polys):
        d, q, _ = seg_nearest(P2[bv], poly)
        better = d < best_d
        best_d[better], best_q[better], bcls[better] = d[better], q[better], k
    P2 = P2.copy()
    P2[bv] = best_q
    cls[bv] = bcls
    used = np.unique(F)
    remap = np.full(NV, -1)
    remap[used] = np.arange(len(used))
    F = remap[F]
    BE = remap[BE]
    cls = cls[used]
    P = P2[used]
    n = len(P)
    zt = top_fn(P[:, 0], P[:, 1])
    V = [np.c_[P, zt], np.c_[P, zt - thick]]
    Fs = [F, F[:, ::-1] + n]
    # boundary vertex inward normals (material lies left of each directed boundary edge)
    a, b = BE[:, 0], BE[:, 1]
    dvec = P[b] - P[a]
    dvec /= np.maximum(np.linalg.norm(dvec, axis=1, keepdims=True), 1e-9)
    left = np.c_[-dvec[:, 1], dvec[:, 0]]
    nin = np.zeros((n, 2))
    np.add.at(nin, a, left)
    np.add.at(nin, b, left)
    nin /= np.maximum(np.linalg.norm(nin, axis=1, keepdims=True), 1e-9)
    is_outer = (cls[a] == 0) & (cls[b] == 0)
    base = 2 * n
    Vall = np.vstack(V)
    extra = []
    # vertex sets: low (outer, skirt_z), inl (inner, skirt_z), inh (inner, under plate)
    bvs = np.unique(BE[is_outer])
    low = np.full(n, -1)
    inl = np.full(n, -1)
    inh = np.full(n, -1)
    k = len(bvs)
    low[bvs] = base + np.arange(k)
    inl[bvs] = base + k + np.arange(k)
    inh[bvs] = base + 2 * k + np.arange(k)
    pin = P[bvs] + nin[bvs] * skirt_t
    zin = top_fn(pin[:, 0], pin[:, 1]) - thick + 0.3
    extra.append(np.c_[P[bvs], np.full(k, skirt_z)])
    extra.append(np.c_[pin, np.full(k, skirt_z)])
    extra.append(np.c_[pin, zin])
    Vall = np.vstack([Vall] + extra)
    ea, eb = a[is_outer], b[is_outer]
    rgt = np.c_[-left[is_outer] * -1, np.zeros(is_outer.sum())]  # right = -left
    rgt = np.c_[-left[is_outer], np.zeros(is_outer.sum())]
    Q1 = np.stack([ea, low[ea], low[eb], eb], 1)
    Q2 = np.stack([low[ea], inl[ea], inl[eb], low[eb]], 1)
    Q3 = np.stack([inl[ea], inh[ea], inh[eb], inl[eb]], 1)
    Fs.append(quads_facing(Vall, Q1, rgt))
    Fs.append(quads_facing(Vall, Q2, [0, 0, -1]))
    Fs.append(quads_facing(Vall, Q3, -rgt))
    ha, hb = a[~is_outer], b[~is_outer]
    if len(ha):
        hr = np.c_[-left[~is_outer], np.zeros(len(ha))]
        Fs.append(quads_facing(Vall, np.stack([ha, ha + n, hb + n, hb], 1), hr))
    return Vall, np.concatenate(Fs)


class Part:
    """Common B-side features for the moulded parts."""

    def __init__(self, outer, holes, top_fn, thick, skirt_z):
        self.outer = ccw(outer)
        self.holes = holes
        self.top_fn = top_fn
        self.thick = thick
        self.skirt_z = skirt_z
        self.mb = MB()

    def under(self, x, y):
        return self.top_fn(np.atleast_1d(x), np.atleast_1d(y)) - self.thick + 0.4

    def rib(self, p0, p1, t, zb, inset=4.0):
        for run in inside_runs(p0, p1, self.outer, self.holes, inset):
            self.mb.add("pp_black", strip(run, t / 2, zb, self.under(run[:, 0], run[:, 1])), 30)

    def boss(self, x, y, r, zb, hole_r=None):
        zt = float(self.under(x, y)[0])
        self.mb.add("pp_black", cylinder((x, y, zb), (x, y, zt), r, n=20), 40)
        self.mb.add("pp_hole", disc_field([[x, y, zb - 0.1]], hole_r or r * 0.45, 12, up=False), 0)

    def clip(self, approx, size=(8, 4, 10), inset=2.0, z0=0.0, hook=1.6):
        d, q, t = seg_nearest(np.array([approx], float), self.outer)
        q, t = q[0], t[0]
        nin = np.array([-t[1], t[0]])
        w, dpt, h = size
        c = q + nin * (inset + dpt / 2)
        R = np.array([[t[0], nin[0], 0], [t[1], nin[1], 0], [0, 0, 1]])
        self.mb.add("pp_black", box((c[0], c[1], z0 + h / 2), (w, dpt, h), R=R, bevel=0.3), 20)
        # hooked tip: ramp barb pointing outward (towards the part edge)
        o = q + nin * inset
        basis = np.stack([np.r_[-nin, 0], [0, 0, 1], np.r_[t, 0]], 1)
        prof = [(0, z0), (hook, z0 + 0.6), (hook, z0 + 1.6), (0, z0 + 3.6)]
        self.mb.add("pp_black", extrude_convex(prof, -w / 2, w / 2, R=basis, t=(o[0], o[1], 0)), 20)

    def flash(self, segments, seed=7, below=0.8):
        rng = np.random.default_rng(seed)
        dense = resample(self.outer, 1.0)
        m = len(dense)
        for f0, f1 in segments:
            i0, i1 = int(f0 * m), int(f1 * m)
            P = dense[np.arange(i0, i1) % m]
            k = len(P)
            d = np.gradient(P, axis=0)
            d /= np.linalg.norm(d, axis=1, keepdims=True)
            outw = np.c_[d[:, 1], -d[:, 0]]
            noise = np.convolve(rng.normal(size=k + 40), np.ones(9) / 9, mode="same")[20:20 + k]
            w = np.clip(0.8 + 2.2 * (noise - noise.min()) / (np.ptp(noise) + 1e-9) ** 1.0, 0.3, 3.5)
            w *= smoothstep(0, 6, np.arange(k)) * smoothstep(0, 6, k - 1 - np.arange(k)) + 0.05
            th = rng.uniform(0.5, 1.0)
            zc = self.top_fn(P[:, 0], P[:, 1]) - below + 0.15 * np.convolve(rng.normal(size=k), np.ones(5) / 5, "same")
            inn = P - outw * 0.6
            out = P + outw * w[:, None]
            V = np.stack([np.c_[inn, zc - th / 2], np.c_[out, zc - th / 2 + 0.1],
                          np.c_[out, zc + th / 2 - 0.1], np.c_[inn, zc + th / 2]], 1).reshape(-1, 3)
            Q, Ex = [], []
            o3 = np.c_[outw, np.zeros(k)]
            d3 = np.c_[d, np.zeros(k)]
            for i in range(k - 1):
                a, b = 4 * i, 4 * i + 4
                Q += [[a + 3, b + 3, b + 2, a + 2], [a + 0, a + 1, b + 1, b + 0], [a + 1, a + 2, b + 2, b + 1]]
                Ex += [[0, 0, 1], [0, 0, -1], o3[i]]
            Q += [[0, 1, 2, 3], [4 * k - 4, 4 * k - 3, 4 * k - 2, 4 * k - 1]]
            Ex += [-d3[0], d3[-1]]
            self.mb.add("pp_flash", (V, quads_facing(V, Q, np.array(Ex))), 50)


def finish_part(mb, ref=None):
    """Recentre: XY footprint centre at 0, lowest point at Z=0.  `ref` (lo, hi) lets a
    defect variant keep the good part's frame and collider (flash is not collided)."""
    lo, hi = ref if ref is not None else mb.bounds()
    t = np.array([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    mb.translate(t)
    mb.collider = (np.asarray(lo) + t, np.asarray(hi) + t)
    return mb


# --------------------------------------------------------------------------- parts


def speaker_cover(side="L", flash=False, missing_clips=(), lod=False):
    # asymmetric (clipped +X top corner) so the L/R pair really is mirrored
    raw = np.array([[-78, -60], [78, -60], [78, 18], [48, 60], [-72, 60]], float)
    outer = ccw(resample(round_corners(raw, 12, 10), 1.5))

    def top(x, y):
        d = seg_nearest(np.c_[x, y], outer)[0]
        crown = 1.6 * (1 - (x / 90) ** 2) * (1 - (y / 70) ** 2)
        z = 16.0 + crown
        z = z + 1.4 * (1 - smoothstep(3.5, 7.0, d)) * smoothstep(0.0, 1.5, d)
        z = z - 1.0 * (1 - smoothstep(0.0, 1.5, d))
        z = z - 0.8 * smoothstep(8.0, 10.0, d)
        return z

    p = Part(outer, [], top, 2.2, 9.0)
    p.mb.add("pp_black", shell(outer, [], top, 2.2, 9.0, 1.6), 35)
    # perforation field (dark through-hole look)
    H = hex_points(-82, 82, -62, 62, 4.0)
    dH = seg_nearest(H, outer)[0]
    H = H[pip(H, outer) & (dH > 11.5)]
    p.mb.add("pp_hole", disc_field(np.c_[H, top(H[:, 0], H[:, 1]) + 0.12], 1.35, 8), 0)
    # mounting tabs on the slanted short sides, with screw holes and bosses under them
    for a, b in ((np.array([-72.0, 60]), np.array([-78.0, -60])), (np.array([78.0, -60]), np.array([78.0, 18]))):
        mid = (a + b) / 2
        t = (b - a) / np.linalg.norm(b - a)
        outw = np.array([t[1], -t[0]])
        c = mid + outw * 6
        R = np.array([[outw[0], t[0], 0], [outw[1], t[1], 0], [0, 0, 1]])
        p.mb.add("pp_black", box((c[0], c[1], 10.1), (20, 26, 2.2), R=R, bevel=1.0), 25)
        hc = mid + outw * 9
        p.mb.add("pp_hole", disc_field([[hc[0], hc[1], 11.25]], 2.0, 12), 0)
        p.mb.add("pp_black", cylinder((hc[0], hc[1], 3.0), (hc[0], hc[1], 9.1), 3.6, n=20), 40)
        p.mb.add("pp_hole", disc_field([[hc[0], hc[1], 2.9]], 1.6, 12, up=False), 0)
    for x in (-40, 0, 40):
        p.rib((x, -70), (x, 70), 1.2, 10.0)
    for y in (-25, 25):
        p.rib((-95, y), (95, y), 1.2, 10.0)
    for x in (-24, 24):
        p.boss(x, 0, 3.2, 5.0)
    clips = [(-50, -60), (0, -60), (50, -60), (-42, 60), (0, 60), (32, 60)]
    for i, c in enumerate(clips):
        if i not in missing_clips:
            p.clip(c, (8, 4, 10), inset=2.0, z0=0.0)
    lo, hi = p.mb.bounds()
    if flash:
        p.flash([(0.04, 0.20), (0.30, 0.38), (0.62, 0.70)], seed=11, below=0.9)
    mb = p.mb
    if lod:  # light copy for baked tray contents: coarse shell and tabs, same frame as the full part
        mb = MB()
        mb.add("pp_black", shell(outer, [], top, 2.2, 9.0, 14.0), 35)
        for cx, cy, a_, b_ in ((-81.0, -1.0, -72.0, 60), (84.0, -21.0, 78.0, -60)):
            a = np.array([a_, b_])
            b = np.array([-78.0, -60]) if a_ < 0 else np.array([78.0, 18])
            t = (b - a) / np.linalg.norm(b - a)
            outw = np.array([t[1], -t[0]])
            c = (a + b) / 2 + outw * 6
            R = np.array([[outw[0], t[0], 0], [outw[1], t[1], 0], [0, 0, 1]])
            mb.add("pp_black", box((c[0], c[1], 10.1), (20, 26, 2.2), R=R), 25)
    if side == "R":
        mb.transform(lambda V: V * np.array([-1, 1, 1]), flip=True)
        lo, hi = np.array([-hi[0], lo[1], lo[2]]), np.array([-lo[0], hi[1], hi[2]])
    return finish_part(mb, (lo, hi))


def glove_box_door():
    xs = np.linspace(210, -210, 41)
    topedge = np.c_[xs, 122 + 10 * (1 - (xs / 210) ** 2)]
    raw = np.vstack([[[-210, -130], [210, -130]], topedge])
    outer = ccw(resample(round_corners(raw, 30, 10), 2.0))

    def top(x, y):
        d = seg_nearest(np.c_[x, y], outer)[0]
        z = 60 - 24 * (y / 140) ** 2 - 7 * (x / 215) ** 2
        z = z - 7 * (1 - smoothstep(0, 16, d)) ** 2
        sd = sd_rrect(x, y, 0, 84, 62, 19, 14)
        z = z - 11 * (1 - smoothstep(-2.5, 2.5, sd))
        z = z - 0.8 * (1 - smoothstep(0.6, 1.6, np.abs(d - 12)))  # styling line
        return z

    p = Part(outer, [], top, 3.0, 14.0)
    p.mb.add("pp_black", shell(outer, [], top, 3.0, 14.0, 3.0), 35)
    # latch handle paddle inside the recess + dark slot behind it
    zr = float(top(np.array([0.0]), np.array([84.0]))[0])
    p.mb.add("pp_black", box((0, 80, zr + 3.2), (100, 22, 6), bevel=2.0), 30)
    p.mb.add("pp_hole", box((0, 95, zr + 0.3), (104, 6, 0.6)), 0)
    # hinge knuckles on the -Y edge
    for x in (-150, 0, 150):
        p.mb.add("pp_black", cylinder((x - 20, -122, 12), (x + 20, -122, 12), 7, n=20), 40)
        p.mb.add("pp_hole", disc_field([[x + 20.05, -122, 12]], 2.5, 10), 0)
        zt = float(p.under(x, -112)[0])
        p.mb.add("pp_black", box((x, -114, (12 + zt) / 2), (34, 10, zt - 12), bevel=0.8), 25)
    for x in (-140, -70, 0, 70, 140):
        p.rib((x, -140), (x, 140), 1.6, 16.0, inset=5)
    for y in (-80, -20, 40):
        p.rib((-220, y), (220, y), 1.6, 16.0, inset=5)
    for x, y in ((-175, -85), (175, -85), (-175, 75), (175, 75)):
        p.boss(x, y, 5.0, 6.0)
    for c in [(-120, -130), (120, -130), (210, 0), (-210, 0), (-110, 130), (110, 130)]:
        p.clip(c, (8, 4, 10), inset=3.0, z0=0.0)
    return finish_part(p.mb)


def door_panel():
    raw = np.array([[-450, -240], [-410, -300], [420, -300], [450, -265], [448, 170], [400, 285],
                    [250, 300], [-330, 300], [-420, 260], [-450, 160]], float)
    outer = ccw(resample(round_corners(raw, 45, 10), 4.0))
    sw = rrect_poly(-240, -8, 48, 24, 8)
    spk = (-290.0, -185.0)

    def top(x, y):
        d = seg_nearest(np.c_[x, y], outer)[0]
        z = 40 + 22 * (1 - ((y - 20) / 320) ** 2)
        z = z - 10 * (1 - smoothstep(0, 30, d)) ** 2
        rib = sd_rrect(x, y, 20, -10, 330, 42, 35)
        z = z + 48 * (1 - smoothstep(-14, 24, rib))
        cav = sd_rrect(x, y, -40, -6, 75, 22, 18)
        z = z - 40 * (1 - smoothstep(-5, 4, cav))
        z = z + 3 * smoothstep(195, 207, y)  # beltline cap step
        rs = np.hypot(x - spk[0], y - spk[1])
        z = z - 3 * (1 - smoothstep(78, 82, rs)) + 2.2 * smoothstep(80, 83, rs) * (1 - smoothstep(88, 92, rs))
        return z

    p = Part(outer, [sw], top, 3.0, 14.0)
    p.mb.add("pp_black", shell(outer, [sw], top, 3.0, 14.0, 7.0, skirt_t=3.0), 38)
    H = hex_points(spk[0] - 80, spk[0] + 80, spk[1] - 80, spk[1] + 80, 7.0)
    H = H[np.hypot(H[:, 0] - spk[0], H[:, 1] - spk[1]) < 74]
    p.mb.add("pp_hole", disc_field(np.c_[H, top(H[:, 0], H[:, 1]) + 0.2], 2.3, 8), 0)
    for x in (-330, -170, 0, 170, 330):
        p.rib((x, -320), (x, 320), 2.0, 18.0, inset=8)
    for y in (-200, -90, 90, 220):
        p.rib((-470, y), (470, y), 2.0, 18.0, inset=8)
    for x, y in ((-380, -250), (380, -250), (-380, 230), (370, 220), (100, -150), (-100, 150)):
        p.boss(x, y, 6.0, 6.0)
    for c in [(-250, -300), (250, -300), (450, 0), (250, 300), (-250, 300), (-450, 0)]:
        p.clip(c, (10, 5, 12), inset=3.5, z0=0.0)
    return finish_part(p.mb)


# --------------------------------------------------------------------------- dunnage


def quilt_sheet(o, u, v, res, cell, amp, edge=25.0):
    """Quilted fabric sheet over parallelogram o + s*u + t*v, puffed along u x v."""
    o, u, v = (np.asarray(a, float) for a in (o, u, v))
    lu, lv = np.linalg.norm(u), np.linalg.norm(v)
    nu, nv = max(int(lu / res), 2), max(int(lv / res), 2)
    s, t = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
    nrm = np.cross(u, v)
    nrm /= np.linalg.norm(nrm)
    a = (s * lu + t * lv) / cell
    b = (s * lu - t * lv) / cell
    q = np.sqrt(np.abs(np.sin(np.pi * a) * np.sin(np.pi * b)))
    fade = smoothstep(0, edge, np.minimum(s * lu, (1 - s) * lu)) * smoothstep(0, edge, np.minimum(t * lv, (1 - t) * lv))
    disp = amp * q * (0.35 + 0.65 * fade)
    P = o + s[..., None] * u + t[..., None] * v + disp[..., None] * nrm
    V = P.reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    i, j = i.ravel(), j.ravel()
    Q = np.stack([i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1], 1)
    return V, quads_facing(V, Q, nrm)


def pocket_insert(ncols, nrows, px, py, depth, z_top, gap=12.0, hem_r=8.0, rod_r=5.0,
                  rail=(25.0, 40.0), rod_over=20.0, rail_over=0.0, cell=70.0, res=17.5, amp=3.5,
                  rail_mat="aluminium"):
    """Hanging fabric pockets: cols along local X (pitch px), rows along Y (pitch py).
    Header rods along Y at each divider rest on rails along X at the row boundaries.
    z_top is the top of the hems.  Returns MB and pocket opening centres."""
    mb = MB()
    X0, Y0 = -ncols * px / 2, -nrows * py / 2
    rod_z = z_top - hem_r
    rail_top = rod_z - rod_r
    rail_w, rail_h = rail
    for k in range(nrows + 1):
        y = Y0 + k * py
        mb.add(rail_mat, box((0, y, rail_top - rail_h / 2), (ncols * px + 2 * rail_over, rail_w, rail_h), bevel=1.5), 30)
    zb = z_top - depth
    openings = []
    for r in range(nrows):
        ya, yb = Y0 + r * py + gap / 2 + rail_w / 2, Y0 + (r + 1) * py - gap / 2 - rail_w / 2
        yw = yb - ya
        for c in range(ncols + 1):
            x = X0 + c * px
            mb.add("fabric_blue", quilt_sheet((x, ya, rod_z - hem_r * 0.7), (0, yw, 0), (0, 0, -(rod_z - hem_r * 0.7 - zb)),
                                              res, cell, amp * 0.6), 70)
            mb.add("fabric_hem", tube([(x, ya - 2, rod_z), (x, yb + 2, rod_z)], hem_r, n=12, caps=True), 60)
        for y, sgn in ((ya, 1), (yb, -1)):
            mb.add("fabric_blue", quilt_sheet((X0, y, rail_top), (ncols * px, 0, 0), (0, 0, -(rail_top - zb)),
                                              res, cell, amp * sgn), 70)
        for c in range(ncols):
            x = X0 + c * px
            mb.add("fabric_blue", quilt_sheet((x, ya, zb), (px, 0, 0), (0, yw, 0), res, cell, -amp * 0.5, edge=px / 3), 70)
            openings.append((x + px / 2, (ya + yb) / 2, z_top))
    for c in range(ncols + 1):
        x = X0 + c * px
        mb.add("aluminium", cylinder((x, Y0 - rod_over, rod_z), (x, -Y0 + rod_over, rod_z), rod_r, n=12), 50)
    return mb, openings


def pocket_box(name, outer=(1200, 1000, 1060), rows=2, cols=10, pocket_depth_mm=520,
               open_front=False, cols_along="x"):
    """Sleeve pack with hanging quilted pockets.  outer = (L along X, W along Y, H)."""
    L, W, H = outer
    mb = MB()
    hp = 150.0
    # --- black plastic 3-runner pallet base
    for y in (-W / 2 + 60, 0, W / 2 - 60):
        mb.add("pallet_black", box((0, y, 11), (L, 110, 22), bevel=4), 30)
    for x in (-L / 2 + 80, 0, L / 2 - 80):
        for y in (-W / 2 + 80, 0, W / 2 - 80):
            mb.add("pallet_black", box((x, y, 74), (160, 160, 106), bevel=8), 30)
    mb.add("pallet_black", box((0, 0, 137.5), (L, W, 25), bevel=5), 30)
    for x in np.linspace(-L / 2 + 160, L / 2 - 160, 7):  # deck underside ribs, read through fork openings
        mb.add("pallet_black", box((x, 0, 120), (12, W - 40, 10)), 30)
    lip = 14.0
    for s in (-1, 1):
        mb.add("pallet_black", box((0, s * (W / 2 - lip / 2), 167.5), (L, lip, 35), bevel=2), 30)
        mb.add("pallet_black", box((s * (L / 2 - lip / 2), 0, 167.5), (lip, W - 2 * lip, 35), bevel=2), 30)
    # --- corrugated PP sleeve
    t = 10.0
    SL, SW = L - 2 * lip, W - 2 * lip
    hw = H - hp
    zc = hp + hw / 2
    z_open = hp + 0.45 * hw
    for s in (-1, 1):
        y = s * (SW / 2 - t / 2)
        if open_front and s < 0:
            mb.add("pp_sleeve_grey", box((0, y, (hp + z_open) / 2), (SL, t, z_open - hp), bevel=1.5), 20)
            for sx in (-1, 1):
                mb.add("pp_sleeve_grey", box((sx * (SL / 2 - 60), y, (z_open + H) / 2), (120, t, H - z_open), bevel=1.5), 20)
            mb.add("pallet_black", box((0, y, z_open + 8), (SL - 240, t + 6, 16), bevel=2), 20)
        else:
            mb.add("pp_sleeve_grey", box((0, y, zc), (SL, t, hw), bevel=1.5), 20)
        mb.add("pp_sleeve_grey", box((s * (SL / 2 - t / 2), 0, zc), (t, SW - 2 * t, hw), bevel=1.5), 20)
    # top edge U-profile
    for s in (-1, 1):
        mb.add("pallet_black", box((0, s * (SW / 2 - t / 2), H - 11), (SL + 4, t + 8, 22), bevel=2), 30)
        mb.add("pallet_black", box((s * (SL / 2 - t / 2), 0, H - 11), (t + 8, SW, 22), bevel=2), 30)
    # vertical seams with rivet columns: overlap strip on each wall
    rz = np.arange(hp + 60, H - 50, 95.0)
    seams = [((-SL / 2 + 90, -SW / 2), (0, -1)), ((SL / 2 - 90, SW / 2), (0, 1)),
             ((-SL / 2, 0), (-1, 0)), ((SL / 2, 0), (1, 0))]
    for (sx, sy), (nx_, ny_) in seams:
        if open_front and ny_ < 0:
            continue
        nvec = np.array([nx_, ny_, 0.0])
        tang = np.array([-ny_, nx_, 0.0])
        base = np.array([sx, sy, 0.0]) + nvec * 1.5
        size = np.abs(tang) * 60 + np.abs(nvec) * 3 + np.array([0, 0, hw - 30])
        mb.add("pp_sleeve_grey", box(base + np.array([0, 0, zc]), size, bevel=1.0), 20)
        for z in rz:
            for off in (-15, 15):
                pcen = base + tang * off + nvec * 1.5 + np.array([0, 0, z])
                mb.add("rivet", cylinder(pcen, pcen + nvec * 2.2, 5.0, n=10), 40)
    # corner fold creases (slightly darker lines read as folds)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.add("pallet_black", box((sx * (SL / 2 - 1), sy * (SW / 2 - 1), zc), (4, 4, hw - 40)), 0)
    # hand holds on the short walls, label holder on the +Y long wall
    for s in (-1, 1):
        for y in (-SW / 4, SW / 4):
            mb.add("pp_hole", box((s * (SL / 2 + 0.6), y, H - 120), (1.5, 130, 38), bevel=0.5), 0)
    mb.add("label_white", box((SL / 4, SW / 2 + 1.0, H - 260), (210, 2, 148)), 0)
    mb.add("glass", box((SL / 4, SW / 2 + 2.5, H - 255), (226, 1, 164)), 0)
    # --- pocket insert
    Li, Wi = SL - 2 * t, SW - 2 * t
    ax, ay = (Li, Wi) if cols_along == "x" else (Wi, Li)
    px = (ax - 30) / cols
    py = (ay - 40) / rows
    z_top = H - 30
    ins, openings = pocket_insert(cols, rows, px, py, pocket_depth_mm, z_top, rod_over=12.0, rail_over=(ax - cols * px) / 2 - 2)
    # rail end brackets on the walls the rails run into
    for k in range(rows + 1):
        y = -rows * py / 2 + k * py
        for s in (-1, 1):
            x = s * (ax / 2 - 12)
            ins.add("aluminium", box((x, y, z_top - 8 - 5 - 45), (24, 40, 70), bevel=2), 30)
    if cols_along != "x":
        ins.transform(lambda V: V[:, [1, 0, 2]], flip=True)
        openings = [(y, x, z) for (x, y, z) in openings]
    mb.extend(ins)
    clear = (px - 16, py - 12 - 25)
    return mb, dict(openings=openings, depth=pocket_depth_mm, pocket_pitch=(px, py), pocket_clear=clear)


def caster(mb, x, y, brake, swivel_dir=-1.0):
    mb.add("steel_zinc", box((x, y, 122.5), (80, 70, 5), bevel=1), 20)
    mb.add("steel_zinc", cylinder((x, y, 104), (x, y, 120), 30, n=24), 40)
    ax_ = x + swivel_dir * 32
    mb.add("steel_zinc", box((x + swivel_dir * 10, y, 101), (72, 50, 6), bevel=1), 20)
    for s in (-1, 1):
        mb.add("steel_zinc", box_between((x + swivel_dir * 4, y + s * 22, 100), (ax_, y + s * 22, 50), 3.5, 30, up=(0, 0, 1)), 20)
    mb.add("rubber_black", cylinder((ax_, y - 16, 50), (ax_, y + 16, 50), 50, n=32), 35)
    mb.add("steel_zinc", cylinder((ax_, y - 18, 50), (ax_, y + 18, 50), 26, n=20), 35)
    mb.add("steel_zinc", cylinder((ax_, y - 27, 50), (ax_, y + 27, 50), 6, n=10), 35)
    if brake:
        mb.add("brake_red", box((ax_ + swivel_dir * 30, y, 103), (34, 44, 6), R=rot_y(swivel_dir * 0.25), bevel=1.5), 30)
        mb.add("brake_red", box((ax_ + swivel_dir * 8, y, 96), (30, 12, 6)), 30)


# Speaker tray: the pocket insert in a rigid frame. Tray frame: origin at the bottom centre (underside of
# the feet), rows along X (pitch 137), slots along Y (pitch 32).
TRAY_H = 20.0                      # pocket floor above the tray origin
TRAY_DEPTH = 130.0
TRAY_HX, TRAY_HY = 306.0, 178.0    # frame half size
TRAY_PITCH = TRAY_H + 196.0        # post top = origin of the tray stacked on top
TRAY_ROWS_X = [-205.5 + 137.0 * k for k in range(4)]
TRAY_SLOTS_Y = [-144.0 + 32.0 * j for j in range(10)]
CART_TRAY_ORIGIN = (-89.0, 0.0, 827.0)  # tray origin in pocket_cart_speaker coordinates


def shipping_label(mb, x, zc, w=150.0, h=100.0, seed=3):
    """White label facing +X with printed-looking text bars and a barcode."""
    mb.add("label_white", box((x + 0.4, 0, zc), (0.8, w, h)), 0)

    def ink(y, z, dy, dz):
        mb.add("paint_black", box((x + 0.9, y, zc + z), (0.3, dy, dz)), 0)

    rng = np.random.default_rng(seed)
    ink(-30, h / 2 - 12, 70, 9)
    ink(48, h / 2 - 12, 34, 9)
    for z in (h / 2 - 26, h / 2 - 35):
        yy = -w / 2 + 10
        while yy < w / 2 - 30:
            d = rng.uniform(8, 22)
            ink(yy + d / 2, z, d, 4.0)
            yy += d + 4
    ink(0, h / 2 - 43, w - 12, 0.9)
    yy = -w / 2 + 14
    while yy < w / 2 - 14:
        d = float(rng.choice([1.0, 2.0, 3.2]))
        ink(yy + d / 2, -16, d, 34)
        yy += d + float(rng.choice([1.2, 2.2]))
    ink(0, -h / 2 + 9, 80, 5)


def speaker_tray(covers=None):
    """Returns MB (with static colliders) and pocket meta, both in tray coordinates."""
    mb = MB()
    h = TRAY_H
    zt = h + TRAY_DEPTH
    ins, openings = pocket_insert(10, 4, 32.0, 137.0, TRAY_DEPTH, zt, gap=6.0, hem_r=4.0, rod_r=3.0,
                                  rail=(10.0, 8.0), rod_over=10.0, rail_over=14.0, cell=38.0, res=9.5, amp=2.0,
                                  rail_mat="pp_black")
    ins.transform(lambda V: V[:, [1, 0, 2]], flip=True)
    openings = [(y, x, z) for (x, y, z) in openings]
    mb.extend(ins)
    mb.add("pallet_black", box((0, 0, 12), (2 * TRAY_HX, 2 * TRAY_HY, 12), bevel=2), 30)
    mb.solid((-TRAY_HX, -TRAY_HY, 0), (TRAY_HX, TRAY_HY, h))
    for sy in (-1, 1):
        mb.add("pp_black", box((0, sy * (TRAY_HY - 4), (16 + zt) / 2), (2 * TRAY_HX - 40, 8, zt - 16), bevel=1.5), 30)
        for x in np.linspace(-220, 220, 5):
            mb.add("pallet_black", box((x, sy * (TRAY_HY - 0.6), (16 + zt - 14) / 2), (9, 1.2, zt - 30)), 0)
        mb.add("aluminium", box((0, sy * (TRAY_HY - 4), zt - 3), (2 * TRAY_HX - 44, 8, 8), bevel=1), 20)
        mb.solid((-TRAY_HX, sy * TRAY_HY - (8 if sy > 0 else 0), h), (TRAY_HX, sy * TRAY_HY + (0 if sy > 0 else 8), zt))
    for sx in (-1, 1):
        mb.add("pp_black", box((sx * (TRAY_HX - 10), 0, (16 + zt) / 2), (20, 2 * TRAY_HY - 40, zt - 16), bevel=2), 30)
        mb.add("aluminium", box((sx * (TRAY_HX - 10), 0, zt - 3), (22, 2 * TRAY_HY - 44, 8), bevel=1), 20)
        mb.add("pp_hole", box((sx * (TRAY_HX + 0.3), 0, 131), (0.8, 112, 20), bevel=0.3), 0)  # hand hold
        for dz, dy, sz in ((143, 0, (3, 124, 4)), (119, 0, (3, 124, 4)), (131, 60, (3, 4, 28)), (131, -60, (3, 4, 28))):
            mb.add("pallet_black", box((sx * (TRAY_HX + 0.5), dy, dz), sz, bevel=1), 20)
        mb.solid((sx * TRAY_HX - (20 if sx > 0 else 0), -TRAY_HY, h), (sx * TRAY_HX + (0 if sx > 0 else 20), TRAY_HY, zt))
        for sy in (-1, 1):
            cx, cy = sx * (TRAY_HX - 10), sy * (TRAY_HY - 10)
            mb.add("pp_black", box((cx, cy, (16 + TRAY_PITCH - 6) / 2), (20, 20, TRAY_PITCH - 6 - 16), bevel=3), 30)
            mb.add("aluminium", box((cx, cy, TRAY_PITCH - 3), (20, 20, 6), bevel=1.5), 20)
            mb.add("rubber_black", box((cx, cy, 3.5), (18, 18, 7), bevel=1), 20)
            for z in (30, zt - 18):
                mb.add("rivet", cylinder((sx * TRAY_HX - sx * 1, cy, z), (sx * TRAY_HX + sx * 1.2, cy, z), 4, n=8), 40)
            mb.solid((cx - 10, cy - 10, zt), (cx + 10, cy + 10, TRAY_PITCH))
    # label holder on the +X end
    for y, z, sz in ((0, 13, (3, 164, 4)), (-81, 64, (3, 4, 106)), (81, 64, (3, 4, 106))):
        mb.add("aluminium", box((TRAY_HX + 1.5, y, z), sz, bevel=0.8), 20)
    if covers:
        shipping_label(mb, TRAY_HX + 0.2, 65.0)
        part = speaker_cover(covers, lod=True)
        # part +X (long side) -> tray +Z, part +Y (120 side) -> tray +X, thickness -> tray +Y
        R = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)
        lo, hi = part.collider  # full-detail part bounds
        for x in TRAY_ROWS_X:
            for y in TRAY_SLOTS_Y:
                one = MB()
                one.extend(part)
                one.transform(lambda V: V @ R.T + np.array([x, y - (lo[2] + hi[2]) / 2, h - lo[0]]))
                mb.extend(one)
    return mb, dict(openings=openings, depth=TRAY_DEPTH, pocket_pitch=(32.0, 137.0), pocket_clear=(24.0, 121.0))


def roll_cart(footprint=(800, 600), deck_z=CART_TRAY_ORIGIN[2]):
    """Steel-tube roll cart with a flat deck that carries one speaker tray; push handle at +X."""
    LX, WY = footprint
    tb = 25.0
    mb = MB()
    zf = 130.0
    cx, cy_, _ = CART_TRAY_ORIGIN
    for sx in (-1, 1):
        for sy in (-1, 1):
            caster(mb, sx * (LX / 2 - 50), sy * (WY / 2 - 45), brake=sx > 0, swivel_dir=-sx)
            x, y = sx * (LX / 2 - tb / 2), sy * (WY / 2 - tb / 2)
            mb.add("steel_powder_grey", box((x, y, (zf + deck_z) / 2), (tb, tb, deck_z - zf), bevel=1.5), 20)
            mb.add("rubber_black", cylinder((x, y, deck_z - 60), (x, y, deck_z + 4), 20, n=20), 40)
    for z in (zf + tb / 2, deck_z - 2 - tb / 2, 480.0):
        for s in (-1, 1):
            mb.add("steel_powder_grey", box((0, s * (WY / 2 - tb / 2), z), (LX - 2 * tb, tb, tb), bevel=1.5), 20)
            mb.add("steel_powder_grey", box((s * (LX / 2 - tb / 2), 0, z), (tb, WY - 2 * tb, tb), bevel=1.5), 20)
    mb.add("steel_powder_grey", box((0, 0, zf + tb + 1), (LX - 2 * tb, WY - 2 * tb, 2)), 20)
    for x in np.linspace(-LX / 2 + 150, LX / 2 - 150, 3):  # lower shelf stiffeners
        mb.add("steel_powder_grey", box((x, 0, zf + tb / 2), (20, WY - 2 * tb, 20)), 20)
    mb.add("steel_powder_grey", box((0, 0, deck_z - 1), (LX - 2 * tb, WY - 2 * tb, 2)), 20)
    # corner locators around the tray
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * (TRAY_HX + 8), cy_ + sy * (TRAY_HY + 8)
            mb.add("paint_yellow", box((x - sx * 22, y, deck_z + 10), (52, 8, 20), bevel=2), 20)
            mb.add("paint_yellow", box((x, y - sy * 22, deck_z + 10), (8, 52, 20), bevel=2), 20)
    hz = 1042.0
    for sy in (-1, 1):
        y = sy * (WY / 2 - tb / 2)
        P = [(LX / 2 - tb / 2, y, deck_z - 150), (LX / 2 - tb / 2, y, deck_z + 90), (LX / 2 + 40, y, hz - 2)]
        mb.add("steel_powder_grey", tube(P, 12.5, n=16), 50)
    hx = LX / 2 + 42
    mb.add("steel_powder_grey", cylinder((hx, -WY / 2 + 2, hz), (hx, WY / 2 - 2, hz), 15, n=20), 40)
    for sy in (-1, 1):
        mb.add("rubber_black", cylinder((hx, sy * (WY / 2 - 160), hz), (hx, sy * (WY / 2 - 30), hz), 18, n=20), 40)
    return mb


def pocket_cart():
    """Roll cart with one empty tray on it.  Pocket openings are where they were before the split."""
    mb = roll_cart()
    tray, meta = speaker_tray()
    tray.translate(CART_TRAY_ORIGIN)
    mb.extend(tray)
    meta["openings"] = [tuple(np.add(p, CART_TRAY_ORIGIN)) for p in meta["openings"]]
    meta["pocket_pitch"] = (32.0, 137.0)
    return mb, meta


# --------------------------------------------------------------------------- moulding machine


def moulding_machine(short=False):
    """~6.5 x 1.8 x 2.3 m.  +X clamp end, -X injection end, -Y operator side.

    short=True: the same machine built in this frame with the clamp end at +2150 and the injection
    end at -2400, no part-drop chute, a stack light and a roof that leaves the fixed platen
    uncovered; moulding_machine_spk_rh() mirrors it in X."""
    mb = MB()
    L, BW = 6500.0, 1300.0
    cx, cs = 0.0, 0.0  # bed centre, clamp-end shift toward the fixed platen
    if short:
        L, cx, cs = 4550.0, -125.0, 1100.0
    zb = 900.0
    zc = 1500.0
    mb.add("paint_darkgrey", box((cx, 0, 60), (L - 60, BW - 60, 120), bevel=4), 20)
    mb.add("paint_offwhite", box((cx, 0, 510), (L, BW, 780), bevel=8), 20)
    mb.add("paint_darkgrey", box((cx, 0, zb + 5), (L, BW + 10, 10), bevel=2), 20)
    for s in (-1, 1):
        mb.add("paint_yellow", box((cx, s * (BW / 2 + 1), zb - 14), (L - 20, 2, 18)), 0)
        for x in ((-1750, -800, 300, 1400) if short else (-2050, -800, 300, 1500, 2600)):
            mb.add("paint_darkgrey", box((x, s * (BW / 2 + 0.8), 510), (6, 2, 740)), 0)
        for z in np.arange(260, 640, 28):  # louvres on the injection end
            mb.add("paint_darkgrey", box((-1800 if short else -2700, s * (BW / 2 + 1), z), (600, 3, 10), bevel=1), 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.add("paint_darkgrey", cylinder((cx + sx * (L / 2 - 200), sy * (BW / 2 - 120), 0),
                                              (cx + sx * (L / 2 - 200), sy * (BW / 2 - 120), 40), 70, n=20), 40)
    # --- clamp unit. short: the moving platen, the mould's B half (core) and the parting face go to mb.moving, a
    # separate mesh the press service slides along the machine axis to open the mould
    mv = MB() if short else mb
    if short:
        mb.moving = mv
    mb.add("paint_darkgrey", box((125, 0, zc), (250, 1150, 1150), bevel=20), 25)
    mv.add("paint_darkgrey", box((985, 0, zc), (250, 1150, 1150), bevel=20), 25)
    mb.add("paint_darkgrey", box((2700 - cs, 0, zc), (200, 1050, 1050), bevel=20), 25)
    mv.add("paint_darkgrey", box((985, 0, zb + 25), (300, 1000, 40)), 20)
    if not short:  # short: the mould is its own pair of props (mould_half), so a crane can change it
        mb.add("steel_machined", box((395, 0, zc), (290, 760, 800), bevel=6), 20)
        mv.add("steel_machined", box((710, 0, zc), (290, 760, 800), bevel=6), 20)
        mv.add("paint_black", box((567, 0, zc), (6, 700, 740)), 0)
    for sy in (-1, 1):
        for sz in (-1, 1):
            y, z = sy * 440, zc + sz * 440
            mb.add("chrome", cylinder((-40, y, z), (2880 - cs, y, z), 55, n=24), 40)
            mb.add("paint_darkgrey", cylinder((-110, y, z), (0, y, z), 88, n=6), 10)
            mb.add("paint_darkgrey", cylinder((2800 - cs, y, z), (2900 - cs, y, z), 88, n=6), 10)
            mv.add("steel_machined", cylinder((850, y, z), (1120, y, z), 80, n=24), 40)
    mb.add("paint_darkgrey", cylinder((2800 - cs, 0, zc), (3200 - cs, 0, zc), 270, n=32), 40)
    mb.add("chrome", cylinder((1110, 0, zc), (2600 - cs, 0, zc), 150, n=32), 40)
    mb.add("paint_darkgrey", box((3150 - cs, 0, 1150), (160, 700, 500), bevel=10), 20)
    # --- guards around the clamp: sliding doors with windows
    gx0, gx1, gxm = -60.0, 2960.0 - cs, 1300.0
    gy = 720.0
    gz0, gz1 = zb + 10, 2130.0
    for s in (-1, 1):
        y = s * gy
        for x in (gx0, gxm, gx1):
            mb.add("paint_darkgrey", box((x, y, (gz0 + gz1) / 2), (60, 60, gz1 - gz0), bevel=3), 20)
        mb.add("paint_darkgrey", box(((gx0 + gx1) / 2, y, gz1 + 25), (gx1 - gx0 + 60, 80, 50), bevel=4), 20)
        mb.add("paint_darkgrey", box(((gx0 + gx1) / 2, y, gz0 + 15), (gx1 - gx0, 50, 30)), 20)
        # sliding door (x gx0..gxm) sits outboard of the fixed panel plane
        for (xa, xb, yo, door) in ((gx0 + 30, gxm + 60, s * 30, True), (gxm + 30, gx1 - 30, 0.0, False)):
            yy = y + yo
            fw = 70.0
            zlo = gz0 + 40 if short or not (s > 0 and door) else 1080.0
            win_lo = 1180.0 if door else 1250.0
            mb.add("paint_offwhite", box(((xa + xb) / 2, yy, (zlo + win_lo) / 2), (xb - xa, 30, win_lo - zlo), bevel=3), 20)
            mb.add("paint_offwhite", box(((xa + xb) / 2, yy, gz1 - fw / 2), (xb - xa, 30, fw), bevel=3), 20)
            mb.add("paint_offwhite", box((xa + fw / 2, yy, (win_lo + gz1) / 2), (fw, 30, gz1 - win_lo), bevel=3), 20)
            mb.add("paint_offwhite", box((xb - fw / 2, yy, (win_lo + gz1) / 2), (fw, 30, gz1 - win_lo), bevel=3), 20)
            mb.add("glass", box(((xa + xb) / 2, yy, (win_lo + gz1 - fw) / 2), (xb - xa - 2 * fw + 10, 8, gz1 - fw - win_lo + 10)), 0)
            if door:
                hxp = xb - 140
                mb.add("paint_yellow", box((hxp, yy + s * 45, 1500), (40, 25, 520), bevel=8), 30)
                for z in (1260, 1740):
                    mb.add("paint_yellow", box((hxp, yy + s * 27, z), (30, 30, 30), bevel=4), 30)
                tri = np.array([[-70, 0], [70, 0], [0, 121]])
                mb.add("paint_yellow", extrude_convex(tri, 0, 2, R=np.array([[1, 0, 0], [0, 0, s], [0, 1, 0]]),
                                                      t=(xa + 260, yy + s * 16, 1240)), 0)
        if s > 0 and not short:  # non-operator side: fixed kick panels either side of the chute opening
            mb.add("paint_offwhite", box(((gx0 + 30 + 250) / 2, y + s * 30, (gz0 + 1080) / 2), (250 - gx0 - 30, 30, 1080 - gz0), bevel=3), 20)
            mb.add("paint_offwhite", box(((1000 + gxm + 60) / 2, y + s * 30, (gz0 + 1080) / 2), (gxm + 60 - 1000, 30, 1080 - gz0), bevel=3), 20)
    rx0, rx1 = (1180.0 if short else gx0 - 30), gx1 + 30  # short: fixed platen top and the mould area open for the part take-out
    mb.add("paint_offwhite", box(((rx0 + rx1) / 2, 0, gz1 + 56), (rx1 - rx0, 2 * gy + 60, 12), bevel=3), 20)
    mb.add("paint_offwhite", box((gx1, 0, (gz0 + gz1) / 2), (30, 2 * gy - 60, gz1 - gz0), bevel=3), 20)
    mb.add("paint_offwhite", box((gx0, 0, gz1 - (261 if short else 200)), (30, 2 * gy - 60, 400), bevel=3), 20)
    # --- injection unit
    for s in (-1, 1):
        mb.add("paint_darkgrey", box((-1240 if short else -1600, s * 300, zb + 35), (2280 if short else 3000, 80, 50), bevel=4), 20)
        mb.add("chrome", cylinder((-1420 if short else -2100, s * 330, 1300), (0, s * 330, 1300), 30, n=16), 40)
    hsg_x, hsg_l = (-1870.0, 1000.0) if short else (-2650.0, 1100.0)  # injection housing
    inj = 780.0 if short else 0.0  # injection drive-motor shift
    mb.add("paint_offwhite", box((hsg_x, 0, 1300), (hsg_l, 900, 780), bevel=25), 20)
    mb.add("paint_darkgrey", box((hsg_x, 0, 1700), (hsg_l - 200, 700, 30), bevel=5), 20)
    mb.add("paint_darkgrey", cylinder((-3000 + inj, 0, 1880), (-2350 + inj, 0, 1880), 150, n=28), 40)
    mb.add("paint_darkgrey", box((-1400 if short else -2100, 0, 1300), (40, 800, 700), bevel=5), 20)
    mb.add("paint_darkgrey", box((-1260 if short else -1950, 0, zb + 300), (300, 500, 600), bevel=10), 20)
    mb.add("steel_machined", cylinder((-1380 if short else -2080, 0, zc), (-150, 0, zc), 65, n=28), 40)
    for x in (np.linspace(-1150, -420, 4) if short else np.linspace(-1850, -420, 6)):
        mb.add("heater_band", cylinder((x - 70, 0, zc), (x + 70, 0, zc), 92, n=28), 40)
        mb.add("paint_darkgrey", box((x, 0, zc + 100), (40, 30, 30)), 20)
    mb.add("steel_machined", cylinder((-150, 0, zc), (0, 0, zc), 65, r1=28, n=24), 40)
    # hopper + dryer
    hx = -1250.0 if short else -1950.0
    mb.add("paint_darkgrey", box((hx, 0, zc + 140), (240, 240, 140), bevel=6), 20)
    mb.add("aluminium", cylinder((hx, 0, zc + 210), (hx, 0, 1960), 110, r1=300, n=32), 40)
    mb.add("aluminium", cylinder((hx, 0, 1960), (hx, 0, 2200), 300, n=32), 40)
    mb.add("paint_darkgrey", cylinder((hx, 0, 2200), (hx, 0, 2215), 312, n=32), 40)
    mb.add("aluminium", cylinder((hx, 0, 2215), (hx, 0, 2300), 300, r1=110, n=32), 40)
    mb.add("glass", box((hx, -301, 2080), (60, 4, 180)), 0)
    mb.add("paint_darkgrey", cylinder((hx, 0, 1950), (hx, 0, 1965), 312, n=32), 40)
    mb.add("paint_yellow", cylinder((hx, 0, 2120), (hx, 0, 2140), 302, n=32), 40)
    # --- operator control panel on -Y near the fixed platen
    mb.add("paint_darkgrey", box((-420, -BW / 2 - 40, 1150), (110, 120, 500), bevel=6), 20)
    mb.add("paint_darkgrey", box((-420, -770, 1420), (110, 260, 80), bevel=6), 20)
    mb.add("paint_offwhite", box((-420, -800, 1700), (680, 110, 520), bevel=15), 20)
    mb.add("paint_black", box((-480, -856, 1730), (470, 4, 330), bevel=1), 0)
    mb.add("hmi_screen", box((-480, -859, 1730), (430, 2, 290)), 0)
    for i, (mat, z) in enumerate((("button_green", 1830), ("button_white", 1750), ("button_red", 1670))):
        mb.add(mat, cylinder((-170, -855, z), (-170, -870, z), 18, n=16), 40)
    mb.add("paint_yellow", cylinder((-170, -855, 1540), (-170, -860, 1540), 48, n=24), 40)
    mb.add("button_red", cylinder((-170, -860, 1540), (-170, -890, 1540), 32, n=24), 40)
    mb.add("paint_darkgrey", box((-420, -800, 1430), (600, 260, 30), bevel=5), 20)
    if short:
        stack_light(mb, 450.0, -640.0, gz1 + 62)
        return mb, None
    # --- part drop chute out of the non-operator side at the clamp end
    mb.add("paint_black", box((625, BW / 2 + 1, 830), (700, 4, 140)), 0)
    a = math.atan2(1040 - 880, 900 - 380)
    R = rot_x(-a)
    cen = np.array([625, (380 + 900) / 2, (1040 + 880) / 2 + 0.0])
    Lc = math.hypot(900 - 380, 1040 - 880)
    mb.add("steel_zinc", box(cen, (700, Lc, 4), R=R), 10)
    for sx in (-1, 1):
        mb.add("steel_zinc", box(cen + R @ np.array([sx * 350, 0, 45]), (4, Lc, 90), R=R), 10)
    mb.add("steel_zinc", box((625, 450, 1080), (700, 140, 4), R=rot_x(-0.6)), 10)
    meta = dict(chute_outlet=(625.0, 900.0, 880.0), mould_centre=(552.0, 0.0, zc))
    return mb, meta


def stack_light(mb, x, y, z0):
    """3-tier stack light (green dim-lit at the bottom, amber, red), 108 mm tall on a surface at z0."""
    mb.add("paint_darkgrey", cylinder((x, y, z0), (x, y, z0 + 8), 34, n=20), 40)
    for i, mat in enumerate(("lamp_green_dim", "lamp_amber", "lamp_red")):
        z = z0 + 8 + 31 * i
        mb.add(mat, cylinder((x, y, z), (x, y, z + 29), 30, n=20), 40)
        mb.add("paint_darkgrey", cylinder((x, y, z + 29), (x, y, z + 31), 32, n=20), 40)
    mb.add("paint_darkgrey", cylinder((x, y, z0 + 101), (x, y, z0 + 108), 24, n=20), 40)


def moulding_machine_spk_rh():
    """moulding_machine(short=True) mirrored in X: clamp toward -X, injection toward +X, operator on -Y."""
    mb, _ = moulding_machine(short=True)
    mirror_x(mb)
    mirror_x(mb.moving)
    mb.solid((-2150, -655, 0), (2400, 655, 910))          # bed
    # clamp unit and moving platen; the mould area (x -1050..-320) is open from above for the top-entry part take-out,
    # closed only by the operator- and rear-side safety gates
    mb.solid((-2100, -765, 910), (-1050, 765, 2192))      # clamp unit + moving platen
    mb.solid((-1050, -765, 910), (-320, -705, 2192))      # operator-side safety gate
    mb.solid((-1050, 705, 910), (-320, 765, 2192))        # rear safety gate
    mb.solid((-1050, -705, 910), (-320, 705, 1000))       # tie-bar floor of the mould space
    mb.solid((-320, -765, 910), (90, 765, 2075))          # fixed platen (take-out mounting pad on top)
    mb.solid((90, -450, 910), (2400, 450, 2300))          # injection unit and hopper
    return mb, dict(mould_centre=(-552.0, 0.0, 1500.0))


# --------------------------------------------------------------------------- moulds (crane-changeable)


def mould_half(side, tag="paint_blue"):
    """One half of the 8-cavity speaker-cover mould (about 2.2 t closed), origin at the parting-plane centre.
    side "a": the cavity half on the fixed platen (+X); "b": the core half on the moving platen (-X). 760 wide (Y)
    x 800 high, with lifting eye bolts on top, cooling-water fittings and a nameplate on the operator side (-Y),
    and a colour tag that tells the two speaker moulds apart."""
    mb = MB()
    s = 1.0 if side == "a" else -1.0
    t = 302.0
    mb.add("steel_machined", box((s * t / 2, 0, 0), (t, 760, 800), bevel=6), 20)
    mb.add("paint_darkgrey", box((s * (t - 25), 0, 0), (50, 760, 840), bevel=4), 20)  # clamp plate (tie-bar gap 770)
    mb.add("steel_zinc", box((s * 4, 0, 0), (8, 740, 780)), 0)  # parting face
    for y in (-230.0, 230.0):  # lifting eye bolts
        mb.add("steel_zinc", cylinder((s * 150, y, 400), (s * 150, y, 440), 18, n=12), 30)
        mb.add("steel_zinc", tube(np.array([[s * 150 + 32 * np.cos(a), y, 470 + 32 * np.sin(a)]
                                            for a in np.linspace(0, 2 * np.pi, 18, endpoint=False)]), 8, n=8, closed=True), 40)
    for k, x in enumerate((60.0, 110.0, 190.0, 240.0)):  # cooling-water nipples on top (in blue / out red): the
        mat = "paint_blue" if k % 2 == 0 else "paint_red"  # mould lifts out between the tie bars with nothing proud
        mb.add(mat, cylinder((s * x, -300, 400), (s * x, -300, 440), 12, n=12), 30)
        mb.add("steel_zinc", cylinder((s * x, -300, 400), (s * x, -300, 415), 18, n=6), 10)
    if side == "a":
        mb.add("aluminium", box((150, -381, 300), (160, 2, 70)), 0)  # nameplate
        mb.add("paint_black", box((150, -382, 300), (120, 1, 12)), 0)
    mb.add(tag, box((s * 150, -381, -330), (200, 3, 40)), 0)  # colour tag
    return mb


def mould_strap():
    """Yellow strap plates bolted across both halves before a mould change, so the mould lifts as one block."""
    mb = MB()
    for y in (-300.0, 300.0):
        mb.add("paint_yellow", box((0, y, 412), (560, 60, 24), bevel=3), 20)
        for x in (-220.0, 220.0):
            mb.add("steel_zinc", cylinder((x, y, 424), (x, y, 434), 14, n=6), 10)
    return mb


def mould_rack():
    """Mould staging stand the crane sets moulds on (2 bays, open from above, platform top z 0.235) with a tall
    3-level storage rack of stored moulds beside it toward -X; origin floor centre of the stand."""
    mb = MB()
    L, D = 2600.0, 1300.0
    for x in (-D / 2, D / 2):  # stand: two deep beams on feet, deck plate, corner guard posts, bay divider
        mb.add("paint_orange", box((x, 0, 120), (100, L, 160), bevel=3), 20)
    mb.add("steel_zinc", box((0, 0, 225), (D, L, 20)), 0)
    mb.solid((-D / 2 - 50, -L / 2, 0), (D / 2 + 50, L / 2, 235))
    for x in (-D / 2, D / 2):
        for y in (-L / 2, 0.0, L / 2):
            h = 1100.0 if y else 500.0
            mb.add("paint_yellow", box((x, y, 235 + h / 2), (80, 80, h), bevel=3), 20)
            mb.solid((x - 40, y - 40, 235), (x + 40, y + 40, 235 + h))
    mb.add("paint_yellow", box((0, -L / 2 - 50, 900), (D, 6, 260)), 0)  # bay load sign
    # storage rack beside the stand
    rx, H = -D - 150.0, 2300.0
    for x in (rx - D / 2, rx + D / 2):
        for y in (-L / 2, 0.0, L / 2):
            mb.add("paint_blue", box((x, y, H / 2), (100, 100, H), bevel=3), 20)
            mb.solid((x - 50, y - 50, 0), (x + 50, y + 50, H))
    for z in (150.0, 950.0, 1750.0):
        for x in (rx - D / 2, rx + D / 2):
            mb.add("paint_orange", box((x, 0, z), (80, L + 100, 140), bevel=3), 20)
        mb.add("steel_zinc", box((rx, 0, z + 75), (D, L, 10)), 0)
        mb.solid((rx - D / 2, -L / 2, z - 70), (rx + D / 2, L / 2, z + 80))
        for y in (-L / 4, L / 4):
            hh = 600.0 if z < 1700 else 520.0
            mb.add("steel_machined", box((rx, y, z + 80 + hh / 2), (600, 760, hh), bevel=6), 20)
            mb.add("paint_darkgrey", box((rx, y, z + 80 + hh / 2), (640, 780, 40)), 0)
    return mb


# --------------------------------------------------------------------------- lights


def highbay_round():
    mb = MB()
    th = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    ring = np.c_[25 * np.cos(th), np.zeros(24), -25 + 25 * np.sin(th)]
    mb.add("steel_zinc", tube(ring, 4, n=10, closed=True), 50)
    mb.add("steel_zinc", cylinder((0, 0, -48), (0, 0, -110), 14, n=16), 40)
    mb.add("heatsink", cylinder((0, 0, -110), (0, 0, -150), 75, n=32), 40)
    mb.add("heatsink", cylinder((0, 0, -150), (0, 0, -232), 112, n=40), 40)
    for k in range(40):
        a = 2 * np.pi * k / 40
        c = np.array([math.cos(a), math.sin(a)]) * 156
        mb.add("heatsink", box((c[0], c[1], -196), (90, 3.0, 64), R=rot_z(a)), 10)
    mb.add("aluminium", cylinder((0, 0, -228), (0, 0, -244), 200, n=48), 40)
    mb.add("led_emit", cylinder((0, 0, -244), (0, 0, -250), 186, n=48), 40)
    return mb


def linear_led(length=1200.0):
    mb = MB()
    mb.add("paint_white", box((0, 0, -27.5), (length, 80, 55), bevel=6), 25)
    mb.add("led_emit", box((0, 0, -56), (length - 30, 64, 3)), 10)
    for s in (-1, 1):
        mb.add("paint_darkgrey", box((s * (length / 2 - 4), 0, -28), (10, 82, 57), bevel=2), 20)
        mb.add("steel_zinc", box((s * (length / 2 - 200), 0, 6), (40, 30, 12), bevel=2), 20)
        mb.add("steel_zinc", cylinder((s * (length / 2 - 200), 0, 12), (s * (length / 2 - 200), 0, 15), 6, n=10), 40)
    return mb


# --------------------------------------------------------------------------- floor kit


def aisle_tape(length=5000.0, width=50.0, mat="tape_yellow"):
    mb = MB()
    mb.add(mat, box((length / 2, 0, 0.5), (length, width, 1.0), bevel=0.3), 10)
    return mb


def _clip_x(poly, x0, x1):
    def clip(P, x, keep_greater):
        out = []
        for i in range(len(P)):
            a, b = P[i - 1], P[i]
            ina = (a[0] >= x) if keep_greater else (a[0] <= x)
            inb = (b[0] >= x) if keep_greater else (b[0] <= x)
            if inb:
                if not ina:
                    t = (x - a[0]) / (b[0] - a[0])
                    out.append(a + t * (b - a))
                out.append(b)
            elif ina:
                t = (x - a[0]) / (b[0] - a[0])
                out.append(a + t * (b - a))
        return np.array(out)
    P = clip(np.asarray(poly, float), x0, True)
    if len(P) < 3:
        return P
    return clip(P, x1, False)


def hazard_tape(length=2000.0, width=50.0, stripe=50.0):
    mb = MB()
    mb.add("tape_black", box((length / 2, 0, 0.4), (length, width, 0.8), bevel=0.2), 10)
    h = width / 2
    s = -width
    while s < length:
        poly = [(s, -h), (s + stripe, -h), (s + stripe + width, h), (s + width, h)]
        P = _clip_x(poly, 0, length)
        if len(P) >= 3:
            mb.add("tape_yellow", extrude_convex(P, 0.8, 1.0), 0)
        s += 2 * stripe
    return mb


def fence_panel(width=1000.0, height=1800.0, mesh=50.0, cut=False):
    """width = mesh width.  cut=True (cut-to-length): base plates no wider than the posts, so the
    overall x extent is width + 120, and one thin collider."""
    mb = MB()
    z0 = 150.0
    for s in (-1, 1):
        x = s * (width / 2 + 30)
        mb.add("paint_yellow", box((x, 0, 1000), (60, 60, 2000), bevel=3), 20)
        mb.add("paint_yellow", box((x, 0, 4), (60 if cut else 150, 150, 8), bevel=1), 20)
        mb.add("paint_black", cylinder((x, 0, 2000), (x, 0, 2006), 28, n=4), 0)
        for z in (z0 + 120, z0 + height - 120):
            mb.add("mesh_dark", box((s * (width / 2 + 5), 0, z), (14, 30, 50)), 10)
        for dx in ((0,) if cut else (-50, 50)):
            for dy in ((-55, 55) if cut else (-50, 50)):
                mb.add("steel_zinc", cylinder((x + dx, dy, 8), (x + dx, dy, 14), 8, n=6), 0)
    fw = 20.0
    mb.add("mesh_dark", box((0, 0, z0 + fw / 2), (width, 30, fw), bevel=1), 20)
    mb.add("mesh_dark", box((0, 0, z0 + height - fw / 2), (width, 30, fw), bevel=1), 20)
    for s in (-1, 1):
        mb.add("mesh_dark", box((s * (width / 2 - fw / 2), 0, z0 + height / 2), (fw, 30, height), bevel=1), 20)
    for x in np.arange(-width / 2 + fw + mesh / 2, width / 2 - fw, mesh):
        mb.add("mesh_dark", box((x, 2, z0 + height / 2), (3, 3, height - 2 * fw)), 0)
    for z in np.arange(z0 + fw + mesh / 2, z0 + height - fw, mesh):
        mb.add("mesh_dark", box((0, -2, z), (width - 2 * fw, 3, 3)), 0)
    if cut:
        mb.solid((-width / 2 - 60, -30, 0), (width / 2 + 60, 30, 2006))
    return mb


def mannequin():
    mb = MB()
    for s in (-1, 1):
        mb.add("paint_black", box((30, s * 100, 40), (280, 115, 80), bevel=30), 30)
        mb.add("cloth_navy", capsule((0, s * 100, 140), (0, s * 96, 860), 66), 45)
    mb.add("cloth_navy", capsule((0, -105, 900), (0, 105, 900), 96), 45)
    mb.add("hivis", box((0, 0, 1185), (250, 400, 560), bevel=95), 45)
    hx, hy, b = 128.0, 203.0, 96.0
    band = [(-hx, -hy + b), (-hx + b, -hy), (hx - b, -hy), (hx, -hy + b), (hx, hy - b), (hx - b, hy), (-hx + b, hy), (-hx, hy - b)]
    for z in (1080, 1180):
        mb.add("reflective", extrude_convex(band, z - 20, z + 20), 10)
    mb.add("hivis", capsule((0, -190, 1420), (0, 190, 1420), 72), 45)
    for s in (-1, 1):
        mb.add("cloth_navy", capsule((0, s * 235, 1410), (20, s * 255, 1090), 52), 45)
        mb.add("cloth_navy", capsule((20, s * 255, 1090), (75, s * 245, 830), 45), 45)
        mb.add("glove_grey", sphere((80, s * 245, 790), 48, n=12, scale=(1, 0.8, 1.2)), 45)
    mb.add("skin", cylinder((0, 0, 1460), (0, 0, 1530), 52, n=20), 45)
    mb.add("skin", sphere((5, 0, 1585), 100, n=18, scale=(1.05, 0.9, 1.15)), 45)
    mb.add("hardhat_white", sphere((5, 0, 1640), 118, n=18, scale=(1.1, 0.95, 0.9), upper_only=True), 45)
    mb.add("hardhat_white", cylinder((5, 0, 1636), (5, 0, 1646), 135, n=32), 40)
    return mb


# --------------------------------------------------------------------------- belt conveyor

BELT_TOP, BELT_HW = 769.0, 350.0


def belt_conveyor(length=4900.0):
    """Electric flat-belt conveyor, pick end at x=0, running +X."""
    L = float(length)
    mb = MB()
    r, th = 44.0, 4.0
    zc = BELT_TOP - r
    # belt: carry and return runs, wraps over both end drums
    for z in (BELT_TOP - th / 2, zc - r + th / 2):
        mb.add("belt_rubber", box((L / 2, 0, z), (L - 2 * r, 2 * BELT_HW, th)), 10)
    for x, a0, a1 in ((r, math.pi / 2, 3 * math.pi / 2), (L - r, -math.pi / 2, math.pi / 2)):
        t = np.linspace(a0, a1, 17)
        prof = [np.array([x + rr * math.cos(a), zc + rr * math.sin(a)]) for a, rr in zip(t, [r] * 17)]
        inner = [np.array([x + (r - th) * math.cos(a), zc + (r - th) * math.sin(a)]) for a in t]
        for i in range(16):
            quad = [prof[i], prof[i + 1], inner[i + 1], inner[i]]
            mb.add("belt_rubber", extrude_convex(quad, -BELT_HW, BELT_HW,
                                                 R=np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)), 25)
        mb.add("steel_machined", cylinder((x, -353, zc), (x, 353, zc), r - th - 0.5, n=32), 40)
        for s in (-1, 1):
            mb.add("steel_zinc", cylinder((x, s * 353, zc), (x, s * 408, zc), 12, n=14), 40)
            mb.add("paint_darkgrey", box((x, s * 407, zc), (70, 6, 70), bevel=2), 20)
            for dx in (-22, 22):
                for dz in (-22, 22):
                    mb.add("steel_zinc", cylinder((x + dx, s * 409, zc + dz), (x + dx, s * 410, zc + dz), 6, n=6), 0)
    mb.add("steel_zinc", box((L / 2, 0, 758), (L - 190, 700, 10)), 10)  # slider bed
    # extrusion side frames with T-slots
    for s in (-1, 1):
        mb.add("aluminium", box((L / 2, s * 380, 705), (L - 100, 44, 120), bevel=3), 20)
        for z in (675, 705, 735):
            mb.add("paint_black", box((L / 2, s * 402.2, z), (L - 104, 0.6, 9)), 0)
        for x in (50, L - 50):
            mb.add("paint_black", box((x, s * 380, 705), (6, 46, 122), bevel=1), 20)
        # side guides
        mb.add("aluminium", box((L / 2, s * 377.5, 786.5), (L - 20, 15, 25), bevel=4), 30)
        mb.add("pp_black", box((L / 2, s * 370.6, 786.5), (L - 20, 1.2, 16)), 0)
        for x in np.linspace(120, L - 120, max(int(L / 600), 2)):
            mb.add("steel_zinc", box((x, s * 388, 768), (30, 8, 34), bevel=1), 20)
            mb.add("rivet", cylinder((x, s * 392, 760), (x, s * 395, 760), 5, n=8), 40)
    # low centre divider from x 900 to the end, carried on end brackets above the belt
    mb.add("aluminium", box(((900 + L) / 2, 0, 783), (L - 900, 8, 22), bevel=2), 30)
    for x in (L - 6,):  # no bracket at the x 900 end: parts ride under it
        for s in (-1, 1):
            mb.add("steel_zinc", box((x, s * 188, 790), (6, 368, 8), bevel=1), 20)
            mb.add("steel_zinc", box((x, s * 376, 776), (10, 10, 26)), 20)
    # end stop at the pick end
    mb.add("aluminium", box((-10, 0, 774), (20, 730, 40), bevel=3), 20)
    mb.add("rubber_black", box((-1.5, 0, 782.5), (3, 700, 23), bevel=1), 20)
    for s in (-1, 1):
        mb.add("steel_zinc", box((10, s * 405, 752), (60, 6, 40), bevel=1), 20)
        mb.add("steel_zinc", box((-8, s * 385, 757), (16, 46, 24), bevel=1), 20)
    # legs
    n = max(int(math.ceil((L - 300) / 1500)) + 1, 2)
    xs = np.linspace(150, L - 150, n)
    for x in xs:
        for s in (-1, 1):
            y = s * 372
            mb.add("aluminium", box((x, y, 355), (60, 60, 580), bevel=4), 20)
            mb.add("paint_black", box((x, y + s * 30.3, 355), (10, 0.6, 570)), 0)
            mb.add("steel_zinc", cylinder((x, y, 18), (x, y, 66), 9, n=12), 40)
            mb.add("steel_zinc", cylinder((x, y, 48), (x, y, 58), 17, n=6), 0)
            mb.add("rubber_black", cylinder((x, y, 0), (x, y, 18), 38, r1=30, n=24), 40)
            mb.solid((x - 30, y - 30, 0), (x + 30, y + 30, 645))
        mb.add("aluminium", box((x, 0, 230), (40, 684, 40), bevel=3), 20)
        mb.add("aluminium", box((x, 0, 625), (40, 684, 40), bevel=3), 20)
    for x0, x1 in zip(xs[:-1], xs[1:]):
        for s in (-1, 1):
            mb.add("aluminium", box(((x0 + x1) / 2, s * 372, 230), (x1 - x0 - 60, 30, 30), bevel=2), 20)
    # drive: gearmotor under the far end with a guarded chain drive to the head drum
    gx = L - 290
    mb.add("paint_blue", box((gx, 250, 530), (150, 120, 170), bevel=18), 30)
    mb.add("paint_blue", cylinder((gx - 75, 250, 530), (gx - 300, 250, 530), 72, n=32), 40)
    for x in np.arange(gx - 270, gx - 90, 22):
        mb.add("paint_blue", cylinder((x, 250, 530), (x + 7, 250, 530), 81, n=32), 40)
    mb.add("paint_darkgrey", cylinder((gx - 300, 250, 530), (gx - 345, 250, 530), 70, n=32), 40)
    mb.add("paint_darkgrey", box((gx - 160, 250, 612), (80, 70, 45), bevel=6), 20)
    mb.add("steel_zinc", box((gx, 250, 620), (110, 110, 14), bevel=2), 20)
    mb.add("steel_zinc", box((gx, 310, 635), (80, 8, 40)), 20)
    mb.add("paint_yellow", box_between((gx, 330, 530), (L - r, 330, zc), 40, 120, up=(0, 0, 1), bevel=18), 30)
    mb.solid((gx - 345, 180, 445), (gx + 80, 360, 640))
    # electrical box with e-stop, operator side
    mb.add("paint_offwhite", box((300, -345, 540), (240, 80, 180), bevel=8), 20)
    mb.add("steel_zinc", box((300, -345, 638), (60, 60, 16), bevel=2), 20)
    mb.add("paint_yellow", cylinder((345, -385, 555), (345, -389, 555), 36, n=28), 40)
    mb.add("button_red", cylinder((345, -389, 555), (345, -410, 555), 14, n=20), 40)
    mb.add("button_red", cylinder((345, -398, 555), (345, -410, 555), 24, n=24), 40)
    for x, mat in ((230, "button_green"), (270, "button_white")):
        mb.add(mat, cylinder((x, -385, 565), (x, -395, 565), 12, n=16), 40)
    mb.add("label_white", box((250, -385.6, 505), (90, 0.8, 30)), 0)
    mb.add("rubber_black", tube([(420, -345, 520), (480, -360, 520), (500, -370, 620), (540, -370, 660), (L - 500, -370, 660),
                                 (L - 420, -300, 640), (L - 420, 180, 640), (gx - 160, 250, 634)], 8, n=8), 50)
    # colliders: belt deck, end stop, frames, guides, divider
    mb.solid((0, -355, 745), (L, 355, BELT_TOP))
    mb.solid((-20, -365, 754), (0, 365, 794))
    for s in (-1, 1):
        ylo, yhi = sorted((s * 358, s * 402))
        mb.solid((50, ylo, 645), (L - 50, yhi, 765))
        ylo, yhi = sorted((s * 370, s * 385))
        mb.solid((10, ylo, 774), (L - 10, yhi, 799))
    mb.solid((900, -4, BELT_TOP), (L, 4, 794))
    return mb


# --------------------------------------------------------------------------- part take-out


def drag_chain(mb, pts, width, axis, pitch=34.0, link_h=26.0):
    """Chain of links along polyline pts; `axis` is the chain's width direction."""
    pts = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    t = np.arange(pitch / 2, s[-1], pitch)
    P = np.stack([np.interp(t, s, pts[:, k]) for k in range(3)], 1)
    T = np.gradient(P, axis=0)
    w = np.asarray(axis, float)
    for p, d in zip(P, T):
        d = d / np.linalg.norm(d)
        u = np.cross(d, w)
        R = np.stack([d, w, u], 1)
        mb.add("pp_black", box(p, (pitch * 0.82, width, link_h), R=R, bevel=4), 25)
        mb.add("paint_darkgrey", box(p, (pitch * 0.4, width + 4, link_h * 0.45), R=R), 10)


def bellows_cup(mb, x, y):
    """Soft two-fold bellows vacuum cup on a stem, lip at z 950."""
    mb.add("paint_darkgrey", box((x, y, 1006), (70, 70, 32), bevel=4), 20)
    mb.add("chrome", cylinder((x, y, 976), (x, y, 992), 11, n=20), 40)
    mb.add("steel_zinc", cylinder((x, y, 982), (x, y, 990), 17, n=6), 0)
    for z0, z1, r0, r1 in ((950, 957, 36, 27), (957, 963, 27, 34), (963, 969, 34, 23), (969, 978, 23, 19)):
        mb.add("rubber_black", cylinder((x, y, z0), (x, y, z1), r0, r1=r1, n=28), 40)


def spk_cup_frame(mb, ax, ay):
    """8-cup tool in pre-mirror coordinates: x beam under the tilt plate, a y bar per cup column."""
    xs = (-15.0, -195.0, -375.0, -555.0)
    mb.add("aluminium", box((-285, ay, 1005.5), (570, 44, 31), bevel=3), 20)
    for x in (2, -572):
        mb.add("paint_darkgrey", box((x, ay, 1005.5), (4, 46, 33), bevel=1), 20)
    for x in xs:
        mb.add("aluminium", box((x, ay, 1006), (30, 440, 30), bevel=3), 20)
        for g in (-220, 220):
            bellows_cup(mb, x, ay + g)
    # one vacuum manifold per cup row, on top of the beam either side of the tilt head
    for s, mx in ((-1, ax - 100), (1, ax + 100)):
        mb.add("steel_machined", box((mx, ay, 1037), (50, 70, 32), bevel=4), 20)
        for k, x in enumerate(xs):
            y = ay + s * 220
            px = mx - 15 + 10 * k if s < 0 else mx + 15 - 10 * k
            mb.add("paint_blue", tube([(x, y - s * 22, 1018), (x, y - s * 40, 1052 + 5 * k), (x, ay + s * 110, 1056 + 5 * k),
                                       (px, ay + s * 55, 1052), (px, ay + s * 30, 1047)], 4, n=8), 50)
    # trunk hoses: up each side of the tilt head, into the second-stage collar (+X one offset in Y to clear the rail)
    for s, y in ((-1, ay), (1, ay + 24)):
        mb.add("paint_blue", tube([(ax + s * 100, ay, 1050), (ax + s * 100, y, 1120), (ax + s * 40, y, 1205),
                                   (ax + s * 40, y, 1570)], 7, n=8), 50)


def part_takeout(frame="plate"):
    """frame="plate": two four-cup plates, vertical at y 1550; "spk": 8 bellows cups (4 x 2, one mould shot) on a frame, vertical at y 1450."""
    mb = MB()
    ax, ay = -435.0, 1550.0 if frame == "plate" else 1450.0
    zb, zt = 2600.0, 2780.0
    # base flange and pillar on the fixed platen
    mb.add("paint_darkgrey", box((0, 0, 2095), (360, 360, 40), bevel=6), 20)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.add("steel_zinc", cylinder((sx * 140, sy * 140, 2115), (sx * 140, sy * 140, 2133), 17, n=6), 0)
    mb.add("paint_white", box((0, 0, 2357.5), (230, 230, 485), bevel=14), 25)
    mb.add("paint_orange", box((0, 0, 2150), (246, 246, 40), bevel=6), 20)
    mb.add("paint_darkgrey", box((0, 0, 2578), (260, 280, 44), bevel=5), 20)
    mb.add("label_white", box((-115.8, 0, 2390), (1, 130, 80)), 0)
    mb.add("paint_darkgrey", box((-135, 0, 2250), (40, 150, 190), bevel=6), 20)
    # traverse beam
    y0, y1 = -400.0, 2050.0
    mb.add("paint_white", box((0, (y0 + y1) / 2, (zb + zt) / 2), (170, y1 - y0, zt - zb), bevel=10), 20)
    for y in (y0 - 14, y1 + 14):
        mb.add("paint_orange", box((0, y, (zb + zt) / 2), (178, 28, zt - zb + 8), bevel=8), 20)
    for z in (zb + 40, zt - 40):
        mb.add("steel_machined", box((-91, (y0 + y1) / 2, z), (12, y1 - y0 - 60, 24), bevel=2), 20)
    mb.add("paint_black", box((-85.6, (y0 + y1) / 2, (zb + zt) / 2), (1.2, y1 - y0 - 60, 34)), 0)  # rack
    mb.add("paint_blue", cylinder((0, y0 - 28, 2690), (0, y0 - 190, 2690), 68, n=28), 40)
    mb.add("paint_darkgrey", box((0, y0 - 215, 2690), (110, 60, 110), bevel=10), 20)
    mb.add("paint_orange", box((86, 700, 2690), (3, 700, 40)), 0)
    # carriage
    mb.add("paint_darkgrey", box((-125, ay, 2690), (60, 300, 250), bevel=10), 20)
    for y in (ay - 110, ay + 110):
        for z in (zb + 40, zt - 40):
            mb.add("steel_zinc", box((-101, y, z), (22, 70, 46), bevel=4), 20)
    mb.add("paint_blue", cylinder((-125, ay - 60, 2815), (-125, ay - 60, 2955), 52, n=24), 40)
    mb.add("paint_darkgrey", box((-125, ay - 60, 2975), (85, 85, 40), bevel=8), 20)
    # kick slide (X) and vertical unit
    mb.add("paint_white", box((-285, ay, 2835), (420, 140, 90), bevel=8), 20)
    mb.add("steel_machined", box((-285, ay + 73, 2835), (400, 8, 30), bevel=1), 20)
    mb.add("paint_orange", box((-70, ay, 2835), (20, 150, 100), bevel=4), 20)
    mb.add("paint_darkgrey", box((-175, ay, 2800), (100, 150, 30), bevel=4), 20)
    mb.add("paint_darkgrey", box((ax + 60, ay, 2800), (50, 190, 180), bevel=8), 20)
    # telescopic vertical: three stages
    mb.add("paint_white", box((ax, ay, 2440), (130, 150, 940), bevel=10), 20)
    mb.add("paint_orange", box((ax, ay, 1985), (144, 164, 40), bevel=6), 20)
    mb.add("paint_white", box((ax, ay, 1765), (96, 112, 410), bevel=8), 20)
    mb.add("paint_orange", box((ax, ay, 1570), (108, 124, 30), bevel=5), 20)
    mb.add("aluminium", box((ax, ay, 1350), (64, 80, 420), bevel=6), 20)
    mb.add("paint_blue", cylinder((ax, ay, 2910), (ax, ay, 3050), 50, n=24), 40)
    for z0, z1, dx in ((2000, 2860, 67), (1590, 1960, 50), (1170, 1545, 34)):
        mb.add("steel_machined", box((ax + dx, ay, (z0 + z1) / 2), (6, 24, z1 - z0), bevel=1), 20)
    # tilt head and cup frame
    mb.add("paint_darkgrey", cylinder((ax, ay, 1090), (ax, ay, 1145), 62, n=28), 40)
    mb.add("steel_machined", cylinder((ax, ay, 1045), (ax, ay, 1090), 45, n=28), 40)
    mb.add("aluminium", box((ax, ay, 1033), (150, 110, 24), bevel=4), 20)
    if frame == "plate":
        for dx in (-55, 55):
            mb.add("aluminium", box((ax + dx, ay, 1005), (30, 600, 30), bevel=3), 20)
        for dy in (-285, -155, 0, 155, 285):
            mb.add("aluminium", box((ax, ay + dy, 1005), (80, 30, 30), bevel=3), 20)
    if frame == "plate":
        for g in (-220, 220):
            mb.add("paint_darkgrey", box((ax, ay + g, 1005), (130, 110, 14), bevel=3), 20)
            for dx in (-45, 45):
                for dy in (-38, 38):
                    x, y = ax + dx, ay + g + dy
                    mb.add("chrome", cylinder((x, y, 972), (x, y, 1000), 5, n=12), 40)
                    mb.add("steel_zinc", cylinder((x, y, 984), (x, y, 992), 10, n=6), 0)
                    mb.add("rubber_black", cylinder((x, y, 970), (x, y, 978), 9, n=20), 40)
                    mb.add("rubber_black", cylinder((x, y, 963), (x, y, 970), 13, r1=9, n=20), 40)
                    mb.add("rubber_black", cylinder((x, y, 958), (x, y, 963), 10, r1=13, n=20), 40)
                    mb.add("rubber_black", cylinder((x, y, 950), (x, y, 958), 15, r1=10, n=20), 40)
            mb.add("paint_blue", tube([(ax, ay + g, 1015), (ax + 30, ay + g * 0.7, 1070), (ax + 45, ay + g * 0.25, 1100),
                                       (ax + 45, ay, 1170), (ax + 40, ay, 1400)], 6, n=8), 50)
    else:
        spk_cup_frame(mb, ax, ay)
    # cable carriers: along the beam top into the carriage, and a loop up the vertical
    drag_chain(mb, [(30, 700, 2794), (30, 1760, 2794)] +
               [(30, 1760 + 62 * math.sin(a), 2856 - 62 * math.cos(a)) for a in np.linspace(0, math.pi, 10)] +
               [(30, ay, 2918)], 70, (1, 0, 0))
    mb.add("steel_zinc", box((30, 1240, 2782), (90, 1100, 4)), 10)
    mb.add("steel_zinc", box((30, ay, 2938), (90, 60, 10), bevel=2), 20)  # moving end, bracketed to the carriage
    mb.add("steel_zinc", box((-50, ay + 25, 2938), (120, 10, 10)), 20)
    mb.add("steel_zinc", box((-110, ay + 25, 2878), (10, 10, 130)), 20)
    drag_chain(mb, [(ax - 92, ay, 2400), (ax - 92, ay, 2990)] +
               [(ax - 92 - 55 + 55 * math.cos(a), ay, 2990 + 55 * math.sin(a)) for a in np.linspace(0, math.pi, 10)] +
               [(ax - 202, ay, 2900)], 60, (0, 1, 0))
    mb.add("paint_darkgrey", box((ax - 76, ay, 2420), (24, 70, 60), bevel=3), 20)
    mb.add("steel_zinc", box((ax - 202, ay, 2880), (60, 70, 12), bevel=2), 20)  # fixed end on the kick slide
    mb.add("steel_zinc", box((ax - 150, ay + 45, 2876), (150, 10, 10)), 20)
    mb.add("steel_zinc", box((ax - 78, ay + 45, 2860), (10, 10, 40)), 20)
    mb.add("steel_zinc", box((ax - 40, ay + 57, 2845), (90, 16, 10)), 20)
    return mb


# --------------------------------------------------------------------------- auto pack bin

BIN_FLOOR, BIN_H = 150.0, 1180.0


def bin_slots():
    return [(x, 0.0, BIN_FLOOR + k * TRAY_PITCH, 90.0) for k in range(4) for x in (-368.0, 0.0, 368.0)]


def auto_pack_bin():
    mb = MB()
    L, W = 1200.0, 1000.0
    # pallet base: 9 feet and deck, open for forks on all four sides
    for x, lx in ((-520, 160), (0, 150), (520, 160)):
        for y, ly in ((-425, 150), (0, 140), (425, 150)):
            mb.add("pallet_black", box((x, y, 50), (lx, ly, 100), bevel=10), 30)
            mb.add("rubber_black", box((x, y, 8), (lx - 8, ly - 8, 16), bevel=3), 20)
            mb.solid((x - lx / 2, y - ly / 2, 0), (x + lx / 2, y + ly / 2, 100))
    mb.add("pallet_black", box((0, 0, 124), (L, W, 50), bevel=8), 30)
    mb.add("bin_plastic", box((0, 0, 149), (L - 80, W - 80, 2)), 10)
    for y in np.linspace(-360, 360, 7):
        mb.add("bin_rib", box((0, y, 149.6), (L - 130, 14, 0.8)), 0)
    mb.solid((-L / 2, -W / 2, 100), (L / 2, W / 2, BIN_FLOOR))
    hw = BIN_H - BIN_FLOOR
    zc = BIN_FLOOR + hw / 2
    # walls: 20 mm panel (inner faces at x +-560, y +-460) plus external ribs to the footprint
    for s in (-1, 1):
        mb.add("bin_plastic", box((s * 570, 0, zc), (20, 920, hw), bevel=3), 20)
        mb.add("bin_plastic", box((0, s * 470, zc), (1120, 20, hw), bevel=3), 20)
        lo, hi = sorted((s * 560, s * 600))
        mb.solid((lo, -500, BIN_FLOOR), (hi, 500, BIN_H))
        lo, hi = sorted((s * 460, s * 500))
        mb.solid((-560, lo, BIN_FLOOR), (560, hi, BIN_H))
    for s in (-1, 1):
        for y in np.linspace(-360, 360, 5):
            mb.add("bin_rib", box((s * 588, y, zc - 10), (18, 34, hw - 70), bevel=6), 20)
        for z in (200, 545, 890):
            mb.add("bin_rib", box((s * 586, 0, z), (16, 900, 40), bevel=5), 20)
        # fold hinge line and hand grip on the short walls
        mb.add("paint_black", box((s * 580.5, 0, 255), (1.5, 920, 8)), 0)
        mb.add("pp_hole", box((s * 597, 0, 1075), (2, 220, 46), bevel=0.5), 0)
        mb.add("bin_rib", box((s * 588, 0, 1110), (20, 270, 18), bevel=5), 20)
        mb.add("bin_rib", box((s * 588, 0, 1040), (20, 270, 18), bevel=5), 20)
        mb.add("label_white", box((s * 596.5, 0, 720), (1.5, 210, 150)), 0)
        for dz, dy, sz in ((-80, 0, (6, 232, 10)), (0, 111, (6, 10, 160)), (0, -111, (6, 10, 160))):
            mb.add("steel_zinc", box((s * 596, dy, 720 + dz), sz, bevel=1.5), 20)
    # back long wall (-Y): ribs
    for x in np.linspace(-450, 450, 6):
        mb.add("bin_rib", box((x, -488, zc - 10), (34, 18, hw - 70), bevel=6), 20)
    for z in (200, 545, 890):
        mb.add("bin_rib", box((0, -486, z), (1100, 16, 40), bevel=5), 20)
    # front long wall (+Y): ribs below, drop-down access door above
    for x in np.linspace(-450, 450, 6):
        mb.add("bin_rib", box((x, 488, 370), (34, 18, 370), bevel=6), 20)
    mb.add("bin_rib", box((0, 486, 200), (1100, 16, 40), bevel=5), 20)
    mb.add("paint_black", box((0, 480.5, 865), (960, 1.5, 590)), 0)  # door gap
    mb.add("bin_rib", box((0, 484, 865), (944, 10, 574), bevel=4), 20)
    for z in (600, 800, 990, 1135):
        mb.add("bin_plastic", box((0, 492, z), (920, 10, 30), bevel=4), 20)
    for x in (-455, -230, 230, 455):
        mb.add("bin_plastic", box((x, 492, 865), (26, 10, 560), bevel=4), 20)
    for x in (-330, 0, 330):
        mb.add("steel_zinc", cylinder((x - 55, 490, 566), (x + 55, 490, 566), 10, n=16), 40)
        mb.add("steel_zinc", box((x, 493, 548), (90, 6, 34), bevel=1), 20)
    for s in (-1, 1):
        mb.add("steel_zinc", box((s * 478, 494, 1090), (70, 8, 46), bevel=3), 20)
        mb.add("paint_yellow", box((s * 462, 497, 1090), (34, 6, 30), bevel=2), 20)
    mb.add("label_white", box((0, 497.5, 895), (297, 1.5, 150)), 0)
    for i, x in enumerate(np.arange(-120, 121, 9.0)):
        mb.add("paint_black", box((x, 498.5, 875), (3 if i % 3 else 5, 0.5, 60)), 0)
    mb.add("paint_black", box((-50, 498.5, 945), (150, 0.5, 22)), 0)
    for dz, dx, sz in ((-80, 0, (318, 6, 10)), (0, 154, (10, 6, 160)), (0, -154, (10, 6, 160))):
        mb.add("steel_zinc", box((dx, 497, 895 + dz), sz, bevel=1.5), 20)
    # steel corner posts and top rim
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.add("steel_zinc", box((sx * 578, sy * 478, zc - 6), (44, 44, hw - 12), bevel=8), 30)
            mb.add("pallet_black", box((sx * 575, sy * 475, BIN_H - 17), (50, 50, 34), bevel=8), 30)
            mb.add("pallet_black", box((sx * 575, sy * 475, 168), (50, 50, 36), bevel=6), 30)
            for z in (260, 560, 860, 1100):
                mb.add("rivet", cylinder((sx * 598, sy * 478, z), (sx * 600, sy * 478, z), 8, n=8), 40)
    for s in (-1, 1):
        mb.add("pallet_black", box((0, s * 478, BIN_H - 15), (1110, 40, 30), bevel=6), 30)
        mb.add("pallet_black", box((s * 578, 0, BIN_H - 15), (40, 910, 30), bevel=6), 30)
    return mb


# --------------------------------------------------------------------------- labelers


def print_apply_labeler():
    """Compact print-and-apply unit; everything above z 50 stays inside 160 x 160."""
    mb = MB()
    # 160 x 160 base: keeps the floor in front of the labeler clear
    mb.add("paint_darkgrey", box((0, 0, 8), (160, 160, 16), bevel=4), 20)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.add("steel_zinc", cylinder((sx * 62, sy * 62, 16), (sx * 62, sy * 62, 26), 9, n=6), 0)
    mb.add("aluminium", box((-30, 0, 190), (80, 100, 350), bevel=6), 20)  # column
    mb.add("paint_black", box((10.5, 0, 190), (1, 12, 340)), 0)
    mb.add("paint_offwhite", box((-27.5, 0, 525), (95, 154, 340), bevel=12), 25)  # printer housing
    mb.add("paint_darkgrey", box((-27.5, 0, 362), (99, 158, 14), bevel=3), 20)
    for x, z, rr, core in ((48, 590, 66, "label_white"), (48, 455, 46, "tape_yellow")):
        mb.add("paint_black", cylinder((20, 0, z), (26, 0, z), rr + 6, n=40), 40)
        mb.add(core, cylinder((28, 0, z), (64, 0, z), rr, n=40), 40)
        mb.add("paint_darkgrey", cylinder((64, 0, z), (68, 0, z), 18, n=24), 40)
        mb.add("steel_machined", cylinder((68, 0, z), (76, 0, z), 8, n=12), 40)
    # label web: supply roll -> print head -> peel edge below the pad -> take-up roll
    for p0, p1 in (((46, -56, 626), (46, -68, 700)), ((46, -68, 700), (46, 20, 752)), ((46, 20, 752), (46, 62, 748)),
                   ((46, 62, 748), (46, 44, 468))):
        mb.add("label_white", box_between(p0, p1, 34, 0.8, up=(0, 0, 1)), 10)
    for y, z in ((-66, 700), (20, 748), (62, 744)):
        mb.add("chrome", cylinder((-10, y, z), (68, y, z), 6, n=14), 40)
    mb.add("paint_darkgrey", box((-30, 0, 722), (70, 120, 54), bevel=8), 30)  # print head block
    for x in (-50, -10):
        for y in (-42, 42):
            mb.add("chrome", cylinder((x, y, 740), (x, y, 766), 7, n=14), 40)
    mb.add("aluminium", box((0, 0, 773), (150, 150, 14), bevel=3), 20)
    mb.add("rubber_black", box((0, 0, 789.5), (160, 160, 19), bevel=3), 25)
    mb.add("label_white", box((0, 0, 799.4), (110, 110, 1.0)), 0)
    for y, dx, dy in ((28, 80, 8), (10, 70, 5), (-6, 76, 5)):
        mb.add("paint_black", box((0, y, 799.95), (dx, dy, 0.1)), 0)
    for i, x in enumerate(np.arange(-36, 37, 6.0)):
        mb.add("paint_black", box((x, -30, 799.95), (1.6 if i % 2 else 3.2, 22, 0.1)), 0)
    # status light on a side bracket, controls, cable
    mb.add("paint_darkgrey", cylinder((55, 68, 660), (55, 68, 676), 11, n=16), 40)
    mb.add("lamp_green", cylinder((55, 68, 676), (55, 68, 700), 10, n=16), 40)
    mb.add("paint_darkgrey", sphere((55, 68, 700), 10, n=10, upper_only=True), 40)
    mb.add("paint_darkgrey", box((40, 66, 655), (36, 24, 10), bevel=2), 20)
    mb.add("hmi_screen", box((-27.5, -77.5, 560), (60, 1, 40)), 0)
    mb.add("button_green", cylinder((-42, -77, 515), (-42, -79.5, 515), 8, n=14), 40)
    mb.add("button_red", cylinder((-12, -77, 515), (-12, -79.5, 515), 8, n=14), 40)
    mb.add("rubber_black", tube([(-68, 40, 430), (-73, 50, 320), (-73, 55, 60), (-73, 58, 26)], 6, n=10), 50)
    mb.solid((-80, -80, 0), (80, 80, 16))
    mb.solid((-75, -77, 16), (70, 77, 700))
    mb.solid((-75, -75, 700), (75, 75, 780))
    mb.solid((-80, -80, 780), (80, 80, 800))
    return mb


def tray_labeler():
    """Floor-standing print-and-apply station; applicator toward +X."""
    mb = MB()
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 265, sy * 215
            mb.add("rubber_black", cylinder((x, y, 0), (x, y, 20), 32, r1=26, n=20), 40)
            mb.add("steel_zinc", cylinder((x, y, 20), (x, y, 60), 9, n=12), 40)
            mb.add("aluminium", box((x, y, 450), (45, 45, 780), bevel=3), 20)
    for z in (80, 380, 820):
        for s in (-1, 1):
            mb.add("aluminium", box((0, s * 215, z), (485, 45, 45), bevel=3), 20)
            mb.add("aluminium", box((s * 265, 0, z), (45, 385, 45), bevel=3), 20)
    mb.add("steel_powder_grey", box((0, 0, 105), (480, 380, 5)), 10)
    mb.add("paint_offwhite", box((-80, 0, 260), (300, 360, 280), bevel=14), 25)  # control cabinet
    mb.add("paint_black", box((-80, -181, 260), (6, 2, 250)), 0)
    mb.add("steel_powder_grey", box((0, 0, 852), (600, 500, 20), bevel=4), 20)
    # printer housing with a hinged clear cover over the label rolls
    mb.add("paint_offwhite", box((-40, 60, 1090), (440, 260, 450), bevel=18), 25)
    mb.add("paint_darkgrey", box((-40, -73, 1090), (420, 8, 430), bevel=3), 20)
    for x, z, rr, core in ((-135, 1185, 112, "label_white"), (80, 1000, 70, "tape_yellow")):
        mb.add("paint_black", cylinder((x, -80, z), (x, -90, z), rr + 12, n=48), 40)
        mb.add(core, cylinder((x, -92, z), (x, -160, z), rr, n=48), 40)
        mb.add("paint_darkgrey", cylinder((x, -160, z), (x, -168, z), 34, n=28), 40)
        mb.add("steel_machined", cylinder((x, -168, z), (x, -180, z), 12, n=14), 40)
    for p0, p1 in (((-135, -126, 1297), (130, -126, 1180)), ((130, -126, 1180), (200, -126, 1100)),
                   ((200, -126, 1075), (80, -126, 930))):
        mb.add("label_white", box_between(p0, p1, 56, 1.0), 10)
    for x, z in ((130, 1176), (200, 1088), (-20, 960)):
        mb.add("chrome", cylinder((x, -76, z), (x, -170, z), 10, n=16), 40)
    mb.add("paint_darkgrey", box((150, -100, 1085), (60, 40, 90), bevel=8), 30)  # print head
    # control panel on a short bracket, operator side
    mb.add("paint_darkgrey", box((180, -235, 900), (40, 80, 40), bevel=5), 20)
    mb.add("paint_offwhite", box((180, -268, 960), (230, 46, 170), bevel=10), 20)
    mb.add("hmi_screen", box((165, -292, 970), (150, 2, 105)), 0)
    mb.add("button_green", cylinder((262, -291, 995), (262, -298, 995), 12, n=16), 40)
    mb.add("button_red", cylinder((262, -291, 940), (262, -306, 940), 18, n=20), 40)
    # tamp applicator: linear slide toward +X, pad facing +X
    mb.add("aluminium", box((250, 60, 1085), (180, 100, 70), bevel=6), 20)
    for y in (30, 90):
        mb.add("chrome", cylinder((300, y, 1085), (520, y, 1085), 14, n=18), 40)
    mb.add("paint_darkgrey", cylinder((330, 60, 1138), (480, 60, 1138), 26, n=20), 40)
    mb.add("chrome", cylinder((480, 60, 1138), (515, 60, 1138), 9, n=12), 40)
    mb.add("paint_darkgrey", box((530, 60, 1096), (30, 130, 130), bevel=6), 20)
    mb.add("aluminium", box((552, 60, 1085), (16, 170, 130), bevel=3), 20)
    mb.add("rubber_black", box((566, 60, 1085), (12, 160, 115), bevel=3), 20)
    mb.add("label_white", box((572.5, 60, 1085), (1, 150, 100)), 0)
    mb.add("paint_blue", tube([(340, 60, 1165), (300, 80, 1250), (200, 90, 1340), (170, 90, 1310)], 5, n=8), 50)
    mb.add("paint_yellow", box((256, 60, 1121), (170, 104, 4)), 10)
    # light stack
    mb.add("steel_zinc", cylinder((-190, 60, 1315), (-190, 60, 1440), 14, n=16), 40)
    for i, mat in enumerate(("lamp_green", "lamp_amber", "lamp_red")):
        z = 1440 + 48 * i
        mb.add(mat, cylinder((-190, 60, z), (-190, 60, z + 44), 34, n=28), 40)
        mb.add("paint_darkgrey", cylinder((-190, 60, z + 44), (-190, 60, z + 48), 36, n=28), 40)
    mb.add("paint_darkgrey", cylinder((-190, 60, 1584), (-190, 60, 1600), 36, r1=20, n=28), 40)
    for z in np.arange(970, 1230, 24):
        mb.add("paint_darkgrey", box((-261.2, 60, z), (2, 170, 8)), 0)
    mb.add("label_white", box((-40, 190.8, 1120), (150, 1.5, 100)), 0)
    mb.add("rubber_black", tube([(-230, 100, 900), (-250, 110, 700), (-250, 110, 400), (-235, 60, 300)], 11, n=10), 50)
    return mb


# --------------------------------------------------------------------------- mid-height fence


def mesh_infill(mb, x0, x1, z0, z1, pitch=50.0, fw=20.0):
    """Framed black wire mesh in the XZ plane."""
    w, h, cx, cz = x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
    for z in (z0 + fw / 2, z1 - fw / 2):
        mb.add("paint_black", box((cx, 0, z), (w, 30, fw), bevel=1.5), 20)
    for x in (x0 + fw / 2, x1 - fw / 2):
        mb.add("paint_black", box((x, 0, cz), (fw, 30, h - 2 * fw), bevel=1.5), 20)
    for x in np.arange(x0 + fw + pitch / 2, x1 - fw, pitch):
        mb.add("mesh_dark", box((x, 2, cz), (3.5, 3.5, h - 2 * fw)), 0)
    for z in np.arange(z0 + fw + pitch / 2, z1 - fw, pitch):
        mb.add("mesh_dark", box((cx, -2, z), (w - 2 * fw, 3.5, 3.5)), 0)


def fence_post(mb, x, h=1200.0):
    mb.add("paint_yellow", box((x, 0, h / 2), (60, 60, h), bevel=4), 20)
    mb.add("paint_yellow", box((x, 0, 4), (60, 150, 8), bevel=1), 20)
    mb.add("paint_black", box((x, 0, h - 3), (60, 62, 6), bevel=2), 20)
    for dy in (-55, 55):
        mb.add("steel_zinc", cylinder((x, dy, 8), (x, dy, 16), 9, n=6), 0)


def mid_fence_panel():
    mb = MB()
    for s in (-1, 1):
        fence_post(mb, s * 470)
        for z in (260, 1040):
            mb.add("paint_black", box((s * 432, 0, z), (18, 30, 50)), 10)
    mesh_infill(mb, -425, 425, 150, 1150)
    mb.solid((-500, -30, 0), (500, 30, 1200))
    return mb


def hazard_rail(mb, x0, x1, zc, h=60.0, depth=44.0, stripe=60.0):
    mb.add("tape_yellow", box(((x0 + x1) / 2, 0, zc), (x1 - x0, depth, h), bevel=2), 20)
    R = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
    s = x0 - h
    while s < x1:
        poly = [(s, zc - h / 2 + 2), (s + stripe, zc - h / 2 + 2), (s + stripe + h, zc + h / 2 - 2), (s + h, zc + h / 2 - 2)]
        P = _clip_x(poly, x0 + 3, x1 - 3)
        if len(P) >= 3:
            for y in (-depth / 2 - 0.3, depth / 2 + 0.3):
                mb.add("tape_black", extrude_convex(P, y - 0.3, y + 0.3, R=R), 0)
        s += 2 * stripe


def sign_texture():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1200, 300), (245, 196, 10))
    d = ImageDraw.Draw(im)
    d.rectangle([10, 10, 1189, 289], outline=(15, 15, 15), width=14)
    d.text((600, 112), "PALLET JACK ACCESS", font=_font(88, True), fill=(15, 15, 15), anchor="mm")
    d.text((600, 215), "KEEP GATE CLEAR", font=_font(56, True), fill=(15, 15, 15), anchor="mm")
    (OUT / "textures").mkdir(parents=True, exist_ok=True)
    im.save(OUT / "textures" / "gate_sign.png", optimize=True)


def mid_fence_gate():
    """2000 mm double-leaf swing gate, closed, in the XZ plane."""
    mb = MB()
    for s in (-1, 1):
        fence_post(mb, s * 970)
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for s in (-1, 1):
        x0, x1 = sorted((s * 8, s * 925))
        mesh_infill(mb, x0, x1, 130, 1140)
        hazard_rail(mb, x0, x1, 1170)
        mb.add("paint_black", box(((x0 + x1) / 2, 0, 640), (x1 - x0 - 30, 26, 26), bevel=2), 20)
        for z in (300, 960):
            mb.add("steel_zinc", cylinder((s * 935, 0, z - 45), (s * 935, 0, z + 45), 13, n=16), 40)
            mb.add("steel_zinc", box((s * 912, 0, z), (44, 34, 30), bevel=2), 20)
            mb.add("steel_zinc", box((s * 938, 0, z - 62), (22, 30, 30), bevel=2), 20)
    # sign on the right-hand leaf, both faces
    sign_texture()
    cx, w, zc, h = 465.0, 560.0, 830.0, 140.0
    mb.add("paint_black", box((cx, 0, zc), (w + 12, 36, h + 12), bevel=2), 20)
    for side in (-1, 1):
        y = side * 18.8
        xl, xr = (cx - w / 2, cx + w / 2) if side < 0 else (cx + w / 2, cx - w / 2)
        mb.textured.append(dict(name=f"sign_{'front' if side < 0 else 'back'}", png="gate_sign.png", lit=True, uv=uv, Q=[[0, 1, 2, 3]],
                                V=[(xl, y, zc - h / 2), (xr, y, zc - h / 2), (xr, y, zc + h / 2), (xl, y, zc + h / 2)]))
    # latch across the meeting stiles, drop rods to the floor
    mb.add("steel_zinc", box((-30, -30, 900), (90, 26, 44), bevel=3), 20)
    mb.add("steel_zinc", box((42, -26, 900), (44, 18, 36), bevel=3), 20)
    mb.add("chrome", cylinder((-50, -40, 900), (58, -40, 900), 9, n=14), 40)
    mb.add("brake_red", sphere((-55, -46, 900), 17, n=10), 40)
    for x in (-40, 40):
        mb.add("chrome", cylinder((x, -28, 0), (x, -28, 420), 8, n=10), 40)
        for z in (170, 380):
            mb.add("steel_zinc", box((x, -22, z), (30, 24, 24), bevel=2), 20)
    mb.solid((-1000, -30, 0), (1000, 30, 1200))
    return mb


# --------------------------------------------------------------------------- OEE display

OEE_XF = 110.0                 # front face plane
OEE_BAR_X = OEE_XF - 4.0       # bar origin plane
OEE_HY, OEE_Z0, OEE_Z1 = 600.0, 1510.0, 2190.0
OEE_W, OEE_WH, OEE_WLY = 500.0, 40.0, -80.0
OEE_TARGET = 0.85
OEE_ROWS = [("OEE", 2060.0), ("Availability", 1970.0), ("Performance", 1880.0), ("Quality", 1790.0),
            ("Tray L", 1695.0), ("Tray R", 1628.0), ("Pallet", 1561.0)]


def _font(px, bold=False):
    from PIL import ImageFont
    return ImageFont.truetype(str(Path(__file__).resolve().parent.parent / ".cache" / "font" / f"DejaVuSans{'-Bold' if bold else ''}.ttf"), px)


def oee_texture():
    from PIL import Image, ImageDraw
    k = 2.0  # px per mm
    im = Image.new("RGB", (int(2 * OEE_HY * k), int((OEE_Z1 - OEE_Z0) * k)), (9, 14, 24))
    d = ImageDraw.Draw(im)

    def P(y, z):
        return ((y + OEE_HY) * k, (OEE_Z1 - z) * k)

    d.rectangle([*P(-OEE_HY, OEE_Z1), *P(OEE_HY, 2105)], fill=(22, 52, 96))
    d.text(P(0, 2148), "SPEAKER COVER CELL 1  —  OEE", font=_font(92, True), fill=(245, 248, 252), anchor="mm")
    y0, y1 = OEE_WLY, OEE_WLY + OEE_W
    for i, (name, z) in enumerate(OEE_ROWS):
        d.text(P(-565, z), name, font=_font(70 if i < 4 else 62, i == 0), fill=(235, 240, 246), anchor="lm")
        d.rectangle([*P(y0 - 3, z + OEE_WH / 2 + 3), *P(y1 + 3, z - OEE_WH / 2 - 3)], outline=(110, 125, 150), width=5)
        if i < 4:
            for frac, txt in ((0, "0"), (0.5, "50"), (1.0, "100 %")):
                y = y0 + frac * OEE_W
                d.line([P(y, z - OEE_WH / 2 - 2), P(y, z - OEE_WH / 2 - 10)], fill=(170, 182, 200), width=5)
                d.text(P(y, z - OEE_WH / 2 - 23), txt, font=_font(38), fill=(170, 182, 200), anchor="mm")
        else:
            d.text(P(y1 + 24, z), "12 trays" if name == "Pallet" else "40 parts", font=_font(46, True),
                   fill=(235, 240, 246), anchor="lm")
    y = y0 + OEE_TARGET * OEE_W
    d.text(P(y, OEE_ROWS[0][1] + OEE_WH / 2 + 15), "target 85 %", font=_font(32), fill=(255, 190, 60), anchor="mm")
    d.line([P(-575, 1727), P(575, 1727)], fill=(70, 85, 110), width=4)
    (OUT / "textures").mkdir(parents=True, exist_ok=True)
    im.save(OUT / "textures" / "oee_face.png", optimize=True)


def oee_windows():
    return [(n, OEE_WLY, OEE_WLY + OEE_W, z - OEE_WH / 2, z + OEE_WH / 2) for n, z in OEE_ROWS]


def oee_display():
    mb = MB()
    oee_texture()
    wins = oee_windows()
    ys = sorted({-OEE_HY, OEE_HY} | {w[1] for w in wins} | {w[2] for w in wins})
    zs = sorted({OEE_Z0, OEE_Z1} | {w[3] for w in wins} | {w[4] for w in wins})
    V, Q, uv, idx = [], [], [], {}

    def vid(y, z):
        if (y, z) not in idx:
            idx[(y, z)] = len(V)
            V.append((OEE_XF, y, z))
            uv.append(((y + OEE_HY) / (2 * OEE_HY), (z - OEE_Z0) / (OEE_Z1 - OEE_Z0)))
        return idx[(y, z)]

    for ya, yb in zip(ys[:-1], ys[1:]):
        for za, zb in zip(zs[:-1], zs[1:]):
            yc, zc = (ya + yb) / 2, (za + zb) / 2
            if any(w[1] < yc < w[2] and w[3] < zc < w[4] for w in wins):
                continue
            Q.append([vid(ya, za), vid(yb, za), vid(yb, zb), vid(ya, zb)])
    mb.textured.append(dict(name="screen_face", png="oee_face.png", V=V, Q=Q, uv=uv))
    # 85 % target line in front of the OEE window
    mb.add("screen_line", box((OEE_XF + 0.8, OEE_WLY + OEE_TARGET * OEE_W, OEE_ROWS[0][1]), (0.8, 4, OEE_WH + 10)), 0)
    # closed housing: back, four sides, bezel
    zc, hh = (OEE_Z0 + OEE_Z1) / 2, OEE_Z1 - OEE_Z0
    mb.add("paint_black", box((OEE_XF - 55, 0, zc), (10, 2 * OEE_HY + 32, hh + 32), bevel=2), 20)
    for s in (-1, 1):
        mb.add("paint_black", box((OEE_XF - 23, s * (OEE_HY + 8), zc), (58, 16, hh + 32), bevel=2), 20)
        mb.add("paint_black", box((OEE_XF - 23, 0, zc + s * (hh / 2 + 8)), (58, 2 * OEE_HY + 32, 16), bevel=2), 20)
        mb.add("paint_darkgrey", box((OEE_XF + 4, s * (OEE_HY + 10), zc), (8, 20, hh + 40), bevel=2), 20)
        mb.add("paint_darkgrey", box((OEE_XF + 4, 0, zc + s * (hh / 2 + 10)), (8, 2 * OEE_HY, 20), bevel=2), 20)
    mb.add("lamp_green", box((OEE_XF + 8.5, OEE_HY - 40, OEE_Z0 - 10), (1, 14, 5)), 0)
    # pedestal: base plate, pole, VESA mount
    mb.add("paint_darkgrey", box((0, 0, 12), (620, 800, 24), bevel=6), 20)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.add("steel_zinc", cylinder((sx * 260, sy * 350, 24), (sx * 260, sy * 350, 34), 14, n=6), 0)
    mb.add("paint_darkgrey", box((0, 0, 34), (200, 200, 20), bevel=4), 20)
    mb.add("steel_powder_grey", box((0, 0, 935), (80, 120, 1820), bevel=10), 25)
    for s in (-1, 1):
        mb.add("steel_powder_grey", box_between((0, s * 200, 30), (0, s * 62, 330), 30, 30, up=(1, 0, 0), bevel=3), 20)
    mb.add("paint_black", box((45, 0, 1850), (10, 460, 460), bevel=3), 20)
    for y in (-180, 180):
        for z in (1670, 2030):
            mb.add("steel_zinc", cylinder((38, y, z), (40, y, z), 11, n=6), 0)
    mb.add("rubber_black", tube([(48, 120, 1500), (-20, 90, 1440), (-48, 40, 1300), (-48, 40, 120), (-90, 60, 30)], 8, n=8), 50)
    mb.solid((-310, -400, 0), (310, 400, 24))
    return mb


def oee_bar(color):
    mb = MB()
    mb.add(f"bar_{color}", box((0, -OEE_W / 2, 0), (4, OEE_W, OEE_WH - 2)), 0)
    return mb


# --------------------------------------------------------------------------- pallet jack


def pallet_jack():
    """Origin: floor, midway between the fork tips; pump unit toward -X."""
    mb = MB()
    L = 1150.0
    for s in (-1, 1):
        y = s * 190
        mb.add("paint_red", box((-(L + 110) / 2, y, 60), (L - 110, 160, 50), bevel=8), 30)
        mb.add("paint_red", extrude_convex([(-110, 35), (-40, 35), (0, 50), (0, 62), (-40, 85), (-110, 85)], -74, 74,
                                           R=np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float), t=(0, y, 0)), 30)
        mb.add("paint_red", box((-(L + 10) / 2, y, 82), (L - 230, 110, 8), bevel=2), 20)
        for x in (-150, -255):
            mb.add("pp_black", cylinder((x, y - 45, 36), (x, y + 45, 36), 36, n=28), 40)
            mb.add("steel_zinc", cylinder((x, y - 48, 36), (x, y + 48, 36), 9, n=10), 40)
    mb.add("paint_red", box((-L - 25, 0, 135), (70, 540, 200), bevel=14), 30)  # fork carriage
    mb.add("paint_yellow", box((-L + 11, 0, 205), (4, 420, 40), bevel=1), 20)
    mb.add("paint_red", box((-L - 105, 0, 140), (100, 180, 120), bevel=14), 30)
    # pump cylinder
    mb.add("paint_red", cylinder((-L - 115, 0, 190), (-L - 115, 0, 380), 58, n=32), 40)
    mb.add("chrome", cylinder((-L - 115, 0, 380), (-L - 115, 0, 440), 30, n=24), 40)
    mb.add("paint_red", box((-L - 100, 0, 445), (110, 80, 30), bevel=6), 30)
    # steering wheels
    for s in (-1, 1):
        mb.add("pp_black", cylinder((-L - 140, s * 40, 90), (-L - 140, s * 90, 90), 90, n=36), 40)
        mb.add("paint_yellow", cylinder((-L - 140, s * 90, 90), (-L - 140, s * 93, 90), 45, n=24), 40)
        mb.add("steel_zinc", cylinder((-L - 140, s * 93, 90), (-L - 140, s * 100, 90), 14, n=12), 40)
    mb.add("steel_zinc", cylinder((-L - 140, -40, 90), (-L - 140, 40, 90), 16, n=14), 40)
    mb.add("paint_red", box((-L - 140, 0, 160), (60, 60, 120), bevel=8), 30)
    # tiller with loop handle
    mb.add("paint_red", tube([(-L - 150, 0, 210), (-L - 215, 0, 700), (-L - 270, 0, 1080)], 21, n=16), 50)
    hx, hz = -L - 270, 1080.0
    loop = [(hx, -35, hz), (hx - 8, -150, hz + 30), (hx - 30, -165, hz + 130), (hx - 40, -120, hz + 170),
            (hx - 40, 120, hz + 170), (hx - 30, 165, hz + 130), (hx - 8, 150, hz + 30), (hx, 35, hz)]
    mb.add("rubber_black", tube(loop, 17, n=12), 50)
    mb.add("paint_red", box((hx, 0, hz), (60, 100, 50), bevel=10), 30)
    mb.add("steel_zinc", box((hx - 26, 0, hz + 75), (10, 130, 16), bevel=3), 30)
    mb.add("steel_zinc", cylinder((hx - 5, 0, hz + 20), (hx - 24, 0, hz + 75), 6, n=8), 40)
    mb.add("label_white", box((-L - 173.5, 0, 300), (1, 60, 40)), 0)
    return mb


# --------------------------------------------------------------------------- speaker cell

SPK_EYE_TOP = BELT_TOP + 30.0  # 799, level with the side guides


def takeout_spk():
    mb = part_takeout("spk")
    mirror_x(mb)
    return mb


def belt_conveyor_spk_short():
    mb = belt_conveyor(3400.0)

    def eye(x, s):
        """Photo-eye on a slim post outside the frame; the head looks across the belt over the guide."""
        mb.add("steel_zinc", box((x, s * 406, 735), (12, 8, 90), bevel=1), 20)
        mb.add("steel_zinc", box((x, s * 399, 778), (16, 22, 6), bevel=1), 20)
        mb.add("paint_yellow", box((x, s * 379, 790), (30, 34, 18), bevel=2), 20)
        mb.add("button_red", cylinder((x, s * 362.5, 790), (x, s * 361.5, 790), 5, n=12), 40)
        mb.add("lamp_amber", box((x, s * 385, 798.5), (6, 6, 1)), 0)

    eye(2600.0, 1)  # belt full
    for s in (-1, 1):
        eye(70.0, s)  # one nest eye per lane
    return mb


def header_mesh(width=910.0, height=1105.0, mesh=50.0):
    """Mesh infill panel with a yellow top rail, for the gap above the tunnel hood (origin: bottom centre, panel in
    the XZ plane). It closes the cage's station-end wall between the hood roof (z 0.895) and the 2 m guard line."""
    mb = MB()
    fw = 20.0
    mb.add("paint_yellow", box((0, 0, height - 20), (width, 50, 40), bevel=2), 20)
    mb.add("mesh_dark", box((0, 0, fw / 2), (width, 30, fw), bevel=1), 20)
    for s in (-1, 1):
        mb.add("mesh_dark", box((s * (width / 2 - fw / 2), 0, height / 2), (fw, 30, height), bevel=1), 20)
    for x in np.arange(-width / 2 + fw + mesh / 2, width / 2 - fw, mesh):
        mb.add("mesh_dark", box((x, 2, (height - 40) / 2), (3, 3, height - 40 - fw)), 0)
    for z in np.arange(fw + mesh / 2, height - 40, mesh):
        mb.add("mesh_dark", box((0, -2, z), (width - 2 * fw, 3, 3)), 0)
    mb.solid((-width / 2, -25, 0), (width / 2, 25, height))
    return mb


def fence_cut(n):
    """Cut-to-length guard panel of overall x extent n."""
    return fence_panel(width=n - 120.0, cut=True)


def _sign_png(png, size, lines, bg, fg):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(im)
    W, H = size
    d.rectangle([8, 8, W - 9, H - 9], outline=fg, width=8)
    for i, text in enumerate(lines):
        px = int(H / (len(lines) + 0.9) * 0.72)
        while _font(px, True).getlength(text) > W - 50:
            px -= 2
        d.text((W / 2, H * (i + 1) / (len(lines) + 1)), text, font=_font(px, True), fill=fg, anchor="mm")
    (OUT / "textures").mkdir(parents=True, exist_ok=True)
    im.save(OUT / "textures" / png, optimize=True)


def _plate_quad(mb, name, png, face, at, c, w, h):
    """Textured quad facing -X (face="-x", plane x=at, c = y centre) or -Y (plane y=at, c = x centre)."""
    (u, z) = c
    if face == "-x":
        V = [(at, u + w / 2, z - h / 2), (at, u - w / 2, z - h / 2), (at, u - w / 2, z + h / 2), (at, u + w / 2, z + h / 2)]
    else:
        V = [(u - w / 2, at, z - h / 2), (u + w / 2, at, z - h / 2), (u + w / 2, at, z + h / 2), (u - w / 2, at, z + h / 2)]
    mb.textured.append(dict(name=name, png=png, lit=True, uv=[(0, 0), (1, 0), (1, 1), (0, 1)], Q=[[0, 1, 2, 3]], V=V))


def guard_fence_door(total=1000.0):
    """Hinged mesh door in a frame, outside face -Y, hinge on -X, latch and interlock on +X."""
    mb = MB()
    xp = total / 2 - 30  # post centres
    for s in (-1, 1):
        mb.add("paint_yellow", box((s * xp, 0, 1000), (60, 60, 2000), bevel=3), 20)
        mb.add("paint_yellow", box((s * xp, 0, 4), (60, 150, 8), bevel=1), 20)
        mb.add("paint_black", cylinder((s * xp, 0, 2000), (s * xp, 0, 2006), 28, n=4), 0)
        for dy in (-55, 55):
            mb.add("steel_zinc", cylinder((s * xp, dy, 8), (s * xp, dy, 14), 8, n=6), 0)
    mb.add("paint_yellow", box((0, 0, 1975), (total - 120, 40, 40), bevel=2), 20)  # header
    hw, z0, z1, fw = xp - 38, 150.0, 1940.0, 30.0  # door leaf
    for z in (z0 + fw / 2, (z0 + z1) / 2, z1 - fw / 2):
        mb.add("paint_black", box((0, 0, z), (2 * hw, 30, fw), bevel=1.5), 20)
    for s in (-1, 1):
        mb.add("paint_black", box((s * (hw - fw / 2), 0, (z0 + z1) / 2), (fw, 30, z1 - z0), bevel=1.5), 20)
    for x in np.arange(-hw + fw + 25, hw - fw, 50.0):
        mb.add("mesh_dark", box((x, 2, (z0 + z1) / 2), (3, 3, z1 - z0 - 2 * fw)), 0)
    for z in np.arange(z0 + fw + 25, z1 - fw, 50.0):
        mb.add("mesh_dark", box((0, -2, z), (2 * hw - 2 * fw, 3, 3)), 0)
    for z in (330, 1050, 1760):  # hinges bridge the leaf and the -X post
        mb.add("steel_zinc", cylinder((-hw - 4, -20, z - 50), (-hw - 4, -20, z + 50), 11, n=16), 40)
        mb.add("steel_zinc", box((-hw + 8, -18, z), (34, 6, 60), bevel=1), 20)
        mb.add("steel_zinc", box((-hw - 8, -28, z), (20, 8, 60), bevel=1), 20)
    # safety interlock switch on the latch post, actuator tongue on the leaf
    mb.add("paint_yellow", box((xp, -52, 1150), (54, 44, 150), bevel=6), 20)
    mb.add("paint_darkgrey", box((xp, -75, 1180), (36, 3, 40), bevel=1), 20)
    mb.add("button_red", cylinder((xp, -74, 1120), (xp, -86, 1120), 13, n=20), 40)
    mb.add("lamp_amber", cylinder((xp, -74, 1208), (xp, -78, 1208), 6, n=12), 40)
    mb.add("steel_zinc", box((hw - 20, -22, 1150), (50, 14, 40), bevel=2), 20)
    mb.add("steel_zinc", box(((hw + xp - 27) / 2, -30, 1150), (xp - 27 - hw + 16, 8, 14)), 20)
    mb.add("rubber_black", tube([(xp, -52, 1225), (xp, -45, 1400), (xp, -36, 1975)], 6, n=8), 50)
    # handle
    mb.add("paint_black", tube([(hw - 60, -15, 1000), (hw - 60, -55, 1000), (hw - 60, -55, 820), (hw - 60, -15, 820)], 11, n=10), 50)
    # lockout hasp and padlock
    mb.add("steel_zinc", box((hw - 6, -18, 930), (44, 6, 36), bevel=1), 20)
    mb.add("steel_zinc", box((xp - 16, -33, 930), (28, 6, 36), bevel=1), 20)
    mb.add("steel_zinc", box((hw + 22, -30, 930), (36, 4, 20)), 20)
    mb.add("chrome", tube([(hw + 20, -38, 910), (hw + 20, -38, 932), (hw + 27, -38, 940), (hw + 34, -38, 932),
                           (hw + 34, -38, 910)], 3.5, n=10), 50)
    mb.add("brake_red", box((hw + 27, -38, 892), (36, 16, 38), bevel=4), 20)
    # sign
    _sign_png("loto_sign.png", (920, 360), ["LOCK OUT", "BEFORE ENTRY"], (185, 20, 18), (245, 245, 240))
    mb.add("label_white", box((0, -19, 1420), (484, 6, 204), bevel=1), 20)
    _plate_quad(mb, "sign", "loto_sign.png", "-y", -22.4, (0.0, 1420.0), 460.0, 180.0)
    mb.solid((-total / 2, -30, 0), (total / 2, 30, 2006))
    return mb


def tunnel_guard():
    """Sheet-metal hood over the belt end; station end at x=0, runs +X to 850."""
    mb = MB()
    L = 850.0
    for s in (-1, 1):
        mb.add("steel_powder_grey", box(((3 + L) / 2, s * 447.5, 797.5), (L - 3, 15, 195), bevel=2), 20)  # skirt
        mb.add("steel_zinc", box(((3 + L) / 2, s * 430, 829), (L - 3, 20, 120), bevel=1), 20)  # inner cheek
        for x in (60.0, L - 60):  # floor legs outside the belt frame
            mb.add("paint_darkgrey", box((x, s * 447.5, 355), (40, 15, 690), bevel=1), 20)
            mb.add("steel_zinc", box((x, s * 447.5, 5), (90, 15, 10)), 20)
    # no solid roof: the mesh header (tunnel_header_mesh) closes the top
    # hazard edge around the station-end opening: two jambs and a lintel
    R = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)  # polygon (y, z), extruded along x
    for y0, y1, z0, z1 in ((-455, 455, 889, 895), (-455, -420, 700, 889), (420, 455, 700, 889)):
        mb.add("tape_yellow", box((1.8, (y0 + y1) / 2, (z0 + z1) / 2), (2.4, y1 - y0, z1 - z0)), 0)
        h = z1 - z0
        v = -455.0 - h
        while v < 455:
            poly = [(v, z0), (v + 30, z0), (v + 30 + h, z1), (v + h, z1)]
            P = _clip_x(poly, y0, y1)
            if len(P) >= 3:
                mb.add("tape_black", extrude_convex(P, 0.0, 0.6, R=R), 0)
            v += 60
    for s in (-1, 1):
        mb.solid((3, s * 447.5 - 7.5, 700), (L, s * 447.5 + 7.5, 889))
    mb.solid((3, -455, 889), (L, 455, 895))
    return mb


def safety_scanner_post():
    mb = MB()
    mb.add("steel_powder_grey", box((0, 0, 5), (150, 150, 10), bevel=2), 20)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.add("steel_zinc", cylinder((sx * 55, sy * 55, 10), (sx * 55, sy * 55, 17), 9, n=6), 0)
    mb.add("paint_darkgrey", cylinder((0, 0, 10), (0, 0, 300), 40, n=32), 40)
    mb.add("paint_yellow", box((-1, 0, 322), (148, 150, 44), bevel=8), 20)
    mb.add("paint_black", box((-8, 0, 367), (130, 138, 50), bevel=6), 20)  # recessed optics band
    mb.add("glass", box((58, 0, 367), (4, 120, 44)), 0)
    mb.add("paint_black", cylinder((20, 0, 344), (20, 0, 390), 42, n=28), 40)
    mb.add("paint_yellow", box((-1, 0, 421), (148, 150, 58), bevel=12), 20)
    mb.add("paint_black", box((73.6, 0, 420), (1.2, 100, 30)), 0)  # front window / display, faces +X
    mb.add("lamp_green_dim", cylinder((73, -35, 420), (75, -35, 420), 6, n=12), 40)
    mb.add("lamp_amber", cylinder((73, 35, 420), (75, 35, 420), 6, n=12), 40)
    return mb


def hexa(P):
    """Solid from 8 corners ordered like box(): for x (2) for y (2) for z (2)."""
    V = np.asarray(P, float)
    return V, orient_outward(V, _tri_quads(_BOX_Q), V.mean(0))


def regrind_bin_spk():
    mb = MB()
    hx, hy = 147.0, 127.0  # wall outer faces; rim carries the 300 x 260 footprint
    t = 4.0
    mb.add("steel_powder_grey", box((0, 0, 13), (2 * hx, 2 * hy, 6)), 20)
    for s in (-1, 1):
        mb.add("steel_powder_grey", box((s * (hx - t / 2), 0, 300), (t, 2 * hy, 600)), 20)
        mb.add("steel_powder_grey", box((0, s * (hy - t / 2), 300), (2 * hx - 2 * t, t, 600)), 20)
        mb.add("paint_darkgrey", box((s * 148.5, 0, 590), (3, 260, 20), bevel=0.8), 20)  # rim
        mb.add("paint_darkgrey", box((0, s * 128.5, 590), (294, 3, 20), bevel=0.8), 20)
        for sy in (-1, 1):
            mb.add("rubber_black", box((s * 125, sy * 105, 5), (30, 30, 10), bevel=2), 20)
    # top deck with the throat hole (210 x 170)
    for s in (-1, 1):
        mb.add("steel_powder_grey", box((s * 126, 0, 598), (42, 2 * hy, 4)), 20)
        mb.add("steel_powder_grey", box((0, s * 106, 598), (210, 42, 4)), 20)
    # funnel: sloped walls from the throat (210 x 170, z 600) to the mouth (240 x 200, z 750)
    (ax, ay), (bx, by) = (105.0, 85.0), (120.0, 100.0)
    for s in (-1, 1):
        P = [(s * (ax + d), sy * (ay + t), 600) if z == 0 else (s * (bx + d), sy * (by + t), 750)
             for d in (0, t) for sy in (-1, 1) for z in (0, 1)]
        mb.add("steel_zinc", hexa(P), 20)
        P = [(sx * ax, s * (ay + d), 600) if z == 0 else (sx * bx, s * (by + d), 750)
             for sx in (-1, 1) for d in (0, t) for z in (0, 1)]
        mb.add("steel_zinc", hexa(P), 20)
    # front handle / sight window and the plate on -X
    mb.add("paint_black", box((-147.3, 0, 140), (0.8, 40, 160)), 0)
    mb.add("resin_pellets", box((-147.8, 0, 100), (0.4, 30, 70)), 0)
    _sign_png("regrind_sign.png", (800, 440), ["REGRIND /", "FLASH SCRAP"], (242, 200, 20), (15, 15, 15))
    mb.add("label_white", box((-148, 0, 390), (2, 228, 130)), 0)
    _plate_quad(mb, "label", "regrind_sign.png", "-x", -149.3, (0.0, 390.0), 220.0, 121.0)
    mb.solid((-hx, -hy, 0), (hx, hy, 16))
    for s in (-1, 1):
        mb.solid((s * (hx - t / 2) - t / 2, -hy, 0), (s * (hx - t / 2) + t / 2, hy, 600))
        mb.solid((-hx, s * (hy - t / 2) - t / 2, 0), (hx, s * (hy - t / 2) + t / 2, 600))
        # funnel: vertical collar outside the mouth
        mb.solid((s * (bx + t / 2) - t / 2, -by - t, 600), (s * (bx + t / 2) + t / 2, by + t, 750))
        mb.solid((-bx, s * (by + t / 2) - t / 2, 600), (bx, s * (by + t / 2) + t / 2, 750))
    # squeeze to 200 deep in X so the bin clears the work area at the belt end and the belt frame: mouth 160 x 200
    k = np.array([200.0 / 300.0, 1.0, 1.0])
    mb.transform(lambda V: V * k)
    mb.static = [(lo * k, hi * k) for lo, hi in mb.static]
    for tx in mb.textured:
        tx["V"] = np.asarray(tx["V"], float) * k
    return mb


def qc_hold_tote_stand():
    """Stand + red lidded tote, 180 (X) x 260 (Y); 140 x 220 opening in the lid (top z 850) with a spring flap.
    Sized to sit between the roll cart (x <= 0.47 m) and the belt (|y| <= 0.41 m) at (0.56, +/-0.555)."""
    W, D, OX, OY = 180.0, 260.0, 140.0, 220.0
    mb = MB()
    lx, ly = W / 2 - 15, D / 2 - 15
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.add("steel_powder_grey", box((sx * lx, sy * ly, 300), (25, 30, 580), bevel=2), 20)
            mb.add("rubber_black", box((sx * lx, sy * ly, 5), (25, 30, 10), bevel=2), 20)
    for s in (-1, 1):
        mb.add("steel_powder_grey", box((s * lx, 0, 200), (20, 2 * ly - 30, 20)), 20)
        mb.add("steel_powder_grey", box((0, s * ly, 200), (2 * lx - 25, 20, 20)), 20)
    mb.add("paint_darkgrey", box((0, 0, 595), (W, D, 10), bevel=2), 20)
    hx, hy, t = W / 2 - 4, D / 2 - 4, 5.0
    mb.add("paint_red", box((0, 0, 603), (2 * hx, 2 * hy, 6)), 20)
    rx, ry = (W - OX) / 2, (D - OY) / 2  # lid ring widths
    for s in (-1, 1):
        mb.add("paint_red", box((s * (hx - t / 2), 0, 718), (t, 2 * hy, 224), bevel=1), 20)
        mb.add("paint_red", box((0, s * (hy - t / 2), 718), (2 * hx - 2 * t, t, 224), bevel=1), 20)
        mb.add("paint_red", box((s * (OX / 2 + rx / 2), 0, 840), (rx, D, 20)), 20)
        mb.add("paint_red", box((0, s * (OY / 2 + ry / 2), 840), (OX, ry, 20)), 20)
    # spring flap hinged on the +X edge of the opening, drawn 14 degrees open
    hinge = np.array([OX / 2 + 1, 0.0, 852.0])
    R = rot_y(math.radians(14))
    mb.add("steel_zinc", box(hinge + R @ np.array([-(OX + 2) / 2, 0, 1.0]), (OX + 2, OY + 2, 2), R=R), 10)
    mb.add("paint_black", box(hinge + R @ np.array([-(OX - 12), 0, 4.0]), (10, 60, 4), R=R), 20)
    mb.add("chrome", cylinder((OX / 2 + 1, -(OY / 2 - 3), 853), (OX / 2 + 1, OY / 2 - 3, 853), 3, n=12), 40)
    for y in (-85, 85):
        mb.add("steel_machined", cylinder((OX / 2 + 1, y - 14, 853), (OX / 2 + 1, y + 14, 853), 5, n=12), 40)
    # padlock tab on the -Y side
    mb.add("steel_zinc", box((0, -(hy + 2), 826), (34, 4, 46), bevel=1), 20)
    mb.add("paint_black", cylinder((0, -(hy + 4), 812), (0, -(hy + 3), 812), 7, n=16), 40)
    _sign_png("qc_hold_sign.png", (880, 480), ["REJECT \u2013", "HOLD FOR QC"], (245, 245, 240), (170, 15, 12))
    mb.add("label_white", box((-(hx + 0.8), 0, 718), (1.6, D - 50, 112)), 0)
    _plate_quad(mb, "label", "qc_hold_sign.png", "-x", -(hx + 2.2), (0.0, 718.0), D - 62, 104.0)
    mb.solid((-W / 2, -D / 2, 590), (W / 2, D / 2, 600))  # stand top
    mb.solid((-hx, -hy, 600), (hx, hy, 606))
    for s in (-1, 1):
        mb.solid((s * (hx - t / 2) - t / 2, -hy, 606), (s * (hx - t / 2) + t / 2, hy, 830))
        mb.solid((-hx, s * (hy - t / 2) - t / 2, 606), (hx, s * (hy - t / 2) + t / 2, 830))
        mb.solid((s * (OX / 2 + rx / 2) - rx / 2, -D / 2, 830), (s * (OX / 2 + rx / 2) + rx / 2, D / 2, 850))
        mb.solid((-OX / 2, s * (OY / 2 + ry / 2) - ry / 2, 830), (OX / 2, s * (OY / 2 + ry / 2) + ry / 2, 850))
    return mb


def mould_temp_controller():
    """Wheeled mould temperature controller, 600 x 400 x 900; controls on +X, hose stubs on -X."""
    mb = MB()
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 240, sy * 150
            mb.add("rubber_black", cylinder((x, y - 18, 45), (x, y + 18, 45), 45, n=28), 40)
            mb.add("steel_zinc", box((x, y, 88), (60, 56, 30), bevel=2), 20)
    mb.add("paint_offwhite", box((0, 0, 470), (600, 400, 740), bevel=18), 25)
    mb.add("paint_blue", box((0, 0, 861), (600, 400, 46), bevel=10), 20)
    for y in (-150, 150):
        mb.add("paint_black", box((-240, y, 890), (20, 20, 20), bevel=3), 20)
    mb.add("paint_black", cylinder((-240, -160, 890), (-240, 160, 890), 10, n=14), 40)
    mb.add("paint_black", box((300.5, -60, 720), (1, 200, 120)), 0)
    mb.add("hmi_screen", box((301.2, -60, 720), (0.6, 170, 90)), 0)
    mb.add("button_green", cylinder((300, 110, 750), (312, 110, 750), 18, n=16), 40)
    mb.add("button_red", cylinder((300, 110, 690), (312, 110, 690), 18, n=16), 40)
    for z in np.arange(200, 420, 30):
        mb.add("paint_darkgrey", box((300.5, 0, z), (1.5, 300, 10)), 0)
    for y, mat in ((-90, "paint_red"), (90, "paint_blue")):
        mb.add("chrome", cylinder((-300, y, 300), (-345, y, 300), 22, n=20), 40)
        mb.add(mat, cylinder((-330, y, 300), (-350, y, 300), 27, n=20), 40)
        mb.add("rubber_black", tube([(-345, y, 300), (-400, y, 292), (-430, y, 250), (-440, y, 160)], 19, n=14), 50)
    return mb


def hopper_loader():
    """Vacuum hopper loader: ~300 dia x 500 can on a tripod stand, flexible material hose."""
    mb = MB()
    for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6):
        c, s = math.cos(a), math.sin(a)
        mb.add("steel_powder_grey", box_between((190 * c, 190 * s, 14), (105 * c, 105 * s, 420), 30, 30), 20)
        mb.add("rubber_black", cylinder((190 * c, 190 * s, 0), (190 * c, 190 * s, 16), 26, n=16), 40)
    mb.add("steel_powder_grey", tube([(130 * math.cos(a), 130 * math.sin(a), 420)
                                      for a in np.linspace(0, 2 * np.pi, 36, endpoint=False)], 14, n=10, closed=True), 50)
    mb.add("aluminium", cylinder((0, 0, 340), (0, 0, 470), 45, r1=150, n=36), 40)
    mb.add("aluminium", cylinder((0, 0, 470), (0, 0, 760), 150, n=36), 40)
    mb.add("steel_zinc", cylinder((0, 0, 752), (0, 0, 776), 160, n=36), 40)
    mb.add("paint_blue", cylinder((0, 0, 776), (0, 0, 870), 115, r1=100, n=32), 40)
    mb.add("paint_darkgrey", cylinder((0, 0, 870), (0, 0, 900), 70, n=24), 40)
    mb.add("glass", box((0, -150, 600), (50, 6, 120)), 0)
    mb.add("steel_zinc", cylinder((0, 0, 300), (0, 0, 345), 48, n=24), 40)  # outlet
    P = [(140, 0, 700), (210, 0, 705), (270, 0, 660), (290, 0, 540), (300, 0, 250), (330, 0, 90),
         (400, 0, 40), (520, 0, 34)]
    mb.add("rubber_black", tube(P, 30, n=16), 50)
    for p in P[1:-1]:
        mb.add("steel_zinc", sphere(p, 32, n=10, scale=(1, 1, 0.35)), 40)
    return mb


def resin_gaylord():
    """Octagonal cardboard resin box on a pallet, open top, pickup wand."""
    mb = MB()
    for y in (-525, 0, 525):
        mb.add("wood", box((0, y, 61), (1150, 100, 78), bevel=3), 20)
        mb.add("wood", box((0, y, 11), (1150, 100, 22), bevel=2), 20)
    for x in np.linspace(-515, 515, 7):
        mb.add("wood", box((x, 0, 111), (120, 1150, 22), bevel=2), 20)
    a, c = 565.0, 250.0  # half across flats, half straight side
    P = np.array([(c, -a), (a, -c), (a, c), (c, a), (-c, a), (-a, c), (-a, -c), (-c, -a)])
    for i in range(8):
        p0, p1 = P[i], P[(i + 1) % 8]
        d = p1 - p0
        n = np.array([d[1], -d[0]]) / np.linalg.norm(d)
        q0, q1 = p0 - n * 4, p1 - n * 4
        mb.add("cardboard", box_between((*q0, 560), (*q1, 560), 8, 876), 20)
        mb.add("paint_darkgrey", box_between((*(p0 - n * 2), 880), (*(p1 - n * 2), 880), 6, 30), 20)  # strap
    mb.add("cardboard", extrude_convex(P, 122, 128), 20)
    mb.add("resin_pellets", extrude_convex(P * 0.97, 128, 860), 20)
    mb.add("label_white", box((0, -a - 0.5, 620), (300, 1, 200)), 0)
    for i, w in enumerate((240, 190, 220, 140)):
        mb.add("paint_black", box((0, -a - 1.2, 680 - 38 * i), (w, 0.4, 14)), 0)
    mb.add("aluminium", cylinder((150, 80, 700), (260, 140, 1330), 22, n=20), 40)
    mb.add("paint_blue", cylinder((245, 132, 1250), (262, 141, 1340), 30, n=20), 40)
    mb.add("rubber_black", tube([(262, 141, 1335), (280, 150, 1420), (360, 170, 1450), (480, 190, 1400),
                                 (640, 200, 1250), (660, 200, 900)], 28, n=14), 50)
    return mb


def work_instruction_board():
    """Work-instruction stand, 900 wide x 1700 tall; white board face toward +X."""
    mb = MB()
    for s in (-1, 1):
        mb.add("aluminium", box((-20, s * 432, 865), (36, 36, 1670), bevel=4), 20)
        mb.add("steel_powder_grey", box((0, s * 432, 45), (500, 50, 30), bevel=4), 20)
        for x in (-220, 220):
            mb.add("rubber_black", cylinder((x, s * 432, 0), (x, s * 432, 32), 22, n=16), 40)
    mb.add("aluminium", box((-20, 0, 300), (30, 830, 30), bevel=3), 20)
    mb.add("aluminium", box((0, 0, 1225), (24, 900, 950), bevel=4), 20)
    mb.add("paint_white", box((12.6, 0, 1225), (1.2, 860, 910)), 0)
    mb.add("paint_blue", box((13.6, 0, 1640), (0.6, 840, 60)), 0)
    rng = np.random.default_rng(7)
    for y in (280, 0, -280):
        mb.add("label_white", box((14, y, 1280), (0.8, 250, 350)), 0)
        mb.add("steel_powder_grey", box((14.6, y, 1380), (0.6, 210, 110)), 0)
        for z in np.arange(1290, 1130, -24):
            w = float(rng.uniform(130, 210))
            mb.add("paint_black", box((14.6, y + (210 - w) / 2, z), (0.6, w, 7)), 0)
        for dz in (185,):
            mb.add("brake_red", cylinder((14, y, 1280 + dz), (22, y, 1280 + dz), 14, n=16), 40)
    mb.add("aluminium", box((28, 0, 770), (44, 700, 14), bevel=3), 20)
    return mb


# --------------------------------------------------------------------------- interface checks


def _verts(mb):
    return np.vstack([p[0] for pcs in mb.parts.values() for p in pcs] +
                     [np.asarray(t["V"], float) for t in mb.textured])


def verify(name, mb):
    """Assert the numbers other code depends on (mm)."""
    V = _verts(mb)
    lo, hi = V.min(0), V.max(0)
    if name == "belt_conveyor_spk":
        q = V[(V[:, 0] >= 0.01) & (V[:, 0] <= 800) & (np.abs(V[:, 1]) < 350)]
        assert q[:, 2].max() <= BELT_TOP + 1e-6, q[:, 2].max()
        assert np.abs(V[:, 1]).max() <= 410 + 1e-6 and abs(lo[2]) < 1e-6 and abs(lo[0] + 20) < 1e-6
        assert abs(hi[0] - 4900) < 1.0 and abs(hi[2] - 799) < 1e-6, hi
    elif name == "imm_part_takeout":
        assert abs(lo[2] - 950) < 1e-6, lo
    elif name == "print_apply_labeler":
        assert np.abs(V[:, :2]).max() <= 80 + 1e-6, "base must stay inside 160 x 160"
        E = []
        for pcs in mb.parts.values():
            for pv, pf, _ in pcs:
                for i, j in ((0, 1), (1, 2), (2, 0)):
                    a, b = pv[pf[:, i]], pv[pf[:, j]]
                    E += [a + (b - a) * t for t in np.linspace(0, 1, 21)]
        E = np.vstack(E)
        up = E[E[:, 2] > 50.01]
        assert np.abs(up[:, :2]).max() <= 80 + 1e-6, np.abs(up[:, :2]).max(0)
        assert abs(hi[2] - 800) < 1e-6, hi
    elif name == "auto_pack_bin":
        assert np.allclose(lo, [-600, -500, 0]) and np.allclose(hi, [600, 500, BIN_H]), (lo, hi)
    elif name.startswith("speaker_tray"):
        assert abs(lo[2]) < 1e-6 and np.abs(V[:, 1]).max() <= 180, (lo, hi)
        assert abs(hi[2] - TRAY_PITCH) < 1e-6, hi
    elif name in ("mid_fence_panel", "mid_fence_gate"):
        hw = 500 if name == "mid_fence_panel" else 1000
        assert abs(lo[0] + hw) < 1e-6 and abs(hi[0] - hw) < 1e-6 and abs(hi[2] - 1200) < 1e-6, (lo, hi)
    else:
        verify_spk(name, mb, V, lo, hi)


def _tri_boxes(mb):
    """(lo, hi) of every visual triangle."""
    T = np.vstack([p[0][p[1]] for pcs in mb.parts.values() for p in pcs])
    return T.min(1), T.max(1)


def _clear_of(boxes_lo, boxes_hi, lo, hi):
    """True if no box overlaps the open region lo..hi."""
    return not ((boxes_lo < np.asarray(hi) - 0.01) & (boxes_hi > np.asarray(lo) + 0.01)).all(1).any()


SPK_NAMES = {"imm_spk_rh", "imm_spk_platen", "mould_spk_a", "mould_spk_b", "mould_spk2_a", "mould_spk2_b", "mould_strap", "mould_rack", "imm_takeout_spk", "belt_conveyor_spk_short", "guard_fence_panel_w1045", "guard_fence_panel_w740", "guard_fence_panel_w1400", "guard_fence_panel_w650",
             "guard_fence_panel_w1270", "guard_fence_panel_w300", "guard_fence_door_w1000", "tunnel_guard_spk",
             "safety_scanner_post", "regrind_bin_spk", "qc_hold_tote_stand", "mould_temp_controller", "hopper_loader",
             "resin_gaylord", "floor_tape_green_5m", "work_instruction_board"}


def verify_spk(name, mb, V, lo, hi):
    if name not in SPK_NAMES:
        return

    def near(a, b, tol=1e-6):
        assert np.allclose(a, b, atol=tol), (name, a, b)

    for blo, bhi in mb.static:
        assert (bhi > blo).all(), (name, blo, bhi)
    slo = np.array([b[0] for b in mb.static]) if mb.static else np.zeros((0, 3))
    shi = np.array([b[1] for b in mb.static]) if mb.static else np.zeros((0, 3))
    if name == "imm_spk_rh":
        near([lo[0], hi[0]], [-2150, 2400], 1.0)
        near(lo[2], 0)
        assert hi[2] <= 2300 + 1e-6, hi
        scr = np.vstack([p[0] for p in mb.parts["hmi_screen"]])
        assert scr[:, 1].max() < -650, "operator panel not on -Y"
        black = [p[0] for p in mb.parts["paint_black"]]
        tlo, thi = _tri_boxes(mb)
        assert _clear_of(tlo, thi, (-305, -180, 2076), (55, 180, 2300)), "flange area on the fixed platen is covered"
    elif name == "imm_takeout_spk":
        near(lo[2], 950)
        tips = V[V[:, 2] < 950.001]
        seen = 0
        for y in (1230.0, 1670.0):
            for x in (15.0, 195.0, 375.0, 555.0):
                q = tips[(np.abs(tips[:, 0] - x) < 60) & (np.abs(tips[:, 1] - y) < 60)]
                assert len(q), (name, "no cup", x, y)
                near((q.min(0) + q.max(0)) / 2, (x, y, 950), 0.01)
                seen += len(q)
        assert len(tips) == seen
        assert hi[1] >= 1900, hi
    elif name == "belt_conveyor_spk_short":
        q = V[(V[:, 0] >= 0.01) & (V[:, 0] <= 800) & (np.abs(V[:, 1]) < 350)]
        assert q[:, 2].max() <= BELT_TOP + 1e-6, q[:, 2].max()
        assert np.abs(V[:, 1]).max() <= 410 + 1e-6 and abs(lo[2]) < 1e-6 and abs(lo[0] + 20) < 1e-6
        assert abs(hi[0] - 3400) < 1.0 and abs(hi[2] - SPK_EYE_TOP) < 1e-6, hi
    elif name.startswith("guard_fence_panel_w") or name == "guard_fence_door_w1000":
        w = float(name.rsplit("_w", 1)[1])
        near([lo[0], hi[0]], [-w / 2, w / 2])
        near(lo[2], 0)
        near(hi[2], 2006, 10)
        assert len(mb.static) == 1
    elif name == "tunnel_guard_spk":
        near([lo[0], hi[0]], [0, 850])
        near(hi[2], 895)
        tlo, thi = _tri_boxes(mb)
        # clear opening: |y| < 420 from below the belt top up to the roof underside (and no belt clash)
        assert _clear_of(tlo, thi, (-1, -420, 0), (851, 420, 889)), "opening obstructed"
        assert _clear_of(slo, shi, (-1, -420, 0), (851, 420, 889))
        low = V[(V[:, 2] < 889 - 0.01)]
        near(np.abs(low[:, 1]).min(), 420)
        near(V[(np.abs(V[:, 1]) < 400)][:, 2].min(), 889)
        assert len(mb.static) == 3
    elif name == "safety_scanner_post":
        near(lo[2], 0)
        near(hi[2], 450)
        assert not mb.static
    elif name == "regrind_bin_spk":
        near([lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]], [-100, 100, -130, 130, 0, 750])
        assert _clear_of(slo, shi, (-75, -100, 16), (75, 100, 2000)), "drop column blocked"
    elif name == "qc_hold_tote_stand":
        near([lo[0], hi[0], lo[1], hi[1], lo[2]], [-90, 90, -130, 130, 0])
        lid = [p[0] for p in mb.parts["paint_red"] if p[0][:, 2].max() > 849]
        near(max(q[:, 2].max() for q in lid), 850)
        llo = np.array([q.min(0) for q in lid])
        lhi = np.array([q.max(0) for q in lid])
        for blo, bhi in ((llo, lhi), (slo, shi)):
            assert _clear_of(blo, bhi, (-70, -110, 606.0), (70, 110, 2000)), "lid opening blocked"
        ring = np.vstack(lid)
        near([ring[ring[:, 0] > 0, 0].min(), np.abs(ring[np.abs(ring[:, 0]) < 71, 1]).min()], [70, 110])
    elif name == "floor_tape_green_5m":
        near([lo[0], hi[0], hi[1] - lo[1]], [0, 5000, 50])
    elif name in ("mould_temp_controller", "hopper_loader", "resin_gaylord", "work_instruction_board"):
        near(lo[2], 0, 0.5)


NEW_JOBS = {
    "belt_conveyor_spk": lambda: (belt_conveyor(4900.0), None, None,
                                  "Origin: floor, belt centre line at the pick end; runs along +X. Belt top z=0.769."),
    "imm_part_takeout": lambda: (part_takeout(), None, None,
                                  "Origin: floor below the mounting pillar. Traverse along +Y; vacuum cup tips at (-0.435, 1.55, 0.95)."),
    "auto_pack_bin": lambda: (auto_pack_bin(), None, None,
                              "Origin: floor centre; 1.2 (X) x 1.0 (Y) returnable bulk bin, drop door on +Y, inner floor z=0.15."),
    "print_apply_labeler": lambda: (print_apply_labeler(), None, None,
                                    "Origin: floor centre; tamp pad top at z=0.800."),
    "tray_labeler": lambda: (tray_labeler(), None, None, "Origin: floor centre; applicator pad toward +X."),
    "mid_fence_panel": lambda: (mid_fence_panel(), None, None, "Origin: floor centre; panel in the XZ plane, 1.0 wide, 1.2 high."),
    "mid_fence_gate": lambda: (mid_fence_gate(), None, None, "Origin: floor centre; closed double-leaf gate in the XZ plane."),
    "oee_display": lambda: (oee_display(), None, None, "Origin: floor centre of the pedestal; screen faces +X."),
    "oee_bar_green": lambda: (oee_bar("green"), None, None, "Origin: centre of the bar's +Y end."),
    "oee_bar_blue": lambda: (oee_bar("blue"), None, None, "Origin: centre of the bar's +Y end."),
    "oee_bar_amber": lambda: (oee_bar("amber"), None, None, "Origin: centre of the bar's +Y end."),
    "pallet_jack": lambda: (pallet_jack(), None, None, "Origin: floor midway between the fork tips; pump unit toward -X."),
    # speaker cell
    "imm_spk_rh": lambda: (lambda mb, meta: (mb, None, meta,
        "Origin: fixed-platen floor point. -X clamp end (x -2.15), +X injection end (x +2.40), -Y operator side "
        "(HMI). Mould centre (-0.552, 0, 1.5). Take-out mounting pad on the fixed platen at (-0.125, 0, 2.075)."))(
        *moulding_machine_spk_rh()),
    "mould_spk_a": lambda: (mould_half("a"), None, None, "Speaker mould 1, cavity half (fixed side), origin parting-plane centre; +X to the fixed platen."),
    "mould_spk_b": lambda: (mould_half("b"), None, None, "Speaker mould 1, core half (moving side), origin parting-plane centre; -X to the moving platen."),
    "mould_spk2_a": lambda: (mould_half("a", "paint_orange"), None, None, "Speaker mould 2 (orange tag), cavity half."),
    "mould_spk2_b": lambda: (mould_half("b", "paint_orange"), None, None, "Speaker mould 2 (orange tag), core half."),
    "mould_strap": lambda: (mould_strap(), None, None, "Strap plates across a closed mould's top, origin parting-plane centre."),
    "mould_rack": lambda: (mould_rack(), None, None, "Mould staging stand (crane set-down, deck top z 0.235, bays at y +/-0.65) with a storage rack toward -X; origin floor centre of the stand."),
    "imm_spk_platen": lambda: (moulding_machine_spk_rh()[0].moving, None, None,
        "Moving platen, mould B half (core) and parting face of imm_spk_rh, closed. Same origin as imm_spk_rh; the "
        "press service slides it along -X (machine axis) by the opening stroke."),
    "imm_takeout_spk": lambda: (takeout_spk(), None, None,
                                "Origin: floor below the mounting pillar. Traverse along +Y; 8 bellows cup tips "
                                "(4 x 2) at x 0.015/0.195/0.375/0.555, y 1.23/1.67, z 0.95; vertical axis x 0.435, y 1.45."),
    "belt_conveyor_spk_short": lambda: (belt_conveyor_spk_short(), None, None,
                                        "Origin: floor, belt centre line at the pick end; runs along +X to 2.7. Belt top "
                                        "z=0.769. Photo-eyes: belt full at x 1.85 (+Y), one per lane at x 0.07."),
    "guard_fence_panel_w1400": lambda: (fence_cut(1400), None, None, "Origin: floor centre; panel in the XZ plane, 1.40 overall."),
    "tunnel_header_mesh": lambda: (header_mesh(), None, None, "Origin: bottom centre; mesh panel in the XZ plane, 0.91 wide, 1.105 tall."),
    "guard_fence_panel_w650": lambda: (fence_cut(650), None, None, "Origin: floor centre; panel in the XZ plane, 0.65 overall."),
    "guard_fence_panel_w1270": lambda: (fence_cut(1270), None, None, "Origin: floor centre; panel in the XZ plane, 1.27 overall."),
    "guard_fence_panel_w300": lambda: (fence_cut(300), None, None, "Origin: floor centre; panel in the XZ plane, 0.30 overall."),
    "guard_fence_panel_w1045": lambda: (fence_cut(1045), None, None, "Origin: floor centre; panel in the XZ plane, 1.045 overall."),
    "guard_fence_panel_w740": lambda: (fence_cut(740), None, None, "Origin: floor centre; panel in the XZ plane, 0.74 overall."),
    "guard_fence_door_w1000": lambda: (guard_fence_door(), None, None,
                                       "Origin: floor centre; closed door in the XZ plane, 1.0 overall. Outside face -Y; "
                                       "hinge on -X, latch and interlock switch on +X."),
    "tunnel_guard_spk": lambda: (tunnel_guard(), None, None,
                                 "Origin: station end, belt centre line, floor; runs +X 0.85. Opening |y|<0.42 from "
                                 "belt top 0.769 to 0.889."),
    "safety_scanner_post": lambda: (safety_scanner_post(), None, None, "Origin: floor centre; scanner window faces +X."),
    "regrind_bin_spk": lambda: (regrind_bin_spk(), None, None,
                                "Origin: floor centre; 0.30 x 0.26 bin, funnel mouth top z 0.75, plate on -X."),
    "qc_hold_tote_stand": lambda: (qc_hold_tote_stand(), None, None,
                                   "Origin: floor centre; 0.22 (X) x 0.30 (Y), lid top z 0.85 with a 0.15 (X) x 0.23 (Y) opening, plate on -X."),
    "mould_temp_controller": lambda: (mould_temp_controller(), None, None, "Origin: floor centre; controls on +X, hoses on -X."),
    "hopper_loader": lambda: (hopper_loader(), None, None, "Origin: floor below the can axis; hose runs off toward +X."),
    "resin_gaylord": lambda: (resin_gaylord(), None, None, "Origin: floor centre of the pallet; label on -Y, wand hose toward +X."),
    "floor_tape_green_5m": lambda: (aisle_tape(5000, mat="tape_green"), None, None,
                                    "Origin: strip start on the centre line at floor level; runs along +X."),
    "work_instruction_board": lambda: (work_instruction_board(), None, None, "Origin: floor centre; board face toward +X."),
}


# --------------------------------------------------------------------------- CC0 detail textures
# Each material in a family gets box-projected UVs and the textures baked by
# assets/textures_cc0.py (ambientCG, CC0): a detail map tinted by the base colour,
# a normal map and a roughness map. tile = metres per texture repeat.
FAMILY_TILE = {"block": 1.2, "paint": 1.2, "metal": 0.5, "plastic": 0.6, "rubber": 0.4, "fabric": 0.12, "steelsheet": 1.0}
FAMILY_OF = {}
for _n in ("paint_offwhite", "paint_darkgrey", "paint_black", "paint_yellow", "paint_white", "paint_orange",
           "paint_red", "paint_blue", "brake_red", "mesh_dark", "tape_yellow", "tape_black", "tape_green"):
    FAMILY_OF[_n] = "paint"
for _n in ("aluminium", "rivet", "steel_zinc", "steel_machined", "chrome", "heater_band", "heatsink", "reflective"):
    FAMILY_OF[_n] = "metal"
for _n in ("pp_black", "pp_flash", "pp_sleeve_grey", "pallet_black", "bin_plastic", "bin_rib", "hardhat_white"):
    FAMILY_OF[_n] = "plastic"
for _n in ("rubber_black", "belt_rubber", "glove_grey"):
    FAMILY_OF[_n] = "rubber"
for _n in ("fabric_blue", "fabric_hem", "cloth_navy", "hivis"):
    FAMILY_OF[_n] = "fabric"
FAMILY_OF["steel_powder_grey"] = "steelsheet"
TEXTURED = os.environ.get("ASSET_TEXTURES", "1") != "0"


def box_uv(V, F, tile):
    """faceVarying UVs: each triangle projected on the plane of its dominant normal axis (metres / tile)."""
    P = V[F]  # (n, 3, 3) metres
    n = np.abs(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))
    ax = n.argmax(1)
    keep = np.array([[1, 2], [0, 2], [0, 1]])[ax]  # drop the dominant axis
    uv = np.take_along_axis(P, keep[:, None, :].repeat(3, 1), axis=2) / tile
    return uv.reshape(-1, 2).astype(np.float32)


def _tex(stage, base, name, fname, raw, st, scale=None, bias=None, out="rgb"):
    t = UsdShade.Shader.Define(stage, f"{base}/{name}")
    t.CreateIdAttr("UsdUVTexture")
    t.CreateInput("file", Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath(f"./textures/{fname}"))
    t.CreateInput("sourceColorSpace", Sdf.ValueTypeNames.Token).Set("raw" if raw else "sRGB")
    t.CreateInput("wrapS", Sdf.ValueTypeNames.Token).Set("repeat")
    t.CreateInput("wrapT", Sdf.ValueTypeNames.Token).Set("repeat")
    t.CreateInput("st", Sdf.ValueTypeNames.Float2).ConnectToSource(st.ConnectableAPI(), "result")
    if scale is not None:
        t.CreateInput("scale", Sdf.ValueTypeNames.Float4).Set(Gf.Vec4f(*scale))
    if bias is not None:
        t.CreateInput("bias", Sdf.ValueTypeNames.Float4).Set(Gf.Vec4f(*bias))
    t.CreateOutput(out, Sdf.ValueTypeNames.Float3 if out == "rgb" else Sdf.ValueTypeNames.Float)
    return t


def _mat_textured(stage, path, name, fam, prefix="tex_", normal_strength=0.7, rough_amp=0.4, tint=True):
    spec = MATS[name] if name in MATS else {"c": (1, 1, 1), "r": 0.6}
    base = f"{path}/{name}"
    mat = UsdShade.Material.Define(stage, base)
    st = UsdShade.Shader.Define(stage, base + "/stReader")
    st.CreateIdAttr("UsdPrimvarReader_float2")
    st.CreateInput("varname", Sdf.ValueTypeNames.String).Set("st")
    st.CreateOutput("result", Sdf.ValueTypeNames.Float2)
    sh = UsdShade.Shader.Define(stage, base + "/PreviewSurface")
    sh.CreateIdAttr("UsdPreviewSurface")
    c = spec["c"]
    if tint:
        d = _tex(stage, base, "Detail", f"{prefix}{fam}_d.jpg", True, st, scale=(c[0] / 0.85, c[1] / 0.85, c[2] / 0.85, 1))
    else:
        d = _tex(stage, base, "Detail", f"{prefix}{fam}_d.jpg", False, st)
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).ConnectToSource(d.ConnectableAPI(), "rgb")
    a = normal_strength
    nt = _tex(stage, base, "Normal", f"{prefix}{fam}_n.jpg", True, st, scale=(2 * a, 2 * a, 2, 1), bias=(-a, -a, -1, 0))
    sh.CreateInput("normal", Sdf.ValueTypeNames.Normal3f).ConnectToSource(nt.ConnectableAPI(), "rgb")
    r0 = float(spec.get("r", 0.5))
    rt = _tex(stage, base, "Rough", f"{prefix}{fam}_r.jpg", True, st, scale=(rough_amp,) * 4,
              bias=(r0 - 0.5 * rough_amp,) * 4, out="r")
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).ConnectToSource(rt.ConnectableAPI(), "r")
    sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(float(spec.get("m", 0.0)))
    if "opacity" in spec:
        sh.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(float(spec["opacity"]))
    if "e" in spec:
        sh.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*spec["e"]))
    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    return mat


# --------------------------------------------------------------------------- writer


def _mat(stage, path, name):
    spec = MATS[name]
    mat = UsdShade.Material.Define(stage, f"{path}/{name}")
    sh = UsdShade.Shader.Define(stage, f"{path}/{name}/PreviewSurface")
    sh.CreateIdAttr("UsdPreviewSurface")
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*spec["c"]))
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(float(spec.get("r", 0.5)))
    sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(float(spec.get("m", 0.0)))
    if "opacity" in spec:
        sh.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(float(spec["opacity"]))
    if "e" in spec:
        sh.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*spec["e"]))
    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    return mat


def _textured(stage, name, t):
    """Flat textured panel with primvars:st and a UsdUVTexture from ./textures/."""
    V = (np.asarray(t["V"], float) * MM).astype(np.float32)
    Q = np.asarray(t["Q"], np.int32).reshape(-1, 4)
    path = f"/{name}/Geom/{t['name']}"
    mesh = UsdGeom.Mesh.Define(stage, path)
    mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(V))
    mesh.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(Q), 4, np.int32)))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(Q.ravel()))
    n = np.cross(V[Q[0, 1]] - V[Q[0, 0]], V[Q[0, 2]] - V[Q[0, 0]])
    n /= np.linalg.norm(n)
    mesh.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(np.tile(n, (len(V), 1)).astype(np.float32)))
    mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
    mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
    mesh.CreateExtentAttr(Vt.Vec3fArray([Gf.Vec3f(*V.min(0).tolist()), Gf.Vec3f(*V.max(0).tolist())]))
    st = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray, UsdGeom.Tokens.vertex)
    st.Set(Vt.Vec2fArray.FromNumpy(np.asarray(t["uv"], np.float32)))
    base = f"/{name}/Looks/{t['name']}"
    mat = UsdShade.Material.Define(stage, base)
    reader = UsdShade.Shader.Define(stage, base + "/stReader")
    reader.CreateIdAttr("UsdPrimvarReader_float2")
    reader.CreateInput("varname", Sdf.ValueTypeNames.String).Set("st")
    tex = UsdShade.Shader.Define(stage, base + "/Texture")
    tex.CreateIdAttr("UsdUVTexture")
    tex.CreateInput("file", Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath(f"./textures/{t['png']}"))
    tex.CreateInput("sourceColorSpace", Sdf.ValueTypeNames.Token).Set("sRGB")
    tex.CreateInput("wrapS", Sdf.ValueTypeNames.Token).Set("clamp")
    tex.CreateInput("wrapT", Sdf.ValueTypeNames.Token).Set("clamp")
    tex.CreateInput("st", Sdf.ValueTypeNames.Float2).ConnectToSource(reader.ConnectableAPI(), "result")
    tex.CreateOutput("rgb", Sdf.ValueTypeNames.Float3)
    sh = UsdShade.Shader.Define(stage, base + "/PreviewSurface")
    sh.CreateIdAttr("UsdPreviewSurface")
    lit = t.get("lit", False)  # lit: a printed sign (diffuse); otherwise a self-lit screen (emissive)
    diffuse = sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f)
    if lit:
        diffuse.ConnectToSource(tex.ConnectableAPI(), "rgb")
    else:
        diffuse.Set(Gf.Vec3f(0.004, 0.004, 0.005))
        sh.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).ConnectToSource(tex.ConnectableAPI(), "rgb")
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.9)
    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat)


def write_usd(name, mb, doc, physics=None, attrs=None):
    path = OUT / f"{name}.usda"
    if path.exists():
        path.unlink()
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    root = UsdGeom.Xform.Define(stage, f"/{name}")
    rp = root.GetPrim()
    stage.SetDefaultPrim(rp)
    Usd.ModelAPI(rp).SetKind(Kind.Tokens.component)
    rp.SetDocumentation(doc)
    stage.GetRootLayer().documentation = f"{name}: procedural asset from assets/build_assets.py. {doc}"
    UsdGeom.Scope.Define(stage, f"/{name}/Looks")
    UsdGeom.Scope.Define(stage, f"/{name}/Geom")
    for mname, pieces in sorted(mb.parts.items()):
        Vs, Fs, Ns, off = [], [], [], 0
        for V, F, ang in pieces:
            V2, F2, N2 = auto_smooth(V, F, ang)
            Vs.append(V2)
            Fs.append(F2 + off)
            Ns.append(N2)
            off += len(V2)
        V = np.round(np.vstack(Vs) * MM, 5).astype(np.float32)
        F = np.vstack(Fs).astype(np.int32)
        N = np.round(np.vstack(Ns), 3).astype(np.float32)
        mesh = UsdGeom.Mesh.Define(stage, f"/{name}/Geom/{mname}")
        mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(V))
        mesh.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(F), 3, np.int32)))
        mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(F.ravel()))
        mesh.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(N))
        mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
        mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
        mesh.CreateOrientationAttr(UsdGeom.Tokens.rightHanded)
        mesh.CreateDoubleSidedAttr(bool(MATS[mname].get("double", False)))
        mesh.CreateExtentAttr(Vt.Vec3fArray([Gf.Vec3f(*V.min(0).tolist()), Gf.Vec3f(*V.max(0).tolist())]))
        mesh.CreateDisplayColorPrimvar().Set(Vt.Vec3fArray([Gf.Vec3f(*MATS[mname]["c"])]))
        fam = FAMILY_OF.get(mname) if TEXTURED else None
        if fam:
            uv = box_uv(V, F, FAMILY_TILE[fam])
            pv = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray, UsdGeom.Tokens.faceVarying)
            pv.Set(Vt.Vec2fArray.FromNumpy(np.round(uv, 3)))
            mat = _mat_textured(stage, f"/{name}/Looks", mname, fam)
        else:
            mat = _mat(stage, f"/{name}/Looks", mname)
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat)
    for t in mb.textured:
        _textured(stage, name, t)
    for i, (clo, chi) in enumerate(mb.static):
        lo, hi = clo * MM, chi * MM
        cube = UsdGeom.Cube.Define(stage, f"/{name}/Collider_{i:02d}")
        cube.CreateSizeAttr(1.0)
        cube.CreateExtentAttr(Vt.Vec3fArray([Gf.Vec3f(-0.5, -0.5, -0.5), Gf.Vec3f(0.5, 0.5, 0.5)]))
        cube.AddTranslateOp().Set(Gf.Vec3d(*((lo + hi) / 2).tolist()))
        cube.AddScaleOp().Set(Gf.Vec3f(*(hi - lo).tolist()))
        cube.CreatePurposeAttr(UsdGeom.Tokens.guide)
        UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
    if physics:
        lo, hi = getattr(mb, "collider", None) or mb.bounds()
        lo, hi = lo * MM, hi * MM
        UsdPhysics.RigidBodyAPI.Apply(rp)
        UsdPhysics.MassAPI.Apply(rp).CreateMassAttr(float(physics["mass"]))
        cube = UsdGeom.Cube.Define(stage, f"/{name}/Collider")
        cube.CreateSizeAttr(1.0)
        cube.CreateExtentAttr(Vt.Vec3fArray([Gf.Vec3f(-0.5, -0.5, -0.5), Gf.Vec3f(0.5, 0.5, 0.5)]))
        cube.AddTranslateOp().Set(Gf.Vec3d(*((lo + hi) / 2).tolist()))
        cube.AddScaleOp().Set(Gf.Vec3f(*(hi - lo).tolist()))
        cube.CreatePurposeAttr(UsdGeom.Tokens.guide)
        UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
        rp.CreateAttribute("machineTending:aFaceTopZ", Sdf.ValueTypeNames.Float).Set(float(hi[2]))
    for k, v in (attrs or {}).items():
        if isinstance(v, list):
            rp.CreateAttribute(k, Sdf.ValueTypeNames.Float3Array).Set(Vt.Vec3fArray([Gf.Vec3f(*(np.array(p) * MM).tolist()) for p in v]))
        elif isinstance(v, tuple):
            rp.CreateAttribute(k, Sdf.ValueTypeNames.Float3).Set(Gf.Vec3f(*(np.array(v) * MM).tolist()))
        else:
            rp.CreateAttribute(k, Sdf.ValueTypeNames.Float).Set(float(v) * MM)
    stage.GetRootLayer().Save()
    return path


BRANDS = re.compile(r"\b(tecpack|engel|arburg|krauss|haitian|sumitomo|nissei|husky|milacron|wittmann|toyota|ford|"
                    r"gm|tesla|bmw|audi|troax|philips|osram|cree)\b", re.I)


def check(path, is_part):
    stage = Usd.Stage.Open(str(path))
    root = stage.GetDefaultPrim()
    assert root and root.IsValid(), "no default prim"
    assert UsdGeom.GetStageMetersPerUnit(stage) == 1.0
    assert UsdGeom.GetStageUpAxis(stage) == UsdGeom.Tokens.z
    size = path.stat().st_size
    assert size < MAX_BYTES, f"{path.name} is {size} bytes"
    layer = stage.GetRootLayer()
    assert not layer.GetCompositionAssetDependencies(), "external references"
    assert not layer.subLayerPaths
    text = path.read_text()
    for tex in re.findall(r"@\./textures/([\w.-]+\.(?:png|jpg))@", text):
        assert (OUT / "textures" / tex).is_file(), tex
    assert "@" not in re.sub(r"@\./textures/[\w.-]+\.(?:png|jpg)@", "", text), "asset path found"
    assert not BRANDS.search(text), f"brand string in {path.name}: {BRANDS.search(text).group(0)}"
    phys = [p for p in stage.Traverse() if any(s.startswith("Physics") for s in p.GetAppliedSchemas())]
    if is_part:
        assert {p.GetName() for p in phys} == {root.GetName(), "Collider"}, phys
    else:  # static colliders only: guide boxes, no rigid body
        for pr in phys:
            assert pr.GetName().startswith("Collider_") and not pr.HasAPI(UsdPhysics.RigidBodyAPI), pr
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_])
    rng = cache.ComputeWorldBound(root).ComputeAlignedRange()
    lo, hi = np.array(rng.GetMin()), np.array(rng.GetMax())
    row = dict(name=path.stem, bytes=size, bbox_min_m=lo.round(4).tolist(), bbox_max_m=hi.round(4).tolist(),
               size_mm=((hi - lo) * 1000).round(1).tolist(),
               tris=int(sum((np.array(UsdGeom.Mesh(p).GetFaceVertexCountsAttr().Get()) - 2).sum()
                             for p in stage.Traverse() if p.IsA(UsdGeom.Mesh))))
    if phys and not is_part:
        row["static_colliders"] = len(phys)
    if is_part:
        col = UsdGeom.Cube(stage.GetPrimAtPath(root.GetPath().AppendChild("Collider")))
        ops = {op.GetOpName(): op.Get() for op in col.GetOrderedXformOps()}
        row["collider_mm"] = (np.array(ops["xformOp:scale"]) * 1000).round(1).tolist()
        row["collider_centre_mm"] = (np.array(ops["xformOp:translate"]) * 1000).round(1).tolist()
        row["mass_kg"] = UsdPhysics.MassAPI(root).GetMassAttr().Get()
        row["purpose"] = col.GetPurposeAttr().Get()
    for a in root.GetAttributes():
        if a.GetName().startswith("machineTending:"):
            v = a.Get()
            row[a.GetName()] = (len(v) if hasattr(v, "__len__") and not isinstance(v, Gf.Vec3f) else
                                (list(np.round(np.array(v), 4)) if isinstance(v, Gf.Vec3f) else round(float(v), 4)))
    return row


PART_DOC = ("Origin: footprint centre in XY, Z=0 at the lowest point of the part (B-side clip tips); "
            "+Z is the A (show) side. Rigid body with a guide-purpose box collider at the visual bounding box.")
BOX_DOC = "Origin: floor centre of the footprint; +X along the long side; Z up."


def write_floor():
    """floor_concrete: one quad over the bay floor (x -12..12, y -12..18 m) with the baked,
    non-repeating concrete from assets/textures_cc0.py. Sits 0.4 mm above the ground plane; no physics."""
    name, (x0, x1), (y0, y1) = "floor_concrete", (-12.0, 12.0), (-12.0, 18.0)
    path = OUT / f"{name}.usda"
    if path.exists():
        path.unlink()
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    root = UsdGeom.Xform.Define(stage, f"/{name}")
    stage.SetDefaultPrim(root.GetPrim())
    Usd.ModelAPI(root.GetPrim()).SetKind(Kind.Tokens.component)
    root.GetPrim().SetDocumentation("Origin: world origin. Baked CC0 concrete floor overlay, place at z 0.0004.")
    UsdGeom.Scope.Define(stage, f"/{name}/Looks")
    mesh = UsdGeom.Mesh.Define(stage, f"/{name}/Geom/floor")
    V = np.array([[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0]], np.float32)
    mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(V))
    mesh.CreateFaceVertexCountsAttr(Vt.IntArray([4]))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray([0, 1, 2, 3]))
    mesh.CreateNormalsAttr(Vt.Vec3fArray([Gf.Vec3f(0, 0, 1)] * 4))
    mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
    mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
    mesh.CreateExtentAttr(Vt.Vec3fArray([Gf.Vec3f(x0, y0, 0), Gf.Vec3f(x1, y1, 0)]))
    st = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray, UsdGeom.Tokens.vertex)
    st.Set(Vt.Vec2fArray([Gf.Vec2f(0, 0), Gf.Vec2f(1, 0), Gf.Vec2f(1, 1), Gf.Vec2f(0, 1)]))
    MATS.setdefault("floor_concrete", dict(c=(1, 1, 1), r=0.55))
    mat = _mat_textured(stage, f"/{name}/Looks", "floor_concrete", "floor", prefix="", normal_strength=1.0,
                        rough_amp=0.8, tint=False)
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat)
    stage.GetRootLayer().Save()
    return path


def build(names=None):
    OUT.mkdir(parents=True, exist_ok=True)
    if names is None or "floor_concrete" in names:
        print(write_floor())
        if names:
            names = [n for n in names if n != "floor_concrete"]
            if not names:
                return
    jobs = {
        "speaker_cover_L_a": lambda: (speaker_cover("L"), dict(mass=0.08), None, PART_DOC),
        "speaker_cover_R_a": lambda: (speaker_cover("R"), dict(mass=0.08), None, PART_DOC),
        "speaker_cover_L_b": lambda: (speaker_cover("L", flash=True), dict(mass=0.08), None, PART_DOC),
        "speaker_cover_L_c": lambda: (speaker_cover("L", missing_clips=[1, 4]), dict(mass=0.08), None, PART_DOC),
        "speaker_cover_R_b": lambda: (speaker_cover("R", flash=True), dict(mass=0.08), None, PART_DOC),
        "speaker_cover_R_c": lambda: (speaker_cover("R", missing_clips=[1, 4]), dict(mass=0.08), None, PART_DOC),
        "glove_box_door": lambda: (glove_box_door(), dict(mass=0.9), None, PART_DOC + " Hinge knuckles on -Y."),
        "door_panel_L": lambda: (door_panel(), dict(mass=2.4), None, PART_DOC + " +X rear, +Y up in the car."),
    }

    def boxjob(name, **kw):
        def f():
            mb, meta = pocket_box(name, **kw)
            return mb, None, meta, BOX_DOC + f" Pockets {kw.get('rows')} rows x {kw.get('cols')}, pitch {np.round(meta['pocket_pitch'], 1).tolist()} mm."
        return f

    jobs["pocket_box_door"] = boxjob("pocket_box_door", outer=(1200, 1000, 1060), rows=1, cols=7, pocket_depth_mm=640, cols_along="y")
    jobs["pocket_box_glove"] = boxjob("pocket_box_glove", outer=(1200, 1000, 900), rows=2, cols=10, pocket_depth_mm=300, cols_along="y")

    def cartjob():
        mb, meta = pocket_cart()
        return mb, None, meta, ("Origin: floor centre (wheel contact plane). Push handle at +X. Roll cart with a removable "
                                "tray: 4 rows (X, 137 mm) x 10 pockets (Y, 32 mm), 130 mm deep, for 190x120 parts on edge.")

    def trayjob(covers):
        def f():
            mb, meta = speaker_tray(covers)
            return mb, None, meta, ("Origin: bottom centre of the tray (underside of the feet); rows along X. Pocket floor "
                                    f"{TRAY_H:.0f} mm up, stacking pitch {TRAY_PITCH:.0f} mm." + (f" 40 {covers} covers." if covers else ""))
        return f

    jobs["pocket_cart_speaker"] = cartjob
    jobs["speaker_roll_cart"] = lambda: (roll_cart(), None, None, "Origin: floor centre; push handle at +X; deck 827 mm, no tray.")
    jobs["speaker_tray_empty"] = trayjob(None)
    jobs["speaker_tray_full_L"] = trayjob("L")
    jobs["speaker_tray_full_R"] = trayjob("R")
    for jname, fn in NEW_JOBS.items():
        jobs[jname] = fn

    def machjob():
        mb, meta = moulding_machine()
        return mb, None, meta, ("Origin: floor centre of the footprint. +X clamp end, -X injection end, -Y operator side "
                                "(HMI), part-drop chute out of +Y at the clamp end.")

    jobs["injection_moulding_machine"] = machjob
    jobs["highbay_light_round"] = lambda: (highbay_round(), None, None, "Origin: top of the hanging hook; hangs to -Z, emissive diffuser faces -Z.")
    jobs["linear_led_1200"] = lambda: (linear_led(), None, None, "Origin: top centre of the housing; hangs to -Z, emissive strip faces -Z.")
    jobs["floor_tape_yellow_5m"] = lambda: (aisle_tape(5000), None, None, "Origin: strip start on the centre line at floor level; runs along +X.")
    jobs["hazard_tape_2m"] = lambda: (hazard_tape(2000), None, None, "Origin: strip start on the centre line at floor level; runs along +X.")
    jobs["guard_fence_panel"] = lambda: (fence_panel(), None, None, "Origin: floor centre between the posts; panel in the XZ plane.")
    jobs["mannequin_hivis"] = lambda: (mannequin(), None, None, "Origin: floor midway between the feet; faces +X; 1.75 m scale figure.")

    rows = []
    for name, job in jobs.items():
        if names and name not in names:
            continue
        mb, phys, meta, doc = job()
        attrs = {}
        if meta and "openings" in meta:
            attrs["machineTending:pocketOpenings"] = [tuple(p) for p in meta["openings"]]
            attrs["machineTending:pocketDepth"] = meta["depth"]
        if meta and "chute_outlet" in meta:
            attrs["machineTending:chuteOutlet"] = meta["chute_outlet"]
            attrs["machineTending:mouldCentre"] = meta["mould_centre"]
        elif meta and "mould_centre" in meta:
            attrs["machineTending:mouldCentre"] = meta["mould_centre"]
        verify(name, mb)
        path = write_usd(name, mb, doc, physics=phys, attrs=attrs)
        row = check(path, phys is not None)
        if meta and "pocket_clear" in meta:
            row["pocket_pitch_mm"] = np.round(meta["pocket_pitch"], 1).tolist()
            row["pocket_clear_mm"] = np.round(meta["pocket_clear"], 1).tolist()
            row["pocket_depth_mm"] = meta["depth"]
        rows.append(row)
        extra = ""
        if "collider_mm" in row:
            extra = f" collider={row['collider_mm']} mass={row['mass_kg']}"
        if "pocket_clear_mm" in row:
            extra = f" pockets={len(meta['openings'])} pitch={row['pocket_pitch_mm']} clear~{row['pocket_clear_mm']}"
        print(f"{name:28s} {row['bytes'] / 1e6:6.2f} MB {row['tris']:7d} tris size_mm={row['size_mm']}{extra}", flush=True)
    man = OUT / "manifest.json"
    old = json.loads(man.read_text()) if man.exists() else {}
    old.update({r["name"]: r for r in rows})
    man.write_text(json.dumps(old, indent=1, default=float))
    return rows


if __name__ == "__main__":
    build(sys.argv[1:] or None)
