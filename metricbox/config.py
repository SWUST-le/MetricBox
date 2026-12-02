"""Application defaults; no machine-specific paths are stored in source."""

import os
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = (Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "MetricBox/data"
                    if getattr(sys, "frozen", False) else APP_DIR / "data")
DATA_DIR = Path(os.environ.get("METRICBOX_DATA_DIR", str(DEFAULT_DATA_DIR)))
REGISTRY_PATH = DATA_DIR / "scripts.json"
DEFAULT_CATEGORIES = ("图像融合", "目标检测", "图像分割", "图像质量", "分类评估", "其他")

