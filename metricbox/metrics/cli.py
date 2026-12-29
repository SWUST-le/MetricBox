"""Shared CLI for bundled metric scripts; single-file or strict folder pairing."""

import argparse
import json
import math
from pathlib import Path
from ..progress import report_progress, report_stage, track_progress


def json_safe(value):
    if isinstance(value, float) and not math.isfinite(value):
        return "Infinity" if value > 0 else "-Infinity"
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_safe(item) for item in value]
    return value


def save_result(result, args, used_paths):
    report_stage("正在准备导出结果")
    text = json.dumps(json_safe(result), ensure_ascii=False, indent=2, allow_nan=False)
    destinations = [path for path in (args.output, args.xlsx) if path is not None]
    if args.append_xlsx:
        if not any(path.suffix.lower() == ".xlsx" for path in destinations):
            raise ValueError("追加时须指定已有 Excel 工作簿")
        if args.output and args.output.suffix.lower() == ".json" and args.output.exists():
            raise ValueError("配套 JSON 已存在，请指定新路径")
    if args.xlsx and args.xlsx.suffix.lower() != ".xlsx":
        raise ValueError("--xlsx 文件须使用 .xlsx 扩展名")
    if args.output and args.output.suffix.lower() not in (".json", ".xlsx"):
        raise ValueError("--output 文件须使用 .json 或 .xlsx 扩展名")
    if len({path.resolve() for path in destinations}) != len(destinations):
        raise ValueError("JSON 与 Excel 输出路径不能重复")
    for path in destinations:
        if path.resolve() in {item.resolve() for item in used_paths}:
            raise ValueError("结果文件不能覆盖输入文件")
    for path in destinations:
        if path.suffix.lower() == ".xlsx":
            report_stage("正在导出 Excel")
            from .excel import write_xlsx
            write_xlsx(json_safe(result), path, append=args.append_xlsx)
    if args.output and args.output.suffix.lower() == ".json":
        report_stage("正在保存 JSON")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    report_stage("结果已保存，正在结束")
    print(text, flush=True)


def image_files(path):
    if not path.exists():
        raise ValueError(f"输入不存在：{path}")
    if path.is_file():
        return {path.name: path}
    files = {str(item.relative_to(path)): item for item in sorted(path.rglob("*"))
             if item.is_file() and item.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}}
    if not files:
        raise ValueError(f"目录中没有支持的图像：{path}")
    return files


def pair_image_paths(*inputs):
    """Prefer exact relative names, then unique relative stems across all inputs.

    Match directories before opening images. Never drop unmatched files, match by
    sorting order, or guess between multiple extensions of the same stem.
    """
    paths = [Path(path) for path in inputs]
    if not paths:
        raise ValueError("至少需要一个输入路径")
    maps = [image_files(path) for path in paths]
    if all(path.is_file() for path in paths):
        return [(paths[0].name, *paths)]
    if not all(path.is_dir() for path in paths):
        raise ValueError("输入须全部为单文件，或全部为目录")
    if all(mapping.keys() == maps[0].keys() for mapping in maps[1:]):
        return [(name, *[mapping[name] for mapping in maps]) for name in maps[0]]
    stem_maps = []
    for directory, mapping in zip(paths, maps):
        stems = {}
        for name, path in mapping.items():
            stem = Path(name).with_suffix("").as_posix()
            if stem in stems:
                raise ValueError(f"配对存在歧义：{directory} 中主文件名 {stem} 对应多个文件："
                                 f"{stems[stem].name}、{path.name}。请统一文件名或保留唯一版本。")
            stems[stem] = path
        stem_maps.append(stems)
    for directory, mapping in zip(paths[1:], stem_maps[1:]):
        if mapping.keys() != stem_maps[0].keys():
            missing = sorted(stem_maps[0].keys() - mapping.keys())
            extra = sorted(mapping.keys() - stem_maps[0].keys())
            raise ValueError(f"目录不匹配（已忽略扩展名，仍须同一相对主文件名）：{directory}；"
                             f"缺少 {len(missing)} 项：{missing[:5]}；多出 {len(extra)} 项：{extra[:5]}")
    return [(str(path.relative_to(paths[0])), *[mapping[stem] for mapping in stem_maps])
            for stem, path in stem_maps[0].items()]


def main(kind, argv=None):
    parser = argparse.ArgumentParser(description=f"MetricBox 内置指标：{kind}（默认不运行演示，须显式 --demo）")
    parser.add_argument("--demo", action="store_true", help="使用内存中的演示数据，不代表真实评估")
    parser.add_argument("--output", type=Path, help="保存 JSON 或 XLSX 结果（按扩展名选择）")
    parser.add_argument("--append-xlsx", action="store_true", help="追加至已有同任务 Excel 工作簿")
    parser.add_argument("--xlsx", type=Path, help="额外保存 Excel .xlsx，可与 --output 的 JSON 同时使用")
    if kind == "fusion":
        parser.add_argument("--image", type=Path, help="8 位灰度融合图或目录")
    else:
        parser.add_argument("--pred", type=Path, help="预测图/目录，分类时为 JSON 标签文件")
        parser.add_argument("--target", type=Path, help="真值图/目录，分类时为 JSON 标签文件")
    if kind == "quality":
        parser.add_argument("--data-range", type=float, default=255.0, help="像素动态范围，默认 255，不自动归一化")
    if kind == "segmentation":
        parser.add_argument("--threshold", type=float, default=127.0, help="像素值严格大于阈值为前景；0/1 掩膜请设为 0.5")
    args = parser.parse_args(argv)
    inputs = [getattr(args, key, None) for key in ("pred", "target", "image")]
    if args.demo and any(inputs):
        parser.error("--demo 不能与真实数据输入同时使用，请移除 --demo")
    if not args.demo and (not args.image if kind == "fusion" else not args.pred or not args.target):
        parser.error("请选择输入文件，或显式使用 --demo 运行演示")
    try:
        report_progress(0, 0, "正在加载依赖、扫描与配对数据")
        import numpy as np
        from PIL import Image
        from .core import quality_metrics, segmentation_metrics, classification_metrics, fusion_metrics

        def load(path):
            with Image.open(path) as image:
                if image.mode not in ("L", "RGB"):
                    raise ValueError(f"仅接受 8 位 L/RGB 图像，请先显式转换：{path}（{image.mode}）")
                return np.array(image)

        records = []
        used_paths = []
        if kind == "classification":
            if args.demo:
                pred, target = [0, 1, 1, 2], [0, 1, 2, 2]
            else:
                used_paths = [args.pred, args.target]
                pred = json.loads(args.pred.read_text(encoding="utf-8-sig"))
                target = json.loads(args.target.read_text(encoding="utf-8-sig"))
            metrics = classification_metrics(pred, target, progress_callback=lambda done, total: report_progress(done, total, "分类评估（样本）"))
            records.append({"name": "labels", "metrics": metrics})
        else:
            if args.demo:
                target = np.arange(256, dtype=np.uint8).reshape(16, 16)
                pred = np.clip(target.astype(float) + 5, 0, 255).astype(np.uint8)
                pairs = [("演示数据", pred, target)]
                total = 1
            elif kind == "fusion":
                images = image_files(args.image)
                used_paths = list(images.values())
                pairs = ((name, load(path), None) for name, path in images.items())
                total = len(images)
            else:
                paired_paths = pair_image_paths(args.pred, args.target)
                used_paths = [path for _, p, t in paired_paths for path in (p, t)]
                pairs = ((name, load(p), load(t)) for name, p, t in paired_paths)
                total = len(paired_paths)
            for name, pred, target in track_progress(pairs, total):
                if kind == "quality":
                    metrics = quality_metrics(pred, target, args.data_range)
                elif kind == "segmentation":
                    metrics = segmentation_metrics(pred, target, args.threshold)
                else:
                    metrics = fusion_metrics(pred)
                records.append({"name": name, "metrics": metrics})
        result = {"task": kind, "demo": args.demo, "count": len(records), "results": records}
        if kind != "classification":
            keys = [key for key in records[0]["metrics"] if key not in ("TP", "FP", "FN", "TN")]
            result["mean_per_image"] = {key: float(np.mean([row["metrics"][key] for row in records])) for key in keys}
        result["settings"] = {key: getattr(args, key) for key in ("data_range", "threshold") if hasattr(args, key)}
        result["inputs"] = {key: str(getattr(args, key).resolve()) for key in ("pred", "target", "image")
                            if getattr(args, key, None) is not None}
        save_result(result, args, used_paths)
    except ImportError as exc:
        parser.error(f"缺少指标依赖，请在所选 Python 环境安装：python -m pip install -r requirements-metrics.txt（{exc}）")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
