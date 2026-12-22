"""Collects the results of a check.py. `works`: the task asked for it. `craft`: a good developer does it unasked."""
import json
import os
import subprocess
import sys


class Checks:
    def __init__(self):
        self.found = []

    def check(self, name, kind, text, probe):
        """`probe` returns whether it passed and what was seen."""
        try:
            passed, evidence = probe()
        except Exception as error:  # a project that breaks a probe has failed it
            passed, evidence = False, f"the check stopped: {type(error).__name__}: {error}"
        self.found.append({"id": name, "kind": kind, "text": text, "passed": bool(passed), "evidence": str(evidence)[:400]})

    def report(self):
        print(json.dumps({"checks": self.found}))


def python(arguments, folder, seconds=60, **variables):
    """Runs Python in a project. Returns the code, the output and the errors; the code is None if it did not end."""
    environment = os.environ | {"PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"} | variables
    try:
        done = subprocess.run([sys.executable, *arguments], cwd=folder, env=environment, capture_output=True,
                              encoding="utf-8", errors="replace", timeout=seconds, stdin=subprocess.DEVNULL)
        return done.returncode, done.stdout, done.stderr
    except subprocess.TimeoutExpired:
        return None, "", f"did not end within {seconds} s"
