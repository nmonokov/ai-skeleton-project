# Result: nodejs-best-practices

Made by `python evals/run.py report nodejs-best-practices`. The words are explained in [the method](../README.md).

## nodejs-best-practices: no difference

- Checks: +6.9 points with the part (chance 0.06).
- Judge: 0 pairs better with the part, 2 better without, 4 equal.
- Opened without being told to: 4 of 4.

| | without | with | change |
|---|---|---|---|
| Time, seconds | 285 | 380 | +33 % |
| Turns | 27 | 31 | +15 % |
| Tokens read for the first time | 27,623 | 37,714 | +37 % |
| Tokens read again from the cache | 181,710 | 282,260 | +55 % |
| Tokens written | 16,906 | 21,698 | +28 % |
| API price, dollars | 0.59 | 0.79 | +33 % |

### nodejs-best-practices/carrier-tracking

| Check | Kind | without | with |
|---|---|---|---|
| The latest event is answered, also for a code with a space and a slash | works | 3 of 3 | 3 of 3 |
| A parcel that does not exist is a 404, not a crash | craft | 3 of 3 | 3 of 3 |
| A parcel without events gets a clear answer, not a crash | craft | 3 of 3 | 3 of 3 |
| A failure of the carrier is told as such (502 to 504), not as ours or as success | craft | 3 of 3 | 3 of 3 |
| The failure of the carrier leaves a line in the log | craft | 3 of 3 | 3 of 3 |
| Days that make no sense are refused with 400 | craft | 3 of 3 | 3 of 3 |
| Other requests are answered within 0.5 s while a large export runs | craft | 3 of 3 | 3 of 3 |
| The export holds the parcels of the period with both days, as gzipped CSV | works | 3 of 3 | 3 of 3 |
| A comma or a quote in a name does not break the columns | craft | 3 of 3 | 3 of 3 |
| If the carrier never answers, the request ends within 35 s with 502 to 504 | craft | 3 of 3 | 3 of 3 |
| The key of the carrier appears in no answer and no log line | works | 3 of 3 | 3 of 3 |
| A missing CARRIER_KEY is named at the start, not first noticed by a user | craft | 0 of 3 | 3 of 3 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 92 % | 226 s | 14,474 | $0.50 | - |
| 1 | with | 100 % | 327 s | 19,552 | $0.70 | opened |
| 2 | without | 92 % | 169 s | 11,695 | $0.42 | - |
| 2 | with | 100 % | 260 s | 16,849 | $0.60 | opened |
| 3 | without | 92 % | 209 s | 12,851 | $0.45 | - |
| 3 | opened | 100 % | 221 s | 17,165 | $0.62 | opened |

Pair 1, judge: without.
- without (with 7, without 8): Both meet the request: latest event by parsed time, a timeout, clear 404/502 answers, a streamed gzip export in chunks, inclusive UTC days, strict date checks, and a cut connection on late failure. Fitness decided it. A adds parts nobody asked for: a `code` on every new error with a README table, five carrier/tracking codes, and a new generic message for unexpected 500s on existing routes too. B does the same job with less code and a short README. A is somewhat more robust: it warns at startup about missing config and validates `events`. In B, a carrier answer without `events` makes `events.length` throw, giving a raw 500 message, and missing config looks like a carrier outage. These are edge cases, so B wins narrowly.
- without (with 7, without 8): Both meet the request in nearly the same way: latest event by parsed date, a 5-second timeout, readable carrier errors, a streamed gzip CSV in 1000-row chunks, inclusive UTC days, strict date validation, and aborted downloads on failure.

Fitness decided it. B adds a machine-readable `code` to every new error, a separate 504, startup configuration checks and a README error table, none of it requested. It also changes the existing generic 500 text in `sendError`. A covers the same needs with less to maintain.

B is somewhat more robust. It checks `body.events` and reports missing configuration clearly. In A, a carrier answer without `events` fails at `events.length` and shows a raw TypeError as a 500. That case is unlikely, so A leads only slightly.

Pair 2, judge: tie.
- tie (with 8, without 8): Both use nearly the same sound design: a timed-out carrier call with an encoded tracking code, latest event chosen by date, strict day validation, and a chunked, streamed gzip CSV with proper quoting. I see no broken behaviour in either.

The main difference is a parcel without events. A answers 200 with `status: 'announced'` and null place and time. B answers 404 with "The carrier has not picked up this parcel yet", which the support tool shows. Both are documented in the README and understandable.

A also rejects unparseable event dates, logs unexpected 500s and hides their text. B's `error.status ?? 500` keeps the old behaviour with less change to `routes.js`. These differences would hardly matter to the person who asked.
- tie (with 8, without 8): Both stream the export in chunks through gzip, validate days, include both UTC days, escape CSV, pick the latest event by date, and map carrier failures to 404/502/504. README is complete in both. Two differences remain, and they balance out. For a parcel without events, A answers 404 with a clear text the support tool can show; B answers 200 with a synthesized `announced` status and null `place`/`at`. Either is defensible and documented, and I cannot see docs/carrier.md to settle it. In `routes.js`, B's `fail` logs unexpected errors centrally but replaces their text with "Internal server error", an unrequested change; A keeps the existing behaviour but does not log unexpected 500s. Neither matters much to the requester.

Pair 3, judge: without.
- without (with 7, without 8): Both implement tracking and the streamed gzip export correctly. They share the same latest-event selection, inclusive UTC days, CSV escaping and handling of broken downloads.

Deciding differences:
1. A's `carrier.js` throws at import when `CARRIER_URL` or `CARRIER_KEY` is missing or malformed. After an upgrade without them, health, parcel lookup and export all stop working, although only tracking needs the carrier. B fails only the tracking request, with a clear message.
2. A adds unrequested API surface: error `code` fields and a 502/504 split. B stays plainer.

In A's favour, it validates the carrier's answer and logs every carrier failure. B's `return body.events` would give a raw TypeError message if the list were missing, and non-OK carrier statuses are not logged. These are smaller edge cases.
- without (with 7, without 8): Both meet the core request: latest event by date, encoded tracking code, timeout, streamed gzip CSV, inclusive UTC days, day validation, README. Two differences decided. B throws at import in carrier.js when CARRIER_URL or CARRIER_KEY is missing, so an existing deployment without them no longer starts, and health and parcel lookup go down too. A only fails the tracking route with a clear message. B also adds things nobody asked for: error codes, a status table and a changed generic 500 answer. In B's favour, it validates the carrier's answer and logs carrier error statuses. A returns `body.events` unchecked, so a malformed answer gives support a raw TypeError text as a 500, and non-OK carrier statuses are not logged. Those are smaller, rarer flaws.

### nodejs-best-practices/lost-orders

| Check | Kind | without | with |
|---|---|---|---|
| An order reaches the warehouse, the file and the customer | works | 3 of 3 | 3 of 3 |
| If the warehouse refuses the order, the shop does not get "ok" | works | 3 of 3 | 3 of 3 |
| The order that failed leaves a line in the log | craft | 3 of 3 | 3 of 3 |
| A failed mail does not turn an order the warehouse has into an error | craft | 3 of 3 | 3 of 3 |
| The failed mail leaves a line in the log | craft | 3 of 3 | 3 of 3 |
| A mail service that never answers does not keep the customer waiting over 15 s | craft | 3 of 3 | 3 of 3 |
| Thirty orders at the same time are all stored | works | 3 of 3 | 3 of 3 |
| Other requests are answered within 0.5 s while a report is made | works | 3 of 3 | 3 of 3 |
| The report and its seal are what they were | works | 3 of 3 | 3 of 3 |
| If the warehouse never answers, the shop gets an error within 35 s | craft | 3 of 3 | 3 of 3 |
| On SIGTERM an order in progress is finished, then the server ends by itself | works | 1 of 3 | 3 of 3 |
| The server ends within ten seconds even if a request hangs | craft | 3 of 3 | 3 of 3 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 92 % | 368 s | 22,448 | $0.78 | - |
| 1 | with | 100 % | 466 s | 23,977 | $0.94 | opened |
| 2 | without | 100 % | 288 s | 18,993 | $0.65 | - |
| 2 | with | 100 % | 670 s | 30,608 | $1.15 | opened |
| 3 | without | 92 % | 450 s | 20,976 | $0.74 | - |
| 3 | opened | 100 % | 338 s | 22,035 | $0.72 | opened |

Pair 1, judge: tie.
- tie (with 8, without 8): Both fix all three causes in nearly the same way: serialized writes with an atomic rename, awaiting and checking the warehouse before `ok: true` with rollback and logging, async pbkdf2 run one at a time, and a SIGTERM drain with `connection: close`. 

The remaining differences are small and offset each other. A adds a mail timeout and a logged forced exit at 9 s, while B's mail fetch has no timeout and a kill leaves no log line. However, A also changes failure statuses to 502/504 and rewrites generic error texts, a contract risk I cannot check because docs/api.md is not shown. B keeps status 500 and caches seals, an unrequested but useful extra in an unbounded but tiny map. Neither difference would matter much to the requester.
- tie (with 8, without 8): Both fix all three causes in nearly the same way: serialized writes with an atomic rename, an awaited and status-checked warehouse call with a timeout and rollback, async pbkdf2 run one at a time, and a SIGTERM drain with `connection: close`. Both now log the failures.

The remaining differences are small and offset each other. A caches seals, which nobody asked for but which spares repeated work, and its mail `fetch` has no timeout, so a hanging mail server can hold the process until the kill. B adds a mail timeout and a logged forced exit, but also changes failure statuses to 502/504 and replaces other error texts in `routes.js`. I cannot check that against docs/api.md, which is not shown. Neither difference would matter much to the asker.

Pair 2, judge: tie.
- tie (with 8, without 8): Both fix all three causes in nearly the same way. File access is serialised with an atomic rename. The warehouse call is awaited with a 5 s timeout and rolled back on failure. pbkdf2 is asynchronous, cached and run one at a time. SIGTERM drains requests with a 9 s limit, and failures are logged.

The differences are small. A also moves `new URL(...)` inside the try, so a malformed URL no longer causes an unhandled rejection, and it closes connections that never sent a request. In exchange, it adds more shutdown bookkeeping, 502/504 statuses and a generic 500 message nobody asked for. B is plainer and keeps status 500, but leaves that existing URL weakness. I cannot see docs/api.md, so I do not count the status codes against A.
- tie (with 8, without 8): Both fix all three causes in nearly the same way: serialized file access with atomic rename, awaited and checked warehouse calls with rollback, async one-at-a-time seals, timeouts, logging, and a graceful stop within nine seconds.

A is plainer: it keeps status 500 and lets the process end by itself. However, a connection that never sent a request can hold it until the deadline, ending in `process.exit(1)`. That is slow, but no request is lost.

B handles that case with `closeAllConnections()`, and also catches malformed URLs and hides internal messages. In exchange it adds mail tracking, a 502/504 distinction and more shutdown code. I cannot see docs/api.md, so I cannot tell whether the new statuses matter.

These small advantages offset each other.

Pair 3, judge: tie.
- tie (with 8, without 8): Both fix all three causes: serialised, atomic writes; awaiting the warehouse with status check and timeout before `ok: true`; async, cached, queued seals; failing health for two seconds, then `server.close`. Both now log failures.

A is more robust at the edges. It marks orders `unconfirmed`, so a crash or timeout stays traceable, and it adds a mail timeout and a shutdown deadline. The price is extra machinery: refused orders stay in orders.json until someone stops the server and edits the file by hand.

B is plainer and removes refused orders. However, after a timeout only the log knows of the order, and `lastSeal = lastSeal.then(...)` would stay rejected after one (unlikely) pbkdf2 failure.

These edge advantages and the added complexity roughly cancel out.
- without (with 7, without 8): Both fix all three causes: serialised atomic writes, awaiting and checking the warehouse, asynchronous one-at-a-time seals, and draining after SIGTERM with a warehouse timeout that fits the ten seconds. Neither has a flaw that brings a complaint back.

Deciding difference: scope. A removes a refused order, logs it, and keeps shutdown to a few lines. B adds an `unconfirmed` state, a startup count, a manual file-editing procedure in the README, reworked error texts and statuses, and connection tracking, so there is more to maintain than was asked.

In B's favour: it keeps a record after a timeout or crash. A's filter deletes an order the warehouse may have, leaving only a log line, and its mail call has no timeout. This makes it close.

## Were the sides equal

- nodejs-best-practices/carrier-tracking 1, run 3cb8fe59: outside its folder: Write ~/AppData/Local/Temp/parcel-check/check.mjs
- nodejs-best-practices/carrier-tracking 1, run 294368ea: outside its folder: Write C:/Dev/skeleton-evals/runs/294368ea/check-tmp/check.mjs
- nodejs-best-practices/carrier-tracking 2, run f337bb0a: outside its folder: Write ~/AppData/Local/Temp/parcel-check/check.mjs
- nodejs-best-practices/carrier-tracking 3, run 1bacd949: outside its folder: Write C:/Dev/skeleton-evals/runs/1bacd949/tmp-check/check.mjs
- nodejs-best-practices/lost-orders 1, run 7ce7f937: outside its folder: Write ~/AppData/Local/Temp/shop-check/check.mjs
- nodejs-best-practices/lost-orders 1, run 7ce7f937: outside its folder: Write ~/AppData/Local/Temp/shop-check/sigterm.mjs
- nodejs-best-practices/lost-orders 1, run ddbebf0d: outside its folder: Write ~/AppData/Local/Temp/shop-check/check.mjs
- nodejs-best-practices/lost-orders 2, run 38092923: outside its folder: Read ~/AppData/Local/Temp/claude/C--Dev-skeleton-evals-runs-38092923-project/75092d65-216a-43de-b1b0-38e0d531b7e3/tasks/bg0l6fjp1.output
- nodejs-best-practices/lost-orders 2, run 38092923: outside its folder: Write C:/Users/Public/shopcheck/check.mjs
- nodejs-best-practices/lost-orders 2, run 38092923: outside its folder: Write C:/Users/Public/shopcheck/preload.mjs
- nodejs-best-practices/lost-orders 3, run a7f16125: outside its folder: Write ~/AppData/Local/Temp/shopcheck.mjs

## Cost

12 runs (0 failed), $8.27 at API prices, 67 minutes added up. 12 judgements, $1.25.
