"""Files outside version control and the lock that guards them."""

import json
import os
import time
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from errors import HarnessError

if os.name == "nt":
    import msvcrt
else:
    import fcntl


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


@contextmanager
def lock(path, timeout=30):
    """Hold an operating-system lock on `path`.

    The system frees it when the holder dies, so a crashed command cannot leave a stale lock behind. The file itself
    stays; its presence means nothing.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+b") as handle:
        deadline = time.monotonic() + timeout
        while not _try_lock(handle):
            if time.monotonic() > deadline:
                raise HarnessError(f"another harness command has held {path} for {timeout} s",
                                   "wait for it or stop that process, then run the command again")
            time.sleep(0.05)
        try:
            yield
        finally:
            _unlock(handle)


def _try_lock(handle):
    try:
        if os.name == "nt":
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _unlock(handle):
    if os.name == "nt":
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        fcntl.flock(handle, fcntl.LOCK_UN)


def read_json(path, default):
    for attempt in range(20):
        try:
            return json.loads(Path(path).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return default
        except PermissionError:  # Windows, while another process replaces the file
            time.sleep(0.02)
        except ValueError:
            return default
    return default


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    temporary.write_text(json.dumps(value, indent=1, ensure_ascii=False), encoding="utf-8")
    for attempt in range(50):
        try:
            os.replace(temporary, path)
            return
        except PermissionError:  # Windows, while another process reads the file
            time.sleep(0.02)
    temporary.unlink()
    raise HarnessError(f"{path} cannot be written: another program keeps it open")


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
