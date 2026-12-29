"""Bake the CC0 texture sets the procedural assets and the floor use.

Sources: ambientCG (CC0 1.0), downloaded by scripts/fetch_sources.py to .cache/cc0/<AssetId>/ as the
1K-JPG sets. Writes to assets/out/textures/:

- tex_<family>_d.jpg  linear detail multiplier (mean 0.85), tinted by each
                      material's base colour in the shader
- tex_<family>_n.jpg  OpenGL normal map (copied)
- tex_<family>_r.jpg  roughness, normalised to mean 0.5 (shader scale/bias)
- floor_d.jpg / floor_n.jpg / floor_r.jpg  one non-repeating baked floor for
                      the bay floor (x -12..12, y -12..18 m)

Run: python assets/textures_cc0.py   (needs numpy, pillow, scipy-free)
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT.parent / ".cache" / "cc0"
OUT = ROOT / "out" / "textures"

# family: (ambientCG id, detail amplitude[, normal/roughness source])
FAMILIES = {
    "paint": ("Concrete034", 0.06, "Metal032"),  # faint mottling; smooth sheet-steel normal (a concrete one reads as plaster)
    "metal": ("Metal009", 0.12),        # brushed / machined
    "plastic": ("Plastic010", 0.08),
    "rubber": ("Rubber004", 0.15),
    "fabric": ("Fabric061", 0.25),
    "steelsheet": ("Metal032", 0.10),   # galvanised / powder coat
}
FLOOR_X = (-12.0, 12.0)
FLOOR_Y = (-12.0, 18.0)
FLOOR_PX_M = 1024 / 6.0  # px per metre (5.9 mm/px)
FLOOR_SRC = ("Concrete031", "Concrete042A")


def _load(asset, kind, mode="RGB"):
    f = SRC / asset / f"{asset}_1K-JPG_{kind}.jpg"
    return np.asarray(Image.open(f).convert(mode), np.float32) / 255.0


def _save(a, name, mode=None):
    a = np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(a, mode).save(OUT / name, quality=90)


def _lum(rgb):
    return rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722


def family_maps():
    for fam, spec in FAMILIES.items():
        asset, amp = spec[0], spec[1]
        L = _lum(_load(asset, "Color"))
        d = (L - L.mean()) / max(L.std(), 1e-4)
        v = 0.85 + 0.85 * amp * np.clip(d, -2.5, 2.5) / 2.5
        _save(np.repeat(v[..., None], 3, 2), f"tex_{fam}_d.jpg")
        asset = spec[2] if len(spec) > 2 else asset
        Image.open(SRC / asset / f"{asset}_1K-JPG_NormalGL.jpg").convert("RGB").save(OUT / f"tex_{fam}_n.jpg", quality=92)
        R = _load(asset, "Roughness", "L")
        _save(np.clip(R - R.mean() + 0.5, 0, 1), f"tex_{fam}_r.jpg", "L")


def block_maps():
    """Painted concrete blockwork: 400 x 200 mm units, 10 mm recessed mortar joints, 3 x 6 units per 1.2 m tile."""
    n = 1024
    L = _lum(_load("Concrete034", "Color"))
    L = np.asarray(Image.fromarray(np.uint8(np.clip(L, 0, 1) * 255)).resize((n, n)), np.float32) / 255.0
    d = (L - L.mean()) / max(L.std(), 1e-4)
    px = n / 1200.0  # px per mm
    y, x = np.mgrid[0:n, 0:n] / px
    course = (y // 200).astype(int)
    xo = (x + np.where(course % 2 == 1, 200.0, 0.0)) % 400.0
    yo = y % 200.0
    dist = np.minimum(np.minimum(xo, 400.0 - xo), np.minimum(yo, 200.0 - yo))  # mm to nearest joint centre line
    joint = np.clip((7.0 - dist) / 3.0, 0, 1)  # ~10 mm joint, soft edge
    rng = np.random.default_rng(3)
    unit = rng.normal(0, 0.025, (8, 4))[course % 8, (((x + np.where(course % 2 == 1, 200.0, 0.0)) // 400).astype(int)) % 4]
    v = 0.85 + 0.05 * np.clip(d, -2.5, 2.5) / 2.5 + unit - 0.16 * joint
    _save(np.repeat(v[..., None], 3, 2), "tex_block_d.jpg")
    h = -joint + 0.04 * np.clip(d, -2.5, 2.5)
    gy, gx = np.gradient(_blur(np.clip(h * 0.5 + 0.5, 0, 1), 1.2))
    nz = np.ones_like(gx) / 6.0
    N = np.stack([-gx, gy, nz], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    Image.fromarray(np.uint8(np.clip(N * 0.5 + 0.5, 0, 1) * 255)).save(OUT / "tex_block_n.jpg", quality=92)
    _save(np.clip(0.8 + 0.1 * joint + 0.03 * d, 0, 1), "tex_block_r.jpg", "L")
    print("block", n)


def _tile(img, w, h, rot):
    t = np.rot90(img, rot)
    reps = (int(np.ceil(h / t.shape[0])), int(np.ceil(w / t.shape[1]))) + ((1,) if t.ndim == 3 else ())
    return np.tile(t, reps)[:h, :w]


def _blur(a, r):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255.0


def floor_maps(seed=7):
    rng = np.random.default_rng(seed)
    W = int(round((FLOOR_X[1] - FLOOR_X[0]) * FLOOR_PX_M))
    H = int(round((FLOOR_Y[1] - FLOOR_Y[0]) * FLOOR_PX_M))
    slab = int(round(6.0 * FLOOR_PX_M))
    srcs = [(_load(a, "Color"), _load(a, "NormalGL"), _load(a, "Roughness", "L")) for a in FLOOR_SRC]
    # each source texture covers one whole 6 m slab (no repeat inside a slab)
    sub = slab
    srcs = [tuple(np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((sub, sub), Image.LANCZOS),
                             np.float32) / 255.0 for m in s) for s in srcs]
    D = np.zeros((H, W, 3), np.float32)
    N = np.zeros((H, W, 3), np.float32)
    R = np.zeros((H, W), np.float32)
    for y0 in range(0, H, slab):
        for x0 in range(0, W, slab):
            c, n, r = srcs[rng.integers(len(srcs))]
            k = int(rng.integers(4))
            h, w = min(slab, H - y0), min(slab, W - x0)
            tint = 1.0 + rng.normal(0, 0.035)
            warm = np.array([1.0 + rng.normal(0, 0.015), 1.0, 1.0 - rng.normal(0, 0.015)])
            D[y0:y0 + h, x0:x0 + w] = _tile(c, w, h, k) * tint * warm
            nn = _tile(n, w, h, k).copy()
            # rotating a normal map rotates its xy vectors
            x, yv = nn[..., 0] * 2 - 1, nn[..., 1] * 2 - 1
            for _ in range(k):
                x, yv = -yv, x
            nn[..., 0], nn[..., 1] = (x + 1) / 2, (yv + 1) / 2
            N[y0:y0 + h, x0:x0 + w] = nn
            R[y0:y0 + h, x0:x0 + w] = _tile(r, w, h, k)
    # floor-grade brightness: polished, sealed industrial slab
    D = D / max(D.mean(), 1e-3) * 0.30
    # low-frequency mottling and grime
    low = _blur(rng.random((H // 16, W // 16)).astype(np.float32), 3)
    low = np.asarray(Image.fromarray((low * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255.0
    D *= (0.88 + 0.24 * low)[..., None]
    R = np.clip(R * 0.6 + 0.2 + 0.15 * (low - 0.5), 0.05, 1)
    img = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(img)

    def px(xm, ym):
        return ((xm - FLOOR_X[0]) * FLOOR_PX_M, (FLOOR_Y[1] - ym) * FLOOR_PX_M)

    # oil and fluid stains near the presses and the forklift lane: irregular clusters
    for _ in range(55):
        xm, ym = rng.uniform(*FLOOR_X), rng.uniform(*FLOOR_Y)
        if rng.random() < 0.5:
            xm = rng.uniform(-8.5, -4.5)
        shade = int(rng.uniform(50, 130))
        for _ in range(int(rng.integers(3, 9))):
            cx, cy = px(xm + rng.normal(0, 0.15), ym + rng.normal(0, 0.15))
            r = rng.uniform(0.03, 0.25) * FLOOR_PX_M
            e = rng.uniform(0.4, 1.0)
            dr.ellipse([cx - r, cy - r * e, cx + r, cy + r * e], fill=shade)
    # tyre marks: wheel pairs along the forklift loop and the pallet-jack route
    for _ in range(30):
        xm = rng.choice([rng.uniform(-8.0, -7.2), rng.uniform(-6.0, -5.2), rng.uniform(-4.9, -4.1)])
        y0m, L = rng.uniform(-10, 15), rng.uniform(1.5, 7)
        drift = rng.normal(0, 0.05)
        shade = int(rng.uniform(35, 90))
        for off in (0.0, rng.choice([0.9, 1.0, 0.55])):
            pts = [px(xm + off + drift * t * t, y0m + t) for t in np.linspace(0, L, 30)]
            dr.line(pts, fill=shade, width=int(rng.uniform(8, 14)))
    stain = _blur(np.asarray(img, np.float32) / 255.0, 4)
    D *= (1.0 - 0.45 * stain)[..., None]
    R = np.clip(R - 0.35 * stain, 0.05, 1)  # oil is glossier
    # saw-cut control joints every 6 m and hairline cracks
    J = Image.new("L", (W, H), 0)
    dj = ImageDraw.Draw(J)
    for x in range(0, W + 1, slab):
        dj.line([(x, 0), (x, H)], fill=255, width=3)
    for y in range(0, H + 1, slab):
        dj.line([(0, y), (W, y)], fill=255, width=3)
    for _ in range(35):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        a = rng.uniform(0, 2 * np.pi)
        pts = [(x, y)]
        for _ in range(int(rng.integers(20, 70))):
            a += rng.normal(0, 0.35)
            x, y = x + 6 * np.cos(a), y + 6 * np.sin(a)
            pts.append((x, y))
        dj.line(pts, fill=int(rng.uniform(120, 220)), width=1)
    j = np.asarray(J, np.float32) / 255.0
    D *= (1.0 - 0.7 * j)[..., None]
    R = np.clip(R + 0.3 * j, 0, 1)
    # joints read as grooves in the normal map: tilt along the gradient
    gy, gx = np.gradient(_blur(j, 1.0))
    N[..., 0] = np.clip(N[..., 0] + gx * 4.0, 0, 1)
    N[..., 1] = np.clip(N[..., 1] - gy * 4.0, 0, 1)
    _save(D, "floor_d.jpg")
    half = (W // 2, H // 2)
    Image.fromarray(np.clip(N * 255, 0, 255).astype(np.uint8)).resize(half, Image.LANCZOS).save(OUT / "floor_n.jpg", quality=92)
    Image.fromarray(np.clip(R * 255, 0, 255).astype(np.uint8), "L").resize(half, Image.LANCZOS).save(OUT / "floor_r.jpg", quality=92)
    print("floor", W, H)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    what = sys.argv[1:] or ["families", "floor"]
    if "families" in what:
        family_maps()
    if "floor" in what:
        floor_maps()
    if "block" in what or what == ["families", "floor"]:
        block_maps()
