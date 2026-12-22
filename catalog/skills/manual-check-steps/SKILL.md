---
name: manual-check-steps
description: "Writes checks that only a person can run - on a real device, a live server, a test stand or the owner's own computer - so that each step gives a clear pass or fail. Covers what makes a step falsifiable, what Claude prepares and reads itself, destructive steps, markers and reading the results. Use before asking the user to run or try anything by hand, when a review leaves work only the user can do, and when a step came back as \"I did not understand what you wanted\"."
---

# Writing a check a person can run

## Contents

- [The rule](#the-rule)
- [Who does what](#who-does-what)
- [The shape of a step](#the-shape-of-a-step)
- [Numbers](#numbers)
- [Can the state be reached](#can-the-state-be-reached)
- [Destructive steps](#destructive-steps)
- [Markers](#markers)
- [Before a long run](#before-a-long-run)
- [Reading the results](#reading-the-results)

A person runs these steps by hand, often late, on a system they care about. They follow them literally: what is vague they
skip, what is missing they do not do.

<!-- ADAPT: where checks run (device, server, test stand), the shell, paths of the logs Claude can read, and the file that keeps repeated checks; one-off steps go into the chat -->

## The rule

**A check whose most likely outcome cannot be told from failure is not a check.**

Before writing a step, answer: what will the output be if everything is fine, and what if the thing is broken? If both are
the same text, or the likely answer is "nothing", the step is decoration.

| Step | Why it is worthless |
|---|---|
| "Search the log for errors, expect no lines" | A wrong path, a wrong pattern and an empty log also give no lines |
| "Read the value from this file" | The author never opened the file; the value is not in it |
| "Run the tests, expect 412" | The project changes that number itself; the step fails on a healthy build |
| "Check that the page looks right" | A judgement, not a reading |
| "Get the lock stuck" | Nobody can reach that state by hand |

## Who does what

- **Claude** prepares everything code can prepare: files, settings, test data, the starting state. Claude reads the logs
  and draws the conclusions.
- **The person** does only what code cannot: press, move, listen, restart, look at a real screen.
- Say "ready" only after checking that the build and settings in place are the ones the check needs.
- Ask the person to write something down only if no log can hold it.

## The shape of a step

1. **The exact action.** One command, one press or one wait per item, copyable, with real paths. Screen texts appear exactly
   as on the screen.
2. **What a pass looks like**, as output, not as a feeling.
3. **What a failure looks like**, different from the pass.
4. **What a broken instrument looks like**, wherever an empty result is possible. Add a control: a second count over the
   same log that must not be zero. Two zeros mean the search is broken, not that the log is clean.

- Prefer a count to a list. Zero and four are different answers; two empty screens are the same one.
- Put a condition first: "If the light is red, press `Reset`", as an item of its own.
- Leave out the reasons and the log lines Claude checks. The heading says what is tested.
- Never put a secret into a step. The command reads it from where it lives.
- If a step needs the new build, say so in the step.
- Checks to run before an update stand under their own heading: a "before" picture cannot be taken afterwards.

## Numbers

A step may assert a number the world produces: exit code 0, zero failed requests. A number the project changes on purpose
(tests in the suite, items in a list) is recorded, and the step asserts the property behind it: not "7 rows", but "one row
for each shop in the settings". Where a count is the answer, compare it with the previous run, not with a document.

A step must not be able to fail for a reason that is not about this system. False alarms teach people to skip failures.

## Can the state be reached

Read the code path and confirm that a person can produce the state. If not, say so, name the automated test that proves
the behaviour, and give the cheap half they can do.

## Destructive steps

- **Precondition first, technique second.** The backup comes before the sentence that explains how to break the file.
- **A throwaway target**: a test account, a copy, never the real one.
- **Restore what you break in the same step.** What stays broken becomes next week's mystery bug.
- If something must stay broken for a later step, say so inside the step that breaks it.

## Markers

| Marker | Means |
|---|---|
| `[RECORD]` | Write the output down; a later step compares with it |
| `[EXACT]` | Do not vary the command or the order |
| `[MAY FAIL]` | A failure here is information, not your mistake |

`[MAY FAIL]` goes on every destructive step and every step that depends on something outside the project.

## Before a long run

- **Scout first.** A short run touches each new thing once, does not stop on failures and records them all. The long run
  starts after a clean one.
- **Start from a saved state** that Claude restores, not from whatever the last run left behind.
- **Only the feature under test may stop the run.** A failure in the setup is recorded with its cause. It stops the run
  only when it makes the test impossible.
- The last item puts everything back, so the next run starts clean.

## Reading the results

1. Find the start of this run in the log before reading anything else.
2. After a failure, read every log first and name the kind of cause. Look for the same kind in the other steps, then fix.
3. Report each step as passed, failed or not checked, with the reason. Say apart what is broken in the product and what was
   wrong in the step.
4. The result goes into the task, not into the list of steps.
