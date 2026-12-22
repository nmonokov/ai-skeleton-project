---
name: mark-for-cleanup
description: >
  Marks temporary code (debug logs, state dumps, diagnostic modules, test hooks, flags switched on for a test run) so it
  can be found later, and removes exactly the marked pieces when asked. Load before writing any code or configuration
  change that exists only for debugging, and whenever the user asks, in any language, to clean up before a release.
  Triggers: "temporary", "for debugging", "debug", "remove later", "clean up", "cleanup", "for release", "before
  publishing", "mark for cleanup".
---

# Marking temporary code and cleaning up

Debugging leaves code behind that is needed only for now. Mark it as you write it. Later, at the user's request, the
cleanup removes the marked code and nothing else.

Each marker carries a tag: a short kebab-case name shared by all parts of one debugging effort. For example,
`upload-stall-debug` marks a logging function, its call in the upload code and the flag that switches it on.

## Markers in code

Write the comment in the file's own syntax.

| Marker | Where it goes | What the cleanup does |
|---|---|---|
| `CLEANUP-FILE <tag>: <reason>` | First line of the file | Deletes the file |
| `CLEANUP-BEGIN <tag>: <reason>` and `CLEANUP-END <tag>` | Lines around a piece of code | Deletes the piece with both marker lines |
| `CLEANUP-SWAP <tag>: <release line>` | The line right above the one to change | Replaces the next line with the release line and deletes the marker |

```ts
// CLEANUP-SWAP upload-stall-debug: const DEBUG_UPLOAD = false;
const DEBUG_UPLOAD = true;
```

## The registry

`CLEANUP.txt` in the project root holds one line per tag: where its parts are, what to do at cleanup, the date. It also
lists the places that take no comment: JSON, `.env`, a setting on a server. Create it with the first tag. A tag without a
line there is a marking error.

## When to mark

Mark what is needed only to find a problem or for a single run: a debug log, a state dump, a diagnostic panel, a flag
switched on, a fake response wired into the app.

Do not mark a deliberate simplification with a `shortcut:` comment, a fix that ships, or error reporting the app keeps.

1. Pick a tag, or reuse the one this debugging already has.
2. Put the markers in the code.
3. Add or extend the tag's line in `CLEANUP.txt`.
4. Name the tag in the reply to the user.

## Cleanup

Runs only at the user's direct request. If they name a tag, clean only that tag.

1. Collect the list, then read `CLEANUP.txt`:

   ```bash
   git grep -nE --untracked "CLEANUP-(FILE|BEGIN|END|SWAP)" -- . ":!.claude" ":!CLEANUP.txt"
   ```

2. Cross-check: every tag in the code has a line in the registry, every `BEGIN` has its `END` with the same tag. On a
   mismatch, show it and stop.
3. Show the plan: tag, file, lines, action. List places outside the repository separately and wait for a yes on them.
4. Delete the marked files and pieces, replace the `SWAP` lines, carry out the registry's other actions.
5. Touch only what is marked. Name a function or import left unused; do not delete it.
6. Verify: the search from step 1 finds nothing for the cleaned tags, the project's checks give the same result as before,
   and `git grep "<tag>"` finds no document that still mentions what was removed.
7. Remove the cleaned lines from `CLEANUP.txt`. Report what was removed, what remains and what was left unused.
