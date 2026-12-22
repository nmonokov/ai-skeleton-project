"""Checksums of the harness files, and their replacement from the skeleton."""

import hashlib
import json
import shutil
from pathlib import Path

import store
from errors import HarnessError

CHECKSUMS = "harness/checksums.json"
LICENSE = "harness/LICENSE"  # in the skeleton it lies in the root and covers the whole repository


def _files(root):
    """{path in a project: file} of the harness in `root`."""
    paths = {path.relative_to(root).as_posix(): path for path in sorted((Path(root) / "harness").rglob("*"))
             if path.is_file() and "__pycache__" not in path.parts}
    paths.pop(CHECKSUMS, None)
    return paths


def _digests(files):
    # Git may check the files out with other line endings.
    return {name: hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for name, path in files.items()}


def record(root):
    text = json.dumps({"files": _digests(_files(root))}, indent=1) + "\n"
    store.write_text(Path(root) / CHECKSUMS, text)


def recorded(root):
    """{path: digest} written at the last install or upgrade, or None."""
    return store.read_json(Path(root) / CHECKSUMS, {}).get("files")


def edited(root):
    """Harness files that differ from what was installed."""
    expected = recorded(root)
    if expected is None:
        return []
    actual = _digests(_files(root))
    return sorted(name for name in {*expected, *actual} if expected.get(name) != actual.get(name))


def upgrade(root, skeleton, force=False):
    """Replace the harness of `root` with the one of the skeleton. Returns the changed paths."""
    source = Path(skeleton).resolve() / "harness"
    target = Path(root).resolve() / "harness"
    if not (source / "__main__.py").is_file():
        raise HarnessError(f"{skeleton} is not a skeleton folder: it has no harness/__main__.py",
                           "python harness upgrade --from <folder of the skeleton repository>")
    if source == target:
        raise HarnessError("the skeleton cannot be upgraded from itself", "run the command inside a project")
    changed = edited(root)
    if changed and not force:
        raise HarnessError("harness files were edited in this project and would be lost: " + ", ".join(changed),
                           "move the change to the skeleton, then: python harness upgrade --from <folder> --force")
    files = _files(source.parent)
    if (source.parent / "LICENSE").is_file():
        files[LICENSE] = source.parent / "LICENSE"
    before, after = _digests(_files(root)), _digests(files)
    for name in before.keys() - after.keys():
        (Path(root) / name).unlink()
    for name, file in files.items():
        (Path(root) / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, Path(root) / name)
    record(root)
    return sorted(name for name in {*before, *after} if before.get(name) != after.get(name))
