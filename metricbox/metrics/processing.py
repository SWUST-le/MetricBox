"""Semantic-label, tolerant edge-map and no-reference grayscale measurements."""
import math
import numpy as np
from .core import paired, image_array, fusion_metrics


def semantic_confusion(pred, target, num_classes, ignore_label=None):
    if type(num_classes) is not int or not 2 <= num_classes <= 256:
        raise ValueError("类别数须为 2–256 的整数")
    if ignore_label is not None and (type(ignore_label) is not int or not 0 <= ignore_label <= 255):
        raise ValueError("忽略标签须为 0–255 的整数或留空")
    pred, target = paired(pred, target)
    if pred.ndim != 2 or any(not np.equal(array, np.floor(array)).all() for array in (pred, target)):
        raise ValueError("语义分割输入须为二维整数类别 ID 图")
    valid = np.ones(target.shape, dtype=bool) if ignore_label is None else target != ignore_label
    p, t = pred[valid], target[valid]
    if np.any((p < 0) | (p >= num_classes) | (t < 0) | (t >= num_classes)):
        raise ValueError("有效像素类别 ID 超出 [0, num_classes-1]；不接受 RGB 颜色标签")
    matrix = np.bincount((t * num_classes + p).astype(np.int64), minlength=num_classes ** 2)
    return matrix.reshape(num_classes, num_classes), int((~valid).sum())


def semantic_metrics(matrix):
    matrix = np.asarray(matrix, dtype=np.int64)
    total = int(matrix.sum())
    if not total:
        return {key: None for key in ("PixelAccuracy", "MeanAccuracy", "mIoU", "FWIoU", "mDice", "Kappa")}, []
    tp, support, predicted = np.diag(matrix), matrix.sum(axis=1), matrix.sum(axis=0)
    union = support + predicted - tp
    iou = np.divide(tp, union, out=np.full(len(tp), np.nan), where=union > 0)
    dice = np.divide(2 * tp, support + predicted, out=np.full(len(tp), np.nan), where=support + predicted > 0)
    recall = np.divide(tp, support, out=np.full(len(tp), np.nan), where=support > 0)
    accuracy = float(tp.sum() / total)
    expected = float(support.astype(float) @ predicted.astype(float) / total ** 2)
    summary = {"PixelAccuracy": accuracy, "MeanAccuracy": float(np.nanmean(recall)),
               "mIoU": float(np.nanmean(iou)), "FWIoU": float(np.nansum(support / total * iou)),
               "mDice": float(np.nanmean(dice)), "Kappa": (accuracy - expected) / (1 - expected) if expected < 1 else None}
    def number(value):
        return None if np.isnan(value) else float(value)
    detail = [{"class_id": i, "IoU": number(iou[i]), "Dice": number(dice[i]), "Recall": number(recall[i]),
               "GT_pixels": int(support[i]), "Pred_pixels": int(predicted[i])} for i in range(len(tp))]
    return summary, detail


def edge_metrics(pred, target, threshold=127, radius=1):
    pred, target = paired(pred, target)
    if pred.ndim != 2 or not math.isfinite(threshold):
        raise ValueError("边缘评估须为单通道图，阈值须为有限数值")
    if type(radius) is not int or not 0 <= radius <= 20:
        raise ValueError("容差半径须为 0–20 的整数像素")
    p, t = pred > threshold, target > threshold
    def dilate(mask):
        result = np.zeros_like(mask)
        h, w = mask.shape
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if dy * dy + dx * dx > radius * radius or abs(dy) >= h or abs(dx) >= w:
                    continue
                result[max(0, dy):min(h, h + dy), max(0, dx):min(w, w + dx)] |= mask[
                    max(0, -dy):min(h, h - dy), max(0, -dx):min(w, w - dx)]
        return result
    npred, ntrue = int(p.sum()), int(t.sum())
    mp, mt = int((p & dilate(t)).sum()), int((t & dilate(p)).sum())
    precision, recall = mp / npred if npred else 0., mt / ntrue if ntrue else 0.
    if npred == ntrue == 0:
        precision = recall = 1.
    intersection, union = int((p & t).sum()), int((p | t).sum())
    return {"EdgePrecision": precision, "EdgeRecall": recall,
            "EdgeF1": 2 * precision * recall / (precision + recall) if precision + recall else 0.,
            "IoU_exact": intersection / union if union else 1., "PredEdges": npred, "TrueEdges": ntrue,
            "MatchedPredEdges": mp, "MatchedTrueEdges": mt}


def no_reference_metrics(image):
    image = image_array(image)
    basic = fusion_metrics(image)  # Finite integral 8-bit grayscale.
    if min(image.shape) < 3:
        raise ValueError("清晰度统计需要至少 3×3 的灰度图")
    laplace = (image[:-2, 1:-1] + image[2:, 1:-1] + image[1:-1, :-2] + image[1:-1, 2:] - 4 * image[1:-1, 1:-1])
    gx = (image[:-2, 2:] + 2 * image[1:-1, 2:] + image[2:, 2:] - image[:-2, :-2] - 2 * image[1:-1, :-2] - image[2:, :-2])
    gy = (image[2:, :-2] + 2 * image[2:, 1:-1] + image[2:, 2:] - image[:-2, :-2] - 2 * image[:-2, 1:-1] - image[:-2, 2:])
    return {"MeanBrightness": float(image.mean()), "ContrastSD": basic["SD"], "Entropy": basic["EN"],
            "DynamicRange": float(image.max() - image.min()), "LaplacianVariance": float(np.var(laplace)),
            "Tenengrad": float(np.mean(gx ** 2 + gy ** 2)), "ClippedFraction": float(np.mean((image == 0) | (image == 255)))}
