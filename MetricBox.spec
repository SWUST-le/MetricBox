# Build from the repository root: python -m PyInstaller --noconfirm MetricBox.spec
from pathlib import Path
import sys
import runpy
from PyInstaller.utils.hooks import collect_submodules

root = Path(SPECPATH)
data = [(str(path), "assets") for path in (root / "assets").glob("*") if path.suffix in (".png", ".ico", ".svg")]
data += [(str(path), "builtin_scripts") for path in (root / "builtin_scripts").glob("*.py")]
a = Analysis([str(root / "main.py")], pathex=[str(root)], datas=data,
             hiddenimports=collect_submodules("metricbox"),
             excludes=["pytest", "scipy", "pandas", "matplotlib", "torch", "IPython"],
             noarchive=False)
pyz = PYZ(a.pure)
if sys.platform == "win32":
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="MetricBox", console=False,
              debug=False, strip=False, upx=False, icon=str(root / "assets/metricbox.ico"))
else:
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="MetricBox",
              console=sys.platform != "darwin", strip=False, upx=False)
    dist = COLLECT(exe, a.binaries, a.datas, name="MetricBox", strip=False, upx=False)
    if sys.platform == "darwin":
        version = runpy.run_path(str(root / "metricbox/__init__.py"))["__version__"]
        app = BUNDLE(dist, name="MetricBox.app", icon=str(root / "assets/metricbox-256.png"),
                     bundle_identifier="io.github.swust-le.metricbox", version=version,
                     info_plist={"NSHighResolutionCapable": True})
