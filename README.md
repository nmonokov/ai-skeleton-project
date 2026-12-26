# AI Skeleton Project

A starting point for projects built with [Claude Code](https://code.claude.com), in its desktop app or in the terminal.
It gives your project two things:

- **Project Harness**: a script that keeps the project's tasks, issues and documentation in order, and a dashboard to
  look at them.
- **A catalog** of skills, agents and rules. You take what fits your project and leave the rest.

![Dashboard with progress and the task board](docs/images/dashboard.png)

Most people work with Claude without any structure: open a session, ask, get code, open the next one. That is fine for a
small thing. In a project that lives for weeks everything starts to spread. Decisions stay in old chats, notes about the
same thing lie in several files and disagree, nobody can say what is done and what is planned, and each new session
guesses or reads half the code again. Asking Claude to keep order helps for a while, then a session forgets.

Here the order does not depend on memory or good will. There is one place for plans, one for problems and one for
knowledge, and a script refuses what breaks this.

Project Harness works on top of Claude Code and does not replace it. Claude Code runs the model, its tools and
permissions; the harness adds the workflow, the checks, the project's memory and the hand-off from one session to the
next.

## How to use it

Open **your own project** in Claude Code, an empty folder or one with code in it. Tell Claude to take what it needs from
here:

```text
Read ADOPT.md in https://github.com/nmonokov/ai-skeleton-project and follow it for this project.
The project: <one or two sentences on what it is>.
I need: <themes, such as backend, interface, research, 3D models>.
Show me what you will bring over before you write anything.
```

A web app:

```text
Read ADOPT.md in https://github.com/nmonokov/ai-skeleton-project and follow it for this project.
The project: a booking site for a small climbing gym, React with a Node.js server.
I need: everything for the interface and the server, a designer who shows me mockups first, and tests before each merge.
Show me what you will bring over before you write anything.
```

A game:

```text
Read ADOPT.md in https://github.com/nmonokov/ai-skeleton-project and follow it for this project.
The project: a puzzle game for a handheld console, written in Lua.
I need: a game designer, an agent for models and sprites, Lua rules, and a category for assets with 3D models and music in it.
Write a skill for building and starting the game on the device.
Show me what you will bring over before you write anything.
```

Claude asks what is missing, proposes the parts and waits for your yes. Your files are not overwritten: lines are added
to `.gitignore`, `.gitattributes` and `.claude/settings.json`, and Claude merges the rest with you. You need Python
3.10+ and git; there is nothing else to install.

### What comes over

- `harness/`: the script and the dashboard. The same in every project, never edited there.
- `harness.json`: the settings: name, parts of the product, test command.
- `project/`: one folder for all documents: tasks, issues, knowledge, discoveries.
- The rule `harness`: tells Claude in every session where things are and what the script owns.
- Four skills, the procedures of the daily work: `category-session` starts sessions, `discovery-session` finds out what
  to build, `task-session` builds it, `github` handles pushes, pull requests and releases.
- Two kinds of automatic checks, see the next table.

Everything else in the catalog is your choice. You name the themes of your project, Claude proposes which skills, agents
and rules fit, and you decide. A small project, or one without code, needs few of them or none. The copies belong to
your project: Claude rewrites them to fit it, and writes what the catalog lacks.

| Check | Runs | Does |
|---|---|---|
| Claude Code hooks | in Claude Code, before and after Claude's own actions | refuse edits to managed files and dangerous git commands, show the state of the project at the start, warn when the context fills up |
| Git hooks | in git, before each commit and push, whoever makes it | check the documents and skills and search for passwords, access keys, tokens and `.env` files; they also catch what is done outside Claude |

The dangerous git commands are a force push, skipping the checks, committing everything at once, and throwing away
everything uncommitted in the main folder.

The search knows the keys and tokens of common services and finds other passwords and tokens by the name before them. It
leaves out passwords in test files and in files such as `.env.example`. It is a net, not a guarantee.

Git does not copy its hooks when a project is cloned. In a new clone run `python harness install-git-hook` once; Claude
is told so when they are missing.

## How a project looks

```text
your-project/
  CLAUDE.md               what the project is, for Claude
  .claude/                skills, agents, rules and hooks, in the usual place of Claude Code
  harness.json            settings of the harness
  harness/                the script and the dashboard, nothing of yours
  project/                all documents
    MASTER.md             what is planned, in progress and done, on one page
    discovery/            loose documents: ideas, research, drafts
    tasks/                planned/  in-progress/  blocked/  completed/  canceled/
    issues/               open/  closed/
    knowledge/<domain>/   how things work now
  src/ ...                your code, as you like it
```

A *domain* is a part of the product, such as "account" or "cart". [`example/`](example/README.md) is a small invented
shop in the middle of work, with a file of each kind.

## How the work flows

```mermaid
flowchart LR
  D["Discovery session<br>free documents"] --> A["ideas cut<br>into tasks"]
  A --> P[planned]
  P -- claim --> I["in progress<br>own branch"]
  I -- checks pass --> C[completed]
  I <--> B[blocked]
  C --> K[(knowledge pages)]
  K -- read first --> I
```

**Discovery** finds out what to build. You talk, research, sketch and make whatever files the topic needs. The result is
documents, files, and tasks once an idea is ready.

**Tasks** build it: one task, one session, one branch. At the end the change is reviewed, and the harness merges it if
the project's checks pass and the knowledge pages cover the change.

### A task is what one session finishes

You say "take the next task", Claude builds it, you try the result, and the session is closed. One prompt is enough
because the task has nothing left to explain, not because it is tiny.

- **How big**: a slice you can try or see working, usually a few hundred lines of code with tests. "The character moves
  with a gamepad" is a feature and becomes several tasks: walking on flat ground, jumping, the camera, the gamepad.
- **What is in it**: a goal, what to read, up to seven steps, and statements that can be checked. Numbers, rules and edge
  cases stand in its Details, or in the discovery document when several tasks share them.
- **What only you can judge**, such as how a jump feels, is marked as a check by hand. Claude asks you to try it before
  the task is completed.

If a task needs a long conversation, that thinking belonged to discovery. A second session for the same task is the
exception, for a task that turned out bigger.

### What the script insists on

**One topic, one page.** A *page* is a file in `project/knowledge/` that says how something works now. A *topic* is what
the page explains, and each page names its topics. `project/knowledge/account/passwords.md` owns "password" and "salt".
When a later session wants to write down how passwords are stored and tries to create `account/password-storage.md`, the
script refuses and names the page that exists. Claude extends that one, so you never have two descriptions that
disagree.

**The folder is the status, `MASTER.md` is the overview.** A task in `project/tasks/planned/` is planned, one in
`completed/` is done. The script builds `MASTER.md` from these folders after every change: what is in progress and on
which branch, what is planned, what is blocked, what was done lately. You and Claude read it first. Nobody edits it by
hand, so it cannot say something else than the tasks do. Claude cannot drag a task to `completed/` either; the script
moves it once the steps are ticked and the checks pass.

**An issue needs a reason.** Claude finds a bug while it builds a task. It tries to solve it there, and then no issue is
written. Only if that is impossible or completely blocks the work, the bug becomes an issue, with the reason: "needs a
database, which T-0012 brings".

### What becomes of an issue

1. It waits in `project/issues/open/`, with its severity.
2. A task takes it: the header of the task says `fixes: [I-0003]`.
3. When that task is completed, the script closes the issue by itself and notes which task fixed it.

An issue that needs no task, such as a duplicate, is closed with a sentence on why.

## Sessions

Near the end of its context Claude Code compresses a long conversation into a summary (*compaction*), and details get
lost. The whole structure below exists so that this never happens to work in progress. Work is split into many short sessions, everything
important is in files, and a numbered session stops in time: when 75 % of its context is used, it writes its state down and
a new session goes on from there. The main session and the category sessions hold no work of their own. They may be
compressed and simply go on.

```text
Shop                              main session: overview, questions, new categories
  Discovery                       category session: starts the sessions below it
    Discovery 1 (12.12.2026)
    Discovery 2 (14.12.2026)
  Tasks                           category session
    Task 0018 (15.12.2026)
    Task 0018-2 (15.12.2026)      goes on where the first one stopped
```

Say "start a discovery about ..." in Discovery and "take the next task" in Tasks. The category session starts a new
session for it and stays short itself. In the desktop app only it can: a session stays for good under the one that started
it. You may also write any request to the main session: it passes it on to the right category, and you click the card that
appears there. A new project has the categories Discovery, Ideas and Tasks. Add your own, also
inside each other. They all work like Discovery: freely, in the main folder. Only Tasks has steps, checks and a separate
copy of the project for each task (a git worktree), so that two tasks can run at the same time.

If two sessions touch the same files, both are told: at once for files Claude edits, at the commit for files a script
made. The first to finish merges; the second brings the changes in and passes the checks again.

**While you are away** (desktop app): write "take the tasks one after another until none is left" in Tasks. When a task is
finished, Tasks starts the next one. A task that needs you is set aside with a note on what is missing. The chain stops if
a session fails, reaches the usage limit of your account or waits for a permission, if you write in one of the task
sessions yourself, or if the computer goes to sleep. Then write "go on with the next task" in Tasks. If a card with a
suggested session waits there, click it.

In the desktop app the sessions stand under their category in the sidebar. In the terminal you need no session for a
category: say the same sentences in the session you have. The new ones run in the background, and `claude agents` lists
them.

## Dashboard

`python harness serve` opens one dashboard in the browser for all projects on the computer, with a tab for each. A
project shows its overview, tasks, sessions sorted into tabs by category, discovery, knowledge, issues, agents, git and
problems.

Tasks, Discovery, Knowledge and Issues in the top bar open a list with the chosen document beside it. On the dashboard a
document opens at the side; a second click on the card makes it a large window.

![Sessions by category with context use and an overlap warning](docs/images/sessions.png)

![A task opened in the dashboard](docs/images/task.png)

It only reads: project files, git, and the transcripts of Claude Code for tokens and agent time.

## GitHub

You do not need GitHub: everything works on your computer alone. If your project is on GitHub, everything committed on
the main branch is also sent there by itself: finished tasks, and also plans, issues and discovery documents. It goes to
the address that git calls `origin`, which is the usual name. The skill `github` helps with the rest: putting a project
on GitHub, checking it before you make it public, pull requests, releases. Creating a repository, making it public,
publishing a release and commenting wait for your yes.

## Commands

Claude runs these itself. `python harness --help` lists the rest. Where there is no command `python`, use `python3`.

| Command | Does |
|---|---|
| `python harness next` | says what to continue or start |
| `python harness context T-0012` | lists what to read for a task, and nothing more |
| `python harness where "<fact>"` | names the page a fact belongs to, and discovery documents about it |
| `python harness task new`, `claim`, `progress`, `complete` | moves a task through its life |
| `python harness session open` | prepares the next session; with `--start` it starts it from the terminal |
| `python harness check` | checks the whole project |
| `python harness install-git-hook` | installs the git hooks, once in each new clone |
| `python harness serve` | opens the dashboard |

From a copy of this repository:

| Command | Does |
|---|---|
| `python <skeleton>/bootstrap.py . --add ui,perf-reviewer` | brings more parts into your project |
| `python harness upgrade --from <skeleton>` | replaces `harness/` with the version here |
| `python <skeleton>/bootstrap.py . --no-harness --groups code` | copies parts without the harness |

## Limits

- The script sees whether a page exists, is in its place and was updated. It cannot see whether the text is true. Read
  what matters to you, or have the `reviewer` agent compare it with the code.
- Everything works in the desktop app and in the terminal; only the start of a session differs. In the app Claude opens
  it in the sidebar. In the terminal it starts in the background, or Claude prints a line and you start it yourself. The
  background start is new and not yet proven in daily work.
- How much the skills, agents and rules help is not proven. Take only what you see a use for.
- If a skill, agent or rule improves here later, your project keeps its own copy. Bring the new one over yourself.
- The tests run on Windows, Linux and macOS after each push. No real project has been built with it for weeks yet.

## This repository

`harness/` is the script. `catalog/` holds all templates: agents, skills, rules, and in `catalog/project/` the CLAUDE.md,
settings and git files a project starts with. [`example/`](example/README.md) shows them filled in. `bootstrap.py` is
the installer, `docs/design.md` the design and its reasons. Tests: `python -m unittest discover -s tests`.

[MIT license](LICENSE). Some skills and rules are adapted from other MIT-licensed projects: their license files lie
beside them, and `catalog/catalog.json` names every source.
