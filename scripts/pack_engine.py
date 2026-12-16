"""Zips the package for the browser: the same files, byte for byte, that run on the command line."""

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "public" / "py" / "stet.zip"
OUT.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted((ROOT / "src" / "stet").rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            z.write(p, p.relative_to(ROOT / "src"))
print(OUT.stat().st_size // 1024, "KB")
