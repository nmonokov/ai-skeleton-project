"""Tokens, agent runs and time, read from Claude Code transcripts.

The transcript format is not documented. Every number that cannot be read is None ("no data"), and nothing here
raises because of what a file contains.
"""

import json
import os
import re
import threading
from datetime import datetime, timezone
from pathlib import Path

# A longer silence means the session or agent was waiting for a person, so it is not counted as work.
IDLE_GAP_SECONDS = 15 * 60

_USAGE_FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
_TOKEN_NAMES = ("input", "cache_write", "cache_read", "output")

_cache = {}
_cache_lock = threading.Lock()


def transcripts_home():
    config = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(config) if config else Path.home() / ".claude") / "projects"


def folder_names(path):
    """The folder names Claude Code may use for the transcripts of sessions started in this path."""
    text = str(path)
    return {re.sub(r"[:\\/.]", "-", text), re.sub(r"[^A-Za-z0-9]", "-", text)}


def transcript_folders(paths, home=None):
    """Folders of the given checkouts, and of their worktrees, including worktrees already removed."""
    home = Path(home) if home else transcripts_home()
    names = {name.lower() for path in paths for name in folder_names(path)}
    prefixes = tuple(name + "--claude-worktrees-" for name in names)
    try:
        entries = sorted(entry for entry in home.iterdir() if entry.is_dir())
    except OSError:
        return []
    return [e for e in entries if e.name.lower() in names or (prefixes and e.name.lower().startswith(prefixes))]


def collect(paths, home=None):
    """Totals per agent type and per session for the project checked out at `paths`."""
    folders = transcript_folders(paths, home)
    unreadable = 0
    transcripts = []
    for folder in folders:
        for path in _glob(folder, "*.jsonl"):
            record = _cached(path, _parse_transcript)
            if record is None:
                unreadable += 1
            else:
                transcripts.append((path, record))
    # A forked session starts with a copy of the session it came from, agents included. The original goes first and
    # keeps the shared part; the copy counts only what is its own.
    transcripts.sort(key=lambda item: (item[1]["first"] or float("inf"), item[1]["foreign"], item[1]["last"] or 0))

    seen_messages, seen_moments = set(), set()
    sessions = []
    agents = {}
    for path, record in transcripts:
        session = {
            "id": path.stem,
            "title": record["title"],
            "branch": record["branch"],
            "models": record["models"],
            "tokens": _sum_usage(record["usage"], seen_messages),
            "spans": _fresh_spans(record["moments"], seen_moments),
            "runs": [],
        }
        sessions.append(session)
        for agent_path in _agent_transcripts(path.with_suffix("") / "subagents"):
            meta_path = agent_path.with_name(agent_path.name[: -len(".jsonl")] + ".meta.json")
            meta = _cached(meta_path, _parse_meta) or {}
            copy = _cached(agent_path, _parse_transcript)
            if copy is None:
                unreadable += 1
            agent = agents.get(agent_path.name)
            if agent is None:
                agent = agents[agent_path.name] = {"type": None, "model": None, "copies": []}
                session["runs"].append(agent)
            agent["type"] = agent["type"] or meta.get("type")
            agent["model"] = agent["model"] or meta.get("model")
            agent["copies"].append(copy or _empty_record())

    for session in sessions:
        session["runs"] = [_finish_run(agent, seen_messages, seen_moments) for agent in session["runs"]]
    rows = [_finish_session(session) for session in sessions]
    rows.sort(key=lambda row: row["last"] or "", reverse=True)
    runs = [run for session in sessions for run in session["runs"]]
    return {
        "available": bool(rows),
        "sessions": rows,
        "agents": _by_type(runs),
        "totals": {
            "sessions": len(rows),
            "agent_runs": len(runs),
            "tokens": _add_tokens([row["tokens"] for row in rows] + [run["tokens"] for run in runs]),
            "seconds": _add(row["seconds"] for row in rows),
        },
        "unreadable": unreadable,
    }


def _finish_run(agent, seen_messages, seen_moments):
    usage, moments, models = {}, {}, set()
    for copy in agent["copies"]:
        moments.update(copy["moments"])
        models.update(copy["models"])
        for key, counts in copy["usage"].items():
            usage[key] = _larger(usage.get(key), counts)
    spans = _fresh_spans(moments, seen_moments)
    return {
        "type": agent["type"] or "unknown",
        "models": sorted(models) or [agent["model"]] * bool(agent["model"]),
        "tokens": _sum_usage(usage, seen_messages),
        "spans": spans,
        "seconds": _seconds(spans),
        "last": spans[-1][1] if spans else None,
    }


def _finish_session(session):
    """The row for the page. Agents work while the session waits, so their time joins the session's time."""
    runs = session["runs"]
    spans = _merge(session["spans"] + [span for run in runs for span in run["spans"]])
    return {
        **{key: session[key] for key in ("id", "title", "branch", "models", "tokens")},
        "agent_runs": len(runs),
        "agent_tokens": _add_tokens(run["tokens"] for run in runs),
        "seconds": _seconds(spans),
        "started": _iso(spans[0][0] if spans else None),
        "last": _iso(spans[-1][1] if spans else None),
    }


def _by_type(runs):
    groups = {}
    for run in runs:
        groups.setdefault(run["type"], []).append(run)
    rows = [{
        "type": name,
        "runs": len(group),
        "tokens": _add_tokens(run["tokens"] for run in group),
        "seconds": _add(run["seconds"] for run in group),
        "no_data_runs": sum(1 for run in group if run["tokens"]["output"] is None or run["seconds"] is None),
        "models": sorted({model for run in group for model in run["models"]}),
        "last": _iso(max((run["last"] for run in group if run["last"]), default=None)),
    } for name, group in groups.items()]
    return sorted(rows, key=lambda row: (-(row["tokens"]["output"] or 0), row["type"]))


# Files

def _glob(folder, pattern):
    try:
        return sorted(folder.glob(pattern))
    except OSError:
        return []


def _agent_transcripts(folder):
    return _glob(folder, "**/agent-*.jsonl") if folder.is_dir() else []


def _cached(path, parse):
    """Parse a file once per size and modification time. None when it cannot be read."""
    key = str(path)
    try:
        info = path.stat()
    except OSError:
        return None
    stamp = (info.st_size, info.st_mtime_ns)
    with _cache_lock:
        hit = _cache.get(key)
    if hit and hit[0] == stamp:
        return hit[1]
    try:
        result = parse(path)
    except Exception:  # Undocumented format: whatever is wrong with one file must not hide the others.
        result = None
    with _cache_lock:
        _cache[key] = (stamp, result)
    return result


def _parse_meta(path):
    data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    if not isinstance(data, dict):
        return None
    return {"type": _text(data.get("agentType")), "model": _text(data.get("model"))}


def _empty_record():
    return {"usage": {}, "moments": {}, "first": None, "last": None, "foreign": 0, "models": [], "title": None,
            "branch": None}


def _parse_transcript(path):
    record = _empty_record()
    usage = record["usage"]
    moments = record["moments"]
    models = set()
    with open(path, "rb") as stream:
        for number, line in enumerate(stream):
            try:
                entry = json.loads(line)
            except (ValueError, RecursionError):
                continue  # Also the normal state of the last line while a session is writing it.
            if not isinstance(entry, dict):
                continue
            moment = _time(entry.get("timestamp"))
            if moment is not None:
                moments[_text(entry.get("uuid")) or f"{entry.get('type')}:{moment}"] = moment
            if entry.get("sessionId") not in (None, path.stem):
                record["foreign"] += 1
            record["branch"] = _text(entry.get("gitBranch")) or record["branch"]
            if entry.get("type") == "custom-title":
                record["title"] = _text(entry.get("customTitle")) or record["title"]
            message = entry.get("message")
            if entry.get("type") != "assistant" or not isinstance(message, dict):
                continue
            model = _text(message.get("model"))
            if model and not model.startswith("<"):
                models.add(model)
            # One API message is written as several lines, each repeating its usage.
            key = _text(message.get("id")) or f"{path}:{number}"
            usage[key] = _larger(usage.get(key), _usage(message.get("usage")))
    record["models"] = sorted(models)
    if moments:
        record["first"], record["last"] = min(moments.values()), max(moments.values())
    return record


# Numbers

def _text(value):
    return value if isinstance(value, str) and value else None


def _usage(value):
    if not isinstance(value, dict):
        return (None,) * len(_USAGE_FIELDS)
    counts = (value.get(field) for field in _USAGE_FIELDS)
    return tuple(c if isinstance(c, int) and not isinstance(c, bool) and c >= 0 else None for c in counts)


def _larger(old, new):
    if old is None:
        return new
    return tuple(max((v for v in pair if v is not None), default=None) for pair in zip(old, new))


def _add(values):
    known = [value for value in values if value is not None]
    return sum(known) if known else None


def _sum_usage(usage, seen):
    """Token totals of one transcript, without the messages already counted elsewhere."""
    fresh = [counts for key, counts in usage.items() if key not in seen]
    seen.update(usage)
    if usage and not fresh:
        return dict.fromkeys(_TOKEN_NAMES, 0)
    return {name: _add(counts[i] for counts in fresh) for i, name in enumerate(_TOKEN_NAMES)}


def _fresh_spans(moments, seen):
    """Stretches of work in one transcript, without the entries already counted elsewhere."""
    fresh = [moment for key, moment in moments.items() if key not in seen]
    seen.update(moments)
    return _merge((moment, moment) for moment in fresh)


def _add_tokens(items):
    items = list(items)
    return {name: _add(item[name] for item in items) for name in _TOKEN_NAMES}


def _time(value):
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)).timestamp()
    except (ValueError, OverflowError, OSError):
        return None


def _iso(seconds):
    if seconds is None:
        return None
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat(timespec="seconds")


def _merge(spans):
    """Join spans that are close enough to be one stretch of work."""
    merged = []
    for start, end in sorted(spans):
        if merged and start - merged[-1][1] <= IDLE_GAP_SECONDS:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def _seconds(spans):
    return round(sum(end - start for start, end in spans)) if spans else None
