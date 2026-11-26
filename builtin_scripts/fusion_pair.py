"""Evaluate a fused image against two registered grayscale sources."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from metricbox.metrics.advanced_cli import main

if __name__ == "__main__":
    main("fusion_pair")
