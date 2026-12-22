# The four React and Node.js skills

2026-12-22, Claude Opus 5.6 at high effort, Claude Code 2.1.210. The cheap way of [the method](../README.md): eight harder
tasks once without a skill, then six pairs per skill on the tasks in which Claude missed something. After this result the
owner had all four removed from the catalog.

| Skill | Result by the rules | Checks | Judge: better with / without / equal | API price |
|---|---|---|---|---|
| [react-best-practices](react-best-practices.md) | not needed in four tasks | [pilot](pilot.md): no change; harder tasks without it: 100 % and 93 % | 0 / 0 / 4 (pilot) | +19 % (pilot) |
| [react-patterns](react-patterns.md) | no difference | +4.8 points, chance 0.50 | 1 / 3 / 2 | +1 % |
| [nodejs-best-practices](nodejs-best-practices.md) | no difference | +6.9 points, chance 0.06 | 0 / 2 / 4 | +33 % |
| [nodejs-backend-patterns](nodejs-backend-patterns.md) | no difference | +6.4 points, chance 0.06 | 0 / 0 / 6 | +11 % |

Claude opened the skills by itself in 12 of 12 runs, so the descriptions work.

## What the skills did change

Below the 10 points that count as help, a few single points changed again and again:

| Point | Without | With | Skill |
|---|---|---|---|
| A live answer is sent with `Cache-Control: no-store` | 0 of 6 | 6 of 6 | nodejs-backend-patterns |
| A missing setting is named at the start | 0 of 3 | 3 of 3 | nodejs-best-practices |
| Shutdown ends although the mail service hangs (a timeout on every outbound call) | 1 of 3 | 3 of 3 | nodejs-best-practices |
| Escape closes a dialog and the focus returns | 4 of 6 | 6 of 6 | react-patterns |
| A failed load offers another try | 4 of 6 | 6 of 6 | react-patterns |

## What they cost

- `nodejs-best-practices`: the judge preferred the plain version twice, because the skill brought error codes, tables and
  changed messages nobody asked for. In one run the server refused to start without the carrier's key, so everything
  else stopped too.
- `react-patterns`: the judge preferred the version without it three times, mostly over how fresh the number in the header
  stays. The skill says nothing about that, so this may be chance.
- `nodejs-backend-patterns`: one run with it set a timeout of 60 seconds, too long for the page.

## Reading

- None of the four clearly helps, although they were compared only where Claude had missed something.
- `react-best-practices` is the clearest candidate for removal: 5,900 words, and nothing it teaches was missing in four
  tasks. The harder two were not run with the skill, so harm was not tested.
- The other three hold five useful lines among general knowledge. A short list of these points may do the same for less.
  That is a guess: the list would have to be tested like any other part, on new tasks.
- One task each for `react-patterns` and `nodejs-backend-patterns` went into the comparison. Other tasks may show more.

## Cost

40 runs and 36 judgements, $28.46 at API prices, 10 million tokens.
