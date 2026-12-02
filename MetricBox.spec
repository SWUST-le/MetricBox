# Build from the repository root: python -m PyInstaller --noconfirm MetricBox.spec
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

root = Path(SPECPATH)
data = [(str(path), "assets") for path in (root / "assets").glob("*") if path.suffix in (".png", ".ico", ".svg")]
data += [(str(path), "builtin_scripts") for path in (root / "builtin_scripts").glob("*.py")]
a = Analysis([str(root / "main.py")], pathex=[str(root)], datas=data,
             hiddenimports=collect_submodules("metricbox"),
             excludes=["pytest", "scipy", "pandas", "matplotlib", "torch", "IPython"],
             noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="MetricBox", console=False,
          debug=False, strip=False, upx=False, icon=str(root / "assets/metricbox.ico"))
