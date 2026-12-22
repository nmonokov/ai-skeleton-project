"""Document headers: the small part of YAML they need, strings and lists of strings."""

import json
import re

FENCE = "---"
KEY = re.compile(r"([A-Za-z_][\w-]*):(?:\s+(.*))?$")
# A plain scalar must read back the same here and in a real YAML parser.
PLAIN = re.compile(r"[^\W_][^\n\r\t\"'\[\]{},#&*!|>%@`\\]*", re.UNICODE)


class HeaderError(ValueError):
    pass


def split(text):
    """(header text or None, body)."""
    lines = text.split("\n")
    if lines[0].rstrip() != FENCE:
        return None, text
    for number, line in enumerate(lines[1:], 1):
        if line.rstrip() == FENCE:
            return "\n".join(lines[1:number]), "\n".join(lines[number + 1:])
    raise HeaderError("the header has no closing ---")


def parse(text):
    result = {}
    key = None
    for number, line in enumerate(text.split("\n"), 2):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped == "-" or stripped.startswith("- "):
            if key is None or not (result[key] == "" or isinstance(result[key], list)):
                raise HeaderError(f"line {number}: a list item without a list")
            if result[key] == "":
                result[key] = []
            result[key].append(_scalar(stripped[1:].strip(), number))
            continue
        match = KEY.match(line)
        if not match:
            raise HeaderError(f"line {number}: expected `key: value`")
        key, value = match.group(1), (match.group(2) or "").strip()
        if key in result:
            raise HeaderError(f"line {number}: `{key}` is given twice")
        result[key] = _inline_list(value, number) if value.startswith("[") else _scalar(value, number)
    return result


def dump(values):
    lines = []
    for key, value in values.items():
        if isinstance(value, list):
            text = "[" + ", ".join(_quote(item) for item in value) + "]"
        else:
            text = "" if value == "" else _quote(value)
        lines.append(f"{key}: {text}".rstrip())
    return "\n".join(lines)


def _quote(text):
    if PLAIN.fullmatch(text) and ": " not in text and not text.endswith((" ", ":")):
        return text
    return json.dumps(text, ensure_ascii=False)


def _scalar(text, number):
    value, rest = _read_scalar(text, 0, number, stops="")
    if text[rest:].strip() and not text[rest:].strip().startswith("#"):
        raise HeaderError(f"line {number}: text after the closing quote")
    return value


def _inline_list(text, number):
    items = []
    position = 1
    while True:
        while position < len(text) and text[position].isspace():
            position += 1
        if position >= len(text):
            raise HeaderError(f"line {number}: the list has no closing ]")
        if text[position] == "]":
            break
        value, position = _read_scalar(text, position, number, stops=",]")
        items.append(value)
        while position < len(text) and text[position].isspace():
            position += 1
        if position < len(text) and text[position] == ",":
            position += 1
        elif position >= len(text) or text[position] != "]":
            raise HeaderError(f"line {number}: expected , or ] in the list")
    rest = text[position + 1:].strip()
    if rest and not rest.startswith("#"):
        raise HeaderError(f"line {number}: text after the closing ]")
    return items


def _read_scalar(text, position, number, stops):
    """(value, position after it)."""
    if text[position:position + 1] == '"':
        try:
            value, end = json.JSONDecoder().raw_decode(text, position)
        except ValueError:
            raise HeaderError(f"line {number}: broken double-quoted text") from None
        return value, end
    if text[position:position + 1] == "'":
        match = re.compile(r"'((?:[^']|'')*)'").match(text, position)
        if not match:
            raise HeaderError(f"line {number}: broken single-quoted text")
        return match.group(1).replace("''", "'"), match.end()
    end = position
    while end < len(text) and text[end] not in stops and not (text[end] == "#" and end and text[end - 1].isspace()):
        end += 1
    return text[position:end].strip(), end
