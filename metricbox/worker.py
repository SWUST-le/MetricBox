"""Run scripts using the packaged Python interpreter without opening another GUI."""
import io
import os
from pathlib import Path
import runpy
import sys
import traceback


def restore_streams():
    # Windowed PyInstaller applications set Python standard streams to None.
    # Subprocess workers receive explicit pipes from ScriptRunner, so reconnect
    # those Windows handles instead of dropping logs/progress into os.devnull.
    for name, number in (("stdout", -11), ("stderr", -12)):
        existing = getattr(sys, name)
        if existing is not None:
            # Some bootloader/runtime combinations provide an existing stream
            # using the system code page, even when PYTHONIOENCODING is set.
            if hasattr(existing, "reconfigure"):
                existing.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
            continue
        stream = None
        if os.name == "nt":
            import ctypes
            import msvcrt
            kernel = ctypes.windll.kernel32
            kernel.GetStdHandle.restype = ctypes.c_void_p
            handle = kernel.GetStdHandle(number)
            if handle not in (None, 0, ctypes.c_void_p(-1).value):
                try:
                    descriptor = msvcrt.open_osfhandle(handle, os.O_WRONLY | os.O_BINARY)
                    stream = io.TextIOWrapper(os.fdopen(descriptor, "wb"), encoding="utf-8", errors="replace", line_buffering=True)
                except OSError:
                    pass
        else:
            try:
                stream = os.fdopen(os.dup(1 if name == "stdout" else 2), "w",
                                   encoding="utf-8", errors="replace", buffering=1)
            except OSError:
                pass
        if stream is None:
            stream = open(os.devnull, "w", encoding="utf-8")
        setattr(sys, name, stream)
        setattr(sys, "__" + name + "__", stream)


def run_script(arguments):
    restore_streams()
    if not arguments:
        print("缺少脚本路径", file=sys.stderr)
        return 2
    script = Path(arguments[0]).resolve()
    if not script.is_file():
        print(f"脚本不存在：{script}", file=sys.stderr)
        return 2
    sys.argv = [str(script), *arguments[1:]]
    sys.path.insert(0, str(script.parent))
    try:
        runpy.run_path(str(script), run_name="__main__")
        return 0
    except SystemExit as exc:
        if exc.code is None:
            return 0
        if isinstance(exc.code, int):
            return exc.code
        print(exc.code, file=sys.stderr)
        return 1
    except Exception:
        traceback.print_exc()
        return 1
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
