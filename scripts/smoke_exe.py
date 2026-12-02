"""Verify a built EXE using its embedded interpreter, resources and real Tk widgets.

Run twice to verify registry persistence across one-file extraction directories:
    python scripts/smoke_exe.py dist/MetricBox.exe
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


WORKER = '''
import json, queue, time
from pathlib import Path
import numpy as np
from PIL import Image
import tkinter as tk
from metricbox.app import MetricBoxApp
from metricbox.config import DATA_DIR, APP_DIR
from metricbox.builtin_catalog import builtin_entries
from metricbox.runner import ScriptRunner

assert DATA_DIR.is_dir() or DATA_DIR.parent.is_dir()
results = {}
for entry in builtin_entries():
    assert Path(entry.path).is_file(), entry.path
    runner = ScriptRunner()
    runner.start(entry)
    deadline = time.monotonic() + 60
    progress = []
    logs = []
    while time.monotonic() < deadline:
        try: event = runner.events.get(timeout=.1)
        except queue.Empty: continue
        if event.kind == 'output': logs.append(event.text)
        if event.kind == 'progress': progress.append(event)
        if event.kind in ('finished','failed','stopped'):
            runner._thread.join(2)
            assert event.returncode == 0, (entry.name, ''.join(logs))
            assert '\\ufffd' not in ''.join(logs), 'Corrupted UTF-8 worker output'
            assert any(p.total and p.completed == p.total for p in progress), entry.name
            results[entry.builtin_key] = 'passed'
            break
    else:
        runner.stop()
        raise AssertionError('worker timed out: ' + entry.name)
root = tk.Tk()
root.withdraw()
app = MetricBoxApp(root)
assert app.brand_icon is not None
assert all(entry.available for entry in app.store.entries)
app.add_builtins()
assert len(app.store.entries) == 9
registry_id = app.store.entries[0].id
DATA_DIR.mkdir(parents=True, exist_ok=True)
reference, processed = DATA_DIR / 'reference.png', DATA_DIR / 'processed.png'
Image.fromarray(np.zeros((16,16),dtype=np.uint8)).save(reference)
Image.fromarray(np.full((16,16),10,dtype=np.uint8)).save(processed)
app.image_panel.original.set(str(reference))
app.image_panel.processed.set(str(processed))
app.run_image_metrics()
assert app.active_entry is not None
output, excel = app._image_output, app._image_xlsx
deadline = time.monotonic() + 60
while app.active_entry is not None and time.monotonic() < deadline:
    root.update()
    time.sleep(.02)
assert app.active_entry is None, 'GUI computation timed out'
assert output.exists() and excel.exists(), app.log.get('1.0','end')
result = json.loads(output.read_text(encoding='utf-8'))
assert result['results'][0]['metrics']['MSE'] == 100
assert float(app.progress_bar.cget('value')) == 100
assert app.progress_bar.cget('style') == 'Success.Horizontal.TProgressbar'
app.close()
print(json.dumps({'builtin_demos':results,'gui_compute':'passed','excel':'passed',
                  'registry_id':registry_id,'bundle':str(APP_DIR),'data':str(DATA_DIR)}))
'''


def main():
    executable = Path(sys.argv[1] if len(sys.argv) > 1 else "dist/MetricBox.exe").resolve()
    with tempfile.TemporaryDirectory(prefix="MetricBox-exe-qa-") as directory:
        folder = Path(directory)
        script = folder / "verify.py"
        script.write_text(WORKER, encoding="utf-8")
        state = folder / "data"
        state.mkdir()
        reports = []
        for _ in range(2):
            result = subprocess.run([str(executable), "--metricbox-run-script", str(script)],
                env={**os.environ, "METRICBOX_DATA_DIR": str(state)}, capture_output=True,
                encoding="utf-8", errors="replace", timeout=240)
            if result.returncode:
                raise RuntimeError(result.stdout + "\n" + result.stderr)
            reports.append(json.loads(result.stdout))
        assert reports[0]["registry_id"] == reports[1]["registry_id"], "Registry did not survive restart"
        print(json.dumps({"exe": str(executable), "runs": reports, "restart_persistence": "passed"}, indent=2))


if __name__ == "__main__":
    main()
