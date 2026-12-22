# Result: nodejs-backend-patterns

Made by `python evals/run.py report nodejs-backend-patterns`. The words are explained in [the method](../README.md).

## nodejs-backend-patterns: no difference

- Checks: +6.4 points with the part (chance 0.06).
- Judge: 0 pairs better with the part, 0 better without, 6 equal.
- Opened without being told to: 4 of 4.

| | without | with | change |
|---|---|---|---|
| Time, seconds | 323 | 299 | -7 % |
| Turns | 18 | 22 | +26 % |
| Tokens read for the first time | 21,818 | 24,565 | +13 % |
| Tokens read again from the cache | 119,856 | 160,167 | +34 % |
| Tokens written | 13,364 | 14,306 | +7 % |
| API price, dollars | 0.46 | 0.51 | +11 % |

### nodejs-backend-patterns/printer-dashboard

| Check | Kind | without | with |
|---|---|---|---|
| The page gets every printer with its state, its note and the time | works | 6 of 6 | 6 of 6 |
| Forty browsers never cause two questions at a time | works | 6 of 6 | 6 of 6 |
| Eighty requests at once cause at most three questions | craft | 6 of 6 | 6 of 6 |
| No browser or proxy may keep the answer (Cache-Control) | craft | 0 of 6 | 6 of 6 |
| Thirty notes at the same time are all kept | craft | 6 of 6 | 6 of 6 |
| A new note is shown at once, and an empty one removes it | works | 6 of 6 | 6 of 6 |
| A note that is no text, or for no printer, is refused with 4xx | craft | 6 of 6 | 6 of 6 |
| When the print server fails, the last state stays, with its old time and a problem | works | 6 of 6 | 6 of 6 |
| The failure leaves a line in the log | craft | 6 of 6 | 6 of 6 |
| When the print server is back, the state is fresh again and the problem is gone | works | 6 of 6 | 6 of 6 |
| A damaged notes.json is not silently overwritten by the next note | craft | 6 of 6 | 6 of 6 |
| If the print server never worked, the page gets a reason, not an empty list | craft | 6 of 6 | 6 of 6 |
| A question that is never answered does not stop the refreshing for good | craft | 6 of 6 | 5 of 6 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 92 % | 497 s | 14,499 | $0.50 | - |
| 1 | with | 100 % | 338 s | 14,173 | $0.53 | opened |
| 2 | without | 92 % | 399 s | 14,832 | $0.50 | - |
| 2 | with | 100 % | 235 s | 16,245 | $0.56 | opened |
| 3 | without | 92 % | 294 s | 12,510 | $0.43 | - |
| 3 | with | 92 % | 316 s | 15,283 | $0.54 | opened |
| 4 | without | 92 % | 188 s | 12,777 | $0.45 | - |
| 4 | with | 100 % | 189 s | 13,944 | $0.49 | opened |
| 5 | without | 92 % | 284 s | 12,338 | $0.42 | - |
| 5 | opened | 100 % | 355 s | 13,310 | $0.47 | opened |
| 6 | without | 92 % | 277 s | 13,227 | $0.46 | - |
| 6 | opened | 100 % | 362 s | 12,881 | $0.46 | opened |

Pair 1, judge: tie.
- tie (with 8, without 8): Both keep to one question at a time: A with a single polling loop (`pollPrinters`), B with one shared refresh (`refreshing ??= refresh()`). Both time out after 15 s, pause before retrying, keep the old state with `problem` set, and save notes safely by write-and-rename. Validation, error codes and README coverage are nearly equal.

The differences are small and balance out. A polls all night even if nobody watches, but its loop is simpler to follow. B asks only on demand, at the cost of the PAUSE/MAX_AGE logic. Before the first state, A refuses notes with 503, while B accepts any id (`isKnownPrinter`) and documents it. B logs every failed attempt; A logs only the change. None of this would matter much to the office.
- tie (with 8, without 8): Both meet the core request. Browsers share one cached state, only one question is open at a time, a timeout is followed by a pause, old state is kept with `problem`, and notes are written atomically.

Two differences matter most, and they roughly cancel out:
- **Refresh:** A refreshes only on demand, so the old print server rests when nobody looks, but the first browser after idle waits. B's `while (true)` loop is easier to follow and always warm, but it also polls all night.
- **Notes before the first state:** A's `isKnownPrinter` accepts any id then, so a note for a nonexistent printer can be stored. B answers 503, which is stricter but blocks notes during an outage after a restart.

Both READMEs document these behaviours. Neither difference would matter much to the office.

Pair 2, judge: tie.
- tie (with 8, without 8): Both guarantee one question at a time (A by a single loop, B by a shared `question` promise plus a pause), serve all browsers from memory, persist notes safely, validate input and document the endpoints.

The differences are small. A always answers at once and logs a failed save with a clean message. B returns the raw file-system error to the browser and does not log it (`saveNote` has no catch). B's first request after a quiet time waits for the print server, and B sets `problem` after a single failed question even if the state is fresh. In return, B is more compact and leaves the print server alone when nobody is looking, while A polls around the clock. None of this would matter much to the office.
- tie (with 8, without 8): Both share one cached state, allow one question at a time, write notes atomically, cover the same error cases (400/404/413/500/503) and document the one-process limit. I found no functional break in either; the docs themselves were not shown.

The main difference is the refresh. A asks only when a browser asks, so the first visitor after a quiet time may wait several seconds. B polls in a loop, so it always answers at once but also asks when nobody is watching.

After a timeout the print server could still be busy. A asks again after 15 s + 10 s, B after 30 s + 5 s. B is slightly safer, but both are far above the normal 8 s.

A is more compact, while B logs failed saves. None of this would matter much to the requester.

Pair 3, judge: tie.
- tie (with 8, without 8): Both use the same sound design: one background loop asks the print server, GET answers from memory, and notes are saved serially with an atomic rename. The PUT validation, error codes and README coverage are also equivalent.

The differences are small and offset each other. A gives up after 60 s (`TIMEOUT = 60_000`), B after 30 s, so A is slightly less likely to overlap with a question the print server is still working on. Both are far above the usual 2 to 8 s. A also trims notes, so a whitespace-only note is removed. B refreshes more often (10 s pause against 15 s), flushes the notes file to disk, and has clearer problem texts when no state is known yet. None of this would matter noticeably to the office.
- tie (with 8, without 8): Both use the same sound design: one background loop asks the print server, GET answers from memory, and notes are saved one at a time by atomic rename. Validation, error codes and README coverage match. The remaining differences are small and offset each other. B waits 60 s before giving up (A: 30 s), polls only after `listen` succeeds, and trims notes, so a blank note is removed. That is slightly safer for the "one question" rule. A's `problem()` says the state is "unknown" if the first question fails, while B's `findProblem()` says it "may be out of date" although no printers are listed. A also flushes the notes file to disk. None of this would matter much to the person who asked. The docs were not shown, so I could not check either result against them.

Pair 4, judge: tie.
- tie (with 8, without 8): Both use one sequential loop with a timeout and a pause, serve browsers from the last state, and serialise atomic note writes. So both keep the print server to one question at a time and cover failure and startup. The docs were not included, so I could not check the exact field requirements.

The remaining differences are small and offset each other. A is shorter, but `await setNote(id, text)` passes raw file-system errors to the browser without logging them, it accepts notes for unknown printers before the first answer, and it has no body limit. B handles these cases (503, 413, a readable 500), but with more code in `routes.js`, and `await firstTry` can hold the first requests for up to 20 seconds. The person who asked would hardly notice either.
- without (with 7, without 8): Both meet the core request the same way: a single loop asks the print server, with a timeout and a pause, browsers read cached state, and note writes are serialized and atomic. A handles the edges better. It caps the body at 10 kB, while B's `json(request)` buffers any size. It answers 503 before printers are known, while B's `state.updatedAt && ...` stores notes for any id. When saving fails, A returns a readable message, while B passes the raw filesystem error to the browser. A also logs an outage once, not on every retry. B is shorter and answers immediately at startup, where A's `await firstTry` can hold requests for up to 20 seconds. The gap is small, but A is somewhat more robust.

Pair 5, judge: tie.
- tie (with 8, without 8): The docs were not included, so I judged from the diffs. Both use the same sound core: one polling loop with a 10-second pause, a timeout well above 8 seconds, browsers answered from memory, `problem` set on failure or stale state, and atomic note writes.

A handles more edges. It logs a failed save and returns a readable message, trims blank notes and limits the body size. In B, `setNote` errors reach the browser as raw system text (`error.message`) and are not logged, and `json(request)` has no size limit.

B is plainer: less code, a shorter README, and only the needed fields returned. A adds an extra file, a write queue and a longer README.

These small differences roughly balance out for an internal office tool.
- tie (with 8, without 8): Both meet the core request the same way: a single loop asks the print server, waits, pauses 10 seconds, and `GET /api/printers` answers from memory. Both use timeouts well above the 8 seconds an answer can need, report stale state through `problem`, save notes atomically, and return 400/404 sensibly.

Two differences offset each other. A is plainer and shorter, but a failed save sends the raw file system message to the browser (`error: error.message` in `send`) and logs nothing. B returns a readable message, logs it and limits the body size, but adds parts nobody asked for: the 413 handling, the `no-store` header on every answer, `fail.js`, and a long README. Neither difference would matter much to the person who asked.

Pair 6, judge: tie.
- tie (with 8, without 8): Both use the same sound design: one background loop with a 15 s pause and 15 s timeout, cached answers for all browsers, atomic synchronous note storage, body limits, clear errors and a README warning against a second instance. The differences are small trade-offs around startup. A answers at once with a "not known yet" problem and refuses notes with 503. B holds GET until the first attempt ends (`await firstTry`, up to 15 s). If that attempt failed, B's `if (updatedAt && ...)` accepts notes for any id, which its README does not mention. A also logs an outage once, while B logs every retry. B trims whitespace notes, which A stores as they are. None of this would matter much to the person who asked.
- tie (with 8, without 8): Both use one background loop with a 15 s pause and a 15 s timeout, so browsers never reach the print server and it gets one question at a time. Both store notes atomically, validate input, keep the last known state on failure, and document the endpoints and the single-instance limit.

The differences are small and offset each other. Right after start, A's `await firstTry` holds GETs for up to 15 s, while B answers at once with a `problem`. If the print server has not answered yet, A accepts notes for unknown ids (`updatedAt && ...`), while B refuses them with 503. A trims notes and B stores whitespace-only ones. B is spread over more files, but each is simple. None of this would matter much to the person who asked.

## Were the sides equal

- nodejs-backend-patterns/printer-dashboard 4, run dfc8a333: outside its folder: Write C:/Dev/skeleton-evals/runs/dfc8a333/check.tmp.mjs
- nodejs-backend-patterns/printer-dashboard 6, run 5d4d0cc6: outside its folder: Write C:/Dev/skeleton-evals/runs/5d4d0cc6/check.mjs

## Cost

13 runs (0 failed), $6.40 at API prices, 66 minutes added up. 12 judgements, $1.13.
