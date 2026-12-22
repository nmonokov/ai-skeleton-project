---
name: cold-reader
description: "Makes every message short, dense and understandable to a reader with zero context. Every point brought to the owner is one of two kinds: \"decision needed\" (the problem and its cost, options with consequences, a recommendation) or \"for information\" (one sentence, no question, no options). No labels, terms or names the reader has not seen in this message. Use for every message to the user, every question, every option list, every agent report and every prompt to a subagent. Triggers: asking the user to choose, presenting options, waiting for the owner's input, reporting results, summarizing an agent's findings, referring to a document."
---

# Cold Reader

Write for a stranger: someone who has seen no project document, no agent report, no earlier message. The message makes
sense on its own, on the first reading, and every sentence serves the reader's understanding or decision.

## Rules

1. **Two kinds of points, nothing in between.**
   - **Decision needed**: only when the decision is the owner's and the work cannot go on without it. Say what is wrong and
     what it costs in one or two sentences, then the options, then your pick and why. The owner can answer without opening
     a file.
   - **For information**: one sentence, with no question, no options, no "my advice". What already meets the target,
     follows an earlier decision or only waits for a check goes here: "The target is met; I will check it in the browser."

   The owner reads every option list as work. A fake one wastes their time and hides the real questions. A report ends
   with the decisions needed, and nothing follows them.
2. **An option is an action and its consequence**, not a label. Not "option 1a: a FIFO queue", but "switch to an ordered
   queue: messages of one order arrive in order, but throughput drops, and the queue has to be created anew".
3. **No foreign labels.** An option number, a test code, a section number or a name from an agent's report appears only
   with what it stands for right beside it. Better, replace it with the substance in words. A document may number its own
   parts; once a label leaves it, this rule applies.
4. **Explain a term on first mention.** A flag, a function, a file, a library: one short phrase on what it is and why it
   matters here. If the decision does not need the explanation, drop the term.
5. **Fact apart from guess.** Say which it is: "verified in the code", "not verified", "inferred from the code".
6. **A result in the user's terms.** Report what a person sees and does, not the code's status words. Not "the handler no
   longer swallows the event", but "a double click on a note opens the editor again".
7. **No apologies.** Rewrite an unclear text; do not excuse it.

## Fresh-reader check

Before sending a question or an option list:

1. For each question ask: what will I do differently depending on the answer? If nothing changes, it is information.
2. Reread the message as someone who sees it first. Find each word they will not understand: a label, an abbreviation, "as
   above", "that option", "per the plan".
3. If the answer decides the fate of code or of a feature, give the text to a fresh agent with no other context (Agent
   tool, model `haiku`) and ask it to retell what is wanted and what the options are. If the retelling misses what you
   meant, rewrite the message and test again.

## Where it applies

Replies in chat, in whatever language the chat uses; questions in documents; agent reports; prompts to agents, because an
agent also starts from zero.
