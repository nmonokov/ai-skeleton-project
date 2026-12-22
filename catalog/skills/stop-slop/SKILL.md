---
name: stop-slop
description: "Removes AI writing patterns from prose: throat-clearing openers, filler adverbs, binary contrasts, dramatic fragments, false agency, a narrator floating above the scene. Use for every piece of prose, in English or Russian: a document, a code comment, a test title, a screen string, an agent's report, and the reply to the user. Applied while writing, not as a pass afterwards."
---
# Stop Slop

Eliminate predictable AI writing patterns from prose.

By Hardik Pandya (https://hvpandya.com), from https://github.com/hardikpandya/stop-slop, MIT license (the LICENSE file
beside this one). Sections "Core Rules" through "Examples" are the upstream text, word for word. The `## Contents` lists,
`references/russian.md` and the last three sections are additions. The last three sections win where they conflict with
the upstream rules.

## Contents

- [Core Rules](#core-rules)
- [Quick Checks](#quick-checks)
- [Scoring](#scoring)
- [Examples](#examples)
- [Where this project overrides the rules](#where-this-project-overrides-the-rules)
- [Never rewrite](#never-rewrite)
- [Scope in this project](#scope-in-this-project)

## Core Rules

1. **Cut filler phrases.** Remove throat-clearing openers, emphasis crutches, and all adverbs. See [references/phrases.md](references/phrases.md).

2. **Break formulaic structures.** Avoid binary contrasts, negative listings, dramatic fragmentation, rhetorical setups, false agency. See [references/structures.md](references/structures.md).

3. **Use active voice.** Every sentence needs a human subject doing something. No passive constructions. No inanimate objects performing human actions ("the complaint becomes a fix").

4. **Be specific.** No vague declaratives ("The reasons are structural"). Name the specific thing. No lazy extremes ("every," "always," "never") doing vague work.

5. **Put the reader in the room.** No narrator-from-a-distance voice. "You" beats "People." Specifics beat abstractions.

6. **Vary rhythm.** Mix sentence lengths. Two items beat three. End paragraphs differently. No em dashes.

7. **Trust readers.** State facts directly. Skip softening, justification, hand-holding.

8. **Cut quotables.** If it sounds like a pull-quote, rewrite it.

## Quick Checks

Before delivering prose:

- Any adverbs? Kill them.
- Any passive voice? Find the actor, make them the subject.
- Inanimate thing doing a human verb ("the decision emerges")? Name the person.
- Sentence starts with a Wh- word? Restructure it.
- Any "here's what/this/that" throat-clearing? Cut to the point.
- Any "not X, it's Y" contrasts? State Y directly.
- Three consecutive sentences match length? Break one.
- Paragraph ends with punchy one-liner? Vary it.
- Em-dash anywhere? Remove it.
- Vague declarative ("The implications are significant")? Name the specific implication.
- Narrator-from-a-distance ("Nobody designed this")? Put the reader in the scene.
- Meta-joiners ("The rest of this essay...")? Delete. Let the essay move.

## Scoring

Rate 1-10 on each dimension:

| Dimension | Question |
|-----------|----------|
| Directness | Statements or announcements? |
| Rhythm | Varied or metronomic? |
| Trust | Respects reader intelligence? |
| Authenticity | Sounds human? |
| Density | Anything cuttable? |

Below 35/50: revise.

## Examples

See [references/examples.md](references/examples.md) for before/after transformations.

## Where this project overrides the rules

1. **Em dashes.** In English prose, none. In Russian, keep the dash where grammar needs it («Кэш — это копия», a dropped
   copula, an apposition) and cut it where it only makes a dramatic pause.
2. **Extremes that are invariants.** "Never", "only", "every" stay when they state a rule something enforces: "every saved
   file carries a version", "only the store writes to disk". The test: can you name the check, the test or the line of
   code that holds the claim? If you cannot, it is a lazy extreme. Name the specific case or cut the word.
3. **Code is an actor.** A module, a function or a test performs verbs for real: "the parser rejects the header", "the
   check fails the commit". Rewriting that to a person would make it false. False agency stays banned for abstractions:
   "the decision emerges", "the data tells us".
4. **A rule may be passive when it binds every actor.** "Every write is read back" holds whoever writes. Everywhere else,
   name the actor.
5. **A closed set is listed whole.** "Two items beat three" is about rhythm. The four states of a task are facts, and a
   list of them has four items.
6. **Precision beats rhythm.** A number, a file path, a quoted error or a hedge that marks something unverified ("not
   verified in the browser") stays, even when it makes the sentence longer. Deleting a true qualifier turns a sentence
   into a false claim, and a false claim costs more than a long sentence.

## Never rewrite

Code, identifiers, command lines and their output, log lines, screen strings, a person's quoted words, and the literal
forms a tool checks: file headers, section names, markers. Style rules apply to the prose around them.

## Scope in this project

- **Russian prose**: read [references/russian.md](references/russian.md). The upstream phrase lists are English; that file
  maps the same patterns to Russian.
- **Existing text is not rewritten wholesale.** A passage you write or edit goes through this skill. A document you only
  cite does not.
- **A style fix never changes what a sentence claims.** Shortening that drops a version, a date or a "not verified" makes
  a fact false.
- **A reviewer reports slop as LOW**, and only in text the change wrote or touched.
