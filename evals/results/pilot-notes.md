# What the pilot showed, and what all parts would cost

2026-12-22, Claude Opus 5.6 at high effort, Claude Code 2.1.210. Numbers: [pilot.md](pilot.md).

## Findings

- The method works. The sides were equal but for the skill, no run without it saw it, and all 8 runs finished.
- `react-best-practices` changed nothing in these two tasks. Every run passed every check, and the judge called all four
  pairs a tie, in both orders. Claude already did all of it without the skill: parallel requests, lookup by key, memoised
  rows, a heavy library loaded late.
- This is not yet a verdict. Four pairs are too few, and both tasks are too easy. Two harder tasks have to follow.
- Claude opened the skill by itself in 2 of 2 runs. In the two runs where it was opened by command, Claude read 7 and 10
  of the rule files and those runs cost the most. On average the side with the skill cost 19 % more at API prices; with
  single runs between $0.39 and $0.89 that may be chance.

## Cost of one run

$0.56 at API prices, 250,000 tokens (most of them read again from the cache, 14,000 written), 4.1 minutes. A judged pair
adds $0.18 and 33,000 tokens.

## Estimate for the other parts

34 parts: 12 skills, 10 rules, 12 agents. The five harness parts wait for their new version and are not included.

| | Cheaper | Thorough |
|---|---|---|
| Step 1 | two tasks per part, one run each without the part; tasks that are too easy are replaced once: 100 runs | - |
| Step 2 | six pairs, only for parts whose tasks leave room to improve, assumed half: 170 runs | six pairs for all 34 parts: 408 runs |
| Also | - | rules on ordinary tasks (33 runs), short runs for the opening of skills (as much as 15 runs), a second round for about ten parts (120 runs) |
| Runs | 270 | 576 |
| API price with the judge | about $170 | about $375 |
| Tokens | about 70 million | about 155 million |
| Hours, four runs at a time | 5 to 6 | 10 to 12 |

- Assumptions: half of the parts go on to step 2, and ten need a second round. All runs are taken to cost as much as the
  React ones; tasks about prose will be cheaper, some agents dearer. Expect the total to be off by up to a half.
- The runs count against the plan; how much of a weekly limit they take was not measured. A run that hits the limit is
  recorded as failed and repeated by the next `run`.
- Not included: writing about 66 more tasks with their checks.
