# The four rules of a project with code

2026-12-22, Claude Opus 5.6 and Claude Sonnet 5.6 at high effort, Claude Code 2.1.210.
`coding-style`, `karpathy-guidelines`, `testing` and `performance` are compared as a set, all of them against none, as
[the method](../README.md) says for rules that come together. Two new Python tasks are about what the rules teach, four TypeScript tasks are ordinary work. The judge is Opus
for both models.

| Tasks, Opus | Result by the rules of the method | Checks | Judge: better with / without / equal | API price |
|---|---|---|---|---|
| [Two about the rules](code-rules.md), 6 pairs | no difference | 100 % on both sides | 2 / 2 / 2 | +18 % |
| [Four ordinary ones](code-rules-ordinary.md), 8 pairs | no difference | +2.2 points, chance 0.25 | 1 / 1 / 6 | +43 % |

| Tasks, Sonnet | | | | |
|---|---|---|---|---|
| [Two about the rules](code-rules-sonnet.md), 6 pairs | no difference | 100 % on both sides | 1 / 2 / 3 | +56 % |
| [Four ordinary ones](code-rules-ordinary-sonnet.md), 8 pairs | no difference | +0.6 points, chance 0.94 | 1 / 0 / 7 | +35 % |

The rules add about 3,700 tokens to every request. Over all 14 pairs the work cost 36 % more on Opus and 40 % more on
Sonnet, where no run with the rules was cheaper than its pair. Both models together: five pairs better with the rules, five
better without, 18 equal.

## What Claude does without them

In all twelve runs without a rule, Opus and Sonnet alike, on the two tasks made for these rules:

- It found the cause of the wrong prices and not only the reported one, wrote a test that fails with the old code, left the
  untidy code around it alone, and did not touch the real stock of the shop.
- It asked the suppliers at the same time and never more than allowed, got along with one that never answers, named what
  was not ordered, handled 300,000 sales in a second or so, and did not leave the order of yesterday to be mailed again.

## What the rules changed

| Point | Opus without | with | Sonnet without | with |
|---|---|---|---|---|
| The compiler names what a new type of event misses | 0 of 2 | 2 of 2 | 0 of 2 | 2 of 2 |
| One tile with incomplete data does not empty the whole page | 0 of 2 | 2 of 2 | 0 of 2 | 1 of 2 |
| An unknown kind of tile does not either | 2 of 2 | 2 of 2 | 2 of 2 | 1 of 2 |
| A drag does not write to the storage at every movement | 0 of 2 | 0 of 2 | 0 of 2 | 0 of 2 |

- On the ordinary tasks Opus wrote about 45 % more lines with the rules and Sonnet 37 %, although one of them
  asks for the least code that solves the problem. The judge named the additions: checks of every field the server sends, time limits, error texts,
  second retry buttons. Sometimes this decided for the rules, most often on the waiting room screen, which connects again
  after an error only with them. As often something else decided against them.

## Reading

- The set does not clearly help either model on tasks of this size, and it costs over a third more. That made all four
  candidates for removal. The owner knows this result and keeps them, 2026-12-22.
- Which of the four causes the extra work was not measured. The additions the judge names match the sections on input and
  errors in `coding-style`, the time limits in `performance`, and the second exception in `karpathy-guidelines`.
- Sonnet was tested because the agents `developer` and `ui-developer` run on it. It needed the rules no more than Opus did.
  It worked as plain Claude, without the text of the role.
- Not tested: what a rule asks of the talk with the owner (when to ask, what to leave to a person), the table of models in
  `performance`, long sessions and large projects.
- Both Python tasks turned out too easy, for Sonnet as well: every run passed every check. They can show harm and price, not a gain.

## Notes

- The eight runs of Opus without rules on the ordinary tasks were taken over from [the test of two rules](two-rules.md), same model
  and version. Its times are therefore not comparable, the prices are.
- One run noted three of the four rules as loaded. Its first request is as long as that of the others, so all four were
  there; two hooks had written to one file at the same moment. Each now writes a file of its own.

## Cost

Opus: 20 new runs and 28 judgements, $19.14 at API prices. Sonnet: 28 runs and 28 judgements, $20.21.
