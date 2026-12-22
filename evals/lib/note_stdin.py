"""A hook for the runs: writes what Claude Code sends on stdin into a file of its own, beside the one named in the first
argument. Several hooks run at the same time, and lines added to one file at the same moment get lost."""
import json
import os
import sys

with open(f"{sys.argv[1]}.{os.getpid()}", "a", encoding="utf-8") as notes:
    notes.write(json.dumps(json.load(sys.stdin)) + "\n")
