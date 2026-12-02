"""Reproducible synthetic denoising example used in README (seed 20261202)."""
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from metricbox.metrics.core import quality_metrics
from metricbox.metrics.cli import json_safe


def main():
    destination = Path(__file__).resolve().parent
    y, x = np.mgrid[:256, :256]
    background = 25 + 65 * x / 255 + 35 * y / 255
    reference = Image.fromarray(background.astype(np.uint8))
    draw = ImageDraw.Draw(reference)
    draw.rectangle((32, 42, 98, 117), fill=165)
    draw.ellipse((138, 32, 218, 112), fill=210)
    draw.polygon(((46, 208), (92, 136), (126, 208)), fill=235)
    draw.rectangle((155, 150, 218, 213), fill=65)
    draw.line((162, 162, 210, 201), fill=190, width=5)
    array = np.asarray(reference, dtype=float)
    noisy = Image.fromarray(np.clip(array + np.random.default_rng(20261202).normal(0, 25, array.shape), 0, 255).astype(np.uint8))
    processed = noisy.filter(ImageFilter.MedianFilter(3))
    for name, image in (("reference", reference), ("noisy", noisy), ("processed", processed)):
        image.save(destination / f"{name}.png")
    comparison = {"description": "Synthetic image; Gaussian noise sigma=25, seed=20261202; 3x3 median denoising",
                  "noisy_vs_reference": quality_metrics(np.array(noisy), np.array(reference)),
                  "processed_vs_reference": quality_metrics(np.array(processed), np.array(reference))}
    (destination / "comparison.json").write_text(json.dumps(json_safe(comparison), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(comparison, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
