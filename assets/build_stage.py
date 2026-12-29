#!/usr/bin/env python3
"""The bay's USD stage (world `usd_stage`): physics scene, ground collision plane and lights, authored here.
Geometry is in the shell props (assets/build_shell.py). Lights: 16 linear lamps (2.0 x 0.28 m rect lights, intensity
400000, not normalised, invisible to cameras, at the fixtures' diffusers), one 15 x 25 m fill rect light under the
roof (5000) and a distant light (1000, outside the closed building).

Run:   scripts/build_assets.sh (all), or: uv run --with numpy --with pillow --with usd-core python -I assets/build_stage.py   ->  assets/out/plant_stage.usda
"""
from __future__ import annotations

import sys
from pathlib import Path

from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux, UsdPhysics

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_shell import LAMP_X, LAMP_Y, LAMP_Z  # noqa: E402

OUT = Path(__file__).resolve().parent / "out" / "plant_stage.usda"


def rect(stage, path, xyz, w, h, intensity, yaw=0.0, visible=True):
    lt = UsdLux.RectLight.Define(stage, path)
    lt.CreateWidthAttr(w)
    lt.CreateHeightAttr(h)
    lt.CreateIntensityAttr(intensity)
    lt.CreateNormalizeAttr(False)
    lt.CreateColorAttr(Gf.Vec3f(1, 1, 1))
    x = UsdGeom.Xformable(lt)
    x.AddTranslateOp().Set(Gf.Vec3d(*xyz))
    x.AddRotateXYZOp().Set(Gf.Vec3f(0, 0, yaw))
    x.AddScaleOp().Set(Gf.Vec3f(0.01, 0.01, 0.01))
    if not visible:
        UsdGeom.Imageable(lt).CreateVisibilityAttr("invisible")
    return lt


def build():
    if OUT.exists():
        OUT.unlink()
    stage = Usd.Stage.CreateNew(str(OUT))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    root = UsdGeom.Xform.Define(stage, "/Root")
    stage.SetDefaultPrim(root.GetPrim())
    stage.GetRootLayer().documentation = "Plant bay stage: ground collision plane + lights (assets/build_stage.py)."
    ps = UsdPhysics.Scene.Define(stage, "/PhysicsScene")
    ps.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
    ps.CreateGravityMagnitudeAttr(9.81)
    px = ps.GetPrim()
    for name, typ, val in (("physxScene:broadphaseType", Sdf.ValueTypeNames.Token, "MBP"),
                           ("physxScene:enableCCD", Sdf.ValueTypeNames.Bool, True),
                           ("physxScene:enableGPUDynamics", Sdf.ValueTypeNames.Bool, False),
                           ("physxScene:enableStabilization", Sdf.ValueTypeNames.Bool, True),
                           ("physxScene:solverType", Sdf.ValueTypeNames.Token, "TGS")):
        px.CreateAttribute(name, typ).Set(val)
    gp = UsdGeom.Plane.Define(stage, "/Root/GroundPlane/CollisionPlane")
    gp.CreateAxisAttr("Z")
    gp.CreateWidthAttr(200.0)
    gp.CreateLengthAttr(200.0)
    gp.CreatePurposeAttr("guide")
    UsdPhysics.CollisionAPI.Apply(gp.GetPrim())
    for i, x in enumerate(LAMP_X):
        for j, y in enumerate(LAMP_Y):
            rect(stage, f"/Root/Lamps/Lamp_{i}{j}", (x / 1000, y / 1000, LAMP_Z / 1000 - 0.001), 28.0, 200.0, 400000.0,
                 visible=False)
    rect(stage, "/Root/FillLight", (0.5, 4.0, 8.52), 1500.0, 2500.0, 5000.0)
    dl = UsdLux.DistantLight.Define(stage, "/Root/DistantLight")
    dl.CreateIntensityAttr(1000.0)
    dl.CreateAngleAttr(0.0)
    UsdGeom.Xformable(dl).AddRotateZYXOp().Set(Gf.Vec3f(0, 64.75, 0))
    stage.GetRootLayer().Save()
    print(OUT, "lamps", len(LAMP_X) * len(LAMP_Y))


if __name__ == "__main__":
    build()
