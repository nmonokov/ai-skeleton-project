"""Finds keys, tokens and passwords in what is about to be committed or pushed. Reports the place, never the value."""

import os
import re
from dataclasses import dataclass

import gitrepo
import patterns

ENV_FILE = "env-file"
# .env, .env.local and prod.env, but not .env.example or example.env.
ENV_NAME = re.compile(r"(?:.*/)?(?:\.env(?:\.(?!(?:example|sample|template|dist)$)[^/]+)?"
                      r"|(?![^/]*(?:example|sample|template|dist))[^/]+\.env)")
KINDS = {
    "private-key": r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----",
    "github": r"\bgh[pousr]_[A-Za-z0-9]{36,}|\bgithub_pat_[A-Za-z0-9_]{50,}",
    "aws": r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b|(?i:aws_secret_access_key)[\"']?\s*[=:]\s*[\"']?[A-Za-z0-9/+]{40}(?![\w/+])",
    "google": r"\bAIza[0-9A-Za-z_-]{35}|\bGOCSPX-[0-9A-Za-z_-]{28}",
    "slack": r"\bxox[abeoprs]-[0-9A-Za-z-]{10,}|\bxapp-\d-[0-9A-Za-z-]{10,}"
             r"|hooks\.slack\.com/services/T[0-9A-Z]+/B[0-9A-Z]+/[0-9A-Za-z]{20,}",
    "anthropic": r"\bsk-ant-[0-9A-Za-z_-]{20,}",
    "gitlab": r"\bgl(?:pat|dt|rt|cbt|ptt|ft|soat|agent)-[0-9A-Za-z_-]{20,}",
    "stripe": r"\b[sr]k_(?:live|test)_[0-9A-Za-z]{16,}|\bwhsec_[0-9A-Za-z+/]{24,}",
    "telegram": r"(?<!\d)\d{8,10}:AA[0-9A-Za-z_-]{33}(?![0-9A-Za-z_-])",
    "npm": r"\bnpm_[0-9A-Za-z]{36}\b",
    "jwt": r"\beyJ[0-9A-Za-z_-]{10,}\.eyJ[0-9A-Za-z_-]{10,}\.[0-9A-Za-z_-]{20,}",
    "openai": r"\bsk-(?:proj|svcacct|admin)-[0-9A-Za-z_-]{20,}|\bsk-[0-9A-Za-z]{40,}",
}
COMPILED = {kind: re.compile(pattern) for kind, pattern in KINDS.items()}
NAMES = {"private-key": "a private key", "github": "a GitHub token", "aws": "an AWS key", "google": "a Google key",
         "slack": "a Slack token", "anthropic": "an Anthropic key", "openai": "an OpenAI key",
         "gitlab": "a GitLab token", "stripe": "a Stripe key", "telegram": "a Telegram bot token", "npm": "an npm token",
         "jwt": "a signed token (JWT)", ENV_FILE: "a file of environment variables", "password": "a password or token"}

# A password has no form of its own, so the name before it gives it away: DB_PASSWORD = "...", clientSecret: '...'.
# Only a name that ends with such a word counts: passwordLabel and password_file hold something else.
SECRET_NAME = (r"[\w.-]*(?:password|passwd|passphrase|pwd|(?<![a-z])pass|secret|api[_-]?key|access[_-]?key|private[_-]?key"
               r"|token|jwt)\d*")
ASSIGNED = re.compile(rf"""(?<![\w.-])["']?(?P<name>{SECRET_NAME})["']?\s*(?::\s*[\w\[\]| ]+?\s*=|:=|=>|=|:)\s*
                      (?:[rbuf]?(?P<quote>["'`])(?P<quoted>.*?)(?P=quote)|(?P<bare>[^\s"'`,;]+)\s*(?:[#;].*)?$)""",
                      re.IGNORECASE | re.VERBOSE)
IN_ADDRESS = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s/:@\"'`]+:(?P<quoted>[^\s/@\"'`]+)@", re.IGNORECASE)
OF_CURL = re.compile(r"\bcurl\b.*?\s(?:-[a-zA-Z]*u|--user)(?:\s*|=)[\"']?[^\s:\"'`]+:(?P<quoted>[^\s\"'`]+)")
# NAME=value in the middle of a command needs no quotes: export, docker run -e, ENV of a Dockerfile, mysql --password=.
IN_COMMAND = re.compile(rf"(?:^|[\s;&|(\"'])(?P<name>{SECRET_NAME})=(?P<shell>[^\s\"'`;&|)]+)", re.IGNORECASE)
SETS_VARIABLE = re.compile(r"(?:^|\s)(?:export|set|ENV|ARG|-e|--env|--build-arg)\s+[\"']?$")
IN_DOCKERFILE = re.compile(rf"^\s*ENV\s+(?P<name>{SECRET_NAME})\s+(?P<shell>[^\s\"'`=]+)\s*$", re.IGNORECASE)
DOCKERFILE = re.compile(r"(?:.*/)?(?:[\w.-]+\.)?(?:docker|container)file(?:\.[\w-]+)?", re.IGNORECASE)
SHELL_SCRIPT = re.compile(r".*\.(?:sh|bash|zsh|ksh|bat|cmd)|(?:.*/)?(?:Makefile|Procfile|\.(?:bash|zsh)\w+|\.profile)", re.IGNORECASE)
# "token" also names words of a language, pages of a list and colours, so its value has to look random.
OFTEN_HARMLESS = re.compile(r".*(?<!access)(?<!auth)(?<!api)(?<!bot)(?<!refresh)(?:token|jwt)")
RANDOM = re.compile(r"(?=.*[a-zA-Z]\d)(?=.*\d[a-zA-Z])[\w+/=.:~-]{16,}")
# Without quotes a value is plain text in these files, and a name or a call in program code.
PLAIN_VALUES = re.compile(r".*\.(?:ya?ml|toml|ini|cfg|conf|config|properties|env|service|tfvars|txt|md)|(?:.*/)?\.[a-z]+rc",
                          re.IGNORECASE)
PLACEHOLDER = re.compile(r"""[<\[{(%$*./#].*|.*(?:\$\{|\{\{|%\().*|(.)\1*|(?:your|my|some|the|an?|insert|enter|put)[ _-].*
                         |.*(?:example|placeholder|change[_-]?(?:me|this|it)|replace[_-]?(?:me|this)|redacted|dummy).*
                         |none|null|nil|true|false|yes|no|undefined|str(?:ing)?|text|required|optional|hidden|todo|tbd|not""",
                         re.IGNORECASE | re.VERBOSE)
HINTS = ("pass", "pwd", "secret", "key", "token", "jwt", "curl", "://")  # looked for first, the patterns are slow
SAMPLES = re.compile(r"(?:.*/)?(?:tests?|__tests__|specs?|e2e|fixtures|mocks?|__mocks__)/.*|(?:.*/)?test_[^/]*"
                     r"|.*[._-](?:test|spec)\.[^/]+|.*\.(?:example|sample|template|dist)", re.IGNORECASE)
DIFF = ("--no-color", "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/", "-U0")
HUNK = re.compile(r"(@@+) .*?\+(\d+)(?:,\d+)? @@")
FIX = ('take the value out, and revoke it if it was real. If it is harmless, add to harness.json: "secrets_allowed": '
       '[{"path": "<file or pattern>", "kind": "<kind>", "reason": "<why>"}]')


@dataclass(frozen=True)
class Finding:
    kind: str
    path: str
    line: int
    commit: str = ""

    def __str__(self):
        place = f"{self.path}:{self.line}" if self.line else self.path
        return f"{place}: {NAMES[self.kind]} ({self.kind})" + (f", commit {self.commit[:10]}" if self.commit else "")


def staged(root, config):
    """Findings in the staged changes."""
    text = gitrepo.run(root, "diff", "--cached", *DIFF, index=commit_index(root)).stdout
    return _allowed(_in_diff(text), config)


def commit_index(root):
    """The index git commits from, or None for the usual one. During `git commit -- <paths>` it is a temporary file."""
    index = os.environ.get("GIT_INDEX_FILE")
    return os.path.join(root, index) if index else None


def in_commits(root, config, *revisions):
    """Findings in what these commits add, given as for `git log`."""
    text = gitrepo.run(root, "-c", "log.showRoot=true", "log", "--cc", *DIFF, "--format=commit %H", *revisions,
                       "--").stdout
    return _allowed(_in_diff(text), config)


def in_texts(before, after, config):
    """Findings in documents that differ between two {path: text}."""
    found = [finding for path, text in after.items() if before.get(path) != text
             for number, line in enumerate(text.split("\n"), 1) for finding in _in_line(line, path, number)]
    return _allowed(found, config)


def _allowed(findings, config):
    return [finding for finding in dict.fromkeys(findings)
            if not any(entry["kind"] == finding.kind and patterns.matches(finding.path, entry["path"])
                       for entry in config["secrets_allowed"])]


def _in_line(line, path, number, commit=""):
    kinds = [kind for kind, pattern in COMPILED.items() if pattern.search(line)]
    if not kinds and _holds_password(line, path):
        kinds = ["password"]
    return [Finding(kind, path, number, commit) for kind in kinds]


def _holds_password(line, path):
    """Test files are left out: invented passwords are normal there, while real keys are still found by their form."""
    if len(line) > 2000 or SAMPLES.fullmatch(path):  # a longer line is generated or minified
        return False
    lowered = line.lower()
    if not any(hint in lowered for hint in HINTS):
        return False
    for name, value in _named_values(line, path):
        # In running text a word may follow the colon; a password there has a digit or a sign in it.
        if path.lower().endswith((".md", ".txt")) and value.strip(".*_").isalpha():
            continue
        name = re.sub(r"[\W_\d]", "", name).lower()
        plain = re.sub(r"[\W_\d]", "", value).lower()
        if len(value) < 4 or re.search(r"\s", value) or PLACEHOLDER.fullmatch(value) or plain and name.endswith(plain):
            continue
        if OFTEN_HARMLESS.fullmatch(name) and not RANDOM.fullmatch(value):
            continue
        return True
    return False


def _named_values(line, path):
    """(name, value) of everything in the line that is written like a secret."""
    plain, script, dockerfile = (pattern.fullmatch(path) for pattern in (PLAIN_VALUES, SHELL_SCRIPT, DOCKERFILE))
    for found in ASSIGNED.finditer(line):
        if found["quoted"] is not None:
            yield found["name"], found["quoted"]
        elif plain:
            yield found["name"], found["bare"]
    for found in IN_COMMAND.finditer(line):
        if script or dockerfile or SETS_VARIABLE.search(line[:found.start("name")]):
            yield found["name"], found["shell"]
    for pattern in (IN_ADDRESS, OF_CURL):
        for found in pattern.finditer(line):
            yield "", found["quoted"]
    if dockerfile:
        for found in IN_DOCKERFILE.finditer(line):
            yield found["name"], found["shell"]


def _in_diff(text):
    """Findings in the added lines of a diff, or of a log with diffs."""
    found = []
    commit = path = ""
    number = columns = 0  # columns of signs before each line of a hunk: one per parent of the commit
    for line in text.split("\n"):
        if columns and line.startswith(("+", "-", " ")):
            signs = line[:columns]
            if signs == "+" * columns:
                found += _in_line(line[columns:], path, number, commit)
            number += "-" not in signs
            continue
        hunk = HUNK.match(line)
        if hunk:
            columns, number = len(hunk.group(1)) - 1, int(hunk.group(2))
            continue
        if line.startswith("\\"):
            continue
        columns = 0
        if line.startswith("commit "):
            commit = line[len("commit "):]
        elif line.startswith("diff --"):  # diff --git a/x b/x, diff --cc x
            path = line.rsplit(" b/", 1)[-1] if line.startswith("diff --git") else line.split(" ", 2)[2]
            path = path.strip('"')
            if ENV_NAME.fullmatch(path):
                found.append(Finding(ENV_FILE, path, 0, commit))
        elif line.startswith("deleted file mode"):
            found = [finding for finding in found if finding != Finding(ENV_FILE, path, 0, commit)]
        elif line.startswith("+++ b/"):
            path = line[len("+++ b/"):].rstrip("\t")
    return found
