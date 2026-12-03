# -*- mode: python ; coding: utf-8 -*-
# Сборка: pyinstaller VedicAstro.spec  ->  dist/VedicAstroChart/VedicAstroChart.exe
import glob
import os

import jhora
from PyInstaller.utils.hooks import collect_all, collect_data_files

jh = os.path.dirname(jhora.__file__)
datas = [
    ("ephe/*.se1", "ephe"),
    ("assets/fonts/*", "assets/fonts"),
    ("assets/icons/*", "assets/icons"),
    (os.path.join(jh, "data", "geonames_places_5k.csv"), "jhora/data"),
]
datas += [(f, "jhora/data") for f in glob.glob(os.path.join(jh, "data", "*.json"))]
datas += [(f, "jhora/lang") for f in glob.glob(os.path.join(jh, "lang", "*_en.*"))]
datas += collect_data_files("tzdata")
binaries, hiddenimports = [], []
for pkg in ("timezonefinder", "timezonefinder_data"):
    d, b, h = collect_all(pkg)
    datas += d; binaries += b; hiddenimports += h

a = Analysis(
    ["run.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports + ["jhora.horoscope.dhasa.graha.vimsottari"],
    excludes=["tkinter", "matplotlib", "scipy", "pandas", "pyqtgraph", "PyQt5", "PySide6", "IPython"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="VedicAstroChart",
          console=False, upx=False, icon="assets/icons/app.ico" if os.path.exists("assets/icons/app.ico") else None)
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name="VedicAstroChart")
