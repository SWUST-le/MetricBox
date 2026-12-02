from dataclasses import replace
import json
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from metricbox.builtin_catalog import builtin_entries
from metricbox.config import APP_DIR
from metricbox.models import ScriptEntry
from metricbox.runner import PythonAdapter
from metricbox.storage import ScriptStore
from metricbox.worker import restore_streams


class PackagingTests(unittest.TestCase):
    def test_worker_reconfigures_existing_non_unicode_streams(self):
        output, errors = io.BytesIO(), io.BytesIO()
        stdout = io.TextIOWrapper(output, encoding="cp1252")
        stderr = io.TextIOWrapper(errors, encoding="cp1252")
        with patch.object(sys, "stdout", stdout), patch.object(sys, "stderr", stderr):
            restore_streams()
            print("中文指标")
            print("错误信息", file=sys.stderr)
        self.assertEqual(output.getvalue().decode("utf-8").strip(), "中文指标")
        self.assertEqual(errors.getvalue().decode("utf-8").strip(), "错误信息")

    def test_frozen_adapter_uses_worker_not_python_u(self):
        entry = builtin_entries()[0]
        with patch.object(sys, "frozen", True, create=True):
            command = PythonAdapter().build_command(entry)
        self.assertEqual(command[:2], [sys.executable, "--metricbox-run-script"])
        self.assertNotIn("-u", command)

    def test_worker_cli_runs_all_builtin_demos_without_opening_gui(self):
        for entry in builtin_entries():
            with self.subTest(entry=entry.name):
                result = subprocess.run([sys.executable, str(APP_DIR / "main.py"), "--metricbox-run-script", entry.path, "--demo"],
                    capture_output=True, encoding="utf-8", errors="replace", timeout=30,
                    env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(json.loads(result.stdout)["demo"])

    def test_registry_relocates_bundled_paths_but_keeps_arguments(self):
        with tempfile.TemporaryDirectory() as temporary:
            old_root = Path(temporary) / "old_unpack"
            entry = replace(builtin_entries()[0], path=str(old_root / "builtin_scripts/detection.py"),
                            working_dir=str(old_root), arguments=["--demo", "--confidence", "0.3"])
            path = Path(temporary) / "scripts.json"
            path.write_text(json.dumps({"version": 1, "scripts": [entry.to_dict()]}), encoding="utf-8")
            restored = ScriptStore(path).load()[0]
            self.assertEqual(restored.path, builtin_entries()[0].path)
            self.assertEqual(restored.working_dir, str(APP_DIR))
            self.assertEqual(restored.arguments, entry.arguments)

