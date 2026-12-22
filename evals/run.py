"""Measures whether a part of catalog/ helps Claude. The method and its reasons: README.md beside this file.

    python evals/run.py verify                                       checks fail where the flaws are, pass on the solution
    python evals/run.py run pilot --part <id> --repeats 2 [--opened 1] [--work <folder>]
    python evals/run.py check pilot                                  checks the kept runs again, without tokens
    python evals/run.py judge pilot                                  blind comparison of each pair
    python evals/run.py report pilot                                 writes results/pilot.md

Reads catalog/, evals/cases/ and evals/lib/. Writes evals/results/<name>.json and .md, and everything else into the work
folder: the packages, one folder per run, the transcripts. Finished runs are kept, so a stopped `run` can be repeated.
Needs Python 3.10, git, Node.js 22 and a signed-in Claude Code (`claude auth login`).
"""
import argparse
import itertools
import json
import os
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATALOG = HERE.parent / "catalog"
CASES = HERE / "cases"
RESULTS = HERE / "results"

MODEL = "claude-opus-5-6"
EFFORT = "high"
PARALLEL = 4
RUN_SECONDS = 1500
RUN_DOLLARS = 6
CHECK_SECONDS = 180
TOOLS = "Read,Write,Edit,Glob,Grep,Bash,Skill,Agent"
ALLOWED = [
    "Read", "Glob", "Grep", "Skill", "Agent", "Bash(npm run *)", "Bash(npm test*)", "Bash(npx vite *)", "Bash(npx tsc *)",
    "Bash(node *)", "Bash(ls *)",
    "Bash(cat *)", "Bash(git diff *)", "Bash(git status *)", "Bash(git log *)", "Bash(python *)",
]
# The name of the role in both arms of an agent test, so that the name gives nothing away
ROLE = "worker"
PLAIN_ROLE = "You are an agent for Claude Code. Do the task you are given fully and report the result in your reply."

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "reasoning": {"type": "string"},
        "score_a": {"type": "integer"},
        "score_b": {"type": "integer"},
        "winner": {"type": "string", "enum": ["A", "B", "tie"]},
    },
    "required": ["reasoning", "score_a", "score_b", "winner"],
}

# What counts as a difference: README.md, "What the words mean"
SCORE_STEP = 10
JUDGE_SHARE = 0.70
CHANCE = 0.10
FEWEST_PAIRS = 5  # fewer cannot reach CHANCE even if all agree
TOO_EASY = 90

# Rules that a project gets together are compared together: with all of them against none
SETS = {"code-rules": ["karpathy-guidelines", "coding-style", "testing", "performance"]}


# --- parts and cases -------------------------------------------------------------------------------------------------

def catalog_parts():
    listed = json.loads((CATALOG / "catalog.json").read_text(encoding="utf-8"))["parts"]
    parts = {part["id"]: part for part in listed}
    sets = {name: {"id": name, "kind": "rule", "members": members} for name, members in SETS.items()
            if all(member in parts for member in members)}
    return parts | sets


def members_of(part):
    parts = catalog_parts()
    return [parts[name] for name in part["members"]] if "members" in part else [part]


def load_case(name):
    folder = CASES / name
    settings = folder / "case.json"
    case = {"packages": None, "output": "files"}
    if settings.exists():
        case |= json.loads(settings.read_text(encoding="utf-8"))
    return case | {"name": name, "folder": folder, "prompt": (folder / "prompt.md").read_text(encoding="utf-8")}


def cases_of(part_id):
    return [f"{part_id}/{folder.name}" for folder in sorted((CASES / part_id).iterdir()) if folder.is_dir()]


def install_part(part, project):
    """Copies one part to where Claude Code looks for it. An agent goes into the command instead: see role_options."""
    for member in part.get("members", []):
        install_part(catalog_parts()[member], project)
    if "members" in part:
        return
    source = CATALOG / part["path"]
    if part["kind"] == "skill":
        shutil.copytree(source, project / ".claude" / "skills" / source.name)
    elif part["kind"] == "rule":
        target = project / ".claude" / "rules"
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def role_options(part, with_role):
    """Both arms start as the same named agent with the same tools; only the role text differs."""
    text = (CATALOG / part["path"]).read_text(encoding="utf-8")
    header, body = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S).groups()
    tools = re.search(r"^tools:\s*(.+)$", header, re.M)
    definition = {"description": "Does one task", "prompt": body.strip() if with_role else PLAIN_ROLE}
    if tools:
        definition["tools"] = [tool.strip() for tool in tools.group(1).split(",")]
    return ["--agents", json.dumps({ROLE: definition}), "--agent", ROLE]


# --- work folder -----------------------------------------------------------------------------------------------------

def require_clean_parents(work):
    """Claude Code reads CLAUDE.md and .claude/ of every folder above the project: none may exist there."""
    for folder in [work, *work.parents]:
        for name in ("CLAUDE.md", "CLAUDE.local.md", ".claude"):
            if (folder / name).exists():
                raise SystemExit(f"{folder / name} would be read by every run. Choose another folder with --work.")


def packages_folder(work, name):
    source = HERE / "lib" / "package.json"
    folder = work / "deps" / name
    installed = folder / "package.json"
    if not (folder / "node_modules").exists() or installed.read_bytes() != source.read_bytes():
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, installed)
        npm = shutil.which("npm")
        subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=folder, check=True)
    return folder / "node_modules"


def link_folder(link, target):
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


def link_packages(project, installed):
    """A node_modules of its own for every run, with a link per package: Vite keeps its cache in there."""
    own = project / "node_modules"
    own.mkdir()
    for entry in installed.iterdir():
        if entry.name == ".bin":
            shutil.copytree(entry, own / ".bin", symlinks=True)
        elif entry.name.startswith("@"):
            (own / entry.name).mkdir()
            for package in entry.iterdir():
                link_folder(own / entry.name / package.name, package)
        elif entry.is_dir() and not entry.name.startswith("."):
            link_folder(own / entry.name, entry)


def git(project, *arguments):
    command = ["git", "-c", "user.name=dev", "-c", "user.email=dev@example.com", "-c", "core.autocrlf=false",
               "-c", "commit.gpgsign=false", *arguments]
    return subprocess.run(command, cwd=project, check=True, capture_output=True, encoding="utf-8").stdout


def make_project(case, folder, work, parts=()):
    project = folder / "project"
    shutil.copytree(case["folder"] / "files", project)
    for part in parts:
        install_part(part, project)
    git(project, "init", "-q", "-b", "main")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "Current state")
    if case["packages"]:
        link_packages(project, packages_folder(work, case["packages"]))
    return project


def run_checks(case, project):
    script = case["folder"] / "check.mjs"
    command = [shutil.which("node"), str(script)]
    if not script.exists():
        script = case["folder"] / "check.py"
        command = [sys.executable, str(script)]
    try:
        done = subprocess.run([*command, str(project)], capture_output=True, encoding="utf-8", timeout=CHECK_SECONDS)
        return json.loads(done.stdout.strip().splitlines()[-1])["checks"]
    except subprocess.TimeoutExpired:
        raise CheckFailed(f"{script} did not end within {CHECK_SECONDS} s") from None
    except (IndexError, ValueError, KeyError):
        raise CheckFailed(f"{script} gave no result:\n{done.stdout[-500:]}\n{done.stderr[-1500:]}") from None


class CheckFailed(RuntimeError):
    """The check script itself has a mistake. The run is kept: repair the script, then `check` it again."""


# --- one run ---------------------------------------------------------------------------------------------------------

def clean_environment(run_folder):
    """The variables of a session this script was started from would reach the runs."""
    kept = {name: value for name, value in os.environ.items()
            if not name.upper().startswith(("CLAUDE", "ANTHROPIC", "MCP_"))}
    return kept | {
        "ENABLE_CLAUDEAI_MCP_SERVERS": "false",
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        "HARNESS_HOME": str(run_folder / "harness-home"),
    }


def call_claude(arguments, prompt, cwd, run_folder, seconds):
    command = [shutil.which("claude"), "-p", "--setting-sources", "project", "--strict-mcp-config",
               "--mcp-config", '{"mcpServers":{}}', "--no-session-persistence", "--output-format", "stream-json",
               "--verbose", *arguments]
    started = time.monotonic()
    try:
        done = subprocess.run(command, input=prompt, cwd=cwd, env=clean_environment(run_folder), capture_output=True,
                              encoding="utf-8", errors="replace", timeout=seconds)
        output, errors = done.stdout, done.stderr
    except subprocess.TimeoutExpired as stopped:
        output = (stopped.stdout or b"").decode("utf-8", "replace") if isinstance(stopped.stdout, bytes) else ""
        errors = f"stopped after {seconds} s"
    events = []
    for line in output.splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    return events, errors, round(time.monotonic() - started, 1)


def usage_of(events):
    """Tokens of the main agent and its subagents, and what they would cost through the API."""
    result = next((event for event in reversed(events) if event.get("type") == "result"), {})
    models = (result.get("modelUsage") or {}).values()
    total = lambda field: sum(model.get(field, 0) for model in models)
    return {
        "input": total("inputTokens"), "cache_write": total("cacheCreationInputTokens"),
        "cache_read": total("cacheReadInputTokens"), "output": total("outputTokens"),
        "dollars": round(result.get("total_cost_usd") or 0, 4), "turns": result.get("num_turns", 0),
        "failed": result.get("result", "no result")[:300] if result.get("is_error", True) else "",
    }


def first_request(events):
    """Tokens Claude reads before it does anything: the prompt, the tools and every rule. The work itself is not in it."""
    usage = next((event["message"].get("usage") or {} for event in events if event.get("type") == "assistant"), {})
    return sum(usage.get(field) or 0
               for field in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))


def tool_calls(events):
    for event in events:
        if event.get("type") == "assistant":
            for block in event["message"].get("content", []):
                if block.get("type") == "tool_use":
                    yield block["name"], block.get("input", {})


def look_into(events, part, project):
    """Whether the part was opened, which of its files were read, and which paths outside its folder the run used."""
    source = CATALOG / part.get("path", "")
    names = {path.name for path in source.rglob("*.md")} if part["kind"] == "skill" else set()
    home = str(project).replace("\\", "/").lower()
    opened, read, outside = False, set(), set()
    for name, values in tool_calls(events):
        if name == "Skill" and part["id"] in str(values.get("skill")):
            opened = True
        paths = [str(values[field]) for field in ("file_path", "path") if values.get(field)]
        if name == "Glob":
            paths.append(values.get("pattern", ""))
        command = values.get("command", "") if name == "Bash" else ""
        if names and any(f"skills/{source.name}" in text.replace("\\", "/") for text in [command, *paths]):
            wanted = re.findall(r"[\w-]+\.md", " ".join([command, *paths]))
            read |= names & set(wanted)
        paths += re.findall(r"[^\s\"']*(?:\.claude/(?:projects|CLAUDE)|/catalog/)[^\s\"']*", command.replace("\\", "/"))
        for path in paths:
            path = path.replace("\\", "/")
            if re.match(r"[A-Za-z]:|/|~|\.\./", path) and not path.lower().startswith(home):
                outside.add(f"{name} {path}")
    return opened or "SKILL.md" in read, sorted(read - {"SKILL.md"}), sorted(outside)


def arm_of(part, side):
    """What one side of the comparison holds. A part's requirements are on both sides."""
    parts = catalog_parts()
    held = [parts[name] for name in part.get("requires", [])]
    if side != "without" and part["kind"] != "agent":
        held.append(part)
    return held


def one_run(job, work):
    part, case, side, repeat, model, effort = (job[key] for key in ("part", "case", "side", "repeat", "model", "effort"))
    folder = work / "runs" / uuid.uuid4().hex[:8]  # a neutral name: the folder must not tell the side
    project = make_project(case, folder, work, arm_of(part, side))
    arguments = [
        "--model", model, "--effort", effort, "--permission-mode", "acceptEdits", "--max-budget-usd", str(RUN_DOLLARS),
        "--tools", TOOLS, "--allowedTools", *ALLOWED,
        "--settings", json.dumps(note_instructions(folder)),
    ]
    if part["kind"] == "agent":
        arguments += role_options(part, side != "without")
    prompt = f"/{part['id']} {case['prompt']}" if side == "opened" else case["prompt"]
    events, errors, seconds = call_claude(arguments, prompt, project, folder, RUN_SECONDS)
    (folder / "transcript.jsonl").write_text("\n".join(map(json.dumps, events)), encoding="utf-8")

    usage = usage_of(events)
    start = next((event for event in events if event.get("subtype") == "init"), {})
    opened, read, outside = look_into(events, part, project)
    reply = next((event.get("result") or "" for event in reversed(events) if event.get("type") == "result"), "")
    record = {
        "id": folder.name, "part": part["id"], "case": case["name"], "side": side, "repeat": repeat,
        "model": model, "effort": effort, "version": start.get("claude_code_version"), "seconds": seconds, "usage": usage,
        "opened": opened or side == "opened", "read": read, "outside": outside,
        "skills": sorted(start.get("skills") or []), "tools": sorted(start.get("tools") or []),
        "agents": sorted(map(str, start.get("agents") or [])),
        "mcp": [server.get("name") for server in start.get("mcp_servers") or []],
        "instructions": loaded_instructions(folder, project), "reply": reply,
    }
    if usage["failed"] or not events:
        record["failed"] = usage["failed"] or errors[-300:]
        return record
    git(project, "add", "-A")
    record["diff"] = git(project, "diff", "--cached", "-U12", "--", ".", ":(exclude).claude", ":(exclude)dist",
                         ":(exclude)package-lock.json", ":(exclude)node_modules")
    try:
        record["checks"] = run_checks(case, project)
    except CheckFailed as mistake:
        record |= {"checks": [], "unchecked": str(mistake)}
    return record


def note_instructions(folder):
    """A hook writes down every CLAUDE.md and rule file that Claude Code loads: the proof that both sides are equal."""
    script = HERE / "lib" / "note_stdin.py"
    command = " ".join(f'"{str(word)}"' for word in
                       (Path(sys.executable).as_posix(), script.as_posix(), (folder / "loaded.jsonl").as_posix()))
    return {"hooks": {"InstructionsLoaded": [{"hooks": [{"type": "command", "command": command}]}]}}


def loaded_instructions(folder, project):
    notes = folder / "loaded.jsonl"
    if not notes.exists():
        return []
    paths = [json.loads(line).get("file_path", "?") for line in notes.read_text(encoding="utf-8").splitlines()]
    return sorted({os.path.relpath(path, project).replace("\\", "/") if path != "?" else path for path in paths})


# --- judge -----------------------------------------------------------------------------------------------------------

def without_names(text, part):
    """The result may name the part it was made with; the judge must not learn it."""
    for name in (re.escape(member["id"]) for member in members_of(part)):
        # An everyday word such as "testing" or performance.now() names a rule only as a file or in backticks
        pattern = name if "-" in name else rf"(?<=rules/){name}\b|(?<=`){name}(?=`)|\b{name}(?=\.md)"
        text = re.sub(pattern, "[...]", text, flags=re.I)
    return text


def judge_once(pair, swapped, work, model, effort):
    part, case = pair["part"], load_case(pair["case"])
    field = "reply" if case["output"] == "reply" else "diff"
    texts = [without_names(pair[side][field], part) for side in ("with", "without")]
    if swapped:
        texts.reverse()
    prompt = (f"<task>\n{case['prompt']}</task>\n\n<result_a>\n{texts[0]}\n</result_a>\n\n"
              f"<result_b>\n{texts[1]}\n</result_b>")
    folder = work / "judge" / uuid.uuid4().hex[:8]
    (folder / "empty").mkdir(parents=True)
    arguments = ["--model", model, "--effort", effort, "--tools", "", "--system-prompt",
                 (HERE / "judge.md").read_text(encoding="utf-8"), "--json-schema", json.dumps(JUDGE_SCHEMA)]
    events, errors, seconds = call_claude(arguments, prompt, folder / "empty", folder, 600)
    result = next((event for event in reversed(events) if event.get("type") == "result"), {})
    answer = result.get("structured_output")
    if not answer:
        return {"failed": str(result.get("result") or errors)[:300], "usage": usage_of(events), "seconds": seconds}
    first, second = ("without", "with") if swapped else ("with", "without")
    return {
        "winner": {"A": first, "B": second, "tie": "tie"}[answer["winner"]],
        f"score_{first}": answer["score_a"], f"score_{second}": answer["score_b"],
        "first": first, "reasoning": answer["reasoning"], "usage": usage_of(events), "seconds": seconds,
    }


def pair_winner(judgements):
    """Two judges saw the pair in opposite orders. Only a verdict that survives the swap counts."""
    winners = {one["winner"] for one in judgements if "winner" in one}
    return winners.pop() if len(winners) == 1 else "tie"


# --- numbers ---------------------------------------------------------------------------------------------------------

def score(record, kind=None):
    checks = [one for one in record["checks"] if kind in (None, one["kind"])]
    return 100 * sum(one["passed"] for one in checks) / len(checks) if checks else 100.0


def chance(differences):
    """How often a difference this large comes up if the part does nothing: flips the sign of every pair."""
    moved = [value for value in differences if value]
    if not moved:
        return 1.0
    seen = abs(sum(moved))
    if len(moved) <= 14:
        flips = list(itertools.product((1, -1), repeat=len(moved)))
    else:
        dice = random.Random(1)
        flips = [[dice.choice((1, -1)) for _ in moved] for _ in range(20000)]
    return sum(abs(sum(s * v for s, v in zip(signs, moved))) >= seen - 1e-9 for signs in flips) / len(flips)


def verdict(score_differences, works_differences, winners):
    """The words of README.md, "What the words mean". `winners`: "with", "without" or "tie" per pair."""
    if len(winners) < FEWEST_PAIRS:
        return "too few pairs for a verdict"
    points = statistics.fmean(score_differences)
    works = statistics.fmean(works_differences)
    votes = [{"with": 1, "without": -1, "tie": 0}[winner] for winner in winners]
    share = 0.5 + statistics.fmean(votes) / 2 if votes else 0.5
    sure_points, sure_votes = chance(score_differences) <= CHANCE, chance(votes) <= CHANCE
    better = (points >= SCORE_STEP and sure_points) or (share >= JUDGE_SHARE and sure_votes)
    worse = (points <= -SCORE_STEP and sure_points) or (share <= 1 - JUDGE_SHARE and sure_votes) \
        or (works <= -SCORE_STEP and chance(works_differences) <= CHANCE)
    if better and worse:
        return "unclear"
    if better:
        return "helps" if works >= 0 else "unclear"
    if worse:
        return "hurts"
    return "no difference" if abs(points) < SCORE_STEP and 1 - JUDGE_SHARE < share < JUDGE_SHARE else "unclear"


# --- commands --------------------------------------------------------------------------------------------------------

def results_file(name):
    return RESULTS / f"{name}.json"


def load_results(name):
    path = results_file(name)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"runs": [], "judgements": []}


def save_results(name, data):
    """The results go into a public repository: the user's home folder is cut out of every path."""
    RESULTS.mkdir(exist_ok=True)
    text = without_home(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    results_file(name).write_text(text, encoding="utf-8", newline="\n")


def without_home(text):
    home = r"(?:[A-Za-z]:|/[a-z])?" + "".join(r"(?:\\{1,2}|/)" + re.escape(part) for part in Path.home().parts[1:])
    return re.sub(home, "~", text, flags=re.I)


def require_login():
    environment = clean_environment(Path(tempfile.gettempdir()))
    done = subprocess.run([shutil.which("claude"), "-p", "Say ok.", "--model", "haiku", "--setting-sources", "project",
                           "--strict-mcp-config", "--tools", "", "--no-session-persistence", "--output-format", "json"],
                          capture_output=True, encoding="utf-8", env=environment, stdin=subprocess.DEVNULL,
                          cwd=tempfile.gettempdir())
    answer = json.loads(done.stdout or "{}")
    if answer.get("is_error", True):
        raise SystemExit(f"Claude Code cannot work: {answer.get('result', done.stderr)}\nRun: claude auth login")


def command_verify(options, work):
    names = [options.case] if options.case else [
        f"{group.name}/{case.name}" for group in sorted(CASES.iterdir()) for case in sorted(group.iterdir())]
    cases = [load_case(name) for name in names]
    for packages in {case["packages"] for case in cases if case["packages"]}:
        packages_folder(work, packages)

    def one(job):
        case, state = job
        folder = work / "verify" / uuid.uuid4().hex[:8]
        project = make_project(case, folder, work)
        if state:
            shutil.copytree(state, project, dirs_exist_ok=True)
        return run_checks(case, project)

    good = True
    with ThreadPoolExecutor(options.parallel) as pool:
        states = {}
        for case in cases:
            flawed = sorted(case["folder"].glob("careless*")) or [None]
            states[case["name"]] = [pool.submit(one, (case, state)) for state in [*flawed, case["folder"] / "solution"]]
    for name, found in states.items():
        *flawed, solved = [future.result() for future in found]
        print(f"\n{name}: with flaws (the start files or careless solutions), then the good solution")
        for position, new in enumerate(solved):
            old = [checks[position] for checks in flawed]
            good &= new["passed"]
            print(f"  {' '.join('pass' if one['passed'] else 'FAIL' for one in old)}  "
                  f"{'pass' if new['passed'] else 'FAIL'}  [{new['kind']}] {new['id']}: "
                  f"{old[-1]['evidence'][:70]} -> {new['evidence'][:90]}")
            if new["kind"] == "craft" and all(one["passed"] for one in old):
                good = False
                print("        ^ cannot fail: it passes where the flaw is present")
    print("\nThe checks work." if good else "\nThe checks need work.")
    return 0 if good else 1


def command_run(options, work):
    jobs = []
    wanted = [(catalog_parts()[part], name) for part in options.part for name in options.cases or cases_of(part)]
    for repeat in range(1, options.repeats + 1):
        for part, name in wanted:
            opened = part["kind"] == "skill" and repeat > options.repeats - options.opened
            sides = ("without",) if options.baseline else ("without", "opened" if opened else "with")
            for side in sides:
                jobs.append({"part": part, "case": load_case(name), "side": side, "repeat": repeat,
                             "model": options.model, "effort": options.effort})
    data = load_results(options.name)
    key = lambda run: (run["part"], run["case"], run["side"], run["repeat"], run["model"], run["effort"])
    for source in options.reuse:
        data["runs"] += [run | {"part": options.part[0]} for run in load_results(source)["runs"]
                         if run["side"] == "without" and run["id"] not in {kept["id"] for kept in data["runs"]}
                         and run["repeat"] <= options.repeats and run["case"] in {name for _, name in wanted}]
    data["runs"] = [run for run in data["runs"] if "failed" not in run]
    finished = set(map(key, data["runs"]))
    jobs = [job for job in jobs
            if key(job | {"part": job["part"]["id"], "case": job["case"]["name"]}) not in finished]
    print(f"{len(jobs)} runs, {options.parallel} at a time, in {work}")
    if options.dry or not jobs:
        for job in jobs:
            print(f"  {job['case']['name']} {job['side']} {job['repeat']}")
        return 0
    require_login()
    for packages in {job["case"]["packages"] for job in jobs if job["case"]["packages"]}:
        packages_folder(work, packages)
    random.Random(7).shuffle(jobs)  # no side runs only at a busy hour
    with ThreadPoolExecutor(options.parallel) as pool:
        for record in pool.map(lambda job: one_run(job, work), jobs):
            data["runs"].append(record)
            save_results(options.name, data)
            print(f"  {record['id']} {record['case']} {record['side']} {record['repeat']}: "
                  + (f"FAILED {record['failed']}" if "failed" in record else
                     f"NOT CHECKED {record['unchecked']}" if "unchecked" in record else
                     f"{score(record):.0f} % of the checks, {record['seconds']:.0f} s, ${record['usage']['dollars']}"
                     + "".join(f"\n      FAIL [{one['kind']}] {one['id']}: {one['evidence'][:150]}"
                               for one in record["checks"] if not one["passed"])))
    return 1 if any("failed" in run for run in data["runs"]) else 0


def command_check(options, work):
    """Checks the kept runs again, for example after a repair of a check script. Costs no tokens."""
    data = load_results(options.name)
    runs = [run for run in data["runs"] if "failed" not in run]
    with ThreadPoolExecutor(options.parallel) as pool:
        found = pool.map(lambda run: run_checks(load_case(run["case"]), work / "runs" / run["id"] / "project"), runs)
        for run, checks in zip(runs, found):
            before = {one["id"]: one["passed"] for one in run["checks"]}
            run["checks"] = checks
            run.pop("unchecked", None)
            print(f"  {run['id']} {run['case']} {run['side']} {run['repeat']}: {score(run):.0f} % of the checks")
            for one in checks:
                if not one["passed"] or before.get(one["id"]) is False:
                    print(f"      {'pass' if one['passed'] else 'FAIL'} [{one['kind']}] {one['id']}: {one['evidence'][:150]}")
    save_results(options.name, data)
    return 0


def pairs_of(data):
    parts = catalog_parts()
    pairs = {}
    for run in data["runs"]:
        if "failed" in run or "unchecked" in run:
            continue
        pair = pairs.setdefault((run["part"], run["case"], run["repeat"]), {})
        pair["without" if run["side"] == "without" else "with"] = run
    return [{"part": parts[part], "case": case, "repeat": repeat, **sides}
            for (part, case, repeat), sides in sorted(pairs.items()) if len(sides) == 2]


def command_judge(options, work):
    data = load_results(options.name)
    require_login()
    done = {(one["pair"], one["swapped"]) for one in data["judgements"] if "failed" not in one}
    data["judgements"] = [one for one in data["judgements"] if "failed" not in one]
    jobs = []
    for pair in pairs_of(data):
        name = f"{pair['with']['id']}-{pair['without']['id']}"
        jobs += [(name, pair, swapped) for swapped in (False, True) if (name, swapped) not in done]
    with ThreadPoolExecutor(options.parallel) as pool:
        answers = pool.map(lambda job: judge_once(job[1], job[2], work, options.model, options.effort), jobs)
        for (name, pair, swapped), answer in zip(jobs, answers):
            data["judgements"].append({"pair": name, "case": pair["case"], "swapped": swapped, **answer})
            save_results(options.name, data)
            print(f"  {pair['case']} {pair['repeat']}: {answer.get('winner', answer.get('failed'))}")
    return 0


def unequal(data):
    """Differences between the sides that the part does not explain, and runs that left their folder."""
    found = []
    for pair in pairs_of(data):
        part, one, other = pair["part"], pair["with"], pair["without"]
        where = f"{pair['case']} {pair['repeat']}"
        own = {name for one_part in members_of(part)
               for name in (one_part["id"], Path(one_part["path"]).name, f".claude/{one_part['path']}")}
        for field in ("skills", "tools", "agents", "mcp", "instructions", "version"):
            left = set(one[field] if isinstance(one[field], list) else [one[field]])
            right = set(other[field] if isinstance(other[field], list) else [other[field]])
            if (left ^ right) - own:
                found.append(f"{where}: {field} differ by {sorted((left ^ right) - own, key=str)}")
        if part["id"] in other["skills"] or other["opened"]:
            found.append(f"{where}: the run without the part had it")
        for run in (one, other):
            found += [f"{where}, run {run['id']}: outside its folder: {path}" for path in run["outside"]]
    return found


def read_again(data, work):
    """The transcripts stay in the work folder: a better reading of them needs no new runs."""
    parts = catalog_parts()
    for run in data["runs"]:
        folder = work / "runs" / run["id"]
        if (folder / "transcript.jsonl").exists():
            events = [json.loads(line) for line in (folder / "transcript.jsonl").read_text(encoding="utf-8").splitlines()]
            opened, run["read"], run["outside"] = look_into(events, parts[run["part"]], folder / "project")
            run["opened"] = opened or run["side"] == "opened"
            run["first_request"] = first_request(events)


def command_report(options, work):
    data = load_results(options.name)
    read_again(data, work)
    save_results(options.name, data)
    text = without_home(report_text(options.name, data))
    (RESULTS / f"{options.name}.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


def report_text(name, data):
    lines = [f"# Result: {name}", "", "Made by `python evals/run.py report " + name + "`. The words are explained in "
             "[the method](../README.md).", ""]
    by_part = {}
    for pair in pairs_of(data):
        by_part.setdefault(pair["part"]["id"], []).append(pair)
    judged = {}
    for one in data["judgements"]:
        judged.setdefault(one["pair"], []).append(one)
    for part, pairs in by_part.items():
        winners = [pair_winner(judged.get(f"{p['with']['id']}-{p['without']['id']}", [])) for p in pairs]
        points = [score(p["with"]) - score(p["without"]) for p in pairs]
        works = [score(p["with"], "works") - score(p["without"], "works") for p in pairs]
        installed = [p["with"] for p in pairs if p["with"]["side"] == "with"]
        word = verdict(points, works, winners)
        lines += [f"## {part}: {word}", "",
                  f"- Checks: {statistics.fmean(points):+.1f} points with the part (chance {chance(points):.2f}).",
                  f"- Judge: {winners.count('with')} pairs better with the part, {winners.count('without')} better "
                  f"without, {winners.count('tie')} equal."]
        if pairs[0]["part"]["kind"] == "skill" and installed:
            lines.append(f"- Opened without being told to: {sum(run['opened'] for run in installed)} of {len(installed)}.")
        for case in sorted({p["case"] for p in pairs}):
            group = [(p, winner) for p, winner in zip(pairs, winners) if p["case"] == case]
            gained = sum(score(p["with"]) - score(p["without"]) for p, winner in group) > 0
            if not gained and all(score(p["without"]) >= TOO_EASY and winner == "tie" for p, winner in group):
                lines.append(f"- {case} is too easy: Claude does it as well without the part.")
        lines += ["", "| | without | with | change |", "|---|---|---|---|"]
        for label, value, digits in MEASURES:
            left = statistics.fmean(value(p["without"]) for p in pairs)
            right = statistics.fmean(value(p["with"]) for p in pairs)
            change = f"{100 * (right / left - 1):+.0f} %" if left else ""
            lines.append(f"| {label} | {left:,.{digits}f} | {right:,.{digits}f} | {change} |")
        lengths = [p["with"]["first_request"] - p["without"]["first_request"] for p in pairs
                   if p["with"].get("first_request") and p["without"].get("first_request")]
        if pairs[0]["part"]["kind"] == "rule" and lengths:
            subject = "The rules add" if "members" in pairs[0]["part"] else "The rule adds"
            lines += ["", f"{subject} {statistics.median(lengths):,.0f} tokens to every request of a session."]
        for case in sorted({p["case"] for p in pairs}):
            group = [p for p in pairs if p["case"] == case]
            lines += ["", f"### {case}", "", "| Check | Kind | without | with |", "|---|---|---|---|"]
            for position, check in enumerate(group[0]["with"]["checks"]):
                passed = lambda side: sum(p[side]["checks"][position]["passed"] for p in group)
                lines.append(f"| {check['text']} | {check['kind']} | {passed('without')} of {len(group)} | "
                             f"{passed('with')} of {len(group)} |")
            lines += ["", "| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |",
                      "|---|---|---|---|---|---|---|"]
            for p in group:
                for run in (p["without"], p["with"]):
                    lines.append(f"| {p['repeat']} | {run['side']} | {score(run):.0f} % | {run['seconds']:.0f} s | "
                                 f"{run['usage']['output']:,} | ${run['usage']['dollars']:.2f} | "
                                 f"{', '.join(run['read']) or ('opened' if run['opened'] else '-')} |")
            for p, winner in zip(pairs, winners):
                if p["case"] == case:
                    lines += ["", f"Pair {p['repeat']}, judge: {winner}."]
                    for one in judged.get(f"{p['with']['id']}-{p['without']['id']}", []):
                        lines.append(f"- {one.get('winner', 'failed')} (with {one.get('score_with')}, without "
                                     f"{one.get('score_without')}): {one.get('reasoning', one.get('failed'))}")
        lines.append("")
    problems = unequal(data)
    failed = [run for run in data["runs"] if "failed" in run]
    judge_cost = sum(one["usage"]["dollars"] for one in data["judgements"])
    lines += ["## Were the sides equal", ""]
    lines += [f"- {problem}" for problem in problems] or ["Nothing differed but the part, and no run left its folder."]
    lines += ["", "## Cost", "",
              f"{len(data['runs'])} runs ({len(failed)} failed), ${sum(r['usage']['dollars'] for r in data['runs']):.2f} "
              f"at API prices, {sum(r['seconds'] for r in data['runs']) / 60:.0f} minutes added up. "
              f"{len(data['judgements'])} judgements, ${judge_cost:.2f}.", ""]
    return "\n".join(lines)


MEASURES = [
    ("Time, seconds", lambda run: run["seconds"], 0),
    ("Turns", lambda run: run["usage"]["turns"], 0),
    ("Tokens read for the first time", lambda run: run["usage"]["input"] + run["usage"]["cache_write"], 0),
    ("Tokens read again from the cache", lambda run: run["usage"]["cache_read"], 0),
    ("Tokens written", lambda run: run["usage"]["output"], 0),
    ("API price, dollars", lambda run: run["usage"]["dollars"], 2),
]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--work", type=Path, default=Path(tempfile.gettempdir()) / "skeleton-evals")
    parser.add_argument("--parallel", type=int, default=PARALLEL)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--effort", default=EFFORT)
    commands = parser.add_subparsers(dest="command", required=True)
    verify = commands.add_parser("verify")
    verify.add_argument("--case")
    run = commands.add_parser("run")
    run.add_argument("name")
    run.add_argument("--part", required=True, nargs="+")
    run.add_argument("--cases", nargs="*", help="tasks from other folders, for example the ordinary ones for a rule")
    run.add_argument("--repeats", type=int, default=3)
    run.add_argument("--opened", type=int, default=0, help="in this many repeats the skill is opened for the agent")
    run.add_argument("--baseline", action="store_true", help="only the runs without the part: is the task hard enough?")
    run.add_argument("--reuse", nargs="*", default=[], metavar="RESULT",
                     help="take the runs without the part from these results: they are the same for every part")
    run.add_argument("--dry", action="store_true", help="only list the runs")
    for name in ("judge", "report", "check"):
        commands.add_parser(name).add_argument("name")
    options = parser.parse_args()
    work = options.work.resolve()
    if options.command != "report":
        require_clean_parents(work)
        work.mkdir(parents=True, exist_ok=True)
    return globals()[f"command_{options.command}"](options, work)


if __name__ == "__main__":
    sys.exit(main())
