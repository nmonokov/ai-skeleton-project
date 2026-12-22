"""Runs all tests and repeats each failure as an annotation, which GitHub shows without signing in."""

import sys
import unittest
from pathlib import Path

SHOWN = 10  # GitHub keeps ten errors for each step
LENGTH = 3500


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    for test, trace in [*result.errors, *result.failures][:SHOWN]:
        text = trace[-LENGTH:].replace("%", "%25").replace("\r", "").replace("\n", "%0A")
        print(f"::error title={test.id()}::{text}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
