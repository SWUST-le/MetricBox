"""Import scripts from a ZIP while retaining their relative files and directories."""

from pathlib import Path
import shutil
import stat
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import BadZipFile, ZipFile
import zlib

from .models import ScriptEntry
from .storage import ScriptStore, StorageError


PYTHON_SUFFIXES = {".py", ".pyw"}
MAX_ZIP_ENTRIES = 5000
MAX_ZIP_BYTES = 256 * 1024 * 1024
WINDOWS_DEVICES = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} | {
    f"{prefix}{digit}" for prefix in ("COM", "LPT") for digit in "123456789¹²³"
}


def _zip_members(archive):
    files = archive.infolist()
    if len(files) > MAX_ZIP_ENTRIES or sum(item.file_size for item in files) > MAX_ZIP_BYTES:
        raise ValueError("ZIP 最多支持 5000 个条目，解压后总大小不能超过 256 MB")

    members = []
    seen = set()
    for item in files:
        name = item.orig_filename.replace("\\", "/")
        is_directory = name.endswith("/")
        parts = name.removesuffix("/").split("/")
        if any(not part or part in (".", "..") or part.endswith((" ", "."))
               or any(ord(char) < 32 or char in '<>:"|?*' for char in part)
               or part.split(".", 1)[0].rstrip().upper() in WINDOWS_DEVICES for part in parts):
            raise ValueError(f"ZIP 包含无效路径：{item.filename}")
        if stat.S_IFMT(item.external_attr >> 16) not in (0, stat.S_IFREG, stat.S_IFDIR):
            raise ValueError(f"ZIP 包含链接或特殊文件：{item.filename}")
        if item.flag_bits & 1:
            raise ValueError("无法导入加密的 ZIP，请先解密后重新压缩")
        key = tuple(part.casefold() for part in parts)
        if key in seen:
            raise ValueError(f"ZIP 包含重复路径：{item.filename}")
        seen.add(key)
        members.append((item, Path(*parts), is_directory))
    return members


def import_zip_scripts(source: Path, store: ScriptStore, **defaults) -> list[ScriptEntry]:
    """Register the whole batch only after every file has been extracted."""
    imports = store.path.parent.resolve() / "imports"
    installed = imports / uuid4().hex
    try:
        with ZipFile(source) as archive:
            members = _zip_members(archive)
            scripts = [path for _, path, is_directory in members
                       if not is_directory and path.suffix.lower() in PYTHON_SUFFIXES]
            if not scripts:
                raise ValueError("ZIP 中没有找到 .py 或 .pyw 脚本")
            imports.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=imports, prefix="unpacking-") as temporary:
                staging = Path(temporary) / "files"
                staging.mkdir()
                for item, relative, is_directory in members:
                    target = staging / relative
                    if is_directory:
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with archive.open(item) as data, target.open("xb") as output:
                            shutil.copyfileobj(data, output)
                staging.rename(installed)
    except (BadZipFile, EOFError, RuntimeError, zlib.error) as exc:
        raise ValueError(f"无法读取 ZIP 压缩包：{exc}") from exc

    entries = [ScriptEntry(name=path.with_suffix("").as_posix(), path=str(installed / path), **defaults)
               for path in scripts]
    try:
        store.add_missing(entries)
    except (ValueError, OSError, StorageError):
        shutil.rmtree(installed, ignore_errors=True)
        raise
    return entries
