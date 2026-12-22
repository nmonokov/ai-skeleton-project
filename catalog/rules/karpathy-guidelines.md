# Karpathy Coding Guidelines

From the oh-my-claudecode rule templates by Yeachan Heo
(https://github.com/Yeachan-Heo/oh-my-claudecode/tree/main/templates/rules), MIT, `LICENSE-oh-my-claudecode` beside this
file. Everything up to "Where this project overrides the rules" is the upstream text, word for word. That last section
wins where the two conflict.

Behavioral guidelines to reduce common LLM coding mistakes, derived from Andrej Karpathy's observations on LLM coding pitfalls. These principles bias toward caution over speed — for trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them — don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it — don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

## Where this project overrides the rules

1. **Whom to ask.** The code answers questions about the code, the knowledge base about decisions, the web about
   libraries. The owner gets preferences, priorities, scope and risk, each as a question that a reader without context can
   answer.
2. **Impossible scenarios.** "Impossible" means the language or a check in the same function rules it out. A full disk, a
   lost connection, a missing field in outside data and a file someone else holds open all happen: handle them.
3. **A defect you notice.** Try to solve it inside the task. It becomes an issue only if that is impossible or completely
   blocks the process. Dead code and style that the task does not need are mentioned, not changed.
4. **The plan.** The steps and acceptance list of the task file are the plan. A task without them is not ready.
5. **Refactors.** "Tests pass before and after" is the minimum. A claim of unchanged behaviour names what proved it.
