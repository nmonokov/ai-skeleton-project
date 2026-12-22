"""Path patterns: * stays inside one folder, ** crosses folders, a plain folder covers what is below it."""

import re
from functools import lru_cache


@lru_cache(maxsize=None)
def _compiled(pattern):
    pattern = pattern.replace("\\", "/").strip("/")
    if pattern.startswith("./"):
        pattern = pattern[2:]
    result = ""
    position = 0
    while position < len(pattern):
        if pattern.startswith("**/", position):
            result += "(?:.*/)?"
            position += 3
        elif pattern.startswith("**", position):
            result += ".*"
            position += 2
        elif pattern[position] == "*":
            result += "[^/]*"
            position += 1
        elif pattern[position] == "?":
            result += "[^/]"
            position += 1
        else:
            result += re.escape(pattern[position])
            position += 1
    return re.compile(result + "(?:/.*)?")


def matches(path, pattern):
    return _compiled(pattern).fullmatch(path) is not None


def matches_any(path, patterns):
    return any(matches(path, pattern) for pattern in patterns)


def overlap(first, second, files):
    """Two patterns overlap if one covers the other or an existing file fits both."""
    return (matches(first.strip("/"), second) or matches(second.strip("/"), first)
            or any(matches(path, first) and matches(path, second) for path in files))
