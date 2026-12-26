# Project Harness

`python harness` owns the state of this project: tasks, issues, documents, sessions. `python harness --help` lists the
commands. Where there is no command `python`, as on many Linux and macOS computers, read `python3` for it here and in
the skills. The procedures are in the skills `category-session`, `discovery-session`, `task-session` and `github`.

Near the end of its context Claude Code compresses a conversation into a summary (compaction), and details get lost. So
work is split into short sessions and everything important is in files: a numbered session stops when 75 % of its context is
used, before that happens.

## Where the truth is

| Question | Look in |
|---|---|
| How does a feature work, what was decided | `project/knowledge/CONTENTS.md`, then the page of the domain |
| What is planned, in progress, blocked, done | `project/MASTER.md`, the overview. Read it first |
| What must I read for a task | `python harness context T-0012` |
| Where does a fact belong | `python harness where "<fact>"` |

A chat is not a source. If a chat and a file disagree, the file wins. If the knowledge pages and the second tier
(completed tasks and closed issues of the domain) lack an answer, say so to the owner, the person whose project this is.
Never fill the gap with a guess.

## What the harness owns

- `project/` holds all its documents. Create, move and close tasks, issues, knowledge pages and discovery documents only
  through it. Then edit their text.
- The folder of a task or an issue is its status. After every change the script builds `project/MASTER.md` from the
  folders.
- Never edit `project/MASTER.md`, `project/knowledge/CONTENTS.md` or `harness/`.
- A refusal says what is wrong. Fix the cause; do not work around the check.
- One topic has one page. Run `where` before writing a fact down, and extend the page it names. It lists the discovery
  documents on the topic, too: continue one of those instead of starting a second.
- Try to solve a problem inside the current task. It becomes an issue only if that is impossible or completely blocks
  the process. A task takes an issue with `fixes: [I-0003]` in its header, and completing the task closes it.
  `python harness issue close` closes one that needs no task.
- Documents describe the present. No history, no record of the conversation: git keeps both.
- Commit named paths. A hook refuses `git add -A`, `--no-verify`, a force push and, in the main checkout, throwing away
  everything uncommitted, such as `git reset --hard`. The skill `github` holds the git part.
- Git hooks are not part of a clone. If the session start says that they are missing, run
  `python harness install-git-hook`.

## The size of a task

A task is what one session carries from claim to completion: a slice of the product that a person can try or see working
at the end. Usually that is a few hundred lines of code with their tests, sometimes more. It is no tiny step and no whole
feature; a feature becomes several tasks.

"One prompt" is about readiness: "take the next task" is enough, and the owner has nothing more to explain. The numbers,
rules, states and edge cases stand in the task's `Details` or in the discovery document it names. A task that needs a
long conversation is not ready: that thinking belongs to a discovery session.

| Too big | Too small |
|---|---|
| more than one result to try | nothing to see or try at the end |
| an acceptance statement hides two or three checks | it makes sense only together with the next task |
| a question is still open | |

- At most 7 steps, 7 acceptance statements and 40 lines of `Details`.
- One main domain, the one a person would name for the result. The paths in `touches` may lie in others.
- An acceptance statement that only a person can judge, such as feel, look or a real device, starts with `By hand:`.
- A second session for one task (`Task 0018-2`) is the exception, for one that turned out bigger.

## The life of a discovery document

Several tasks are cut from one document, and each reads its part of it, by section or rule number.

- As long as an unfinished task links to it, nothing is cut out and nothing is renumbered.
- A completed task writes into a knowledge page what was built, with the numbers as they are in the code. From then on the
  page is the truth about that part.
- If the task built something else than the document says, it corrects that place in the document, too: later tasks read
  it.
- When the last task of a `refined` document is completed or canceled, the harness marks it `absorbed`. It is history then.

## Sessions

The owner sorts sessions into categories and has asked Claude to start the numbered ones without a further question.

| Session | Job | Skill |
|---|---|---|
| Main session, named after the project | Overview, questions about the project, new categories. Creates no code | `category-session` to start the categories |
| Category session (Discovery, Ideas, Tasks, ...) | Starts its numbered sessions, relays their results | `category-session` |
| Numbered, any category but Tasks: `Discovery 2 (date)` | Works freely: talks, researches, writes documents, makes files | `discovery-session` |
| Numbered, Tasks: `Task 0018 (date)` | Builds one task | `task-session` |

**Every category works like Discovery. Only Tasks is different.** Whatever a category is called and wherever it is
nested, its sessions work in the main checkout and commit there at any time, also while tasks run. Two things are not
theirs: files that a running task covers by `touches` or has changed (a hook refuses the commit, in every other session
too), and building the features of the product, which is the job of Tasks. The main session and the category sessions
create no code at all; the hook refuses their commits of code on the main branch only while a task runs.

**A numbered session is opened by the session of its category**, in the desktop app: whatever the category is called and
whenever it was added. The app shows a session under the one that started it and cannot move it. So the main session
starts category sessions only, and a nested category is started by its parent. Asked for work that belongs to a category,
it files the task if one is needed, writes the request to that category session itself with `SendMessage`, and tells the
owner where a card waits for their click. A question about the project as a whole it answers itself. A missing category
session is started first. `session open` refuses the rest.

**Never two sessions for one task.** When one session is to replace another, stop the old one first and see that it has
stopped. Only then open the new one.

**A refused start leads to a card.** The desktop app starts a session in a turn that the owner began, or where it reports
that a session you started has finished, but not where another session's message woke you. If it refuses, show the session as a suggested task (`start_session` with
`initiation: "own_initiative"`), say in one line that a click is needed, and end the turn. This holds for the main
session, too. Subagents or work in this session never replace a session of its own.

**When to stop.** The harness reports to a numbered session how full its context is. At the warning, 65 %, finish the current
piece and start nothing new. At the hand-off, 75 %, write the state where the session's skill says, commit, run
`python harness session handoff` and do what it prints. It differs: in the desktop app the category session starts the
next one, so that it appears beside this one; in the terminal this session starts it.

**The main session and the category sessions do not stop.** They hold no work of their own: tasks, documents and the list of
sessions are in files. They are compacted and go on, are told no limit, and start new sessions at any fill level. After a
compaction they run `python harness brief` before the next step.

## Agents and copied parts

Agents report in their reply and never leave report files. The session that called them checks their claims against the
code. Where a text names an agent or a skill that this project does not have, do that step yourself.

The skills, agents and rules in `.claude/` belong to this project: rewrite them to fit it. `python harness check` fails
while an `ADAPT:` marker is left. It checks the skills too, so run it after creating or editing one.

## Language

Chat in the owner's language. Files are written in the language that `harness.json` names under `language`. Write short
and plain, for a reader who has not seen this conversation. If the project has the skills `stop-slop` and `cold-reader`,
prose follows the first and messages to the owner the second.
