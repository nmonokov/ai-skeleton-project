---
name: discovery-session
description: "How a numbered session of any category except Tasks works, whatever the category is called: free talk, research, documents through the harness, files of any kind made and committed in the main checkout, ideas cut into tasks. Use in every numbered session that is not named \"Task ...\", when the owner wants to think an idea through, and when a document is ready to become tasks."
---

# Discovery session

The result is in files, not in this conversation: after a hand-off another session goes on from the document.

Every category works like this one; only Tasks is different. You work freely in the main checkout: talk with the owner,
research, compare, sketch, write documents and make whatever files the topic needs. Not every session ends in tasks.

## Work

1. Run `python harness where "<topic>"`. Read the pages and documents it names before you ask the owner something they
   already answer.
2. Use the agents that CLAUDE.md lists for discovery or for both phases. Give each one question or one piece.
3. If `where` named a discovery document on this topic, continue that one. Otherwise create one with
   `python harness discovery new --category "<category>" --title "..." --summary "..."`, then edit its text. Write down
   what was found, which files exist and what is still open. The rule `harness` says how long it lives and when a
   knowledge page takes over. Number rules that several tasks will need, so that a task can name them.
4. Show the owner the files you made before you call them done.
5. Commit each finished piece by path: `git add <path>`, then `git commit -m "<what it is>" -- <path>`. This works at
   any time, also while tasks run.

## What belongs to tasks

- **Files a running task covers.** The commit is refused and names the task; both sessions get a message.
  `python harness brief` lists the paths the tasks have named. Leave them to the task, or agree with the owner.
- **The features of the product.** Building them is the job of Tasks, with acceptance, review and checks. A script that
  makes your files is yours; the code that loads them in the product is a task. The harness does not check this
  difference, so you do.

## Turn an idea into tasks

1. If the project has the agent `architect`, give it the document. It returns open questions and the tasks in order.
   Without it, do the same yourself: settle what is open first; cut along results a person can check, with
   checkable acceptance statements; give each task the size that the rule `harness` describes.
2. Bring the owner the list of tasks and every question that changes the work.
3. File each task in that order, so that `--depends-on` can name an ID that exists:
   `python harness task new --from <document> --title "..." --domain <domain> --kind feature --body -`. The body is the
   text of the sections Goal, Context, Details, Steps and Acceptance; `--help` lists the options for the header.
   - **Context**: each entry starts with what to read, `[[domain/page]]`, `[[discovery/<category>/<name>]]` or a path in
     backticks, and goes on with the part that matters: "rules 2 and 5". The build session reads this list and no more.
     A file or page that an earlier task will make is named by its path; `touches` of that task cover it.
   - **Details**, optional: numbers, rules, states and edge cases of this task alone. What several tasks share stays in
     the document.
4. Let a fresh subagent read a task that other tasks build on, or one with many rules or states. Tell it only: "You will
   build T-0012. Run `python harness context T-0012`, read what it lists, change nothing, and list every place where you
   would have to guess, and every contradiction." It finds what you no longer see. Settle each point in the task or the
   document; what changes the product goes to the owner.
5. Set `status: refined` in the document once everything in it that will be built is cut into tasks. As a `draft` it
   stays open for more.

A task must stand without this conversation: the session that builds it sees the task and what its Context names, nothing
else. If it would have to guess a number or a rule, the task is not ready.

## Hand-off

The state goes into the document: what is settled, what is open, what to do next. If this session has written none and
the talk needs none yet, `python harness session handoff --note "<what is settled, what is open>"` passes on up to 1000
characters to the next session.
