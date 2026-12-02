"""All-size XYXY detection AP: greedy matching, 101 recall points, no crowd/ignore."""
import math
import numpy as np


def validate_records(records, prediction=False):
    if not isinstance(records, list):
        raise ValueError("检测数据须为 JSON 对象列表")
    for row in records:
        if not isinstance(row, dict):
            raise ValueError("每条检测记录须为对象")
        allowed = {"image_id", "class_id", "bbox"} | ({"score"} if prediction else set())
        if set(row) != allowed:
            raise ValueError(f"记录字段须恰为 {sorted(allowed)}；不支持 crowd、ignore 或 COCO 原始结构")
        if type(row["image_id"]) not in (int, str) or row["image_id"] == "":
            raise ValueError("image_id 须为非空字符串或整数")
        if type(row["class_id"]) is not int or row["class_id"] < 0:
            raise ValueError("class_id 须为非负整数")
        box = row["bbox"]
        if not isinstance(box, list) or len(box) != 4 or any(type(v) not in (int, float) or not math.isfinite(v) for v in box):
            raise ValueError("bbox 须为有限数值 [xmin, ymin, xmax, ymax]")
        if box[0] < 0 or box[1] < 0 or box[2] <= box[0] or box[3] <= box[1]:
            raise ValueError("bbox 需非负坐标及正面积，使用连续 XYXY 坐标（不加 1）")
        if prediction and (type(row["score"]) not in (int, float) or not math.isfinite(row["score"]) or not 0 <= row["score"] <= 1):
            raise ValueError("score 须为 [0,1] 内有限数值")


def box_iou(a, b):
    overlap = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - overlap
    return overlap / union


def detection_metrics(predictions, targets, confidence=0.5, progress_callback=None):
    validate_records(predictions, True)
    validate_records(targets)
    if not targets:
        raise ValueError("真值列表为空，AP 无定义；至少需要一条真值")
    if not math.isfinite(confidence) or not 0 <= confidence <= 1:
        raise ValueError("confidence 须在 [0,1] 内")
    classes = sorted({r["class_id"] for r in predictions + targets})
    details = []
    tasks = len(classes) * 10
    if progress_callback:
        progress_callback(0, tasks)
    for label in classes:
        gt = [r for r in targets if r["class_id"] == label]
        pred = sorted((r for r in predictions if r["class_id"] == label), key=lambda r: -r["score"])
        aps = []
        operating_tp = operating_fp = 0
        for threshold in np.linspace(0.5, 0.95, 10):
            matched = set()
            hits = []
            for row in pred:
                candidates = [(box_iou(row["bbox"], target["bbox"]), index) for index, target in enumerate(gt)
                              if index not in matched and type(row["image_id"]) is type(target["image_id"])
                              and row["image_id"] == target["image_id"]]
                overlap, index = max(candidates, default=(0, -1))
                hit = index >= 0 and overlap + 1e-12 >= threshold
                hits.append(int(hit))
                if hit:
                    matched.add(index)
                if threshold == 0.5 and row["score"] >= confidence:
                    operating_tp += int(hit)
                    operating_fp += int(not hit)
            if gt:
                tp = np.cumsum(hits)
                recalls = tp / len(gt)
                precisions = tp / np.arange(1, len(hits) + 1)
                aps.append(float(np.mean([np.max(precisions[recalls >= point], initial=0)
                                          for point in np.linspace(0, 1, 101)])))
            else:
                aps.append(None)
            if progress_callback:
                progress_callback(len(details) * 10 + len(aps), tasks)
        fn = len(gt) - operating_tp
        precision = operating_tp / (operating_tp + operating_fp) if operating_tp + operating_fp else 0.0
        recall = operating_tp / len(gt) if gt else 0.0
        details.append({"name": str(label), "metrics": {
            "AP50": aps[0], "AP75": aps[5], "AP50_95": float(np.mean(aps)) if gt else None,
            "Precision": precision, "Recall": recall, "F1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
            "TP": operating_tp, "FP": operating_fp, "FN": fn, "GT": len(gt), "Predictions": len(pred)}})
    evaluated = [r["metrics"] for r in details if r["metrics"]["GT"]]
    tp, fp, fn = (sum(r["metrics"][key] for r in details) for key in ("TP", "FP", "FN"))
    p, r = tp / (tp + fp) if tp + fp else 0.0, tp / (tp + fn)
    summary = {"mAP50": float(np.mean([m["AP50"] for m in evaluated])),
               "mAP75": float(np.mean([m["AP75"] for m in evaluated])),
               "mAP50_95": float(np.mean([m["AP50_95"] for m in evaluated])),
               "Precision": p, "Recall": r, "F1": 2 * p * r / (p + r) if p + r else 0.0,
               "TP": tp, "FP": fp, "FN": fn}
    return summary, details
