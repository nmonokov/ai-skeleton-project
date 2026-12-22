"""How full the context of a session is.

A hook gets the size of the window but not the tokens in use; those come from the last answer in the transcript.
"""

import json
import os

TAIL_BYTES = 2_000_000
REPEAT_STEP = 0.05
WRONG_WINDOW = 0.01  # remembered as reported once the assumed window has proved too small


def used_tokens(transcript_path):
    """Context tokens of the last answer in the main thread, or None."""
    if not transcript_path or not os.path.isfile(transcript_path):
        return None
    size = os.path.getsize(transcript_path)
    for start in {max(0, size - TAIL_BYTES): None, 0: None}:
        with open(transcript_path, "rb") as handle:
            handle.seek(start)
            lines = handle.read().split(b"\n")
        for line in reversed(lines):
            if b'"usage"' in line:
                tokens = _tokens(line)
                if tokens:
                    return tokens
    return None


def _tokens(line):
    try:
        record = json.loads(line)
        if record.get("type") != "assistant" or record.get("isSidechain"):
            return None
        usage = record["message"]["usage"]
        return sum(usage.get(key) or 0
                   for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    except (ValueError, KeyError, TypeError, AttributeError):  # cut off at the start of the tail, or another format
        return None


def measure(transcript_path, window_size, settings):
    """{"tokens", "window", "assumed", "share"} or None when the transcript tells nothing."""
    tokens = used_tokens(transcript_path)
    if tokens is None:
        return None
    window = window_size or settings["window"]
    return {"tokens": tokens, "window": window, "assumed": not window_size, "share": tokens / window}


SAVE_FIRST = ("Hand off now: write the state into the task (python harness task progress) or the discovery document, commit, "
              "run python harness session handoff and do what it prints. Start nothing new.")
NOTHING_TO_SAVE = ("Hand off now: commit what you changed, run python harness session handoff and do what it prints. A new "
                   "session goes on with the same job, and this one has no state to write down. Start nothing new.")


def announcement(measured, reported, settings, leads=False):
    """(message or None, share to remember as reported). Each threshold speaks once, the hand-off every 5 % again.

    `leads` is the main session or a category session: it holds no work of its own.
    """
    share, warn, limit = measured["share"], settings["warn_share"], settings["handoff_share"]
    if share < warn:
        return None, 0  # also after a compaction, so that the warning can come again
    state = f"Context {share:.0%} used ({measured['tokens']:,} of {measured['window']:,} tokens). "
    if measured["assumed"]:
        state += ("The window size is assumed from context.window in harness.json, because Claude Code has not "
                  "reported it yet. ")
        if share > 1:
            text = state + "It is larger than that in fact; correct context.window."
            return (None if reported == WRONG_WINDOW else text), WRONG_WINDOW
    if share >= limit:
        if reported >= limit and share < reported + REPEAT_STEP:
            return None, reported
        return state + (NOTHING_TO_SAVE if leads else SAVE_FIRST), share
    if reported >= warn:
        return None, reported
    return state + f"Finish the current piece and start nothing new; the hand-off comes at {limit:.0%}.", share
