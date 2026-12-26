"""The guard for shell commands and the search for secrets. Every refusal has a harmless twin that passes."""

import json
import shutil
import subprocess
import unittest

from test_core_support import HARNESS, ProjectTest, git  # first: it puts the harness on the path

import commandguard
import gitrepo
import secretscan
import validate

# Built from pieces, so that no file of this repository holds something that looks like a key.
SAMPLES = {
    "private-key": "-----BEGIN RSA " + "PRIVATE KEY-----",
    "github": "ghp" + "_" + "a1B2" * 9,
    "aws": "AKIA" + "ABCDEFGH12345678",
    "google": "AIza" + "Sy0" * 11 + "ab",
    "slack": "xoxb" + "-123456789012-abcdef",
    "anthropic": "sk-ant" + "-api03-" + "x9" * 12,
    "openai": "sk-proj" + "-" + "x9" * 12,
    "gitlab": "glpat" + "-" + "x9" * 10,
    "stripe": "sk_live" + "_" + "x9" * 12,
    "telegram": "8123456789" + ":AA" + "x9_" * 11,
    "npm": "npm" + "_" + "a1B2" * 9,
    "jwt": "eyJ" + "hbGciOiJ9" * 2 + "." + "eyJ" + "zdWIiOiI5" * 2 + "." + "x9" * 12,
}


class CommandLines(unittest.TestCase):
    def test_words(self):
        for shell, line, expected in (
            ("bash", "a 'b c' \"d;e\" f\\ g && h|i;j & k", [["a", "b c", "d;e", "f g"], ["h"], ["i"], ["j"], ["k"]]),
            ("bash", "a 2>&1 >out.txt b &>x # c\nd", [["a", "b"], ["d"]]),
            ("bash", "git commit -F - <<'EOF'\ngit push --force\nEOF\nls", [["git", "commit", "-F", "-"], ["ls"]]),
            ("bash", "(cd x && ls) || { rm y; }", [["cd", "x"], ["ls"], ["rm", "y"]]),
            ("bash", "echo $(a; b) x", [["echo", "$(a; b)", "x"]]),
            ("powershell", "git commit -m @'\nit's; git push -f\n'@; ls C:\\x\\y", [
                ["git", "commit", "-m", "\nit's; git push -f"], ["ls", "C:\\x\\y"]]),
            ("powershell", 'a "b `"c`" d"', [["a", 'b `"c`" d']]),
        ):
            self.assertEqual(commandguard.split_commands(line, shell), expected, line)

    def test_unsure(self):
        for line in ("echo 'open", 'echo "open', "cat <<EOF\nnever closed", "diff <(a) <(b)"):
            with self.assertRaises(commandguard.Unsure):
                commandguard.split_commands(line, "bash")


class Guard(ProjectTest):
    def reason(self, command, folder=None, tool="Bash"):
        answer = self.hook("PreToolUse", folder or self.root, tool_name=tool, tool_input={"command": command})
        return answer and answer["hookSpecificOutput"]["permissionDecisionReason"]

    def check(self, refused, allowed, folder=None, tool="Bash"):
        for command, message in refused.items():
            self.assertIn(message, self.reason(command, folder, tool) or "", command)
        for command in allowed:
            self.assertIsNone(self.reason(command, folder, tool), command)

    def test_push(self):
        tree = self.worktree("work")
        lease = "git push --force-with-lease origin work"
        self.check({
            "git push --force": "needs the owner's yes. After it, for a branch of your own: " + lease,
            "git push --force up feat": "git push --force-with-lease up feat",
            "git push -fu origin work": lease,
            "cd src; git push origin +work": lease,
            "git push --force origin main": "never pushed by force",
            "git push --force-with-lease origin HEAD:main": "never pushed by force",
            "git push origin --delete main": "never deleted",
            "git push origin :refs/heads/main": "never deleted",
            "git push --no-verify": "--no-verify skips",
            f"cd {self.root.as_posix()} && git push --force-with-lease": "never pushed by force",
            f"git -C '{self.root.as_posix()}' branch -D main": "never deleted",
        }, [
            "git push", "git push -u origin work", lease, "git push --force-with-lease", "git push origin main",
            "git push --force --dry-run", "git push origin --delete old", "git push origin :old", "git branch -d old",
            'git commit -m "never git push --force; git add -A"', "echo git push --force", "grep -r 'git push -f' .",
            "git commit -m \"$(cat <<'EOF'\nSay \"no\" to git push --force && git add -A\nEOF\n)\"",
            "git push --force 'open", "cd $SOMEWHERE && git push -f",
        ], tree)

    def test_commit_and_add(self):
        tree = self.worktree("work")
        self.check({
            "git add -A": "Name the paths",
            "git add . && git commit -m x": "Name the paths",
            "git add -u": "Name the paths",
            "git -c a.b=c commit -am 'x'": "Name the paths",
            "git commit --all -m x": "Name the paths",
            "git commit -nm x": "--no-verify skips",
            "GIT_EDITOR=true git commit --no-verify": "--no-verify skips",
        }, [
            "git add src/auth.py", "git add -A src/auth.py", "git add -An", "git add -- src", "git commit -m '-a' -- src",
            "git commit -m-a", "git commit -m --no-verify", "git commit --message --all", "git commit --amend --no-edit",
        ], tree)
        self.check({'& git add -A; if ($?) { git status }': "Name the paths", "git.exe commit -am x": "Name the paths"},
                   ["git commit -m @'\ngit add -A\n'@", 'git commit -m "a `"git add -A`" b"'], tree, "PowerShell")

    def test_uncommitted_work_in_the_main_checkout(self):
        refused = ["git reset --hard HEAD~3", "git reset --hard", "git clean -fd", "git clean -xdf .", "git clean --force", "git checkout -- .",
                   "git checkout .", "git checkout HEAD -- .", "git checkout -f", "git restore .", "git restore -s HEAD~1 .",
                   "git restore --staged --worktree ."]
        self.check(dict.fromkeys(refused, "uncommitted work of every session"), [
            "git reset", "git reset --soft HEAD~1", "git reset -- src/auth.py", "git clean -nd", "git clean -f src/new.py",
            "git checkout -- src/auth.py", "git checkout -b x", "git checkout side", "git restore src/auth.py", "git restore --staged ."])
        self.check({}, refused, self.worktree("work"))

    def test_code_in_the_main_checkout(self):
        self.write(self.root, "src/auth.py", "auth = 2\n")
        code = ["git add src/auth.py && git commit -m x", "git commit -m x -- src/auth.py"]
        self.check({}, code)
        tree = self.worktree("work")
        self.ok(tree, "task", "claim", self.new_task())
        self.check(dict.fromkeys(code, "straight to main while T-0001"), [
            "git add docs/a.md && git commit -m x", "git commit -m x -- project/discovery/ideas/a.md harness.json", "git commit -m x"])
        git(self.root, "add", "src/auth.py")
        self.check({"git commit -m x": "src/auth.py would go straight"}, ["git commit -m x -- README.md"])
        self.check({}, code, tree)

    def test_files_of_a_running_task_are_refused_to_every_session(self):
        tree = self.worktree("work")
        self.ok(tree, "task", "claim", self.new_task("Guide", "account", "--touches", "docs/**"), session="t1")
        self.write(self.root, "docs/guide.md", "x\n")
        belongs = "docs/guide.md belongs to T-0001 (Guide), which is in progress"
        self.check({"git add docs/guide.md && git commit -m x": belongs, "git commit -m x -- docs/guide.md": belongs},
                   ["git commit -m x -- README.md"])  # an unknown session: it has no entry yet
        told = self.hook("PostToolUse", tree, session="t1", tool_name="Bash", tool_input={"command": "ls"})
        self.assertIn("has worked on docs/guide.md in the main checkout, which your task covers",
                      told["hookSpecificOutput"]["additionalContext"])
        self.assertIn("belongs to the session", self.hook("PostToolUse", self.root, tool_name="Bash", tool_input={})[
            "hookSpecificOutput"]["additionalContext"])

    def test_every_category_but_tasks_commits_freely(self):
        self.ok(self.root, "category", "add", "Night shift")
        self.ok(self.root, "category", "add", "Odds and ends", "--parent", "Night shift")
        tree = self.worktree("work")
        self.ok(tree, "task", "claim", self.new_task("Second factor", "account", "--touches", "src/auth.py",
                                                     "--touches", "sounds"), session="t1")
        self.commit(tree, "src/made-by-script.py", "x = 1\n")
        self.write(self.root, "shapes/ship/hull.bin", "\0\1")
        self.write(self.root, "src/auth.py", "auth = 2\n")
        commit = "git add shapes/ship/hull.bin && git commit -m x"
        self.check({commit: "straight to main while T-0001"}, [])  # a session without a category

        prompt = json.loads(self.ok(self.root, "session", "open", "--category", "Odds and ends"))["prompt"]
        self.hook("UserPromptSubmit", self.root, prompt=prompt)
        self.check({}, [
            commit, "git add shapes && git commit -m x", "git commit -m x -- src/cart.py project/discovery/odds-and-ends/ship.md",
            "cd shapes/ship && git add hull.bin && git commit -m x -- hull.bin"])
        self.check({}, [commit], tool="PowerShell")
        belongs = "belongs to T-0001 (Second factor), which is in progress"
        self.check({
            "git add shapes src && git commit -m x": f"src/auth.py {belongs}",
            "git commit -m x -- sounds/bell.wav": f"sounds/bell.wav {belongs}",
            "git commit -m x -- src/made-by-script.py": f"src/made-by-script.py {belongs}",
        }, [])
        for folder, session, text in ((self.root, "s1", "belongs to the session"),
                                      (tree, "t1", "has worked on src/auth.py in the main checkout, which your task covers")):
            told = self.hook("PostToolUse", folder, session=session, tool_name="Bash", tool_input={"command": "ls"})
            self.assertIn(text, told["hookSpecificOutput"]["additionalContext"])
        git(self.root, "add", "shapes/ship/hull.bin")
        git(self.root, "commit", "--quiet", "-m", "Ship", "--", "shapes/ship/hull.bin")
        self.assert_valid(self.root)

    def test_task_and_issue_files(self):
        path = f"project/tasks/planned/{self.new_task()}-second-factor.md"
        self.check({
            f"mv {path} project/tasks/completed/": "only through the harness",
            f"git mv {path} project/tasks/canceled/x.md": "only through the harness",
            f"rm -f ./{path}": "only through the harness",
            "rm -rf project/tasks": "only through the harness",
            "cd project/tasks/planned && rm T-0001*": "only through the harness",
            "rm -rf project": "only through the harness",
            "mv notes.md project/issues/open/I-0009-x.md": "issue close",
        }, [f"cat {path}", "rm src/auth.py", "rm project/tasks/planned/notes/step.md", "rm project/knowledge/cart/total.md",
            "mv src/a.py src/tasks/", f"git add {path}",
            "rm -rf /nowhere/tasks", f"git commit -m 'rm {path}'"])
        self.check({f"Move-Item -Path {path} -Destination project\\tasks\\blocked": "only through the harness",
                    f"Remove-Item {path.replace('/', chr(92))} -Force": "only through the harness"},
                   ["Remove-Item src\\auth.py"], tool="PowerShell")
        self.write(self.root, "project/tasks/planned/T-0001-copy.md", "x")
        self.check({}, ["rm project/tasks/planned/T-0001-copy.md"])


class Secrets(ProjectTest):
    def setUp(self):
        super().setUp()
        self.ok(self.root, "install-git-hook")
        self.write(self.root, "harness/github.py", "")
        self.write(self.root, ".git/info/exclude", "harness/\n")
        # The harness folder of the test project is empty, so its hooks call the one of this repository.
        for name in ("pre-commit", "pre-push"):
            hook = self.root / ".git/hooks" / name
            text = hook.read_text(encoding="utf-8")
            hook.write_text(text.replace("python harness", f'python "{HARNESS.as_posix()}"')
                            .replace("python3 harness", f'python3 "{HARNESS.as_posix()}"'), encoding="utf-8", newline="\n")

    def failure(self, *arguments, folder=None):
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            git(folder or self.root, *arguments)
        return caught.exception.stderr + caught.exception.stdout

    def test_every_kind_and_its_harmless_twin(self):
        for kind, sample in SAMPLES.items():
            for path in ("a", "tests/a.py", "app.env.example"):  # test files, too
                self.assertEqual([item.kind for item in secretscan._in_line(f'key = "{sample}"', path, 1)], [kind], kind)
            self.assertEqual(secretscan._in_line(f'key = "{sample[:12]}"', "a", 1), [], kind)
        for name, expected in ((".env", True), ("app/.env.local", True), (".env.example", False), ("my.env.py", False),
                               ("prod.env", True), ("app/prod.env", True), ("example.env", False), ("app.env.example", False)):
            self.assertEqual(bool(secretscan.ENV_NAME.fullmatch(name)), expected, name)

    def test_passwords_and_their_harmless_twins(self):
        secret, random = "Hunter2" + "-Summer", "k39f" + "jdkf93kd" * 2
        found = {"a.py": [f'password = "{secret}"', 'DB_PASSWORD: str = "qwerty"', f'url = "postgres://shop:{secret}@db/shop"'],
                 "a.js": ["const dbPassword = 'correcthorse';", '"clientSecret": "9fQ2-aa81-zz"'],
                 "c.yml": ["password: hunter2"], "c.ini": ["db_pass=S3cret!"], "n.md": ["- Password: hunter2!"],
                 "a.go": ['password := "letmein99"'], ".npmrc": ["//r/:_password=abc12345"],
                 "b.py": [f'token = "{random}"', f'CRM_TOKEN = "{random}"', f'jwt = "{random}"', 'api_token = "qwerty"'],
                 "deploy.sh": [f"export DB_PASSWORD={secret}", f"DB_PASSWORD={secret} ./run", f"mysql --password={secret} -u root",
                               f"curl -u admin:{secret} https://a.example", f"curl -su 'admin:{secret}' https://a.example"],
                 "Dockerfile": [f"ENV DB_PASSWORD={secret}", f"ENV DB_PASSWORD {secret}", f"ARG A=1 DB_PASSWORD={secret} B=2"],
                 "guide.md": [f"docker run -e DB_PASSWORD={secret} shop"], "Makefile": [f"\tDB_PASSWORD={secret} ./run"],
                 "ci.yml": [f"  - run: export CRM_TOKEN={random} && ./run"]}
        harmless = {"a.py": ['password = os.environ["DB_PASSWORD"]', "password = getpass()", 'password = ""',
                             'password = "password"', 'secret = "changeme"', 'if password == "x1y2z3":',
                             '"forgot_password": "/account/reset"', 'bypass = "yes-really"'],
                    "a.ts": ["password: string;", 'passwordLabel: "Kennwort"', 'placeholder: "Enter your password"'],
                    "c.yml": ["password: ${DB_PASSWORD}", "password: <your password>"],
                    "n.md": ["Hourly pass: `LightsRunner` runs", "Password: required", "The password: it must be long"], "a.sh": ['PASSWORD="$1"'],
                    "b.sh": ["PASSWORD=$1", "PASSWORD=$(cat /run/x)", "PASSWORD=${PASSWORD:-}", "pass=$((pass + 1))",
                             'curl -u "$USER:$PASS" https://a.example', "docker run --user 1000:1000 shop"],
                    "Dockerfile": ["ARG CRM_TOKEN", "ENV PASSWORD_FILE=/run/secrets/a1b2c3"],
                    "guide.md": ["docker run -e DB_PASSWORD=<your password> shop", "docker run -e DB_PASSWORD=$DB_PASSWORD shop"],
                    "b.py": ['token = "identifier"', "token = next(tokens)", "run(password=password)", f"f(token={random})",
                             '"token": "color-background-dark-500"'], "b.ts": ["nextPageToken: string"],
                    "ci.yml": ["token: ${{ secrets.GITHUB_TOKEN }}"], "tests/a.sh": [f"export DB_PASSWORD={secret}"],
                    "tests/a.py": [f'password = "{secret}"'], "app.env.example": [f"PASSWORD={secret}"]}
        for expected, cases in ((["password"], found), ([], harmless)):
            for path, lines in cases.items():
                for line in lines:
                    self.assertEqual([item.kind for item in secretscan._in_line(line, path, 1)], expected, f"{path}: {line}")
        self.write(self.root, "src/key.py", f'password = "{secret}"\n')
        git(self.root, "add", "src/key.py")
        output = self.failure("commit", "-m", "x")
        self.assertIn("src/key.py:1: a password or token (password)", output)
        self.assertNotIn(secret, output)

    def test_commit(self):
        self.write(self.root, "src/key.py", f"one = 1\ntwo = 2\nkey = '{SAMPLES['github']}'\n")
        self.write(self.root, ".env", "A=1\n")
        git(self.root, "add", "src/key.py", ".env")
        for arguments in (("commit", "-m", "x"), ("commit", "-m", "x", "--", "src/key.py")):
            output = self.failure(*arguments)
            self.assertIn("src/key.py:3: a GitHub token (github)", output)
            self.assertNotIn(SAMPLES["github"], output)
        self.assertIn(".env: a file of environment variables", self.failure("commit", "-m", "x"))
        config = (self.root / "harness.json").read_text(encoding="utf-8")
        entry = '{"secrets_allowed": [{"path": "src/key.py", "kind": "github", "reason": "revoked sample"}],'
        self.write(self.root, "harness.json", config.replace("{", entry, 1))
        git(self.root, "commit", "--quiet", "-m", "x", "--", "src/key.py")
        git(self.root, "rm", "--quiet", "--cached", ".env")
        self.write(self.root, "harness.json", config.replace("{", '{"secrets_allowed": [{"path": "src/key.py"}],', 1))
        self.assertIn('needs "path", "kind" and "reason"', self.refused(self.root, "check"))

    def test_a_commit_answers_for_itself_only(self):
        self.new_page(self.root, "cart/total", "totals")
        git(self.root, "add", "project")
        git(self.root, "commit", "--quiet", "-m", "page")
        self.ok(self.root, "kb", "new", "account/mfa", "--title", "Second factor", "--summary", "s", "--owns", "TOTP")
        self.write(self.root, "src/sketch.py", "x = 1\n")
        git(self.root, "add", "src/sketch.py")
        done = subprocess.run(["git", "commit", "-m", "sketch", "--", "src/sketch.py"], cwd=self.root, capture_output=True,
                              encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("note: 4 errors in files that this commit does not contain", done.stderr)
        git(self.root, "add", "project")
        self.assertIn('section "Reuse" is empty', self.failure("commit", "-m", "x"))
        git(self.root, "reset", "--quiet", "--hard")
        # What is staged counts, not what the file says since.
        self.write(self.root, "stray.md", "x\n")
        git(self.root, "add", "stray.md")
        (self.root / "stray.md").unlink()
        self.assertIn("stray Markdown file", self.failure("commit", "-m", "x"))
        git(self.root, "reset", "--quiet", "--hard")
        # An error the commit causes in another file.
        text = (self.root / "project/knowledge/cart/total.md").read_text(encoding="utf-8")
        self.write(self.root, "project/knowledge/cart/total.md", text.replace("owns:", "sources: [src/cart.py]\nowns:"))
        git(self.root, "commit", "--quiet", "-m", "source", "--", "project/knowledge/cart/total.md")
        git(self.root, "rm", "--quiet", "src/cart.py")
        self.assertIn("source src/cart.py matches no file", self.failure("commit", "-m", "x"))
        git(self.root, "reset", "--quiet", "--hard")
        self.write(self.root, "project/MASTER.md", "x\n")
        self.write(self.root, "src/sketch.py", "x = 2\n")
        self.assertIn("project/MASTER.md: does not match", self.failure("commit", "-m", "x", "--", "src/sketch.py"))
        git(self.root, "checkout", "--quiet", "project/MASTER.md")
        path = next((self.root / "project/tasks/planned").glob(f"{self.new_task()}*"))
        self.write(self.root, "project/tasks/planned/T-0001-copy.md", path.read_text(encoding="utf-8"))
        self.assertIn("T-0001 exists twice", self.failure("commit", "-m", "x", "--", "src/sketch.py"))

    def test_a_commit_of_many_files_starts_few_git_calls(self):
        for number in range(30):
            self.write(self.root, f"src/made/{number}.txt", "x\n")
        self.write(self.root, "stray.md", "x\n")
        git(self.root, "add", "src/made", "stray.md")
        git(self.root, "rm", "--quiet", "src/other.py")
        calls, real = [], gitrepo.run

        def counted(*arguments, **options):
            calls.append(arguments)
            return real(*arguments, **options)

        gitrepo.run = counted
        try:
            refused, _, _ = validate.of_commit(self.root)
        finally:
            gitrepo.run = real
        self.assertEqual([problem.path for problem in refused], ["stray.md"])
        self.assertLess(len(calls), 15)

    def test_state_commits_are_searched_too(self):
        error = self.refused(self.root, "issue", "new", "--title", "Leak", "--domain", "cart", "--severity", "minor",
                             "--problem", f"The key {SAMPLES['aws']} is public", "--evidence", "e", "--why-not-now", "w")
        self.assertIn("I-0001-leak.md:", error)
        self.assertNotIn(SAMPLES["aws"], error)
        self.assert_clean(self.root)

    def test_push(self):
        remote = self.base / "remote.git"
        git(self.base, "init", "--quiet", "--bare", "-b", "main", str(remote))
        git(self.root, "remote", "add", "origin", str(remote))
        git(self.root, "push", "--quiet", "origin", "main")
        self.write(self.root, "src/key.py", f"key = '{SAMPLES['slack']}'\n")
        git(self.root, "add", "src/key.py")
        git(self.root, "commit", "--quiet", "--no-verify", "-m", "key")
        git(self.root, "rm", "--quiet", "src/key.py")
        git(self.root, "commit", "--quiet", "-m", "gone")
        output = self.failure("push", "origin", "main")
        self.assertRegex(output, r"src/key\.py:1: a Slack token \(slack\), commit [0-9a-f]{10}")
        self.assertNotIn(SAMPLES["slack"], output)
        self.assertIn("a Slack token", self.run_cli(self.root, "check", "--secrets")[1])
        git(self.root, "reset", "--quiet", "--hard", "HEAD~2")
        self.assertEqual(self.run_cli(self.root, "check", "--secrets")[0], 0)

        self.commit(self.root, "src/a.py", "a = 1\n")
        git(self.root, "push", "--quiet", "origin", "main")
        self.assertIn("never deleted on the remote", self.failure("push", "origin", ":main"))
        git(self.root, "reset", "--quiet", "--hard", "HEAD~1")
        self.commit(self.root, "src/b.py", "b = 1\n")
        self.assertIn("has commits that this push would drop", self.failure("push", "--force", "origin", "main"))
        git(self.root, "push", "--quiet", "--force", "origin", "main:other")
        git(self.root, "push", "--quiet", "origin", ":other")
        self.write(self.root, "stray.md", "x")
        self.assertIn("stray Markdown file", self.failure("push", "origin", "main:third"))

    def test_a_branch_without_the_harness_can_commit(self):
        old = self.worktree("old")
        self.commit(old, "stray.md", "x")
        git(self.root, "push", "--quiet", str(self.base / "old"), "main:refs/heads/new")
        shutil.rmtree(self.root / "harness")
        self.commit(self.root, "stray.md", "x")

    def test_foreign_hooks(self):
        hooks = self.root / ".git/hooks"
        (hooks / "pre-push").write_text("#!/bin/sh\necho mine\n", encoding="utf-8")
        (hooks / "pre-commit").write_text("#!/bin/sh\n# harness pre-commit\nexec python harness check\n", encoding="utf-8")
        self.assertEqual(self.ok_json(self.root, "github", "status")["hooks"], {"pre-commit": "outdated",
                                                                                "pre-push": "foreign"})
        (hooks / "pre-commit").unlink()
        self.assertIn("pre-push belongs to something else; nothing was installed", self.refused(self.root, "install-git-hook"))
        self.assertFalse((hooks / "pre-commit").exists())
        by_hand = '#!/bin/sh\necho mine\npython harness git-hook pre-push "$@" || exit 1\n'
        (hooks / "pre-push").write_text(by_hand, encoding="utf-8", newline="\n")
        self.assertIn("pre-commit", self.ok(self.root, "install-git-hook"))
        self.assertEqual((hooks / "pre-push").read_text(encoding="utf-8"), by_hand)
        git(self.root, "config", "core.hooksPath", str(self.base / "shared"))
        self.assertIn("core.hooksPath points to", self.refused(self.root, "install-git-hook"))


if __name__ == "__main__":
    unittest.main()
