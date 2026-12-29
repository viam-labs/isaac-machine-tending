#!/usr/bin/env python3
"""Pack dist/scene into dist/machine-tending-scene.tar.gz reproducibly: sorted names, owner and group 0 with no
names, fixed modification time, regular files and directories only."""
import gzip
import io
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "dist" / "scene", ROOT / "dist" / "machine-tending-scene.tar.gz"
MTIME = 1798416000  # 2026-12-28T00:00:00Z


def norm(ti: tarfile.TarInfo) -> tarfile.TarInfo:
    if not (ti.isfile() or ti.isdir()):
        sys.exit(f"refusing non-regular member {ti.name}")
    ti.uid = ti.gid = 0
    ti.uname = ti.gname = ""
    ti.mtime = MTIME
    ti.mode = 0o755 if ti.isdir() else 0o644
    return ti


buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as tf:
    for p in sorted(SRC.rglob("*")):
        tf.add(p, arcname="./" + str(p.relative_to(SRC)), recursive=False, filter=norm)
with open(OUT, "wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=MTIME) as gz:
    gz.write(buf.getvalue())
print(OUT, OUT.stat().st_size)
