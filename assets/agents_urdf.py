"""Moving plant agents as planar joint chains: base fixed at the world origin, prismatic ag_x and ag_y (world metres)
and a revolute ag_yaw, carrying the agent's look as OBJ meshes.

Teleporting props with set_prop_pose costs ~5.5 ms of sim loop per call whatever the prop, so five agents at
10 Hz cost the sim its real time. As `arm` components (like the crane) they glide on timed joint moves with no per-frame calls.

The meshes are converted from the assets' USD: each Mesh prim is baked to world (prop) coordinates, triangulated and
grouped by colour (displayColor, else the bound UsdPreviewSurface diffuse, else a per-agent fallback; the forklift's
textures become flat colours). Run with the repo venv: python -I assets/agents_urdf.py -> assets/out/agents/.
"""
import sys
from pathlib import Path

from pxr import Gf, Usd, UsdGeom, UsdShade

HERE = Path(__file__).resolve().parent
OUT = HERE / "out" / "agents"
SRC = HERE / "out"

AGENTS = {  # urdf name: [(usd file, yaw offset deg, forward offset m, fallback colours by mesh-name substring)]
    "agent_forklift": [("pl_forklift.usda", 0.0, 0.0, {})],
    "agent_ped": [("mannequin_hivis.usda", 0.0, 0.0, {})],
    "agent_jack": [("mannequin_hivis.usda", 0.0, 0.55, {}), ("pallet_jack.usda", 180.0, -0.6, {})],
}


def colour_of(prim, fallback):
    pv = UsdGeom.PrimvarsAPI(prim).GetPrimvar("displayColor")
    if pv and pv.HasValue():
        v = pv.Get()
        if v is not None and len(v):
            return tuple(round(float(c), 3) for c in v[0])
    mat, _ = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()
    if mat:
        for p in Usd.PrimRange(mat.GetPrim()):
            sh = UsdShade.Shader(p)
            if sh and sh.GetIdAttr().Get() == "UsdPreviewSurface":
                i = sh.GetInput("diffuseColor")
                if i and i.Get() is not None:
                    return tuple(round(float(c), 3) for c in i.Get())
    for key, c in fallback.items():
        if key and key in str(prim.GetPath()):
            return c
    return fallback.get("", (0.6, 0.6, 0.6))


def texture_groups(st, faces_v, tex, k):
    """Flat colours from the diffuse texture: sample it at each face's mean UV, cluster into k colours (k-means)."""
    import numpy as np
    from PIL import Image
    img = np.asarray(Image.open(tex).convert("RGB"), dtype=np.float32) / 255.0
    h, w = img.shape[:2]
    uv = np.asarray(st, dtype=np.float64)[np.asarray(faces_v)].mean(axis=1)
    px = np.clip((uv[:, 0] % 1.0) * (w - 1), 0, w - 1).astype(int)
    py = np.clip((uv[:, 1] % 1.0) * (h - 1), 0, h - 1).astype(int)  # this asset: v runs down the image
    col = img[py, px] ** 2.2  # cluster in linear light
    rng = np.random.default_rng(0)
    cen = col[rng.choice(len(col), k, replace=False)]
    for _ in range(25):
        lab = np.argmin(((col[:, None, :] - cen[None]) ** 2).sum(-1), axis=1)
        cen = np.array([col[lab == j].mean(0) if (lab == j).any() else cen[j] for j in range(k)])
    return lab, cen


def bake(usd_file, yaw_deg, fwd, fallback, groups):
    stage = Usd.Stage.Open(str(SRC / usd_file))
    mpu = UsdGeom.GetStageMetersPerUnit(stage) or 1.0
    place = Gf.Matrix4d().SetRotate(Gf.Rotation(Gf.Vec3d(0, 0, 1), yaw_deg)) * Gf.Matrix4d().SetTranslate(Gf.Vec3d(fwd, 0, 0))
    cache = UsdGeom.XformCache()
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh) or "collision" in str(prim.GetPath()) or UsdGeom.Imageable(prim).ComputeVisibility() == "invisible":
            continue
        if UsdGeom.Imageable(prim).GetPurposeAttr().Get() in ("guide", "proxy"):
            continue
        m = UsdGeom.Mesh(prim)
        pts, counts, idx = m.GetPointsAttr().Get(), m.GetFaceVertexCountsAttr().Get(), m.GetFaceVertexIndicesAttr().Get()
        if not pts or not counts:
            continue
        xf = cache.GetLocalToWorldTransform(prim) * place
        world = [xf.Transform(Gf.Vec3d(p)) * mpu for p in pts]
        tri, k = [], 0
        for n in counts:
            for j in range(1, n - 1):
                tri.append((idx[k], idx[k + j], idx[k + j + 1]))
            k += n
        if "texture" in fallback:  # one group per texture colour cluster
            st = UsdGeom.PrimvarsAPI(prim).GetPrimvar("st_0").Get()
            lab, cen = texture_groups(st, tri, SRC / fallback["texture"], fallback["k"])
            keys = [tuple(round(float(c) ** (1 / 2.2), 3) for c in cen[j]) for j in lab]
        else:
            keys = [colour_of(prim, fallback)] * len(tri)
        remap = {}
        for t, key in zip(tri, keys):
            g = groups.setdefault(key, ([], []))
            ids = []
            for v in t:
                r = remap.setdefault((key, v), len(g[0]))
                if r == len(g[0]):
                    g[0].append(world[v])
                ids.append(r)
            g[1].append(tuple(ids))


def write(name, parts):
    groups = {}
    for usd_file, yaw, fwd, fb in parts:
        bake(usd_file, yaw, fwd, fb, groups)
    mats, vis, tris = {}, [], 0
    for c, (pts, faces) in groups.items():
        mn = mats.setdefault(c, f"m{len(mats)}")
        f = OUT / f"{name}_{mn}.obj"
        with open(f, "w") as o:
            o.write("".join(f"v {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}\n" for p in pts))
            o.write("".join(f"f {a + 1} {b + 1} {d + 1}\n" for a, b, d in faces))
        tris += len(faces)
        vis.append(f'<visual name="{mn}"><geometry><mesh filename="agents/{f.name}"/></geometry><material name="{mn}"/></visual>')
    materials = "".join(f'<material name="{n}"><color rgba="{c[0]} {c[1]} {c[2]} 1"/></material>' for c, n in mats.items())
    inert = '<inertial><mass value="20"/><inertia ixx="1" iyy="1" izz="1" ixy="0" ixz="0" iyz="0"/></inertial>'
    joint = ('<joint name="{n}" type="{t}"><parent link="{p}"/><child link="{c}"/><axis xyz="{a}"/>'
             '<limit lower="{lo}" upper="{hi}" effort="100000" velocity="10"/></joint>')
    urdf = (f'<?xml version="1.0"?><robot name="{name}">{materials}'
            f'<link name="ag_world">{inert}</link><link name="ag_xl">{inert}</link><link name="ag_yl">{inert}</link>'
            f'<link name="ag_body">{inert}{"".join(vis)}</link>'
            + joint.format(n="ag_x", t="prismatic", p="ag_world", c="ag_xl", a="1 0 0", lo=-12, hi=11)
            + joint.format(n="ag_y", t="prismatic", p="ag_xl", c="ag_yl", a="0 1 0", lo=-14, hi=20)
            + joint.format(n="ag_yaw", t="revolute", p="ag_yl", c="ag_body", a="0 0 1", lo=-62.8, hi=62.8)
            + "</robot>")
    (HERE / "out" / f"{name}.urdf").write_text(urdf)
    print(name, "tris", tris, "colours", len(mats))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n in sys.argv[1:] or AGENTS:
        write(n, AGENTS[n])
