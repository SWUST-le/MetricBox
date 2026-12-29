"""Background execution with an adapter registry and UI-safe event queue."""

from dataclasses import dataclass
import codecs
import json
import os
from pathlib import Path
import queue
import shutil
import signal
import subprocess
import sys
import threading
from typing import Protocol

from .models import ScriptEntry
from .progress import PREFIX


def parse_arguments(text: str) -> list[str]:
    """JSON keeps Windows paths, spaces and quotes unambiguous."""
    if not text.strip():
        return []
    try:
        result = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError('参数需为 JSON 数组，例如 ["--input", "E:/dataset"]') from exc
    if not isinstance(result, list) or not all(isinstance(value, str) for value in result):
        raise ValueError('参数需为字符串数组，例如 ["--batch-size", "8"]')
    return result


class ExecutionAdapter(Protocol):
    def build_command(self, entry: ScriptEntry) -> list[str]: ...


class PythonAdapter:
    def build_command(self, entry: ScriptEntry) -> list[str]:
        interpreter = os.path.expanduser(entry.interpreter.strip()) or sys.executable
        if getattr(sys, "frozen", False) and Path(interpreter).resolve() == Path(sys.executable).resolve():
            return [sys.executable, "--metricbox-run-script", str(Path(entry.path).resolve()), *entry.arguments]
        executable = shutil.which(interpreter)
        if not executable:
            raise ValueError("找不到 Python 解释器，请选择当前系统可运行的 Python 程序")
        return [executable, "-u", str(Path(entry.path).resolve()), *entry.arguments]


ADAPTERS: dict[str, ExecutionAdapter] = {".py": PythonAdapter(), ".pyw": PythonAdapter()}


@dataclass
class RunEvent:
    kind: str
    text: str = ""
    returncode: int | None = None
    completed: int = 0
    total: int = 0
    stage: str = ""
    item: str = ""


class OutputDecoder:
    """Extract bounded progress records even when pipe reads split the marker."""
    def __init__(self):
        self.buffer = ""

    def feed(self, text):
        self.buffer += text
        events = []
        while self.buffer:
            start = self.buffer.find(PREFIX)
            if start < 0:
                keep = max((n for n in range(1, len(PREFIX)) if self.buffer.endswith(PREFIX[:n])), default=0)
                output = self.buffer[:-keep] if keep else self.buffer
                if output:
                    events.append(RunEvent("output", output))
                self.buffer = self.buffer[-keep:] if keep else ""
                break
            if start:
                events.append(RunEvent("output", self.buffer[:start]))
                self.buffer = self.buffer[start:]
            end = self.buffer.find("\n")
            if end < 0:
                if len(self.buffer) <= 16384:
                    break
                events.append(RunEvent("output", self.buffer[0]))
                self.buffer = self.buffer[1:]
                continue
            raw, self.buffer = self.buffer[:end + 1], self.buffer[end + 1:]
            try:
                value = json.loads(raw[len(PREFIX):])
                done, total = value["completed"], value["total"]
                stage, item = value.get("stage", "计算中"), value.get("item", "")
                if (type(done) is not int or type(total) is not int or not 0 <= done <= total <= 10**12
                        or not isinstance(stage, str) or len(stage) > 200 or not isinstance(item, str) or len(item) > 1000):
                    raise ValueError("invalid progress")
                events.append(RunEvent("progress", completed=done, total=total, stage=stage, item=item))
            except (ValueError, TypeError, KeyError):
                events.append(RunEvent("output", raw))
        return events

    def finish(self):
        result = [RunEvent("output", self.buffer)] if self.buffer else []
        self.buffer = ""
        return result


class ScriptRunner:
    def __init__(self):
        self.events: queue.Queue[RunEvent] = queue.Queue(maxsize=512)
        self._thread: threading.Thread | None = None
        self._process: subprocess.Popen | None = None
        self._cancel = threading.Event()

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def prepare(self, entry: ScriptEntry) -> tuple[list[str], str]:
        script = Path(entry.path).resolve()
        if not script.is_file():
            raise ValueError("脚本文件不存在，请编辑脚本路径")
        adapter = ADAPTERS.get(script.suffix.lower())
        if not adapter:
            raise ValueError(f"已收录此文件；当前运行器尚不支持 {script.suffix or '无扩展名'}，可添加执行适配器")
        working_dir = Path(entry.working_dir).resolve() if entry.working_dir else script.parent
        if not working_dir.is_dir():
            raise ValueError("工作目录不存在，请编辑配置")
        return adapter.build_command(entry), str(working_dir)

    def start(self, entry: ScriptEntry) -> None:
        if self.running:
            raise ValueError("已有脚本运行中，请等待完成或先停止")
        command, working_dir = self.prepare(entry)
        self._cancel.clear()
        self._thread = threading.Thread(target=self._execute, args=(command, working_dir), daemon=True)
        self._thread.start()

    @staticmethod
    def _spawn(command, **options):
        if not getattr(sys, "frozen", False) or Path(command[0]).resolve() == Path(sys.executable).resolve():
            return subprocess.Popen(command, **options)
        if os.name != "nt":
            env = options["env"]
            if sys.platform.startswith("linux"):
                if "LD_LIBRARY_PATH_ORIG" in env:
                    env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
                else:
                    env.pop("LD_LIBRARY_PATH", None)
            for key in ("TCL_LIBRARY", "TK_LIBRARY"):
                if key in env and Path(env[key]).is_relative_to(sys._MEIPASS):
                    del env[key]
            return subprocess.Popen(command, **options)
        # Do not make an external Python/Conda environment load DLLs from the bundle.
        import ctypes
        kernel = ctypes.windll.kernel32
        buffer = ctypes.create_unicode_buffer(32768)
        kernel.GetDllDirectoryW(len(buffer), buffer)
        previous = buffer.value or None
        kernel.SetDllDirectoryW(None)
        try:
            return subprocess.Popen(command, **options)
        finally:
            kernel.SetDllDirectoryW(previous)

    def _execute(self, command: list[str], working_dir: str) -> None:
        outcome = RunEvent("finished", returncode=-1)
        try:
            self.events.put(RunEvent("output", f"命令：{subprocess.list2cmdline(command)}\n工作目录：{working_dir}\n\n"))
            environment = os.environ.copy()
            environment["PYTHONIOENCODING"] = "utf-8"
            environment["PYTHONUNBUFFERED"] = "1"
            environment["METRICBOX_PROGRESS"] = "1"
            self._process = self._spawn(
                command, cwd=working_dir, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                env=environment,
                start_new_session=os.name != "nt",
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            if self._cancel.is_set():
                self._terminate_process()
            assert self._process.stdout is not None
            decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
            output_decoder = OutputDecoder()
            with self._process.stdout:
                # Read chunks so progress bars without newlines also appear in the UI.
                while chunk := os.read(self._process.stdout.fileno(), 4096):
                    for event in output_decoder.feed(decoder.decode(chunk)):
                        self.events.put(event)
                tail = decoder.decode(b"", final=True)
                for event in output_decoder.feed(tail) + output_decoder.finish():
                    self.events.put(event)
            returncode = self._process.wait()
            if self._cancel.is_set():
                outcome = RunEvent("stopped", "运行已停止", returncode)
            else:
                outcome = RunEvent("finished", "运行成功" if returncode == 0 else "运行失败", returncode)
        except OSError as exc:
            outcome = RunEvent("failed", str(exc), -1)
        finally:
            self._process = None
            self.events.put(outcome)

    def _terminate_process(self) -> None:
        process = self._process
        if process is None or process.poll() is not None:
            return
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                               capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=10)
                if process.poll() is None:
                    process.kill()
            else:
                # Each task owns a separate session, including any child workers.
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
        except (OSError, subprocess.TimeoutExpired):
            if process.poll() is None:
                process.kill()

    def stop(self) -> None:
        self._cancel.set()
        threading.Thread(target=self._terminate_process, daemon=True).start()

