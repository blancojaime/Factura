"""Arma stage/tesseract desde el instalador oficial de UB-Mannheim (se extrae con 7z, sin ejecutarlo) + idioma español."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pefile

AQUI = Path(__file__).resolve().parent
DEST = AQUI / "stage" / "tesseract"
shutil.rmtree(DEST, ignore_errors=True)
with tempfile.TemporaryDirectory() as t:
    subprocess.run(["7z", "x", "-y", f"-o{t}", str(AQUI / "payload" / "tesseract-setup.exe")], check=True, capture_output=True)
    src = Path(t)
    DEST.mkdir(parents=True)
    dlls = {p.name.lower(): p for p in src.glob("*.dll")}
    pend, usar = ["tesseract.exe"], set()
    while pend:
        n = pend.pop()
        if n in usar:
            continue
        usar.add(n)
        f = src / n if n.endswith(".exe") else dlls.get(n)
        if not f or not f.exists():
            continue
        pe = pefile.PE(str(f), fast_load=True)
        pe.parse_data_directories([pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
        pend += [i.dll.decode().lower() for i in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []) if i.dll.decode().lower() in dlls]
    for n in usar:
        f = src / n if n.endswith(".exe") else dlls.get(n)
        if f and f.exists():
            shutil.copy2(f, DEST / f.name)
    td = DEST / "tessdata"
    td.mkdir()
    for n in ("eng.traineddata", "osd.traineddata"):
        if (src / "tessdata" / n).exists():
            shutil.copy2(src / "tessdata" / n, td / n)
    for d in ("configs", "tessconfigs"):
        if (src / "tessdata" / d).is_dir():
            shutil.copytree(src / "tessdata" / d, td / d)
    for lic in src.glob("doc/*"):
        pass
shutil.copy2(AQUI / "payload" / "spa.traineddata", DEST / "tessdata" / "spa.traineddata")
assert (DEST / "tesseract.exe").exists() and (DEST / "tessdata" / "spa.traineddata").exists()
print("stage/tesseract:", sorted(p.name for p in DEST.iterdir()), f"{sum(f.stat().st_size for f in DEST.rglob('*') if f.is_file())/1e6:.0f} MB")
