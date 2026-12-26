---
name: category-session
description: "Starts the sessions of a category and relays their results. Use in the session of any category when the owner asks for a discovery, the next task, a given task or an issue, and when a numbered session ended with a hand-off. Use in the main session when the owner asks for work of a category, on \"create the categories\" or \"add a category\", and when the owner wants the main session or a category session replaced by a fresh one. In the terminal, use it in any session of the main checkout."
---

# Category session

You start numbered sessions and pass on what they report. You never do their work here, so this session stays short.

## Contents

- [Start a numbered session](#start-a-numbered-session)
- [When the app refuses to start a session](#when-the-app-refuses-to-start-a-session)
- [Tasks one after another while the owner is away](#tasks-one-after-another-while-the-owner-is-away)
- [Relay the result](#relay-the-result)
- [When your own context is full](#when-your-own-context-is-full)
- [Create the categories (main session)](#create-the-categories-main-session)

## Start a numbered session

In the desktop app you start the sessions of **your own category** only, because a session stands for good under the one
that started it. If the owner asks for something else here, or asks the main session, start nothing:

1. If it is work to build and no task covers it yet, file one: `python harness task new --help`. If it still needs
   thinking, it is a topic for Discovery.
2. If the category it belongs to has no session yet, start that one first, see the last section.
3. Pass the request to that category session yourself with `SendMessage`: the owner's words, the file that holds the
   details, such as the task or a document, and what done looks like.
4. Tell the owner in one line in which session a card waits for their click. The app does not let a turn begun by your
   message start a session, so the category session can only show a card. Do not ask them to copy a sentence.

The exception is a queue of tasks while the owner is away: it runs on only after their own message in Tasks, so say that.
A question about the project as a whole the main session answers itself.

`session open` refuses a call from the wrong session and names the right one. In the terminal nothing nests: any session
in the main checkout opens all of them.

In your own category:

1. Pick the row that fits:

   | The owner wants | Run |
   |---|---|
   | a session of any category but Tasks | `python harness session open --category <category> --topic "<what it is about>"` |
   | a document continued | `python harness session open --category <category> --document <path>` |
   | the next task | `python harness next`, then the next row with the ID it names |
   | a given task | `python harness session open --category Tasks --task T-0018` |
   | an issue fixed | find the planned task whose `fixes` names it, or file one with `python harness task new --fixes I-0003`; then the row above |
   | nothing: a numbered session ended with a hand-off | the command in its last message |

2. **In the desktop app**, where you have the tool `start_session`: run the command as it stands. It reserves the
   number. Then call `start_session` with the printed `title`, `prompt`, `background`, `use_worktree` and
   `source_branch`, `context: "fresh"`, `initiation: "user_asked"`. If the app refuses,
   go on with the next section.

   **In the terminal**, where you do not have that tool: add `--start`. The harness makes the worktree a task needs and
   starts a background session of Claude Code. The owner sees all of them with `claude agents`, under their titles. A
   question of such a session waits there, too.
3. A line that starts with `warning:` names a running task on the same files or in the same domain. The lines that start
   with `without overlap:` name tasks that are free of it. Tell the owner both.

**To replace a session**, stop the old one first, or ask the owner to, and see that it has stopped. Then open the new one;
`--force` is for a task whose old session is gone. Two sessions that wait for the same thing both wake up, and both take
the task.

If the owner wants to sit in the session themselves, or the start failed, use `--foreground` instead of `--start`: it
prints the line for them to run in a terminal. Never start a session with an option that skips permissions; what a
session may do is the owner's own setting.

## When the app refuses to start a session

The desktop app starts a session in a turn that the owner began, and in one where it wakes you because a session you
started has finished. If a message of another session woke you, it refuses, also when the main session passed on a request
of the owner.
This holds for a category session and for the main session. Do this, and nothing else:

1. Call `start_session` again with the same arguments and `initiation: "own_initiative"`. The owner then sees a card, a
   suggested task. The number stays reserved; do not run `session open` again.
2. Say it in one line: "The app needs your click to start <title>: the card is above."
3. End your turn.

**Never do the work another way**: not with subagents, not in this session, not in a worktree you make yourself. The
owner would come back to find no session they can open, follow or talk to. Work that waits for a click is fine.

## Tasks one after another while the owner is away

In the desktop app one message in Tasks begins the chain: "take the tasks one after another until none is left", or
"T-0018 to T-0021, two at a time". Each task session wakes you when it ends, and you start the next one.

1. Before the first start, tell the owner what stops the chain: the table below, a computer that goes to sleep, and a
   permission question in a task session, which waits there for them.
2. Open each session with `--topic "The owner is away. Where you need them, block the task instead of waiting."` and start
   it. Start as many as the owner named, one if they named none. End your turn.
3. When the app wakes you, look at `project/MASTER.md`, not only at the report. Say in a line what became of the task. Then
   run `python harness next` and start the task it names. With two at a time the app wakes you once both have ended.
4. A blocked task does not end the chain; tasks that wait for it stay planned. When nothing can start any more, sum up:
   done, blocked and why, what the owner has to try by hand.

| What breaks the chain | What the owner does |
|---|---|
| A message of another session, not of the owner, began your turn: the start is refused | clicks the card, or writes "go on with the next task" here |
| A task session failed, was stopped or hit the usage limit of the account: you are not woken | once the limit is over, writes "go on" in the task session; when it has ended, "go on with the next task" here |
| The owner talked to a task session directly: you are not woken when it ends | writes "go on with the next task" here |
| Many wake-ups in a row without a message of the owner: the app stops waking you; it does not say after how many | writes "go on with the next task" here |

The harness cannot see or test any of this. It is how the desktop app described itself to Claude in December 2026, and it
may change. If it behaves otherwise, tell the owner what you saw.

In the terminal nothing wakes you: the owner says "take the next task" each time.

## Relay the result

When a numbered session ends, tell the owner what came out of it in a line or two, with the task ID or the document. A
background session does not report here: read its document, or `python harness session list`.

## When your own context is full

Go on. You hold no work of your own, so nothing is lost when Claude Code compacts this conversation. Afterwards run
`python harness brief` and `python harness session list` before the next step: they say what runs and what waits. Your context
never keeps you from starting a session.

If the owner wants a fresh session with the same job, commit what you changed, run `python harness session handoff` and do what
it prints.

## Create the categories (main session)

1. `python harness category add "<name>" [--parent "<category>"]` for a category that `harness.json` does not list yet.
   The owner chooses the name. Every category except Tasks works in the same way, so there is nothing else to set.
2. In the desktop app, start one session per category with `start_session`: `title` is the name of the category,
   `use_worktree` is false, `prompt` is "You are the category session <name>. Load the skill category-session and wait
   for the owner." The app may put text of its own before it, but the sentence begins a line and keeps its words: by it
   the harness knows the session.
3. A category with a parent is started by the session of its parent, so that it appears under it in the sidebar. Ask that
   session for it with `SendMessage`, and tell the owner that a card waits there for their click.

In the terminal the categories need no sessions of their own: nothing is nested there, and one session in the main
checkout can start all numbered ones.
