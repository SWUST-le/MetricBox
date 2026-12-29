"""Translate image form values into an isolated, real-data metric job."""

from dataclasses import dataclass, replace
from datetime import datetime
import math
from pathlib import Path
import uuid

from .builtin_catalog import builtin_entries
from .models import ScriptEntry


@dataclass
class ImageJob:
    entry: ScriptEntry
    output: Path
    xlsx_output: Path | None = None


def prepare_image_job(kind, original, processed, output, threshold, data_range,
                      result_dir, template=None, output_format="json", source_b="",
                      num_classes="2", ignore_label="", edge_radius="1", append_excel=False):
    if kind not in ("quality", "segmentation", "fusion", "fusion_pair", "detection", "semantic", "edges", "no_reference"):
        raise ValueError("请选择支持的图像指标")

    def input_path(value, label):
        if not value.strip():
            raise ValueError(f"请选择或填写{label}路径")
        path = Path(value.strip()).expanduser()
        if not path.is_absolute():
            raise ValueError(f"{label}请填写绝对路径，或使用选择按钮")
        path = path.resolve()
        if not path.is_file() and not path.is_dir():
            raise ValueError(f"{label}不存在：{path}")
        return path

    prediction = input_path(processed, "处理后图像")
    reference = None if kind in ("fusion", "no_reference") else input_path(original, "原始图像 / 真值")
    second_source = input_path(source_b, "源图 B") if kind == "fusion_pair" else None
    if kind == "detection" and any(not path.is_file() or path.suffix.lower() != ".json" for path in (prediction, reference)):
        raise ValueError("目标检测需要两份 JSON 标注文件")
    if reference and prediction.is_dir() != reference.is_dir():
        raise ValueError("原始图像与处理后图像必须同时选择单张图片，或同时选择目录")
    if output.strip():
        destination = Path(output.strip()).expanduser()
        if not destination.is_absolute():
            raise ValueError("结果文件请填写绝对路径，或使用选择按钮")
        if destination.suffix.lower() not in (".json", ".xlsx"):
            raise ValueError("结果文件须使用 .json 或 .xlsx 扩展名")
        output_format = destination.suffix.lower()[1:]
        destination = destination.resolve()
    else:
        if output_format not in ("json", "xlsx"):
            raise ValueError("请选择 JSON 或 Excel 输出格式")
        name = f"{kind}_{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:8]}.{output_format}"
        destination = Path(result_dir).resolve() / name
    if destination in (prediction, reference, second_source) or destination.is_dir():
        raise ValueError("结果文件不能覆盖输入文件或目录")
    if append_excel:
        if not output.strip() or output_format != "xlsx" or not destination.is_file():
            raise ValueError("请选择已有的 MetricBox Excel 工作簿（.xlsx）")
    elif destination.exists():
        raise ValueError("结果文件已存在，请选择新文件名，避免覆盖历史结果")
    xlsx_output = destination if output_format == "xlsx" else None
    if xlsx_output:
        destination = destination.with_suffix(".json")
        if append_excel:
            destination = destination.with_name(f"{destination.stem}_{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:8]}.json")
        if destination.exists() or destination in (prediction, reference, second_source):
            raise ValueError("配套 JSON 文件已存在或与输入重复，请选择新文件名")
    arguments = ["--image", str(prediction)] if kind in ("fusion", "no_reference") else [
        "--pred", str(prediction), "--target", str(reference)]
    if second_source:
        if second_source.is_dir() != prediction.is_dir():
            raise ValueError("双源融合三路输入须全部为图片，或全部为目录")
        arguments = ["--image", str(prediction), "--source-a", str(reference), "--source-b", str(second_source)]
    if kind in ("quality", "segmentation", "edges"):
        label, value = ("动态范围", data_range) if kind == "quality" else ("掩膜阈值", threshold)
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{label}须为有效数值") from exc
        if not math.isfinite(number) or (kind == "quality" and number <= 0):
            raise ValueError(f"{label}须为有限数值，且动态范围须大于零")
        arguments += ["--data-range" if kind == "quality" else "--threshold", str(number)]
    def integer(value, label, low, high):
        try:
            result = int(str(value).strip())
        except ValueError as exc:
            raise ValueError(f"{label}须为整数") from exc
        if not low <= result <= high:
            raise ValueError(f"{label}须在 {low}–{high} 之间")
        return str(result)
    if kind == "semantic":
        arguments += ["--num-classes", integer(num_classes, "类别数", 2, 256)]
        if str(ignore_label).strip():
            arguments += ["--ignore-label", integer(ignore_label, "忽略标签", 0, 255)]
    if kind == "edges":
        arguments += ["--radius", integer(edge_radius, "容差半径", 0, 20)]
    arguments += ["--output", str(destination)]
    if xlsx_output:
        arguments += ["--xlsx", str(xlsx_output)]
    if append_excel:
        arguments.append("--append-xlsx")
    default = next(entry for entry in builtin_entries() if Path(entry.path).stem == kind)
    return ImageJob(replace(template or default, arguments=arguments), destination, xlsx_output)
