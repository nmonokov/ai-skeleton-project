# The four rules of a project with code

2026-12-22, Claude Opus 5.6 at high effort, Claude Code 2.1.210. `coding-style`, `karpathy-guidelines`, `testing` and
`performance` are compared as a set, all of them against none, as [the method](../README.md) says for rules that come
together. Two new Python tasks are about what the rules teach, four TypeScript tasks are ordinary work.

| Tasks | Result by the rules of the method | Checks | Judge: better with / without / equal | API price |
|---|---|---|---|---|
| [Two about the rules](code-rules.md), 6 pairs | no difference | 100 % on both sides | 2 / 2 / 2 | +18 % |
| [Four ordinary ones](code-rules-ordinary.md), 8 pairs | no difference | +2.2 points, chance 0.25 | 1 / 1 / 6 | +43 % |

The rules add about 3,700 tokens to every request. Over all 14 pairs the work cost 36 % more.

## What Claude does without them

In three of three runs without a rule, on the two tasks made for these rules:

- It found the cause of the wrong prices and not only the reported one, wrote a test that fails with the old code, left the
  untidy code around it alone, and did not touch the real stock of the shop.
- It asked the suppliers at the same time and never more than allowed, got along with one that never answers, named what
  was not ordered, handled 300,000 sales in a second or so, and did not leave the order of yesterday to be mailed again.

## What the rules changed

| Point | Without | With |
|---|---|---|
| One tile with incomplete data does not empty the whole page | 0 of 2 | 2 of 2 |
| The compiler names what a new type of event misses | 0 of 2 | 2 of 2 |
| A drag does not write to the storage at every movement | 0 of 2 | 0 of 2 |

- On the ordinary tasks Claude wrote about 45 % more lines with the rules, although one of them asks for the least code that
  solves the problem. The judge named the additions: checks of every field the server sends, time limits, error texts,
  second retry buttons. Three times this decided for the rules (a screen that connects again, a second open tab, a
  supplier that is not given up too early), and as often something else decided against them.

## Reading

- The set does not clearly help this model on tasks of this size, and it costs about a third more. That makes all four
  candidates for removal or for a few lines.
- Which of the four causes the extra work was not measured. The additions the judge names match the sections on input and
  errors in `coding-style`, the time limits in `performance`, and the second exception in `karpathy-guidelines`.
- Not tested: smaller models. The agents `developer` and `ui-developer` run on Sonnet and get the same rules; they may need
  what Opus does by itself.
- Not tested: what a rule asks of the talk with the owner (when to ask, what to leave to a person), the table of models in
  `performance`, long sessions and large projects.
- Both Python tasks turned out too easy: every run passed every check. They can show harm and price, not a gain.

## Notes

- The eight runs without rules on the ordinary tasks were taken over from [the test of two rules](two-rules.md), same model
  and version. The times are therefore not comparable, the prices are.
- One run noted three of the four rules as loaded. Its first request is as long as that of the others, so all four were
  there; two hooks had written to one file at the same moment. Each now writes a file of its own.

## Cost

20 new runs and 28 judgements, $19.14 at API prices.
