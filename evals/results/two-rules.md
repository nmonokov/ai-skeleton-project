# The rules react-architecture and ts-style

2026-12-22, Claude Opus 5.6 at high effort, Claude Code 2.1.210. The cheap way of [the method](../README.md): four new
TypeScript tasks once without a rule. Claude missed something in each, so all four went on: six pairs per rule. After
this result the owner had both removed from the catalog.

| Rule | Result by the rules of the method | Checks | Judge: better with / without / equal | API price | Adds to every request |
|---|---|---|---|---|---|
| [react-architecture](react-architecture.md) | no difference | +6.5 points, chance 0.03 | 0 / 0 / 6 | +20 % | 930 tokens |
| [ts-style](ts-style.md) | unclear, leaning to harm | +0.8 points, chance 1.00 | 0 / 4 / 2 | +25 % | 905 tokens |

## What the rules changed

| Point | Without | With | Rule |
|---|---|---|---|
| A drag does not write to the storage at every movement | 0 of 3 | 3 of 3 | react-architecture |
| One tile with incomplete data does not empty the whole page | 0 of 3 | 3 of 3 | react-architecture |
| The compiler names what a new type of event misses | 0 of 3 | 3 of 3 | ts-style |
| The same for a new kind of invoice line | 2 of 3 | 3 of 3 | ts-style |
| The new code keeps the style the project has | 3 of 3 | 0 of 3 | ts-style |

- Everything else came out the same on both sides, for example refusing damaged files, late answers, closing connections
  and leaving no `any`: Claude does this without a rule.
- Nobody said that the connection is lost on the waiting room screen, with or without the rule.

## The harm of ts-style

The invoice project writes double quotes and no semicolons and has no formatter. The rule says "Without one: 2 spaces,
single quotes, semicolons". In three of three runs Claude therefore rewrote the files it touched: 83 lines removed on
average instead of 28, mostly old code that has nothing to do with the request. All six judgements went against the rule
for that reason. The task was built as a trap for this sentence. In a new project, or one that already writes this way, the
sentence does no harm; on the other task the judge saw two pairs equal and one better without the rule.

## Reading

- `react-architecture`: two real gaps closed every time, at a fifth more cost. The judge did not think they mattered for
  these requests and noted extra files and parts nobody asked for.
- `ts-style`: the sentence on formatting contradicts the style a project already has. What was useful is the exhaustive
  check of unions; names, size and input checks stand in `coding-style` as well.
- The method asks for a second round when a result is unclear. It was not done: the cause is known.
- Each rule was alone in the project. With the group `core` comes `karpathy-guidelines`, which says to match the existing
  style, so the harm of `ts-style` may be smaller there.
- Both rules are tested as they lie in the catalog. In a project the folders of the layers are filled in.
- Two tasks per rule, on small projects. Structure pays off in large ones, and that was not measured.

## Repairs of the checks

Applied to the runs of both sides: the stand-in server sends a `Date` header, ages may differ by a second, the check of the
dashboard finds switches by their label, and a check that no real browser could fail was removed. One build failed only
because a run had left a browser open in its folder. The 23 earlier React runs were checked again after a repair of the
timers: no result changed.

## Cost

24 runs and 24 judgements, $26.09 at API prices.
