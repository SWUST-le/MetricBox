"""Common file/directory CLI for additional image processing measurements."""
import argparse
from pathlib import Path
from .cli import image_files, save_result


def main(kind, argv=None):
    parser = argparse.ArgumentParser(description="MetricBox 图像处理指标")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--xlsx", type=Path)
    if kind == "no_reference":
        parser.add_argument("--image", type=Path)
        names = ("image",)
    else:
        parser.add_argument("--pred", type=Path)
        parser.add_argument("--target", type=Path)
        names = ("pred", "target")
    if kind == "semantic":
        parser.add_argument("--num-classes", type=int, default=2)
        parser.add_argument("--ignore-label", type=int)
    if kind == "edges":
        parser.add_argument("--threshold", type=float, default=127)
        parser.add_argument("--radius", type=int, default=1)
    args = parser.parse_args(argv)
    paths = [getattr(args, key) for key in names]
    if (args.demo and any(paths)) or (not args.demo and not all(paths)):
        parser.error("请指定全部真实输入，或单独使用 --demo")
    try:
        import numpy as np
        from PIL import Image
        from .processing import semantic_confusion, semantic_metrics, edge_metrics, no_reference_metrics
        used, records = [], []
        if args.demo:
            image = np.arange(256, dtype=np.uint8).reshape(16, 16)
            if kind == "semantic":
                image = (image > 127).astype(np.uint8)
            items = [("演示图", image, image)]
        else:
            maps = [image_files(path) for path in paths]
            if all(path.is_file() for path in paths):
                files = [(paths[0].name, *paths)]
            elif all(path.is_dir() for path in paths) and all(m.keys() == maps[0].keys() for m in maps[1:]):
                files = [(name, *[m[name] for m in maps]) for name in maps[0]]
            else:
                raise ValueError("输入须全部是单文件，或按相对文件名严格配对的目录")
            used = [path for _, *row in files for path in row]
            def load(path):
                with Image.open(path) as image:
                    modes = ("L", "P") if kind == "semantic" else ("L",)
                    if image.mode not in modes:
                        raise ValueError(f"输入须为 {'L/P 类别 ID' if kind == 'semantic' else 'L 灰度'} 图：{path}")
                    return np.array(image)
            items = ((name, load(row[0]), load(row[1]) if len(row) == 2 else None) for name, *row in files)
        total = None
        settings = {}
        for name, pred, target in items:
            if kind == "semantic":
                matrix, ignored = semantic_confusion(pred, target, args.num_classes, args.ignore_label)
                total = matrix.copy() if total is None else total + matrix
                metrics, _ = semantic_metrics(matrix)
                metrics.update(ValidPixels=int(matrix.sum()), IgnoredPixels=ignored)
                settings = {"num_classes": args.num_classes, "ignore_label": args.ignore_label,
                            "averaging": "global confusion; absent classes excluded from class means"}
            elif kind == "edges":
                metrics = edge_metrics(pred, target, args.threshold, args.radius)
                settings = {"threshold": args.threshold, "radius_pixels": args.radius,
                            "matching": "Euclidean disk; independent nearest-within-radius; not one-to-one BSDS"}
            else:
                metrics = no_reference_metrics(pred)
                settings = {"Laplacian": "4-neighbour, valid interior, population variance",
                            "Tenengrad": "unnormalized 3x3 Sobel energy, valid interior", "range": "0-255, no rescaling"}
            records.append({"name": name, "metrics": metrics})
        result = {"task": kind, "demo": args.demo, "count": len(records), "results": records,
                  "settings": settings, "inputs": {key: str(path.resolve()) for key, path in zip(names, paths) if path}}
        if kind == "semantic":
            if not total.sum():
                raise ValueError("所有真值像素均被忽略，数据集指标无定义")
            summary, classes = semantic_metrics(total)
            result.update(summary=summary, per_class=classes, labels=list(range(args.num_classes)), confusion_matrix=total.tolist())
        else:
            keys = ("EdgePrecision", "EdgeRecall", "EdgeF1", "IoU_exact") if kind == "edges" else records[0]["metrics"]
            result["mean_per_image"] = {key: float(np.mean([r["metrics"][key] for r in records])) for key in keys}
        save_result(result, args, used)
    except ImportError as exc:
        parser.error(f"请安装 requirements-metrics.txt：{exc}")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
