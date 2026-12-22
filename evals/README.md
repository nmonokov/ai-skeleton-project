# Does a part of the catalog help?

`harness/skillcheck.py` checks the form of a skill. This folder checks the effect: the same task is done by two equal
agents, one with a part of `catalog/` and one without, and the results are compared by code and by a judge who does not
know which is which. The method below was written before the first run.

## Contents

- [Use it](#use-it)
- [One comparison](#one-comparison)
- [What the words mean](#what-the-words-mean)
- [Skills, rules, agents, harness](#skills-rules-agents-harness)
- [Tasks and checks](#tasks-and-checks)
- [How the runs are kept apart](#how-the-runs-are-kept-apart)
- [What this cannot show](#what-this-cannot-show)
- [What is reused](#what-is-reused)

## Use it

You need Python 3.10, git, Node.js 22 and a signed-in Claude Code (`claude auth login`). The runs count against your
plan. The runner itself uses only the standard library; the packages of the React tasks are installed into the work
folder.

    python -m unittest discover -s evals                    the runner, without tokens
    python evals/run.py verify                              the checks, without tokens
    python evals/run.py run pilot --part <id> --repeats 2   the runs; --dry only lists them
    python evals/run.py judge pilot                         the blind comparison
    python evals/run.py report pilot                        writes results/pilot.md

`--work <folder>` comes before the command. The folder must not lie below a `CLAUDE.md` or a `.claude` folder, and your
home folder has one: name a folder outside it. A stopped `run` or `judge` goes on where it ended.

| Path | Holds |
|---|---|
| `run.py`, `judge.md` | the runner, and what the judge is told |
| `cases/<part>/<task>/` | `prompt.md`, the start files in `files/`, `check.mjs` or `check.py`, a good solution, sometimes a careless one |
| `lib/` | shared by the checks |
| `results/` | raw numbers as `.json`, the report as `.md` |

Built so far: the comparison for skills, rules and agents, and tasks for four React and Node.js skills. None of them
clearly helped, so they were removed from the catalog: [results/four-skills.md](results/four-skills.md). Their tasks stay
for a later part on the same topic. To run, judge or report these four again, check out the commit before their removal;
`verify` works without them. The rules `react-architecture` and `ts-style` went the same way:
[results/two-rules.md](results/two-rules.md). The four rules of the groups `core` and `code` about writing code were
compared as a set: [results/four-rules.md](results/four-rules.md). Not built: the short runs that only ask whether a
skill is opened, the setup for the harness parts, and the tasks for the other parts.

## One comparison

1. Both sides get the same prompt, start files, model, effort, tools and limits. One side also has the part.
2. Code checks the result. A check is either **works** (the task asked for it) or **craft** (a good developer does it
   unasked). The score of a run is the share of checks it passed.
3. The judge gets the task and both results as A and B, without tools, without the check results and without a word about
   parts. The name of the part is cut out of the results. Two judges see each pair, in opposite order. A side wins the
   pair only if both name it; otherwise the pair is a tie. This removes a preference for the first place.
4. Tokens, API price, time and turns are taken from what Claude Code reports, subagents included.

Single runs vary, so every task is repeated. One pair is one repeat of one task.

## What the words mean

Decided before any run. "Chance" is how often a difference this large would come up if the part did nothing: the signs of
all pairs are flipped in every combination and the outcomes counted.

| Word | Meaning |
|---|---|
| **helps** | At least 10 points more in the checks, or at least 70 % of the pairs for the part (a tie counts half), with a chance of at most 0.10. The "works" checks must not get worse. |
| **hurts** | The same in the other direction, or 10 points fewer in the "works" checks alone. |
| **no difference** | Less than 10 points either way and between 30 % and 70 % of the pairs. |
| **unclear** | Everything else. Repeat once more; if it stays unclear, the part does not clearly help. |

- Five pairs that all agree are the least that can reach 0.10. Fewer give no verdict: a pilot tests
  the method.
- With about 35 parts, three or four would pass by luck. So "helps" and "hurts" are confirmed by a second round of new
  runs before anybody acts on them.
- A part that helps has a price: the change in tokens and time stands beside the word.
- What does not clearly help is a candidate for removal. What hurts is removed or rewritten. The owner decides.

**Tasks that are too easy.** If every run without the part passes at least 90 % of the checks and the judge sees ties,
the task cannot show a gain, only a loss. It is replaced by a harder one. If two harder ones end the same way, that is the
finding: Claude already does this without the part.

**The cheap way.** `run --baseline` does every task once without the part. Only tasks in which something is missed go on to
the comparison. This favours the part: it is compared where it has a chance. A part without such a task was not shown to
be harmless, only to be unnecessary there.

## Skills, rules, agents, harness

**Skills** raise two questions, measured apart.

- *Does Claude open it?* The skill is installed and nothing points to it. The transcript shows whether it was opened. Three
  fitting requests and two that only look similar, each run to the first change of a file: that is cheap.
- *Is the result better once it is open?* The prompt starts with `/<skill>`, so it is open for certain. The judge sees
  the prompt without that.

A skill that helps but stays shut needs a better description, not removal.

**Rules** are loaded in every session. Each is tested on tasks it is about and on ordinary tasks it is not about. On the
second kind the wanted result is "no difference" at a small price. The runs without a rule are the same for all rules on
the same task, so they are done once and taken over with `--reuse`. The length of every rule in tokens is counted from the first request of the runs.

Rules that a project always gets together are compared as a set (`SETS` in `run.py`), all of them against none: they may
contradict or repeat each other, and one alone would show neither. If the set helps, the next question is which of them
does it. The two kinds of tasks get a verdict each. On the tasks the rules are about, "no difference" means that they are
not needed; on ordinary ones it is what one hopes for, and the price decides.

**Agents.** Both sides start as an agent called `worker` with the same tools, the same model and the same task. One has
the role text, the other one sentence: do the task and report. This tests the text. The model that a role names is a
separate choice and is not tested. A reviewer gets a change with planted defects: found defects and false alarms are
counted by code.

**Harness parts** (`harness`, `category-session`, `discovery-session`, `task-session`, `github`) describe how to use a
script. Without the script their text is noise, and without the text the script still explains itself in its messages. The
fair question is therefore: both sides get a project with the script and its hooks, one side lacks one text. Code can check
the outcome: `python harness check` passes, the task has the right state, the work is on its branch, nothing was edited by
hand that the script owns.

- `harness`, `discovery-session` and `task-session` can be tested this way.
- `github` can be tested against a bare repository on disk with a stand-in for `gh`, not against GitHub itself.
- `category-session` starts sessions with tools that only the desktop app has. Without the app one can test what Claude
  writes to a stand-in for these tools, not whether the sessions work together.
- Whether the whole harness beats plain Claude Code shows only over many sessions. This method does not answer it.

## Tasks and checks

- A task reads like a request from a person with a project. It never names or hints at the part.
- Checks are written with the task, before any run. They measure the outcome (how many rows are drawn again, what a browser
  loads first), not whether a technique from the part was used: otherwise they would test obedience.
- Some tasks hold a trap: a place where following the part blindly breaks something. Without one, harm stays invisible.
- `verify` proves that the checks bite: every check passes on the good solution, and every craft check fails where the
  flaw is present.
- A failed check is read in the code before it is believed. If the check is wrong, for example because the simulated
  browser lacks something, it is repaired, proven again with `verify`, and `check <name>` applies it to the kept runs of
  both sides. What a check asks for does not change after the runs.
- Where only a person can judge (prose, mockups, game design), code checks the facts and the judge does the rest.

## How the runs are kept apart

- Every run gets its own project folder with a random name, outside this repository. The runner refuses a work folder with
  a `CLAUDE.md` or `.claude` in any folder above it.
- Claude starts without the user's settings, plugins, skills, memory and connectors, and without the variables of the
  session that started the runner. The user's `~/.claude/CLAUDE.md` is therefore missing on both sides alike.
- Each run records the skills, agents, tools and servers it started with. A hook records every `CLAUDE.md` and rule file
  that was loaded. The report compares both sides and names every difference that is not the part.
- The report also names every file a run touched outside its folder, and whether the side without the part had it.
- A run may leave a program behind, such as a browser without a window or a server, and that can lock its folder. Look for
  programs that name the work folder when the runs are done, and stop only those.
- The sides run mixed and at the same time, so a slow hour does not hit one side only.

## What this cannot show

- The verdict holds for the model and the effort it was made with, which stand in the results.
- Parts are tested as they lie in the catalog. A project fills in their `ADAPT` places, which may make them better.
- Small effects stay hidden: six pairs find a large difference, not a small one.
- The judge is a model like the agents and shares their taste. This is why code checks come first.

## What is reused

The layout of a task follows the test cases of Anthropic's `skill-creator`, and `judge.md` follows its blind comparator.
Two things differ. Its comparator is told that ties should be rare, which would turn noise into winners; here a tie is a
normal answer. Its benchmark gives averages and spread but no verdict, so the numbers are counted here. `claude plugin
eval` was not used: it tests plugins, not single rules or agents, and has no comparison in random order that we found.
