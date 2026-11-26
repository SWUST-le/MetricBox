"""Two-source 8-bit grayscale fusion metrics, with explicit degenerate cases."""
import numpy as np
from .core import paired, fusion_metrics, quality_metrics


def correlation(a, b):
    a, b = a.ravel() - a.mean(), b.ravel() - b.mean()
    denominator = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.clip(a @ b / denominator, -1, 1)) if denominator else None


def mutual_information(a, b):
    joint = np.bincount((a.astype(np.int64) * 256 + b.astype(np.int64)).ravel(), minlength=65536).reshape(256, 256)
    joint = joint / joint.sum()
    independent = joint.sum(axis=1)[:, None] * joint.sum(axis=0)[None, :]
    mask = joint > 0
    return float(np.sum(joint[mask] * np.log2(joint[mask] / independent[mask])))


def fusion_pair_metrics(fused, source_a, source_b):
    fused, source_a = paired(fused, source_a)
    _, source_b = paired(fused, source_b)
    for image in (fused, source_a, source_b):
        fusion_metrics(image)  # Enforce finite, integral 8-bit grayscale inputs.
    result = fusion_metrics(fused)
    dx, dy = np.diff(fused, axis=1)[:-1, :], np.diff(fused, axis=0)[:, :-1]
    result["AG"] = float(np.mean(np.sqrt((dx ** 2 + dy ** 2) / 2)))
    result["MI_A"] = mutual_information(source_a, fused)
    result["MI_B"] = mutual_information(source_b, fused)
    result["MI"] = result["MI_A"] + result["MI_B"]
    result["CC_A"], result["CC_B"] = correlation(source_a, fused), correlation(source_b, fused)
    result["CC"] = None if result["CC_A"] is None or result["CC_B"] is None else (result["CC_A"] + result["CC_B"]) / 2
    first, second = correlation(fused - source_b, source_a), correlation(fused - source_a, source_b)
    result["SCD"] = None if first is None or second is None else first + second
    result["SSIM_A"] = quality_metrics(fused, source_a)["SSIM"]
    result["SSIM_B"] = quality_metrics(fused, source_b)["SSIM"]
    result["SSIM_mean"] = (result["SSIM_A"] + result["SSIM_B"]) / 2
    return result
