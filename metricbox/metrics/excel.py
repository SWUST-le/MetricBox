"""Portable application XLSX exporter. Loaded only when Excel output is requested."""

import math
import os
from pathlib import Path
import tempfile


def _append_experiment(existing, incoming):
    from copy import copy
    from openpyxl.utils import get_column_letter

    if "汇总" not in existing or existing["汇总"]["B2"].value != "task":
        raise ValueError("请选择 MetricBox 导出的工作簿")
    summary = existing["汇总"]
    if summary["C2"].value != incoming["汇总"]["C2"].value:
        raise ValueError("已有表格的计算任务不同，请选择同一任务的表格或新建文件")
    numbered = summary.max_column == 4
    run = 2
    if numbered:
        ids = [cell.value for cell in summary["D"][1:]]
        if not ids or any(type(value) is not int for value in ids):
            raise ValueError("汇总表的实验编号无效")
        run = max(ids) + 1

    for source in incoming:
        previous = f"混淆矩阵 {run - 1}" if source.title == "混淆矩阵" and numbered else source.title
        if previous not in existing:
            raise ValueError(f"工作簿缺少工作表：{source.title}")
        # Class labels and matrix dimensions can change between runs.
        matrix = source.title == "混淆矩阵"
        if matrix:
            if run == 2:
                existing[source.title].title = "混淆矩阵 1"
            target = existing.create_sheet(f"混淆矩阵 {run}")
            target.freeze_panes = "B2"
            target.sheet_view.showGridLines = False
            start = 1
        else:
            target = existing[source.title]
            expected = [cell.value for cell in source[1]]
            if numbered:
                expected.append("实验编号")
            if [cell.value for cell in target[1]] != expected:
                raise ValueError(f"工作表「{source.title}」列与本次结果不一致，请新建文件")
            column = source.max_column + 1
            if not numbered:
                header = target.cell(1, column, "实验编号")
                header.font = copy(target["A1"].font)
                header.fill = copy(target["A1"].fill)
                header.alignment = copy(target["A1"].alignment)
                target.column_dimensions[get_column_letter(column)].width = 16
                for index in range(2, target.max_row + 1):
                    target.cell(index, column, 1)
            start = 2
        offset = 0 if matrix else target.max_row - 1
        for key, dimension in source.column_dimensions.items():
            dest = target.column_dimensions[key]
            dest.width = max(dest.width, dimension.width)
        for row in source.iter_rows(min_row=start):
            index = offset + row[0].row
            target.row_dimensions[index].height = source.row_dimensions[row[0].row].height
            for cell in row:
                dest = target.cell(index, cell.column, cell.value)
                dest.data_type = cell.data_type
                dest.font = copy(cell.font)
                dest.alignment = copy(cell.alignment)
                dest.fill = copy(cell.fill)
                dest.number_format = cell.number_format
            if not matrix:
                target.cell(index, column, run)
        target.auto_filter.ref = target.dimensions


def write_xlsx(result, destination, append=False):
    from openpyxl import Workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    book = Workbook()
    book.remove(book.active)

    def sheet(name, rows, header_row=1):
        page = book.create_sheet(name)
        page.sheet_view.showGridLines = False
        for row in rows:
            for value in row:
                if isinstance(value, str) and (len(value) > 32767 or ILLEGAL_CHARACTERS_RE.search(value)):
                    raise ValueError("表格文本超出 Excel 限制或包含不支持的控制字符")
            page.append(row)
        for row in page:
            for cell in row:
                value = cell.value
                if isinstance(value, float) and not math.isfinite(value):
                    cell.value = "Infinity" if value > 0 else "-Infinity"
                if isinstance(cell.value, str):
                    if len(cell.value) > 32767 or ILLEGAL_CHARACTERS_RE.search(cell.value):
                        raise ValueError("表格文本超出 Excel 限制或包含不支持的控制字符")
                    # Labels and filenames are always data, even if they start with '='.
                    cell.data_type = "s"
                cell.font = Font(name="Microsoft YaHei", size=10, color="1B2940")
                cell.alignment = Alignment(vertical="center", horizontal="right" if cell.data_type == "n" else "left", wrap_text=True)
                if isinstance(cell.value, float):
                    cell.number_format = "0.000000"
                elif isinstance(cell.value, int) and not isinstance(cell.value, bool):
                    cell.number_format = "#,##0"
        for cell in page[header_row]:
            cell.fill = PatternFill("solid", fgColor="294477")
            cell.font = Font(name="Microsoft YaHei", size=10, bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center", vertical="center")
        page.row_dimensions[header_row].height = 26
        for column in range(1, page.max_column + 1):
            width = max((sum(2 if ord(ch) > 127 else 1 for ch in str(page.cell(row, column).value or ""))
                         for row in range(header_row, page.max_row + 1)), default=12)
            page.column_dimensions[get_column_letter(column)].width = min(65, max(16, width + 3))
        for row in range(header_row + 1, page.max_row + 1):
            line_count = max((math.ceil(sum(2 if ord(ch) > 127 else 1 for ch in str(cell.value or "")) /
                                        page.column_dimensions[cell.column_letter].width) for cell in page[row]), default=1)
            page.row_dimensions[row].height = max(23, min(120, 17 * line_count))
        if name != "汇总":
            page.freeze_panes = "B2"
            page.auto_filter.ref = page.dimensions
        return page

    summary = [["类别", "项目", "值"], ["任务", "task", result["task"]],
               ["任务", "演示数据", result["demo"]], ["任务", "记录数", result["count"]]]
    if "summary" in result:
        summary += [["数据集汇总", key, value] for key, value in result["summary"].items()]
    elif "mean_per_image" in result:
        summary += [["逐图等权平均", key, value] for key, value in result["mean_per_image"].items()]
    else:
        metrics = result["results"][0]["metrics"]
        summary.append(["分类汇总", "Accuracy", metrics["Accuracy"]])
        for method in ("macro", "weighted", "micro"):
            summary += [[method, key, value] for key, value in metrics[method].items()]
    summary += [["输入", key, value] for key, value in result.get("inputs", {}).items()]
    summary += [["计算参数", key, value] for key, value in result.get("settings", {}).items()]
    summary += [["说明", "汇总口径", "全局像素混淆矩阵；真值 ignore 像素不参与，缺席类别不按零参与类别平均。" if result["task"] == "semantic" else "检测 AP 先按类别计算后平均；P/R/F1 按数据集累计匹配计数。" if result["task"] == "detection" else "图像指标为逐图等权平均；不是合并全部像素后的全局指标。"],
                ["说明", "Infinity", "正无穷，例如相同图像的 PSNR；按文本保留，不替换成零。"],
                ["说明", "结果类型", "本次计算的静态数值，不含随单元格变化而重新计算的公式。"],
                ["说明", "空白值", "null 导出为空白，表示无定义；不是零，也不按零参与平均。"]]
    sheet("汇总", summary)
    if result["task"] == "classification":
        metrics = result["results"][0]["metrics"]
        sheet("逐类指标", [["类别", "Precision", "Recall", "F1", "support"]] +
              [[row[key] for key in ("label", "Precision", "Recall", "F1", "support")] for row in metrics["per_class"]])
        sheet("混淆矩阵", [["真值 / 预测", *metrics["labels"]]] +
              [[label, *values] for label, values in zip(metrics["labels"], metrics["confusion_matrix"])])
    else:
        keys = list(result["results"][0]["metrics"])
        sheet("逐类检测" if result["task"] == "detection" else "逐图明细", [["类别" if result["task"] == "detection" else "图像文件", *keys]] +
              [[record["name"], *[record["metrics"][key] for key in keys]] for record in result["results"]])
    if result["task"] == "semantic":
        keys = ["class_id", "IoU", "Dice", "Recall", "GT_pixels", "Pred_pixels"]
        sheet("逐类分割", [keys] + [[row[key] for key in keys] for row in result["per_class"]])
        sheet("混淆矩阵", [["真值 / 预测", *result["labels"]]] +
              [[label, *row] for label, row in zip(result["labels"], result["confusion_matrix"])])
    destination = Path(destination)
    temporary = None
    existing = None
    try:
        if append:
            from openpyxl import load_workbook
            original = destination.stat()
            with destination.open("rb") as stream:
                existing = load_workbook(stream)
            _append_experiment(existing, book)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".xlsx", delete=False) as handle:
            temporary = Path(handle.name)
        (existing if append else book).save(temporary)
        if append:
            current = destination.stat()
            if (current.st_mtime_ns, current.st_size) != (original.st_mtime_ns, original.st_size):
                raise ValueError("表格在导出期间发生变化，请重试")
        os.replace(temporary, destination)
    finally:
        book.close()
        if existing is not None:
            existing.close()
        if temporary and temporary.exists():
            temporary.unlink()
