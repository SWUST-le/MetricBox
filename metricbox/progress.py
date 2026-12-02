"""Optional subprocess progress protocol; ordinary CLI JSON stays unchanged."""
import json
import os
import sys

PREFIX = "\x1eMETRICBOX_PROGRESS "
_last = (0, 0)


def report_progress(completed, total, stage="计算中", item=""):
    global _last
    _last = (completed, total)
    if os.environ.get("METRICBOX_PROGRESS") == "1":
        message = {"completed": completed, "total": total, "stage": stage, "item": str(item)[:1000]}
        sys.stderr.write(PREFIX + json.dumps(message, ensure_ascii=False) + "\n")
        sys.stderr.flush()


def report_stage(stage):
    report_progress(*_last, stage=stage)


def track_progress(items, total):
    report_progress(0, total, "计算中")
    for index, item in enumerate(items, 1):
        name = str(item[0]) if isinstance(item, tuple) else ""
        report_progress(index - 1, total, "正在计算", name)
        yield item
        report_progress(index, total, "已计算", name)
    report_progress(total, total, "正在汇总结果")
