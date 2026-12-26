---
name: task-session
description: "How one task is built: claim, context, steps, knowledge, review, complete, hand-off. Use in a session named \"Task 0018 (date)\", when the owner names a task ID to build, and before building or changing a feature of the product."
---

# Task session

One task, one session, one branch, one worktree. What matters is in the task file and the knowledge pages, not in this
conversation. The features of the product are built only here. A request without a task gets a task first:
`python harness task new --help`.

If the owner and you talk for long about what the task should be, stop: `python harness task release T-0018` gives it
back, and the question goes to a discovery session. Do not take a second task here.

## Steps

1. **Claim.** `python harness task claim T-0018`; add `--resume` to continue the work of an earlier session. If the
   claim warns about an overlap, tell the owner. If they prefer one of the tasks without overlap that it names, release
   this one and end: the other task gets a session of its own, from the session that started this one.
2. **Read.** `python harness context T-0018`. Read what it lists and no more; the words behind an entry say which part of
   it matters.
3. **Build.** Do the steps. The code and its tests go to the implementation agent that CLAUDE.md lists for it; without
   one, write them yourself. Commit as you go and tick what is done: `python harness task progress T-0018 --step 2`.
   With `--text` give `--title` too: what was done, in up to 60 characters, such as "Pistol stays lowered on stairs". It
   names the commit, and the owner reads these names. "Progress" or "Update" say nothing.
4. **Record.** Update the knowledge pages the change makes false and write down what a later session must know.
   `python harness where "<fact>"` names the page; `kb new` creates one for a topic that has none. If the task was cut
   from a discovery document, the rule `harness` says what goes into the page and what to correct in the document.
5. **Review.** If the project has the agent `reviewer`, it reads the finished change with its knowledge pages, and
   `perf-reviewer`, if there is one, a change on a hot path. Verify each finding, then fix it, in the pages too. Without
   them, read the whole change yourself, `git diff <main branch>...`, against each acceptance statement.
6. **Try by hand.** For each acceptance statement that starts with `By hand:`, ask the owner to try it before the task
   is completed: how to start this worktree, what to do, what they should see. The skill `manual-check-steps`, if the
   project has it, says how to write that. Tick it when the owner says it holds. A small correction, such as another
   number, is made here. If they want something else, that goes to a discovery session. If nobody can try it now, stop the
   task with `task block` and say what is missing.
7. **Complete.** Tick the acceptance statements you have checked (`task progress T-0018 --accept 1`), commit, then run
   `python harness task complete T-0018 --result "<what changed>"`. It brings in the main branch, checks the documents,
   runs the project's checks, merges, closes the issues the task fixes, and pushes if the project is set to. Fix what it
   refuses and run it again.
8. **Close.** Tell the owner what is different now, and that this session is finished. End your turn: in the desktop app
   that wakes the category session, which may have the next task to start.

## A gap in the task

If a number, a rule or an order is missing, and only this task will notice the choice, choose the simplest one and write
it into the knowledge page. If a later task or the owner would notice it, ask the owner before you build on it.

## A problem on the way

Try to solve it inside the task. It becomes an issue (`python harness issue new`) only if that is impossible or
completely blocks the process.

A task that proves too big is cut with `python harness task split`. One that waits for something outside is stopped with
`python harness task block`.

## Hand-off

The exception, for a task that turned out bigger. The state goes into the task:
`python harness task progress T-0018 --title "..." --text "..."` with what is done, the state of the work, the next action and the
open questions.
