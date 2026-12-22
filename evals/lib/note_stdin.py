"""A hook for the runs: adds what Claude Code sends on stdin as one line to the file named in the first argument."""
import json
import sys

with open(sys.argv[1], "a", encoding="utf-8") as notes:
    notes.write(json.dumps(json.load(sys.stdin)) + "\n")
