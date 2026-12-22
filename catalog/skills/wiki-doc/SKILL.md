---
name: wiki-doc
description: "Writes an evidence-backed technical page for a team wiki: a migration, a comparison of two approaches, a behaviour change, a decision the team must make. Every point is a conclusion, a verbatim quote from official docs that proves it, and a link to that quote. Produces a Markdown file. Use when the user asks, in any language, for a wiki page, a Confluence or Notion page, a summary for the team, or a write-up of differences, drawbacks or required changes. Do NOT use for chat answers, code comments, README files or the project's own knowledge pages."
---

# Wiki Doc

Readers of this page skim, and they trust no claim without a source. Each point lands in a few seconds and carries its own
proof.

If the project has the skills `stop-slop` and `cold-reader`, load them before writing. Read what the project already knows:
`python harness where "<topic>"`.

## Page structure

```
# <Topic>: from <current approach> to <new approach>

## Why <new approach>
<What we have today and what it blocks.>
<What the new approach gives: a short list of concrete capabilities.>
<One quote that proves the main one, with its link.>

## What we do ourselves
<Numbered list, one line per point below. A reader who stops here knows the price.>

## 1. <Conclusion as a heading>
...
```

## A point

1. **Conclusion.** One to three sentences: what changes for us and what we must do. An outcome ("A failed send no longer
   reaches the user"), not a topic ("Error handling").
2. **Proof.** A verbatim quote in a `>` block, or a code block with the exact schema from the docs. It proves the conclusion
   and is not something the team already knows.
3. **Link** to the section the quote comes from, on its own line. The link text is the title of the page or section.

For a difference between today and the new approach, put a table first, then the quotes under a label for each side:

| | Current | New |
|---|---|---|
| A message fails | It is lost | It is retried, then kept in a separate queue |

If a quote seems to contradict the conclusion, because the docs state the general rule and this is the exception, put a
sentence before it that says how to read it.

## Evidence

- **Fetch every quote.** Open the page and copy the sentence word for word, never from memory. The agent `scout`, if
  the project has it, finds the page and returns the link; you copy the sentence.
- **Order of sources**: official documentation, the maintainers' issue tracker, then community answers. A community source
  adds a workaround; it never overrides the docs.
- **Mark inference**: "Inferred from the retry rules; the docs do not state it directly." A claim with no proof stays off the
  page.
- Name the version, or the date you read the page, when the behaviour depends on it.

## What to cut

- Points that change nothing we build or decide, and workarounds already rejected.
- What every reader knows, and how to click through a console.
- Prices, unless the page is about cost.
- A second quote where one proves the point.

For a security-relevant point, say in one or two sentences who owns what and what breaks if it fails.

## The file

One Markdown file, `docs/<topic>.md`. Wiki markup or HTML only if the user asks for it.

<!-- ADAPT: which wiki the page goes to, who reads it, and an approved page to follow as an example, if there is one -->
