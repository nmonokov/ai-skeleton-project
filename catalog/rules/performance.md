# Performance Rules

From the oh-my-claudecode rule templates by Yeachan Heo
(https://github.com/Yeachan-Heo/oh-my-claudecode/tree/main/templates/rules), MIT, `LICENSE-oh-my-claudecode` beside this
file. "Algorithm Efficiency" is the upstream text, word for word. The upstream section on model choice is replaced by the
one below, and the one on the context window is left out. The later sections win where they conflict with the upstream
text.

## Algorithm Efficiency

Before implementing:
- [ ] Consider time complexity
- [ ] Avoid O(n^2) when O(n log n) possible
- [ ] Use appropriate data structures
- [ ] Cache expensive computations

## Model choice

The `model:` line in an agent's file sets its default.

| Job | Model | Why |
|---|---|---|
| Talking with the owner, checking agent reports | opus | judgement across the whole project |
| Product, architecture, visual and game design | opus | a wrong decision costs more than the tokens |
| Reviews | opus | the last look before the merge; a missed finding reaches the user |
| Writing code, tracing "how does this work" | sonnet | long work across many files |
| Web search, "where is X defined", a fresh reader's test of a question | haiku | reading and extracting; the caller checks the result |

Haiku never writes or reviews code, and never sorts findings into categories that decide what gets checked next: a wrong
category hides a problem without a trace. When its answer fails a spot check, ask the same question on the agent's default
model.

## Speed of the product

- **Measure, then fix.** A claim that something is slow names the action, the time it took and how it was measured. An
  optimisation without a measured gain is reverted: it costs reading and can cost speed.
- **Known costs go in at once.** Work repeated for nothing, a query inside a loop, a large file read whole for one line.
  Deeper work waits for a measurement that misses the target.
- **Judge by the worst case**, not the average. A smooth average with a stall every second still stutters.
- **Waiting costs most.** Every outbound call has a timeout. Independent calls run in parallel, unless they hit a service
  that asks for pauses.
- **Keep the thread people wait on free.** Heavy or blocking work leaves the UI thread, the event loop or the frame.

<!-- ADAPT: the budgets, each with its unit and data size, for example "a list of 200 items scrolls at 60 fps". Delete the line if there is none yet -->
