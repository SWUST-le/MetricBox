"""Application defaults; no machine-specific paths are stored in source."""

import os
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent


def packaged_data_dir(platform):
    if platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")
    elif platform == "darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", ""))
        if not base.is_absolute():
            base = Path.home() / ".local/share"
    return base / "MetricBox/data"


DEFAULT_DATA_DIR = packaged_data_dir(sys.platform) if getattr(sys, "frozen", False) else APP_DIR / "data"
DATA_DIR = Path(os.environ.get("METRICBOX_DATA_DIR") or DEFAULT_DATA_DIR).expanduser()
REGISTRY_PATH = DATA_DIR / "scripts.json"
DEFAULT_CATEGORIES = ("图像融合", "目标检测", "图像分割", "图像质量", "分类评估", "其他")

