#!/usr/bin/env python3
"""Download the third-party sources the asset build uses into .cache/ (pinned URLs, SHA-256 checked):
ambientCG CC0 texture sets (1K JPG) and the DejaVu fonts (sign faces). Re-running skips verified files."""
from __future__ import annotations

import hashlib
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
CC0 = {  # ambientCG id: SHA-256 of <id>_1K-JPG.zip (CC0 1.0, https://ambientcg.com)
    "Concrete031": "3068e551435d3cdae3942017799d8871b940c88ebfaf5c2b87376972ae448fd6",
    "Concrete034": "5839d284d94ffb8d2a56df742ec522b13dd311c52dbd42b8fd33f0409ceedb81",
    "Concrete042A": "07f5a1d1389bd1ecef41a528c5a0b2acee571627b27b6de0b111fef0d28610e4",
    "Fabric061": "537a84d3a91d50bc907d2e86f4f024041643eb6a04c10b115cdf308f29508eb2",
    "Metal009": "1b1970219b40fe707e7194b28702f1a65b0d227bbea56da69dfbc8d8b5cfcb5e",
    "Metal032": "9e4f363905a647958c273154fa125d2a6440892d0e583f9b3af24bb08b5afc3c",
    "Plastic010": "46a2504dbef278475b85c846713804a36823c7151cb79c90728d5c6eab283a19",
    "Rubber004": "d8933e73c3b983892209bb143ca4bc13a48e4d55720ab12f6e6a303c96c84a31",
}
FONT_URL = "https://github.com/dejavu-fonts/dejavu-fonts/releases/download/version_2_37/dejavu-fonts-ttf-2.37.tar.bz2"
FONT_SHA = "fa9ca4d13871dd122f61258a80d01751d603b4d3ee14095d65453b4e846e17d7"


def get(url: str, dest: Path, sha: str) -> None:
    if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() == sha:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "isaac-scene-builder"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    got = hashlib.sha256(data).hexdigest()
    if got != sha:
        sys.exit(f"checksum mismatch for {url}: {got}")
    dest.write_bytes(data)
    print("fetched", dest.name)


def main() -> None:
    for aid, sha in CC0.items():
        z = CACHE / "cc0_zip" / f"{aid}.zip"
        get(f"https://ambientcg.com/get?file={aid}_1K-JPG.zip", z, sha)
        out = CACHE / "cc0" / aid
        if not out.exists():
            out.mkdir(parents=True)
            with zipfile.ZipFile(z) as zf:
                for n in zf.namelist():
                    if n.endswith(".jpg"):
                        (out / Path(n).name).write_bytes(zf.read(n))
    f = CACHE / "font" / "dejavu.tar.bz2"
    get(FONT_URL, f, FONT_SHA)
    with tarfile.open(f) as tf:
        for m in tf.getmembers():
            if m.name.endswith(("ttf/DejaVuSans.ttf", "ttf/DejaVuSans-Bold.ttf", "/LICENSE")):
                (CACHE / "font" / Path(m.name).name).write_bytes(tf.extractfile(m).read())
    print("sources ready in", CACHE)


if __name__ == "__main__":
    main()
