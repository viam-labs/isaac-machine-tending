#!/usr/bin/env bash
# Build every scene asset from source and pack the scene File archive.
#   scripts/build_assets.sh            -> dist/machine-tending-scene.tar.gz
# Needs uv (https://docs.astral.sh/uv/) and network access for the pinned third-party sources (scripts/fetch_sources.py).
set -euo pipefail
cd "$(dirname "$0")/.."
PY=(uv run --no-project --python 3.12 --with numpy --with pillow --with usd-core python -I)
"${PY[@]}" scripts/fetch_sources.py
"${PY[@]}" assets/textures_cc0.py families floor block
"${PY[@]}" assets/build_assets.py
"${PY[@]}" assets/build_plant.py
"${PY[@]}" assets/build_shell.py
"${PY[@]}" assets/build_stage.py
"${PY[@]}" assets/takeout_urdf.py
"${PY[@]}" assets/crane_urdf.py
"${PY[@]}" assets/agents_urdf.py
rm -rf dist/scene && mkdir -p dist/scene/textures dist/scene/agents
cp assets/out/*.usda assets/out/*.urdf dist/scene/
cp assets/out/textures/* dist/scene/textures/
cp assets/out/agents/* dist/scene/agents/
cp NOTICE.md LICENSE dist/scene/
cp .cache/font/LICENSE dist/scene/DEJAVU-LICENSE.txt
"${PY[@]}" scripts/pack_scene.py
sha256sum dist/machine-tending-scene.tar.gz
