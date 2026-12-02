import json
from pathlib import Path
import queue
import sys
import tempfile
import time
import unittest

from metricbox.builtin_catalog import builtin_entries
from metricbox.models import ScriptEntry
from metricbox.progress import PREFIX
from metricbox.runner import OutputDecoder, ScriptRunner


class ProgressParserTests(unittest.TestCase):
    def test_fragmented_records_preserve_surrounding_text(self):
        message = PREFIX + json.dumps({"completed": 3, "total": 10, "stage": "计算", "item": "中文.png"}, ensure_ascii=False) + "\n"
        decoder, events = OutputDecoder(), []
        for character in "普通输出，无换行" + message + "后续日志\n":
            events.extend(decoder.feed(character))
        events += decoder.finish()
        self.assertEqual("".join(e.text for e in events if e.kind == "output"), "普通输出，无换行后续日志\n")
        progress = [e for e in events if e.kind == "progress"]
        self.assertEqual(len(progress), 1)
        self.assertEqual((progress[0].completed, progress[0].total, progress[0].item), (3, 10, "中文.png"))

    def test_malformed_records_are_logs_not_terminal_events(self):
        for value in ([], {}, {"completed": True, "total": 1}, {"completed": 3, "total": 2}):
            decoder = OutputDecoder()
            raw = PREFIX + json.dumps(value) + "\n"
            events = decoder.feed(raw) + decoder.finish()
            self.assertTrue(all(event.kind == "output" for event in events))
            self.assertEqual("".join(event.text for event in events), raw)
        decoder = OutputDecoder()
        decoder.feed(PREFIX + "x" * 20000)
        self.assertLessEqual(len(decoder.buffer), 16384)


class ProgressProcessTests(unittest.TestCase):
    def drain(self, runner, timeout=20):
        events = []
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                event = runner.events.get(timeout=.1)
            except queue.Empty:
                continue
            events.append(event)
            if event.kind in ("finished", "failed", "stopped"):
                runner._thread.join(2)
                return events
        runner.stop()
        self.fail("运行未结束")

    def test_every_builtin_reports_progress_and_clean_output(self):
        for entry in builtin_entries():
            with self.subTest(script=entry.path):
                runner = ScriptRunner()
                runner.start(entry)
                events = self.drain(runner)
                self.assertEqual(events[-1].returncode, 0)
                progress = [e for e in events if e.kind == "progress" and e.total]
                self.assertTrue(progress)
                self.assertEqual(progress[0].completed, 0)
                self.assertEqual(progress[-1].completed, progress[-1].total)
                self.assertTrue(any("汇总" in e.stage or "导出" in e.stage or "结束" in e.stage for e in progress))
                logs = "".join(e.text for e in events if e.kind == "output")
                self.assertNotIn(PREFIX, logs)
                self.assertIn('"demo": true', logs)

    def test_generic_script_without_protocol_stays_compatible(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ordinary.py"
            path.write_text("print('ordinary output', end='', flush=True)", encoding="utf-8")
            runner = ScriptRunner()
            runner.start(ScriptEntry(name="custom", path=str(path), interpreter=sys.executable))
            events = self.drain(runner)
            self.assertEqual(events[-1].returncode, 0)
            self.assertFalse(any(e.kind == "progress" for e in events))
            self.assertIn("ordinary output", "".join(e.text for e in events))
