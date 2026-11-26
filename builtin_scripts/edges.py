"""Evaluate predicted edge maps against reference edge maps."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from metricbox.metrics.processing_cli import main

if __name__ == "__main__":
    main("edges")
