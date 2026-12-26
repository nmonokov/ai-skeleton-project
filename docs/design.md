# AI Skeleton Project: design

This page says how the project works and why it is built this way. How to use it: [README](../README.md). "The owner" is
the person whose project it is, the one who talks with Claude.

The skeleton is a GitHub repository that projects take their way of working from. It holds a catalog of reusable parts
(skills, agents, rules), a script that brings them into a new or existing project, and Project Harness: a script that
owns the state of tasks, issues and documents, with a local web dashboard on top. In commands and folders it is plain
`harness`.

Near the end of its context Claude Code compresses a conversation into a summary (compaction), and details get lost. So
work is split into short sessions and everything important is in files: a session stops before that point, and
compaction never happens. The categories, the size of a task, the one place for each fact and the hand-off all serve
this.

## 1. The problems it solves

Claude Code alone is enough for a small job. In a project that goes on for weeks and takes many sessions, these things
start to hurt:

| With Claude Code alone | With the harness |
|---|---|
| A new session knows nothing of the last one. What was decided stays in an old chat, so you explain it again or Claude guesses | Decisions and facts are in knowledge pages. A session gets a short brief at the start and a list of what to read for its task |
| A long conversation is compressed when the context is full, and details get lost without a word | Sessions are short. Before the context is full, a session writes its state down and a new one goes on |
| You ask Claude to write things down, and it starts another file each time. Two files say different things about one subject | One topic has one page. The script refuses a second one and names the first (section 6) |
| Nobody can say what is done, what is half done and what is planned without searching the chats | Every task is a file in the folder of its status. `MASTER.md` and the dashboard show all of them |
| "Done" is what Claude says. The tests may not have run, and the notes still describe the old state | A task is completed by the script, after its steps, the project's tests and the knowledge pages are checked |
| Rules in CLAUDE.md are a request. In a long session some of them are forgotten | What can be checked is checked by a script, and a hook stops the action before it happens |
| A bug noticed on the way is forgotten, or Claude leaves the work to chase it | It is solved inside the task. If that is impossible, it becomes an issue with a reason, and waits in one place |
| Two sessions in one folder overwrite each other's changes | Each task has its own copy of the project, and sessions that touch the same files are told |

## 2. Three parts

1. **Catalog**: all templates. A project copies the agents, skills and rules it needs and rewrites them for itself.
   `catalog/project/` holds what every project starts with: CLAUDE.md, the settings with the hooks, the git files.
2. **Harness**: the same code in every project. A project configures it and never edits it. It is a project-level
   harness on top of Claude Code, the agent harness that runs the model, its tools and permissions.
3. **Bootstrap**: `ADOPT.md` and `bootstrap.py`. The person opens their own project in Claude Code and points Claude at
   `ADOPT.md`, which says what to ask, how to pick parts by size and theme and what to adapt. The script does the
   copying. A clone of this repository would carry the whole catalog into every project, and a project that exists
   already could not use it.

The harness is Python, standard library only, copied into the project's `harness/` folder. Hooks and a fresh clone then
work without an install. Its files carry checksums; `harness upgrade` replaces them from the skeleton. The skeleton's
`LICENSE` lies among them, because MIT asks for the notice to travel with the code.

### What the bootstrap does

It runs in an empty folder, in a fresh repository and in a project with code.

- **It never overwrites.** An existing file stays, and the script lists what Claude has to merge. Lines are added to
  `.gitignore` and `.gitattributes`. `.claude/settings.json` gets the hooks, a permission to run `python harness`,
  `worktree.bgIsolation: "none"` (section 9) and `idleCompaction: false`, which keeps the desktop app from compacting an
  idle session; the terminal may not know it. What the project has set itself wins.
- **It refuses before it writes**: names the harness needs that something else holds (`harness/`, `project/`), a
  settings file it cannot read, a subfolder of a repository, an extra worktree.
  Git hooks of the project stay and are reported. `--dry-run` shows the outcome first.
- **It commits only the first commit** of a repository, and only its own files. Files that were never in git may hold
  secrets. With earlier commits, the changes stay uncommitted for review.
- **It reads the project**: the main branch comes from the repository, a remote named `origin` switches `push` on, and
  the Markdown files that are there already are allowed, so the first check reports only what has to be adapted.
- **It forces nothing.** Without `--groups` and `--include` only the harness comes: its script, its rule and four
  skills. The groups `core` and `code` are recommendations, and `--exclude` works on every part in them.
- `--add <parts>` brings more parts later and adds their rows to the tables in CLAUDE.md. `--no-harness` copies parts
  alone.

**An adoption ends with the sessions.** The session that installs the harness starts a session for each category, gives
the person one sentence to write there, and stops. It is a bad place to build something: a trial with Claude Code 2.1.210
in the terminal showed that a session which began in a folder without `.claude/` runs none of the hooks created there
later. With a settings file at the start it picked up new hooks while it ran and had missed only `SessionStart`. The
desktop app was not tried. A session started after the installation has them all.

### Where the rules of the harness live

The text a session follows is a rule, `catalog/rules/harness.md`, and four skills: `category-session`,
`discovery-session`, `task-session`, `github`. The rule is loaded always and says where the truth is; a skill is loaded
for its procedure. They form the group `harness`, which every project gets. An existing CLAUDE.md therefore does not
have to change for the harness to work: CLAUDE.md holds what is special to the project and the tables of its agents and
skills.

The harness is made for Claude Code, in the desktop app and in the terminal.

## 3. Two phases

Work on a project is of two kinds: finding out what to build, and building it. They need different rules, so the harness
treats them differently. Both go on side by side for the whole life of a project, and each session does one of them.

**Discovery** is thinking. You talk with Claude, research, sketch, try things out, and nobody asks for steps or checks.
Every category except Tasks works this way, whatever its name.

- *What comes out*: documents in `project/discovery/`, and any other files the topic needs, such as pictures or models.
  When an idea is clear enough, it is cut into tasks. That is not a must: a loose document is a good result, too.
  `task new --from <document>` can turn it into tasks later, and the document then lists them.
- *What is still checked*: a document lies in its folder, has a title and a summary, and does not repeat another one.
  What it says and how is free.
- *Where*: in the main folder of the project. The files are committed there at any time.

**Implementation** is building. It happens only in Tasks, and here every rule of this page applies.

- *What comes out*: finished code, and knowledge pages that describe it.
- *What is checked*: the size of the task, its steps, the project's own tests, the knowledge pages. Section 7 has the list.
- *Where*: in a separate copy of the project with its own branch (a git worktree). Unfinished code never lies in the main
  folder, and two tasks can run at the same time. The result comes into the main folder when the task is completed.

The catalog has agents for both. They are optional.

| For | Agents |
|---|---|
| Discovery | product-manager, architect, game-designer, ux-designer |
| Implementation | developer, reviewer, perf-reviewer, ui-developer |
| Both | scout, code-base-master, designer, modeler |

## 4. Project layout

```
CLAUDE.md               about the project
.claude/                skills, agents, rules, Claude Code hooks
harness.json            domains, categories, check commands, limits, where .md files may live
harness/                the harness code, read-only for the project
project/                every document of the harness
  MASTER.md             the overview: in progress, planned, blocked, recently done
  discovery/<category>/ loose documents of every category but Tasks
  tasks/                planned/  in-progress/  blocked/  completed/  canceled/
  issues/               open/  closed/
  knowledge/
    CONTENTS.md         generated: domains and their pages
    account/            mfa.md  password-rules.md
```

`project/` is one constant, `FOLDER` in `harness/documents.py`, and the code makes every path from it. Links between
pages (`[[account/mfa]]`) and IDs leave it out.

`example/` shows this layout filled in: an invented shop, made by running the harness. A test checks it against the
current harness, because nothing else would.

- The folder is the status of a task or an issue. No header repeats it.
- `MASTER.md` is the overview that people and Claude read first. The script builds it from the folders after every
  change, and `CONTENTS.md` in the same way. Nobody edits them, so they cannot disagree with the files, and a merge
  conflict in them is settled by generating them again.
- Documents refer to tasks and issues by ID (`T-0012`, `I-0003`), never by path. A file can then move between folders
  without breaking references. The dashboard turns IDs into links.

## 5. Document types

Each type has a fixed set of headers and sections. An unknown section, a missing one or an exceeded limit is an error.
Limits live in `harness.json`; these are the defaults.

**Task** (120 lines at most). Header: `id`, `title`, `domain`, `kind` (feature, fix, chore, exploration), `milestone`,
`depends_on`, `fixes`, `touches` (path patterns). The harness adds `branch` and dates; a completed task has `branch`,
`started` and `finished`, a canceled one a `reason`.

| Section | Limit | Present |
|---|---|---|
| Goal | 5 lines | always |
| Context | 10 links to knowledge pages, discovery documents or files, each with the part that matters | always |
| Details | 40 lines: numbers, rules, states and edge cases of this task alone | optional |
| Steps | 7 checkboxes; more means `task split` | always |
| Acceptance | 7 checkable statements | always |
| Progress | 25 lines, overwritten each time | only in progress or blocked |
| Result | 15 lines: what changed, commits, knowledge pages | only completed |

What Context names has to exist, or a task named in `depends_on` creates it first: its `touches` cover the file. If only
another unfinished task would create it, `check` warns and names that task. What several tasks share stays in the
discovery document they were cut from; `Details` holds the rest, so that the session that builds the task has to guess
nothing.

**Issue** (40 lines). Header: `id`, `title`, `domain`, `severity`, `found_in`. Sections: Problem, Evidence,
Why not fixed now; Resolution once closed.

| Severity | Meaning |
|---|---|
| blocking | The app cannot be used, or the work cannot go on |
| severe | An expected flow breaks |
| minor | Visual flaws and small bugs that barely affect use |
| backlog | Nice to have; may be canceled |

**Discovery document** (400 lines). Header: `title`, `summary`, `status` (draft, refined, absorbed), `domain`, `tasks`.
Free sections. Tasks link to it as `[[discovery/<category>/<name>]]`. It is never the truth about the project: what is
built is described in a knowledge page. The rule `harness` says how long a document stays whole and who corrects it. When
its last task is finished, the harness sets `absorbed`, unless the document is still a `draft` that may be cut further.

**Knowledge page** (150 lines). Header: `title`, `summary`, `domain`, `owns`, `sources` (code paths), `tasks`. Sections:
What it is, How it works, Reuse (snippets with their source path), Decisions (current ones only, one line of reason
each). It describes the present. A replaced decision is replaced in the text; git keeps the old one.

## 6. One topic, one page

The knowledge base is what a fresh session trusts, so the script protects it from spreading.

- **Domains are registered** in `harness.json`. A page in an unregistered domain is an error.
- **Every page declares what it `owns`**: the terms it is the authority on. A term owned by two pages is an error. Other
  pages link to the owner with `[[account/mfa]]` instead of explaining the term again.
- **`where "<fact>"` comes before writing.** It ranks existing pages and answers "put it here" or "no page yet". It
  lists the discovery documents on the topic as well, so that no second one is started.
- **`kb new` refuses a near-duplicate** and names the page to extend, also when the title only builds on a term that a
  page of the domain owns ("Password storage" and "password"). `--distinct "<reason>"` is for topics that do differ.
- **Copied text is an error**: `check` compares paragraphs across live documents. The exception is a discovery document
  that was cut into tasks. It stays whole for the later ones, so the pages of the first ones may say the same.
- **Stray documents are an error**: a `.md` file outside the allowed places fails `check`.

## 7. Harness commands

All state changes go through the script. A command checks everything first and only then writes, so a failed or
repeated command leaves the project intact.

The title of each commit says what happened: `T-0012 blocked: the key is missing`, `T-0012 done: <title of the task>`,
`T-0012: <what was done>`. For `task progress` the session gives it with `--title`; without it the ticked step or the first
sentence of the text stands there.

| Command | Does |
|---|---|
| `next` | Says what to continue: this session's task, then an abandoned one, then the first planned one that is not blocked |
| `task new / split / claim / progress / block / unblock / release / cancel / complete` | Moves a task through its life |
| `issue new / close` | Refuses an issue without severity and the reason the current task cannot solve it; shows similar open ones |
| `context T-0012` | Prints the minimum reading list for a task: everything its Context names, then the pages of its domain |
| `where "<fact>"`, `kb new / confirm` | Finds the page that owns a topic and the discovery documents about it, creates a page, or says that one is still true |
| `discovery new` | Creates a document of a category other than Tasks |
| `category add`, `session open / prompt / handoff` | Manages categories and sessions: numbers, titles, briefs, hand-off. `open --start` starts one from the terminal |
| `brief` | What a new session sees first: state, its category, where knowledge lives |
| `sync` | Fetches `main` from `origin`, if there is one, and brings it into the worktree; pushes only if `push` is on |
| `check [--secrets]` | Validates the whole project; the git hooks use it, too (section 8). `--secrets` searches the history too |
| `github status / connect`, `cleanup` | Shows how the copy on GitHub stands, connects one, lists or removes merged branches and worktrees |
| `install-git-hook` | Installs the git hooks, once in each clone |
| `render`, `upgrade` | Builds the overviews again; replaces `harness/` with the version of the skeleton |
| `serve` | Starts the dashboard and opens it in the browser |

### Starting a task

1. `claim` takes a lock shared by all worktrees and checks dependencies and overlaps with tasks in progress.
2. It moves the file to `in-progress/`, records the branch and commits that to `main`. Two sessions cannot claim the
   same task: the second is refused.
3. `context` lists what the task's Context names, with the words beside it, then the knowledge pages of its domain and of
   the domains it links to. Those are read first.
4. Completed tasks and closed issues of the domain are the second tier, opened only when the pages lack the answer. If
   the second tier lacks it too, the session tells the owner and does not invent one. Open issues of the domain are
   listed apart, to know about.

### Completing a task

`task complete` goes through these points in this order and stops at the first that fails:

1. Every step and acceptance statement is ticked, and the result is given.
2. `main` is merged into the branch.
3. Knowledge: the task updates or creates a page, or states why there is nothing to record. A page whose `sources`
   include a changed file is updated or explicitly confirmed.
4. References: every live document that mentions this task or the issues it fixes is updated or confirmed.
5. The documents as they will be, with the task in `completed/`, its Result instead of Progress and the fixed issues in
   `closed/`, meet all rules of sections 5 and 6.
6. The check commands of the project pass.

Point 5 looks at the later tasks as well: a file that this task was to create, and that one of them names in Context, has
to be there now.

Then these documents are written, `MASTER.md` and `CONTENTS.md` are generated, and the branch merges into `main`, which
is pushed if `push` is on. Other sessions are told that `main` moved.

### Why a task has this size

The rule `harness` defines the size of a task, and README explains it for people. The reasons:

- One session carries it to the end, so it has to fit into one context with room to spare. A whole feature does not.
- At its end there is something to try. A tiny step has nothing to show, and each task costs a claim, a review and a merge.
- It needs no conversation, because the thinking was done in discovery and stands in the document and in `Details`. The
  limits on steps and statements keep a task from growing; they say nothing about how much code a step takes.

A second session for a task is the exception, for one that turned out bigger. A session that cannot finish writes
Progress (done, state of the work, next action, open questions) and commits. The next session runs `next` and continues
from there (section 9).

## 8. How the rules are enforced

| Layer | Stops |
|---|---|
| Claude Code hook before each edit | Creating files in `project/tasks/`, `issues/`, `knowledge/`, `discovery/` without the harness; editing generated files, `harness/`, or another session's task |
| Claude Code hook after each edit | Reports a broken structure to the session at once |
| Claude Code hook before each shell command | Moving or deleting a task or an issue; a force push, a skipped check, a commit of everything at once; in the main checkout, throwing away everything uncommitted and committing files a running task covers |
| Git hook before a commit | Errors in the committed files and those the commit causes elsewhere, however they were produced; a secret in the staged changes. Errors in other files are only noted |
| Git hook before a push | Any error in the project; a secret in the outgoing commits; deleting `main` on the server or dropping its commits. It also uploads the files of Git LFS |

Claude Code runs the first three around its own actions. Git runs the next two, so they also catch what is done outside
Claude: a commit from an editor, a script, a person at the keyboard. They are not part of a clone, so `install-git-hook`
runs once in each, and the start of a session says when they are missing. If you want the same check on GitHub as well,
the skill `github` adds a workflow for it.

Claude Code hooks can block a tool call, also inside subagents, and they receive the working folder. In desktop
worktree sessions the hook settings are read from the main checkout, so hooks take the worktree path from `cwd`.

**Skills are checked, too.** `check` looks at every folder in `.claude/skills/`. A skill Claude would not find or could
not follow is an error: a folder without `SKILL.md`, a broken header, no description, a link or a script that does not
exist. Rules of good order are warnings: a description over 1024 characters, a file over 100 lines without a contents
list, links between reference files, a script without install commands, paths of one computer.
`python harness/skillcheck.py <folder>` checks one skill and counts most rules as failures; paths of one computer, a
`SKILL.md` over 500 lines and a file that `SKILL.md` does not link stay warnings.

**What a script cannot check:** whether a sentence is true, whether a summary is good, whether a severity is honest.
There the harness only forces the session to look at the exact place and answer. The review checks content: the agent
`reviewer`, if the project has it, or the session itself against the acceptance statements.

## 9. Categories and sessions

A session gets one task or one topic, keeps its state in files and stops in time. The desktop app shows a session under
the one that started it.

```
Game (main session)
  Discovery                          category session, starts the numbered ones
    Discovery 1 (12.12.2026)
    Discovery 2 (14.12.2026)
  Tasks
    Task 0018 (15.12.2026)           own worktree and branch
    Task 0018-2 (15.12.2026)         continues 0018 after a hand-off
  Assets                             a category may hold categories
    3D Models
      3D Models 1 (16.12.2026)
```

- Discovery, Ideas and Tasks exist from the start, and `category add` adds more. **Every category works like Discovery;
  only Tasks is different.** Give a category any name and put it anywhere. Ideas, texts, pictures or models come out of
  free talk, where steps and acceptance statements would only be in the way.
- A path that a running task covers by `touches` or has changed belongs to that task: a commit of it on `main` is
  refused in every other session, and both are told. The harness knows the category of a session from its registry. In a
  session it cannot place, in the main session and in a category session, no code goes to `main` while a task runs.
- Building features is the job of Tasks. The skill says so; a script cannot tell a tool for making files from the
  product.
- The harness numbers sessions, builds titles and writes the brief. In the desktop app Claude starts the session,
  because only the model can call the app.
- **In the terminal** `session open --start` starts it with `claude --bg`, a background session, which `claude agents`
  lists. The harness makes the worktree of a task itself, because `claude --worktree` starts from the default branch or
  HEAD and could not continue an earlier branch. The new session gets a short line that names `session prompt <key>`,
  and the brief comes from there: a long text with quotes does not survive every shell. `--foreground` prints the line
  for the owner to run. No option that skips permissions is ever passed. If claude does not start, the number and the
  worktree are taken back.
- A background session moves into a worktree before its first edit. The categories other than Tasks work in the main
  checkout, so the settings turn this off (`worktree.bgIsolation: "none"`); task sessions are in their worktree already.
- **Only its category session starts a numbered session**, in every category, also one added later: "take the next task"
  is said in Tasks. The app shows a session under the one that started it and cannot move it afterwards. The main session
  starts category sessions only.
- **The owner may write any request to the main session.** It decides where the request belongs and passes it on with
  `SendMessage`. The app does not let a turn begun by that message start a session, so the category session shows a card,
  and one click of the owner is enough. Only a queue of tasks has to be begun by the owner in Tasks.
- `session open` enforces this in the desktop app, which it knows by the variable `CLAUDE_CODE_HOST_SESSION_ID`. It
  refuses the main session, the session of another category and a numbered one, and names the session the request goes to.
  Often the harness does not know what a session is, because only a hand-off or its first prompt says so. Such a caller
  is refused only if another session leads the category, and learns how to claim that job. In the terminal nothing nests,
  so any session in the main checkout can start it.
- **A session is replaced only after the old one has stopped.** Two that wait for one event both wake up and both claim
  the task.
- **When to stop.** A hook compares the usage of a numbered session with the real window size: a warning at 65 %, the hand-off at 75 %. The
  session writes its state into the task or discovery document, runs `session handoff` and ends its turn. The app then
  wakes the category session, which starts the next number beside the old one. In the terminal nobody wakes the category
  session, so the session that hands off starts the next one itself.
- **When the app refuses a start.** It starts a session in a turn that the owner began or that follows a finished
  session, not in one that another session's message began. The session then shows a suggested task, says that a click is needed and stops. Without this
  rule Claude looks for another way and builds the task with subagents: the work gets done, but the owner finds no
  session to open or talk to.
- **Tasks one after another.** One message in Tasks is enough for a whole queue: each task session that ends wakes Tasks,
  which starts the next. The skill `category-session` says how, what breaks the chain and what the owner then writes. Seen
  in a real project: a start refused after another session's message. Known only from what the app tells Claude about
  itself, not tried: that Tasks is not woken after a failed or stopped session, after one the owner talked to, and after
  many wake-ups in a row.
- A discovery session that has written no document yet passes on a note of at most 1000 characters (`--note`), and the
  next one is opened with `session open --after <key>`.
- The main session and the category sessions are not told to stop. They hold no work of their own, so a compaction costs them
  nothing, and replacing them would break the chain: the app wakes only the session that started a numbered one.
  `session handoff` still reserves a successor for them, for an owner who wants a fresh one.
- A continued task starts from the previous branch, so no work is lost.

## 10. Parallel sessions

- One task, one branch, one worktree. The main checkout only integrates.
- Live data (who is running, last activity, touched files, messages) sits in the shared git folder, not in commits.
- **At claim:** if `touches` or `domain` overlaps with a running task, the session gets a warning with that task's
  name and offers another task.
- **While working:** when a session edits a file that another session has changed, both are warned. A file that a script
  changed counts once it is committed. The harness puts the message in the other session's inbox and a hook delivers it
  with that session's next action. An idle session sees it when it resumes.
- **At the end:** the first to finish merges. The second cannot complete until it has merged the new `main` and passed
  the checks again.
- **No shared branch** for two sessions that need each other's unfinished code: neither could validate its own work while
  the other one changes it.

## 11. Dashboard

A read-only page over the same files. One dashboard serves all projects of the computer, with a tab for each. A project
registers itself at its first Claude Code session or when its dashboard is opened. `~/.harness` holds that list and the
port of the dashboard. The page stores nothing about the work, so it can stop and start at any time.

Inside a project the views follow the work: Overview, Tasks, Sessions, Discovery, Knowledge, then Issues, Agents, Git
and Problems. Sessions are split into tabs by category.

- **Tasks, Discovery, Knowledge and Issues** open a view of their own from the top bar: the list on the left, the chosen
  document beside it. The other names in the bar lead to a place on the dashboard, one long page.
- **On the dashboard** a document opens at the side. A second click on its card, or "Expand", makes it a window over the
  page, which then stands still. A click beside the window puts it back to the side, "Close" closes both.
- What is open stands in the address, so that a reload and the Back button keep it.
- A warning says in words what it means. The main session and those of a category show no context limit, because
  they have none.

| View | Source |
|---|---|
| Progress by milestone and domain; tasks by status; issues by severity | file headers |
| Sessions by category: task, branch, last activity, warnings | shared git folder |
| Tokens, agent runs, time per agent | Claude Code transcripts |
| Git: branches, worktrees, recent commits, uncommitted files | `git` |
| Problems | `check` |

Claude Code does not document the format of its transcripts, so it may change. One module reads them, and the dashboard
shows "no data" where it cannot.

## 12. Leaving discovery

A task enters `project/tasks/planned/` only through the validator: a registered main domain, a goal, up to 7 steps,
acceptance statements and a Context whose links and paths exist. `task new --from <document>` puts the document into
Context by itself. The script cannot see whether a number or a rule is missing. Whoever wrote the task hardly sees it
either, so a fresh subagent reads the important ones and lists where it would have to guess. A session that later claims the task needs nothing from the discovery conversation.

## 13. Catalog

Every part has a manifest entry: what it is for, tags, source, license, and the places a project must adapt. Those
places are marked `ADAPT:` in the text, and `check` fails while a marker is left in a project.

| Group | Parts |
|---|---|
| Harness, every project | rule `harness`; skills `category-session`, `discovery-session`, `task-session`, `github` |
| Core, recommended | skills `stop-slop`, `cold-reader`; rules `karpathy-guidelines`, `docs-style`; agents `scout`, `product-manager`, `architect` |
| Code, recommended for programs | skills `minimal-code`, `mark-for-cleanup`, `manual-check-steps`; rules `performance`, `testing`, `coding-style`; agents `developer`, `reviewer`, `perf-reviewer`, `code-base-master` |
| UI | agents `ux-designer`, `designer`, `ui-developer` |
| Languages | rules `lua-style`, `lua-architecture`, `c-style` |
| Engine | rule `engine-editor` |
| Research | `throttled-fetch`, `wiki-doc`, `spreadsheet-report` |
| Game | agents `game-designer`, `modeler` |

- Only the harness is certain to be there. A part that names another one says what to do without it, and `requires` in
  the catalog is kept for parts that do not work alone. A test checks this.
- A part holds nothing private: no names, paths, hosts or quotes of a real project.
- The repository is MIT. `stop-slop`, `minimal-code` and the oh-my-claudecode rules come from other MIT projects and
  keep their license files.

## 14. GitHub

The harness needs no GitHub. If the project is on GitHub or another server (a git remote), the harness fetches before a
change of state, sends everything committed on `main` there by itself, also plans, issues and discovery documents, and
stops if the two `main` branches have diverged. It uses only the remote named `origin`. The skill `github` holds the
procedures around it: connecting, the check before the first public push, pull requests, releases, conflicts.

- **What others can see needs the owner's yes**: creating a repository, changing its visibility, publishing a release,
  commenting, merging a pull request, rewriting pushed history. A hook cannot tell whether the owner agreed, so what it
  refuses the owner runs in their own terminal.
- **Issues of the project stay in the project.** GitHub Issues are for reports from outside, and an accepted one becomes
  a harness issue. Two trackers with the same content would drift apart.
- **Secrets** are searched for in staged changes, outgoing commits and, before `github connect`, the history of `main`.
  Found are keys and tokens of known services, passwords and other tokens by the name before them, and `.env` files.
  Left out are passwords in test files and in files such as `.env.example`, where invented ones are normal. It is a net,
  not a guarantee. A false alarm is listed under `secrets_allowed` in `harness.json` with its path, kind and reason.
- **Git LFS** keeps large files outside git and uploads them in a pre-push hook. The harness skips that hook for its own
  pushes, so it uploads them itself first, if a `.gitattributes` names LFS. A repository has room for one pre-push hook:
  the one of the harness does the work of the other, and `install-git-hook` puts it in its place.
- **`gh` is optional.** Everything the harness has to do uses plain git.
