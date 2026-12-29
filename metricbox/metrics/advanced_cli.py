"""CLI for detection JSON and two-source fusion image evaluation."""
import argparse
import json
from pathlib import Path

from .cli import pair_image_paths, save_result
from ..progress import report_progress, track_progress


def main(kind, argv=None):
    parser = argparse.ArgumentParser(description="MetricBox 检测 / 双源融合评估")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--append-xlsx", action="store_true", help="追加至已有同任务 Excel 工作簿")
    parser.add_argument("--xlsx", type=Path)
    if kind == "detection":
        parser.add_argument("--pred", type=Path)
        parser.add_argument("--target", type=Path)
        parser.add_argument("--confidence", type=float, default=0.5, help="仅用于 P/R/F1；AP 使用全部预测")
        names = ("pred", "target")
    else:
        parser.add_argument("--image", type=Path)
        parser.add_argument("--source-a", type=Path)
        parser.add_argument("--source-b", type=Path)
        names = ("image", "source_a", "source_b")
    args = parser.parse_args(argv)
    paths = [getattr(args, key) for key in names]
    if args.demo and any(paths):
        parser.error("--demo 不能与真实输入同时使用")
    if not args.demo and not all(paths):
        parser.error("请填写全部输入路径，或使用 --demo")
    try:
        report_progress(0, 0, "正在加载依赖、扫描与配对数据")
        import numpy as np
        from PIL import Image
        used = []
        if kind == "detection":
            from .detection import detection_metrics
            if args.demo:
                target = [{"image_id": "demo", "class_id": 0, "bbox": [0, 0, 10, 10]}]
                pred = [{**target[0], "score": 0.9}]
            else:
                used = paths
                pred, target = [json.loads(path.read_text(encoding="utf-8-sig")) for path in paths]
            summary, records = detection_metrics(pred, target, args.confidence,
                progress_callback=lambda done, total: report_progress(done, total, "检测评估（类别×IoU 任务组）"))
            count = len({(type(row["image_id"]).__name__, row["image_id"]) for row in pred + target})
            result = {"summary": summary, "results": records, "count": count,
                      "settings": {"confidence_for_PR": args.confidence, "PR_IoU": 0.5,
                                   "AP": "101 recall points; IoU 0.50:0.05:0.95; all boxes; no crowd/ignore/area filtering"}}
        else:
            from .fusion_pair import fusion_pair_metrics
            if args.demo:
                a = np.arange(256, dtype=np.uint8).reshape(16, 16)
                b = np.flipud(a)
                triples = [("演示图", a, a, b)]
                total = 1
            else:
                files = pair_image_paths(*paths)
                used = [path for _, *items in files for path in items]
                def load(path):
                    with Image.open(path) as image:
                        if image.mode != "L":
                            raise ValueError(f"双源融合仅接受 8 位 L 灰度图：{path}")
                        return np.array(image)
                triples = ((name, *[load(path) for path in items]) for name, *items in files)
                total = len(files)
            records = [{"name": name, "metrics": fusion_pair_metrics(f, a, b)} for name, f, a, b in track_progress(triples, total)]
            averages = {key: None if any(r["metrics"][key] is None for r in records) else
                        float(np.mean([r["metrics"][key] for r in records])) for key in records[0]["metrics"]}
            result = {"mean_per_image": averages, "results": records, "count": len(records),
                      "settings": {"MI": "256 bins; log2; MI_A + MI_B", "CC": "mean(CC_A, CC_B)",
                                   "SCD": "corr(F-B,A) + corr(F-A,B)", "undefined_correlation": "null; not excluded from mean"}}
        result.update(task=kind, demo=args.demo,
                      inputs={key: str(path.resolve()) for key, path in zip(names, paths) if path})
        save_result(result, args, used)
    except ImportError as exc:
        parser.error(f"请安装 requirements-metrics.txt：{exc}")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
