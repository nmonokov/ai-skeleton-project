"""Bring the harness and parts of the catalog into a project, new or existing.

    python bootstrap.py . --name Shop --summary "Online shop" --domains "account=Sign-in;cart=Cart" \
        --groups core,code,ui --checks "npm test"
    python bootstrap.py . --add ui,perf-reviewer

Never overwrites a file. What it cannot merge itself it lists for the person or the Claude session that runs it.
Standard library only.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

SKELETON = Path(__file__).resolve().parent
TEMPLATE = SKELETON / "catalog" / "project"  # the files of the project itself, beside its agents, skills and rules
CATALOG = SKELETON / "catalog"
sys.path.insert(0, str(SKELETON / "harness"))
sys.dont_write_bytecode = True  # the skeleton stays as it was
import documents  # noqa: E402
import github  # noqa: E402

HARNESS_GROUP = "harness"
RESERVED = {"harness", documents.FOLDER}
FOLDERS = (".claude", ".claude/skills", ".claude/agents", ".claude/rules")
ORIGIN = ".claude/catalog-origin.json"
SETTINGS = ".claude/settings.json"
MARKDOWN_ALLOWED = ["README.md", "CLAUDE.md", "CHANGELOG.md", ".claude/**", ".github/**", "docs/**"]
HOOK_MANAGERS = (".husky", ".pre-commit-config.yaml", "lefthook.yml")
GIT_HOOKS = {  # what a hook of the project has to call; harness/ marks its own with "# harness <name>"
    "pre-commit": "python harness git-hook pre-commit",
    "pre-push": 'python harness git-hook pre-push "$@"',
}
MANY = 5
CELLS = {
    "Agent": lambda part: f"`{part['id']}`",
    "Skill or rule": lambda part: f"`{part['id']}`",
    "Phase": lambda part: "both" if part["phase"] == "any" else part["phase"],
    "Job": lambda part: part["summary"],
    "When": lambda part: part["when"],
}
AGENT_COLUMNS = ("Agent", "Phase", "Job")
SKILL_COLUMNS = ("Skill or rule", "When")


def fail(message) -> NoReturn:
    sys.exit(f"bootstrap: {message}")


def split(text, separator=","):
    return [item.strip() for item in (text or "").split(separator) if item.strip()]


def parse_domains(text):
    domains = {}
    for item in split(text, ";"):
        name, _, summary = (value.strip() for value in item.partition("="))
        if not summary:
            fail(f'domain "{item}" needs a summary: --domains "account=Sign-in and profile;cart=Cart"')
        if documents.slugify(name) != name:
            fail(f'domain "{name}" becomes a folder: write it as "{documents.slugify(name)}"')
        domains[name] = summary
    return domains


def parse_categories(text):
    """The three categories every project has and the extra ones; "Art/Music" is Music inside Art and brings Art along."""
    categories = [
        {"name": "Discovery", "kind": "discovery", "parent": None},
        {"name": "Ideas", "kind": "discovery", "parent": None},
        {"name": "Tasks", "kind": "implementation", "parent": None},
    ]
    for item in split(text):
        parent = None
        for name in split(item, "/"):
            if all(category["name"] != name for category in categories):
                categories.append({"name": name, "kind": "discovery", "parent": parent})
            parent = name
    return categories


# The catalog

def load_catalog():
    parts = json.loads((CATALOG / "catalog.json").read_text(encoding="utf-8"))["parts"]
    return {part["id"]: part for part in parts}


def choose(catalog, groups, include, exclude):
    """Chosen parts with everything they require, in catalog order."""
    unknown = [name for name in include + exclude if name not in catalog]
    known_groups = {group for part in catalog.values() for group in part["groups"]}
    unknown += [group for group in groups if group not in known_groups]
    if unknown:
        fail(f"not in the catalog: {', '.join(unknown)}. See python bootstrap.py --list")
    if HARNESS_GROUP in groups:
        fixed = [name for name in exclude if HARNESS_GROUP in catalog[name]["groups"]]
        if fixed:
            fail(f"{', '.join(fixed)} belongs to the harness and cannot be excluded; --no-harness copies parts only")
    chosen = {name for name, part in catalog.items() if set(part["groups"]) & set(groups)} | set(include)
    chosen -= set(exclude)
    queue = sorted(chosen)
    while queue:
        name = queue.pop()
        for needed in catalog[name].get("requires", []):
            if needed in exclude:
                fail(f"{needed} is excluded but {name} requires it")
            if needed not in chosen:
                chosen.add(needed)
                queue.append(needed)
    return [part for name, part in catalog.items() if name in chosen]


def list_catalog(catalog):
    for part in catalog.values():
        print(f"{part['kind']:<6} {part['id']:<24} {','.join(part['groups']):<16} {part['summary']}")


def files_in(path):
    """All files below a folder without Python's cache, or the file itself."""
    if path.is_file():
        return [path]
    # By text, because Windows sorts paths without regard to case, and a version must not depend on the system.
    found = sorted(path.rglob("*"), key=lambda item: item.as_posix())
    return [item for item in found if item.is_file() and "__pycache__" not in item.parts]


def digest(path):
    total = hashlib.sha256()
    for item in files_in(path):
        total.update(item.name.encode() + unix(item.read_bytes()))
    return total.hexdigest()[:16]


def unix(data):
    return data.replace(b"\r\n", b"\n")


# Writing into the project

class Writer:
    """Adds files and lines, never replaces a file. With `dry`, only notes what it would do."""

    def __init__(self, target, dry=False):
        self.target = target
        self.dry = dry
        self.written = []  # paths, new and changed
        self.changed = []  # those that were there and get lines
        self.by_hand = []  # what a person or Claude has to do

    def _write(self, path, data):
        self.written.append(path)
        if not self.dry:
            (self.target / path).parent.mkdir(parents=True, exist_ok=True)
            (self.target / path).write_bytes(data)

    def put(self, path, data, advice=""):
        """Create a file. One that is there with another text stays, and `advice` says what to do about it."""
        data = data.encode() if isinstance(data, str) else data
        there = self.target / path
        if not there.exists():
            self._write(path, data)
        elif not there.is_file() or unix(there.read_bytes()) != unix(data):
            self.by_hand.append(f"{path} was there already and stays. {advice}")

    def edit(self, path, change):
        """Replace the text of a file by change(text). Line endings and a byte order mark stay."""
        data = (self.target / path).read_bytes() if (self.target / path).exists() else b""
        text = data.decode("utf-8-sig")
        old = text.replace("\r\n", "\n")
        new = change(old)
        if new != old:
            if data:
                self.changed.append(path)
            mark = b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b""
            self._write(path, mark + (new.replace("\n", "\r\n") if "\r\n" in text else new).encode())

    def copy_parts(self, parts):
        """Copy the parts and record which version each came from. Returns the new ones."""
        origin = json.loads(text_of(self.target / ORIGIN) or "{}")
        copied = []
        for part in parts:
            source = CATALOG / part["path"]
            goal = f".claude/{part['kind']}s/{source.name}"
            there = self.target / goal
            if part["id"] in origin and there.exists():
                continue
            if there.exists() and digest(there) != digest(source):
                self.by_hand.append(f"{goal} was there already and stays. Compare it with {source} and add what it lacks")
                continue
            for item in files_in(source):
                self.put(goal if source.is_file() else f"{goal}/{item.relative_to(source).as_posix()}", item.read_bytes())
            if part.get("license_file") and source.is_file():  # a skill has its license inside its folder
                license_file = CATALOG / part["license_file"]
                self.put(f".claude/{part['kind']}s/{license_file.name}", license_file.read_bytes(),
                         f"Add the text of {license_file}")
            origin[part["id"]] = {"path": goal, "version": digest(source)}
            copied.append(part)
        if copied:
            self.edit(ORIGIN, lambda text: json.dumps(origin, indent=2) + "\n")
        return copied


def text_of(path):
    return path.read_text(encoding="utf-8-sig") if path.is_file() else ""


def missing_lines(text, wanted):
    present = {line.strip() for line in text.split("\n")}
    return [line for line in wanted.split("\n") if line and line not in present]


def with_ignores(text):
    lines = missing_lines(text, text_of(TEMPLATE / "gitignore"))
    if not lines:
        return text
    return (text.rstrip("\n") + "\n" if text.strip() else "") + "\n".join(lines) + "\n"


def with_attributes(text):
    """Ours go on top: the last matching line wins, so every line of the project keeps its effect."""
    lines = missing_lines(text, text_of(TEMPLATE / "gitattributes"))
    if any(line.split()[:1] == ["*"] for line in text.split("\n")):
        lines = [line for line in lines if line.split()[0] != "*"]
    return "\n".join([*lines, text]) if lines else text


def merge_settings(theirs):
    """The project's settings with our hooks and permissions added."""
    ours = json.loads(text_of(TEMPLATE / "settings.json"))
    result = {**{key: value for key, value in ours.items() if key not in ("hooks", "permissions")}, **theirs}
    hooks = result["hooks"] = dict(theirs.get("hooks", {}))
    for event, groups in ours["hooks"].items():
        command = groups[0]["hooks"][0]["command"]
        if json.dumps(command) not in json.dumps(hooks.get(event, [])):
            hooks[event] = [*hooks.get(event, []), *groups]
    result["worktree"] = {**ours["worktree"], **theirs.get("worktree", {})}
    permissions = result["permissions"] = dict(theirs.get("permissions", {}))
    allowed = permissions.get("allow", [])
    permissions["allow"] = [*allowed, *(rule for rule in ours["permissions"]["allow"] if rule not in allowed)]
    return result


def read_settings(target):
    try:
        found = json.loads(text_of(target / SETTINGS) or "{}")
        well_formed = (isinstance(found, dict)
                       and all(isinstance(groups, list) for groups in dict(found.get("hooks", {})).values())
                       and isinstance(dict(found.get("permissions", {})).get("allow", []), list)
                   and isinstance(found.get("worktree", {}), dict))
    except (ValueError, TypeError):
        well_formed = False
    if not well_formed:
        fail(f"{SETTINGS} is not valid, so the hooks cannot be added. Correct it and run this again. Nothing was written")
    return found


# CLAUDE.md

def row(cells):
    return f"| {' | '.join(cells)} |"


def table(parts, columns):
    return "\n".join([row(columns), "|" + "---|" * len(columns),
                      *(row(CELLS[name](part) for name in columns) for part in parts)])


def tables(parts):
    """The sections of CLAUDE.md that name the parts."""
    agents = [part for part in parts if part["kind"] == "agent"]
    others = [part for part in parts if part["kind"] != "agent"]
    return "\n\n".join([*(["## Agents", table(agents, AGENT_COLUMNS)] if agents else []),
                        *(["## Skills and rules", table(others, SKILL_COLUMNS)] if others else [])])


def new_claude_md(arguments, parts):
    text = text_of(TEMPLATE / "CLAUDE.md")
    for key, value in {"tables": tables(parts), "name": arguments.name, "summary": arguments.summary}.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def pointer():
    """The paragraph of CLAUDE.md that leads to the harness rule."""
    return next(part for part in text_of(TEMPLATE / "CLAUDE.md").split("\n\n") if "rules/harness.md" in part)


def add_rows(text, parts):
    """(text with a row for each part that has none, parts whose table was not found)."""
    lines = text.split("\n")
    left = []
    for part in parts:
        if f"| `{part['id']}` |" in text:
            continue
        first = "Agent" if part["kind"] == "agent" else "Skill or rule"
        for number, line in enumerate(lines):
            columns = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if columns[0] == first and len(columns) > 1 and all(name in CELLS for name in columns):
                while number < len(lines) and lines[number].lstrip().startswith("|"):
                    number += 1
                lines.insert(number, row(CELLS[name](part) for name in columns))
                break
        else:
            left.append(part)
    agents = [part for part in left if part["kind"] == "agent"]
    heading = "## Skills and rules"
    if agents and heading in lines:  # a project that began without agents has no table for them
        lines.insert(lines.index(heading), f"## Agents\n\n{table(agents, AGENT_COLUMNS)}\n")
        left = [part for part in left if part["kind"] != "agent"]
    return "\n".join(lines), left


# Git

def git(folder, *arguments, text=None):
    try:
        done = subprocess.run(["git", "-c", "core.quotepath=off", *arguments], cwd=folder,
                              input=(text or "").encode(), capture_output=True)
    except OSError as error:
        fail(f"git could not run: {error}")
    # Decoded here, because text mode would write Windows line endings into the names git reads.
    return subprocess.CompletedProcess(done.args, done.returncode, done.stdout.decode("utf-8", "replace"),
                                       done.stderr.decode("utf-8", "replace"))


def listed(folder, *arguments, text=None):
    """NUL-separated names a git command prints."""
    return [name for name in git(folder, *arguments, text=text).stdout.split("\0") if name]


def is_repository(target):
    """Whether the target is the main checkout of a repository. Refuses places the harness cannot work in."""
    folder = target
    while not folder.is_dir():
        folder = folder.parent
    found = git(folder, "rev-parse", "--show-toplevel")
    if found.returncode:
        if (target / ".git").exists():
            fail(f"git cannot use the repository in {target}:\n{found.stderr.strip()}")
        return False
    top = Path(found.stdout.strip())
    if folder != target or not os.path.samefile(top, target):
        fail(f"{target} lies inside the repository {top}. Use its top folder. If this is a project of its own, create "
             "the folder and run git init in it first")
    if (target / ".git").is_file():
        main = git(target, "worktree", "list", "--porcelain").stdout.split("\n")[0].removeprefix("worktree ")
        fail(f"{target} is an extra worktree. Run this in the main checkout: {main}")
    if git(target, "symbolic-ref", "--quiet", "HEAD").returncode:
        fail("HEAD is detached. Switch to a branch first: git switch <branch>")
    return True


def current_branch(target):
    return git(target, "symbolic-ref", "--short", "HEAD").stdout.strip()


def main_branch(target):
    """The branch the remote calls its default, else main or master, else the current one."""
    local = git(target, "for-each-ref", "--format=%(refname:short)", "refs/heads").stdout.split()
    remote = git(target, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").stdout.strip().partition("/")[2]
    return next((name for name in (remote, "main", "master") if name in local), current_branch(target))


def other_hooks(target, repository):
    """What already runs before a commit or a push here."""
    if repository:
        shared = git(target, "config", "core.hooksPath").stdout.strip()
        if shared:
            return [f"a hook manager (git setting core.hooksPath = {shared})"]
        found = []
        for name, line in GIT_HOOKS.items():
            hook = target / ".git/hooks" / name
            text = hook.read_text(encoding="utf-8", errors="replace") if hook.exists() else ""
            if text and f"# harness {name}" not in text and line not in text \
                    and not (name == "pre-push" and github.only_lfs(text)):
                found.append(f".git/hooks/{name}")
        if found:
            return found
    return [name for name in HOOK_MANAGERS if (target / name).exists()]


def commit(target, paths):
    """Commit exactly these paths. Returns why git refused, or None."""
    names = "\0".join(paths)
    for command in (["add"], ["commit", "--quiet", "-m", "Start with the harness"]):
        done = git(target, "--literal-pathspecs", *command, "--pathspec-from-file=-", "--pathspec-file-nul", text=names)
        if done.returncode:
            return (done.stderr or done.stdout).strip()
    return None


# The whole project

def refuse_collisions(target):
    """Names the harness needs and something else holds. Called before anything is written."""
    if (target / "harness.json").exists():
        fail(f"{target} has the harness already. More parts: python bootstrap.py <folder> --add <parts>. "
             "A newer harness: python harness upgrade --from <skeleton>")
    taken = [entry.name for entry in (target.iterdir() if target.exists() else [])
             if entry.name.lower() in RESERVED and any(item.name != ".gitkeep" for item in files_in(entry))]
    taken += files_for_folders(target)
    if taken:
        fail(f"the harness needs these names, and something else has them: {', '.join(sorted(taken, key=str.lower))}. "
             "Rename them, or copy catalog parts alone with --no-harness. Nothing was written")


def files_for_folders(target):
    return [name for name in FOLDERS if (target / name).is_file()]


def allowed_markdown(before):
    """Places of the Markdown files the project had, so that the first check does not report them."""
    strays = {}
    for path in before:
        if path.endswith(".md") and path not in MARKDOWN_ALLOWED \
                and not path.startswith((".claude/", ".github/", "docs/")):
            strays.setdefault(path.split("/")[0], []).append(path)
    return [place for top, paths in sorted(strays.items())
            for place in ([f"{top}/**"] if len(paths) > MANY else sorted(paths))]


def write_harness(writer, arguments, domains, parts, branch, before):
    target = writer.target
    for source in files_in(SKELETON / "harness"):
        writer.put(source.relative_to(SKELETON).as_posix(), source.read_bytes())
    writer.put("harness/LICENSE", (SKELETON / "LICENSE").read_bytes())  # the project's own license is in its root
    categories = parse_categories(arguments.categories)
    config = {
        "name": arguments.name,
        "language": arguments.language,
        "main_branch": branch,
        "push": (target / ".git").exists() and "origin" in git(target, "remote").stdout.split(),
        "domains": domains,
        "categories": categories,
        "checks": arguments.checks or [],
        "markdown_allowed": MARKDOWN_ALLOWED + allowed_markdown(before),
    }
    writer.put("harness.json", json.dumps(config, indent=2, ensure_ascii=False) + "\n")
    folders = [("tasks", name) for name in documents.TASK_FOLDERS] + [("issues", name) for name in documents.ISSUE_FOLDERS]
    folders += [("knowledge", name) for name in domains]
    folders += [("discovery", documents.slugify(category["name"])) for category in categories
                if category["kind"] == "discovery"]
    for folder in folders:
        writer.put(documents.place(*folder, ".gitkeep"), "")

    writer.edit(".gitignore", with_ignores)
    writer.edit(".gitattributes", with_attributes)
    settings = read_settings(target)
    merged = merge_settings(settings)
    writer.edit(SETTINGS, lambda text: text if merged == settings else
                json.dumps(merged, indent=2, ensure_ascii=False) + "\n")
    if merged["worktree"]["bgIsolation"] != "none":
        writer.by_hand.append(f"{SETTINGS} sets worktree.bgIsolation. While it is not \"none\", a background session of a "
                              "category other than Tasks moves into a worktree before it writes")
    writer.put("CLAUDE.md", new_claude_md(arguments, parts),
               "Remove what contradicts .claude/rules/harness.md, and add this paragraph and the tables, so that the way "
               f"of working and the agents are found:\n\n{pointer()}\n\n{tables(parts)}\n")


def run_harness(target, command):
    """Returns why the command failed, or None."""
    done = subprocess.run([sys.executable, "harness", command], cwd=target, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return f"python harness {command} failed:\n{done.stdout}{done.stderr}" if done.returncode else None


def install(arguments, catalog, target):
    """The harness with its parts, in an empty folder or an existing project."""
    if not (arguments.name and arguments.summary):
        fail("--name and --summary are required")
    domains = parse_domains(arguments.domains)
    if not domains:
        fail("name at least one domain with --domains; more can be added in harness.json later")
    parts = choose(catalog, [HARNESS_GROUP, *split(arguments.groups)], split(arguments.include), split(arguments.exclude))
    repository = is_repository(target)
    refuse_collisions(target)
    read_settings(target)
    hooks = other_hooks(target, repository)
    writer = Writer(target, arguments.dry_run)
    if hooks:
        # Hooks serve all branches, also older ones that have no harness.
        lines = [f"to {name}: [ ! -f harness/github.py ] || {line} || exit 1" for name, line in GIT_HOOKS.items()]
        writer.by_hand.append(f"{' and '.join(hooks)}: yours stays, so no git hook of the harness is installed. Add "
                              "before the other commands "
                              f"{'; '.join(lines)}")
    if not repository and not arguments.dry_run:
        target.mkdir(parents=True, exist_ok=True)
        made = git(target, "init", "--quiet", "-b", "main")
        if made.returncode:
            fail(f"git init failed:\n{made.stderr.strip()}")
    in_git = repository or not arguments.dry_run
    before = listed(target, "ls-files", "-z", "--cached", "--others", "--exclude-standard") if in_git else []
    branch = main_branch(target) if in_git else "main"

    writer.copy_parts(parts)
    write_harness(writer, arguments, domains, parts, branch, before)
    hidden = listed(target, "check-ignore", "--stdin", "-z", text="\0".join(writer.written)) if in_git else []
    if hidden:
        writer.by_hand.append(f".gitignore hides {len(hidden)} of the new files, such as {', '.join(hidden[:3])}. Change "
                              "the line that does it: worktrees and other people would not get them")
    if repository and branch != current_branch(target):
        writer.by_hand.append(f"the harness keeps its state on {branch}, and this checkout is on {current_branch(target)}. "
                              f"Commit here, merge into {branch} and switch to it, or change main_branch in harness.json")
    note = about_pushing(target) if repository else None
    if note:
        writer.by_hand.append(note)
    if arguments.dry_run:
        new = [path for path in writer.written if path not in writer.changed]
        shown = [path for path in new if not path.startswith(("harness/", ".claude/"))]
        print(f"new files: {len(new)}, all of harness/ and .claude/ and these: {', '.join(shown)}")
        print(f"your files that get lines: {', '.join(writer.changed) or 'none'}")
        report(writer, parts, "")
        return

    failure = run_harness(target, "render")
    if failure:
        fail(failure)
    first = git(target, "rev-parse", "--verify", "--quiet", "HEAD").returncode != 0
    generated = [*documents.GENERATED, "harness/checksums.json"]
    problem = commit(target, [path for path in writer.written + generated if path not in hidden]) if first else None
    failure = None if hooks else run_harness(target, "install-git-hook")
    if failure:
        writer.by_hand.append(failure)
    report(writer, parts, committed(target, first, problem))
    print("next: fill the ADAPT markers that python harness check lists, then commit")


def about_pushing(target):
    """What the harness will do with the server the repository is connected to, or None without one."""
    remotes = git(target, "remote").stdout.split()
    if "origin" in remotes:
        return ("the repository is connected to a server such as GitHub, so every state change of the harness on the main "
                "branch will be pushed there. If that is not wanted, set push to false in harness.json")
    if remotes:
        return (f"the harness will push nothing: it uses only a remote named origin, and this repository has "
                f"{', '.join(remotes)}. If finished tasks are to be sent there: git remote rename {remotes[0]} origin, then "
                "set push to true in harness.json")
    return None


def committed(target, first, problem):
    """What happened to the new files in git."""
    if not first:
        return "nothing was committed: review the changes, then commit them yourself"
    if problem:
        return f"NOT committed, git refused: {problem}"
    others = listed(target, "ls-files", "-z", "--others", "--exclude-standard")
    text = "the new files are the first commit"
    if others:
        text += (f". {len(others)} files that were there before are not in git yet. Look for secrets in them, then commit "
                 "them: a task session sees committed files only")
    return text


def copy_only(arguments, catalog, target):
    """--no-harness: catalog parts and nothing else."""
    parts = choose(catalog, split(arguments.groups), split(arguments.include), split(arguments.exclude))
    if files_for_folders(target):
        fail(f"a file has the name of a folder this needs: {', '.join(files_for_folders(target))}. Nothing was written")
    writer = Writer(target, arguments.dry_run)
    copied = writer.copy_parts(parts)
    writer.put(".claude/LICENSE-ai-skeleton-project", (SKELETON / "LICENSE").read_bytes())
    writer.by_hand.append("some parts name `python harness`, which this project does not have: change those lines")
    if copied:
        writer.by_hand.append(f"CLAUDE.md should name the parts:\n\n{tables(copied)}\n")
    report(writer, copied, "no harness; nothing was committed")


def add(arguments, catalog, target):
    """--add: more parts for a project that has some."""
    if not ((target / "harness.json").is_file() or (target / ORIGIN).is_file()):
        fail(f"{target} has no parts of the skeleton yet. Run this without --add first")
    names = split(arguments.add)
    groups = {group for part in catalog.values() for group in part["groups"]}
    # `harness` is a part and a group; the group brings the part along.
    parts = choose(catalog, [name for name in names if name in groups], [name for name in names if name not in groups], [])
    writer = Writer(target, arguments.dry_run)
    copied = writer.copy_parts(parts)
    left = copied
    if (target / "CLAUDE.md").is_file():
        text, left = add_rows(text_of(target / "CLAUDE.md"), copied)
        writer.edit("CLAUDE.md", lambda old: text)
    if left:
        writer.by_hand.append(f"CLAUDE.md has no table these rows fit into. Add them:\n\n{tables(left)}\n")
    report(writer, copied, "nothing was committed: review the changes, then commit them yourself" if copied else
           "nothing new to add")


def report(writer, parts, state):
    if writer.dry:
        state = "dry run: nothing was written"
    print(f"{writer.target}: {len(parts)} parts")
    for part in parts:
        print(f"  {part['kind']:<6} {part['id']:<24} {part['summary']}")
    print(state)
    if writer.by_hand:
        print("to do by hand:")
        for item in writer.by_hand:
            print(f"- {item}")
    fitting = [f"- {part['id']}: {part['rewrite']}" for part in parts if part.get("rewrite")]
    if fitting:
        print("examples to rewrite for this project; the others are neutral and can stay:")
        print("\n".join(fitting))


def parse_arguments():
    parser = argparse.ArgumentParser(description="Bring the harness and parts of the catalog into a project.")
    parser.add_argument("target", nargs="?", help="folder of the project, new or existing; . is the current one")
    parser.add_argument("--name")
    parser.add_argument("--summary", help="one or two sentences on what the project is")
    parser.add_argument("--domains", default="", help='"account=Sign-in and profile;cart=Cart"')
    parser.add_argument("--groups", default="", help="catalog groups, comma-separated; harness always comes along")
    parser.add_argument("--include", default="", help="extra catalog parts")
    parser.add_argument("--exclude", default="", help="parts to leave out")
    parser.add_argument("--categories", default="", 
                        help='extra categories, comma-separated; "Art/Music" is Music inside Art')
    parser.add_argument("--checks", action="append", help="command that must pass before a merge; repeatable")
    parser.add_argument("--language", default="English", help="language of the project's files")
    parser.add_argument("--add", metavar="PARTS", help="bring more parts or groups into a project made with this script")
    parser.add_argument("--no-harness", action="store_true", help="copy catalog parts only")
    parser.add_argument("--dry-run", action="store_true", help="show what would happen and write nothing")
    parser.add_argument("--list", action="store_true", help="show the catalog")
    return parser.parse_args()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    arguments = parse_arguments()
    catalog = load_catalog()
    if arguments.list:
        return list_catalog(catalog)
    if not arguments.target:
        fail("name the folder of the project, such as . for the current one")
    target = Path(arguments.target).resolve()
    if target == SKELETON or SKELETON in target.parents:
        fail("this is the skeleton itself. Run it in the folder of your project: python <skeleton>/bootstrap.py .")
    if target.is_file():
        fail(f"{target} is a file")
    if arguments.add:
        return add(arguments, catalog, target)
    if arguments.no_harness:
        return copy_only(arguments, catalog, target)
    install(arguments, catalog, target)
    if shutil.which("python") is None:
        print("note: there is no command `python` here. The hooks use python3; read python3 for python in every command")


if __name__ == "__main__":
    main()
