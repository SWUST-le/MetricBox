"""Verify a packaged desktop app using its embedded interpreter, resources and real Tk widgets.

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
import json, queue, sys, time
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image
import tkinter as tk
from metricbox.app import MetricBoxApp
from metricbox.config import DATA_DIR, APP_DIR
from metricbox.builtin_catalog import builtin_entries
from metricbox.runner import ScriptRunner
from metricbox.ui.script_dialog import ScriptDialog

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
if sys.platform != "darwin":
    root.withdraw()

def pump_events():
    if sys.platform == "darwin":
        root.after(25, root.quit)
        root.mainloop()
    else:
        root.update()

app = MetricBoxApp(root)
pump_events()
assert app.brand_icon is not None
assert all(entry.available for entry in app.store.entries)
first_run = not app.store.entries
app.add_builtins()
assert len([entry for entry in app.store.entries if entry.builtin_key]) == 9
registry_id = app.store.entries[0].id
DATA_DIR.mkdir(parents=True, exist_ok=True)
if first_run:
    single = DATA_DIR / '单个指标.py'
    single.write_text("print('single')", encoding='utf-8')
    archive = DATA_DIR / '批量指标.ZIP'
    with ZipFile(archive, 'w') as package:
        package.writestr('任务/main.py', "from pathlib import Path; print(Path('input.txt').read_text())")
        package.writestr('任务/input.txt', 'zip-data-ok')
        package.writestr('second.pyw', "print('second')")
    for source in (single, archive):
        app.add_button.invoke()
        dialog = next(child for child in root.winfo_children() if isinstance(child, ScriptDialog))
        dialog.values['path'].set(str(source))
        dialog.save_button.invoke()
        pump_events()
        assert not dialog.winfo_exists()
    archive.unlink()
custom = [entry for entry in app.store.entries if not entry.builtin_key]
assert [entry.name for entry in custom] == ['单个指标', '任务/main', 'second']
assert all(entry.available for entry in custom)
app.start_entry(custom[1])
deadline = time.monotonic() + 60
while app.active_entry is not None and time.monotonic() < deadline:
    pump_events()
    time.sleep(.02)
assert app.active_entry is None and 'zip-data-ok' in app.log.get('1.0', 'end')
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
    pump_events()
    time.sleep(.02)
assert app.active_entry is None, 'GUI computation timed out'
assert output.exists() and excel.exists(), app.log.get('1.0','end')
result = json.loads(output.read_text(encoding='utf-8'))
assert result['results'][0]['metrics']['MSE'] == 100
assert float(app.progress_bar.cget('value')) == 100
assert app.progress_bar.cget('style') == 'Success.Horizontal.TProgressbar'
app.image_panel.save_mode.set('追加到已有表格')
app.image_panel.change_save_mode()
app.image_panel.output.set(str(excel))
app.run_image_metrics()
second = app._image_output
deadline = time.monotonic() + 60
while app.active_entry is not None and time.monotonic() < deadline:
    pump_events()
    time.sleep(.02)
assert app.active_entry is None and second != output and second.is_file(), app.log.get('1.0','end')
from openpyxl import load_workbook
book = load_workbook(excel, read_only=True)
assert [row[-1] for row in book['逐图明细'].values] == ['实验编号', 1, 2]
book.close()
app.close()
print(json.dumps({'builtin_demos':results,'gui_compute':'passed','excel':'passed',
                  'script_import':'passed','imported_id':custom[1].id,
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
        assert reports[0]["imported_id"] == reports[1]["imported_id"], "Imported script did not survive restart"
        print(json.dumps({"exe": str(executable), "runs": reports, "restart_persistence": "passed"}, indent=2))


if __name__ == "__main__":
    main()
