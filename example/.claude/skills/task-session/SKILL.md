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
2. **Read.** `python harness context T-0018`. Read what it lists and no more.
3. **Build.** Do the steps. The code and its tests go to the implementation agent that CLAUDE.md lists for it; without
   one, write them yourself. Commit as you go and tick what is done: `python harness task progress T-0018 --step 2`.
4. **Record.** Update the knowledge pages the change makes false and write down what a later session must know.
   `python harness where "<fact>"` names the page; `kb new` creates one for a topic that has none. If a discovery
   document lists this task under `tasks` and everything in it is now built and described in pages, set its
   `status: absorbed`: `git grep -l T-0018 -- project/discovery`.
5. **Review.** If the project has the agent `reviewer`, it reads the finished change with its knowledge pages, and
   `perf-reviewer`, if there is one, a change on a hot path. Verify each finding, then fix it, in the pages too. Without
   them, read the whole change yourself, `git diff <main branch>...`, against each acceptance statement.
6. **Complete.** Tick the acceptance statements you have checked (`task progress T-0018 --accept 1`), commit, then run
   `python harness task complete T-0018 --result "<what changed>"`. It brings in the main branch, checks the documents,
   runs the project's checks, merges, closes the issues the task fixes, and pushes if the project is set to. Fix what it
   refuses and run it again.
7. **Close.** Tell the owner what is different now, and that this session is finished.

## A problem on the way

Try to solve it inside the task. It becomes an issue (`python harness issue new`) only if that is impossible or
completely blocks the process.

A task that proves too big is cut with `python harness task split`. One that waits for something outside is stopped with
`python harness task block`.

## Hand-off

The exception, for a task that turned out bigger. The state goes into the task:
`python harness task progress T-0018 --text "..."` with what is done, the state of the work, the next action and the
open questions.
