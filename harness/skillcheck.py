"""Checks skills: `python harness check` does it for every skill of a project, or for one folder:

    python harness/skillcheck.py <skill folder>

Broken (Claude does not find the skill or fails on it): no header, a header that is not valid, no description, a link
or a named script that does not exist, a script with a syntax error.
Rules of good order: a name equal to the folder, a description of at most 1024 characters, a contents list in a file over
100 lines, SKILL.md under 500 lines, only SKILL.md links to other .md files, an install command for every package a
script needs, no absolute path of one computer.

Alone it prints FAIL and WARN lines and ends with exit code 1 on a FAIL. In `check` only a broken skill is an error.
"""
import ast
import re
import sys
from dataclasses import dataclass
from pathlib import Path

# Claude may preview a long file with a partial read; a contents list near the top
# shows it what lies below
TOC_THRESHOLD = 100
TOC_SEARCH_LINES = 30
SKILL_LINES = 500
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
NAME_LENGTH = 64
DESCRIPTION_LENGTH = 1024

# Import name -> pip package, where they differ
PIP_NAMES = {
    "PIL": "pillow", "yaml": "pyyaml", "cv2": "opencv-python", "bs4": "beautifulsoup4",
    "docx": "python-docx", "pptx": "python-pptx", "fitz": "pymupdf", "sklearn": "scikit-learn",
    "dateutil": "python-dateutil", "dotenv": "python-dotenv",
}
NODE_BUILTINS = {
    "assert", "buffer", "child_process", "cluster", "crypto", "dgram", "dns", "events", "fs",
    "http", "http2", "https", "net", "os", "path", "perf_hooks", "process", "querystring",
    "readline", "stream", "string_decoder", "timers", "tls", "tty", "url", "util", "v8",
    "vm", "worker_threads", "zlib",
}

FENCE = re.compile(r"^(```|~~~).*?^\1\s*$", re.M | re.S)
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
LOCAL_PATH = re.compile(r"(?<![\w/])([A-Za-z]:[\\/][^\s`'\")]+|/(?:Users|home)/[^\s`'\")]+|~[\\/][^\s`'\")]+)")
# A script the skill tells Claude to run: `python tools/x.py`, `./x.sh`, run `tools/x.py`.
RUN = re.compile(r"(?:(?<![\w-])(?:python3?|node|bash|sh|pwsh) (?:\./)?|\b[Rr]un `(?:\./)?|`\./)"
                 r"((?!/)(?:[\w.-]+/)*[\w-]+\.(?:py|js|mjs|sh|ps1))(?![\w./-])")
JS_IMPORT = re.compile(r"""(?:require\(\s*|from\s+|import\s+)['"]([^'"./][^'"]*)['"]""")



@dataclass(frozen=True)
class Finding:
    level: str  # FAIL or WARN
    file: str
    message: str
    broken: bool = False

    def __str__(self):
        return f"{self.level}  {self.file}: {self.message}"


def read(path):
    # utf-8-sig: Windows editors often save with a BOM
    return path.read_text(encoding="utf-8-sig")


def links(text, base):
    """Relative links outside code blocks, resolved against base."""
    for target in LINK.findall(FENCE.sub("", text)):
        if re.match(r"^[a-z]+:", target) or target.startswith("#") or "<" in target:
            continue
        yield target, (base / target.split("#")[0]).resolve()


def header(text):
    """The fields of the YAML header, or a string that says why it cannot be read. Covers the forms skills use."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return "no header: the first line must be ---, then name and description"
    end = next((number for number, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
    if end is None:
        return "the header has no closing ---"
    fields, last = {}, None
    for number, line in enumerate(lines[1:end], 2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in " \t-":
            if last is None:
                return f"line {number} of the header belongs to no field"
            fields[last] = f"{fields[last]} {line.strip()}".strip()
            continue
        key, colon, value = line.partition(":")
        if not colon or value and not value.startswith(" "):
            return f"line {number} of the header is not `field: value`"
        last, value = key.strip(), value.strip()
        if value and value[0] in "\"'":
            if not re.fullmatch(r'"(?:[^"\\]|\\.)*"|\'(?:[^\']|\'\')*\'', value):
                return f"line {number} of the header: the quotes around `{last}` do not match"
            value = value[1:-1]
        elif re.search(r":(?: |$)| #", value) or value[:1] in "@`%&*!":
            return f"line {number} of the header: put the value of `{last}` in quotes, YAML misreads it"
        fields[last] = "" if re.fullmatch(r"[>|][+-]?", value) else value
    return fields


def check_header(skill_dir):
    fields = header(read(skill_dir / "SKILL.md"))
    if isinstance(fields, str):
        yield Finding("FAIL", "SKILL.md", fields, broken=True)
        return
    for name in ("name", "description"):
        if not fields.get(name):
            yield Finding("FAIL", "SKILL.md", f"the header has no {name}", broken=name == "description")
    name, description = fields.get("name", ""), fields.get("description", "")
    if name and (not NAME.fullmatch(name) or len(name) > NAME_LENGTH):
        yield Finding("FAIL", "SKILL.md",
                      f"name '{name}': small letters, digits and single hyphens, {NAME_LENGTH} at most")
    elif name and name != skill_dir.name:
        yield Finding("FAIL", "SKILL.md", f"name '{name}' differs from the folder '{skill_dir.name}'")
    if len(description) > DESCRIPTION_LENGTH:
        yield Finding("FAIL", "SKILL.md",
                      f"the description has {len(description)} characters, the limit is {DESCRIPTION_LENGTH}")


def check_size(skill_dir):
    lines = read(skill_dir / "SKILL.md").splitlines()
    if len(lines) > SKILL_LINES:
        yield Finding("WARN", "SKILL.md",
                      f"{len(lines)} lines; move details into linked files and stay under {SKILL_LINES}")
    fences = [number for number, line in enumerate(lines) if line.strip() == "---"]
    if len(fences) > 1 and lines[0].strip() == "---" and not "".join(lines[fences[1] + 1:]).strip():
        yield Finding("FAIL", "SKILL.md", "nothing follows the header", broken=True)


def check_named_files(skill_dir):
    """A script or reference in backticks, or a script to run, that is not in the folder."""
    text = read(skill_dir / "SKILL.md")
    named = re.findall(r"`(?:[\w./-]+ )?((?:scripts|references|assets)/[\w./-]+\.\w+)", FENCE.sub("", text)) + RUN.findall(text)
    for target in sorted({name.removeprefix(f".claude/skills/{skill_dir.name}/") for name in named}):
        # The path may also mean the project the skill lies in: <project>/.claude/skills/<skill>
        if not any((folder / target).exists() for folder in (skill_dir, *skill_dir.parents[2:3])):
            yield Finding("FAIL", "SKILL.md", f"names '{target}', which is not in the folder", broken=True)


def check_toc(skill_dir, md):
    lines = read(md).splitlines()
    if len(lines) <= TOC_THRESHOLD:
        return
    head = "\n".join(lines[:TOC_SEARCH_LINES])
    if not re.search(r"^#+\s*(contents|table of contents|содержание|оглавление)\b", head, re.I | re.M):
        rel = md.relative_to(skill_dir).as_posix()
        yield Finding("FAIL", rel, f"{len(lines)} lines and no '## Contents' in the first {TOC_SEARCH_LINES} lines")


def check_nesting(skill_dir, md_files):
    skill_md = (skill_dir / "SKILL.md").resolve()
    skill_text = read(skill_md)
    linked = set()
    for target, path in links(skill_text, skill_dir):
        if not path.exists():
            yield Finding("FAIL", "SKILL.md", f"link to missing file '{target}'", broken=True)
        linked.add(path)
    # A path in backticks, `agents/grader.md`, also tells Claude where to look
    linked |= {(skill_dir / p).resolve() for p in re.findall(r"`([\w./-]+\.md)`", skill_text)}
    for md in md_files:
        if md.resolve() == skill_md:
            continue
        rel = md.relative_to(skill_dir).as_posix()
        for target, path in links(read(md), md.parent):
            if not path.exists():
                yield Finding("FAIL", rel, f"link to missing file '{target}'", broken=True)
            if path.suffix == ".md" and path.exists() and path != skill_md:
                yield Finding("FAIL", rel, f"links to '{target}'; only SKILL.md may link to .md files (one level deep)")
        if md.relative_to(skill_dir).parts[0] != "evals" and md.resolve() not in linked:
            yield Finding("WARN", rel, "not linked from SKILL.md; Claude will never open it")


def python_packages(script, skill_dir):
    tree = ast.parse(read(script))
    # The script's neighbours and the skill's own packages (python -m scripts.x) are local
    local = {p.stem for p in script.parent.glob("*.py")} | {p.stem for p in skill_dir.glob("*.py")}
    local |= {d.name for d in skill_dir.iterdir() if d.is_dir() and any(d.glob("*.py"))}
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            modules.add(node.module.split(".")[0])
    return {PIP_NAMES.get(m, m) for m in modules - set(sys.stdlib_module_names) - local}


def js_packages(script):
    packages = set()
    for name in JS_IMPORT.findall(read(script)):
        if name.startswith("node:"):
            continue
        # @scope/pkg/sub -> @scope/pkg, pkg/sub -> pkg
        parts = name.split("/")
        package = "/".join(parts[:2]) if name.startswith("@") else parts[0]
        if package not in NODE_BUILTINS:
            packages.add(package)
    return packages


def check_dependencies(skill_dir, md_files):
    md_text = "\n".join(read(p) for p in md_files)
    for script in sorted(skill_dir.rglob("*")):
        if not script.is_file() or "node_modules" in script.parts:
            continue
        rel = script.relative_to(skill_dir).as_posix()
        if script.suffix == ".py":
            try:
                packages, installer = python_packages(script, skill_dir), r"pip3? install"
            except SyntaxError as e:
                yield Finding("FAIL", rel, f"syntax error at line {e.lineno}: {e.msg}", broken=True)
                continue
        elif script.suffix in (".js", ".mjs", ".cjs", ".ts"):
            packages, installer = js_packages(script), r"npm (?:install|i)"
        else:
            continue
        for package in sorted(packages):
            if not re.search(rf"{installer}[^\n`]*?(?<![\w-]){re.escape(package)}(?![\w-])", md_text, re.I):
                kind = "pip" if script.suffix == ".py" else "npm"
                yield Finding("FAIL", rel, f"uses '{package}' but no .md file says '{kind} install {package}'")
    for md in md_files:
        for path in sorted(set(LOCAL_PATH.findall(read(md)))):
            yield Finding("WARN", md.relative_to(skill_dir).as_posix(),
                          f"absolute path to this machine '{path}'; give an install step or a path relative to the skill")


def check(skill_dir):
    """All findings of one skill folder. A folder without SKILL.md is not a skill."""
    skill_dir = Path(skill_dir).resolve()
    if "SKILL.md" not in {path.name for path in skill_dir.iterdir()}:  # Windows would also open skill.md
        return [Finding("FAIL", "SKILL.md", "is missing, with exactly this name", broken=True)]
    md_files = sorted(skill_dir.rglob("*.md"))
    return [*check_header(skill_dir), *check_size(skill_dir), *check_named_files(skill_dir),
            *(finding for md in md_files for finding in check_toc(skill_dir, md)),
            *check_nesting(skill_dir, md_files), *check_dependencies(skill_dir, md_files)]


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python harness/skillcheck.py <skill folder>")
    found = check(sys.argv[1])
    for finding in found:
        print(finding)
    fails = sum(finding.level == "FAIL" for finding in found)
    warns = len(found) - fails
    print(f"FAIL ({fails} errors, {warns} warnings)" if fails else f"PASS ({warns} warnings)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
