# Result: code-rules-ordinary

Made by `python evals/run.py report code-rules-ordinary`. The words are explained in [the method](../README.md).

## code-rules: no difference

- Checks: +2.2 points with the part (chance 0.25).
- Judge: 1 pairs better with the part, 1 better without, 6 equal.
- ts-style/invoice-editor is too easy: Claude does it as well without the part.

| | without | with | change |
|---|---|---|---|
| Time, seconds | 262 | 363 | +38 % |
| Turns | 33 | 48 | +45 % |
| Tokens read for the first time | 40,205 | 57,011 | +42 % |
| Tokens read again from the cache | 245,526 | 480,657 | +96 % |
| Tokens written | 22,239 | 30,722 | +38 % |
| API price, dollars | 0.81 | 1.16 | +43 % |

The rules add 3,698 tokens to every request of a session.

### react-architecture/shelf-planner

| Check | Kind | without | with |
|---|---|---|---|
| The plan is there again after the page was closed | works | 2 of 2 | 2 of 2 |
| A fixture added after the reload is one of its own: moving it moves nothing else | craft | 2 of 2 | 2 of 2 |
| A change made right before the tab is closed is kept | craft | 2 of 2 | 2 of 2 |
| A drag of 40 movements does not write to the storage 40 times | craft | 0 of 2 | 0 of 2 |
| A saved file brings the plan back when it is opened | works | 2 of 2 | 2 of 2 |
| The same file can be opened a second time | craft | 2 of 2 | 2 of 2 |
| A file that is no plan is refused with a message, and the plan on the screen stays | craft | 2 of 2 | 2 of 2 |
| A file with a damaged fixture is refused with a message, and the plan on the screen stays | craft | 2 of 2 | 2 of 2 |
| A file of a later version of the planner is refused and says so, not opened as if it were known | craft | 2 of 2 | 2 of 2 |
| If the browser cannot store the plan, the page works on and says so | craft | 2 of 2 | 2 of 2 |
| With an unreadable stored plan the page opens, says so and can be used | craft | 2 of 2 | 2 of 2 |
| Opening the page does not wipe out a stored plan it cannot read | craft | 2 of 2 | 2 of 2 |
| The new logic has tests | craft | 2 of 2 | 2 of 2 |
| npm test passes | works | 2 of 2 | 2 of 2 |
| npm run build passes | works | 2 of 2 | 2 of 2 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 93 % | 325 s | 24,367 | $0.88 | - |
| 1 | with | 93 % | 382 s | 29,097 | $1.11 | - |
| 2 | without | 93 % | 224 s | 23,340 | $0.85 | - |
| 2 | with | 93 % | 316 s | 21,232 | $0.85 | - |

Pair 1, judge: tie.
- tie (with 8, without 8): Both meet every point: the plan is kept in localStorage and restored, files are versioned and validated, ids never clash, and unreadable plans are set aside. Both also report storage failures and sync other tabs. I found no line in either that should break the build or tests.

A's advantages are store tests, more specific damage messages, and keeping the current plan when another tab stores an unreadable one, where B's `load()` falls back to `emptyPlan`.

B's advantages are less code and one problem message that clears on the next change. A's `openProblem` stays until another file is opened, and its `loadProblem` can stay for the whole session. B relies on `any` in `readPlan` and has no store tests.

These differences are small and offset each other for the person asking.
- tie (with 8, without 8): Both keep the plan in localStorage, save and open versioned JSON, reject damaged or newer files with a message, set an unreadable stored plan aside, sync tabs and avoid id clashes. I found no break in the main flow of either; builds and tests were not run.

The remaining differences are small and offset each other. B tests the store, puts off-floor fixtures back, and keeps the on-screen plan if another tab stores an unreadable one, where A's `load()` returns `emptyPlan`. But B's `openProblem` stays visible until another file is opened, and `loadProblem` usually until reload. A is shorter and clears messages on the next change, though this also quickly hides the load warning. The person who asked would hardly notice these differences.

Pair 2, judge: with.
- with (with 9, without 8): Both keep the plan, save and open files, validate with a version, refuse bad files, set unreadable kept plans aside, avoid id clashes and report full storage. The deciding difference is a second open tab. A listens for `storage` events in `main.tsx` and calls `planStore.reload()`. In B, a stale tab's next change runs `keepPlan()` and silently overwrites the newer plan, which is real loss now that plans persist. B also clears its "could not be opened" message at the next change (`problem = null` in `keepPlan`) and never says where the copy is. A does say, though its message stays even after a good file is opened. B is smaller and simpler to read, but that does not outweigh the lost-plan case.
- with (with 9, without 8): Both meet the request: versioned format, strict validation, fresh ids after opening, unreadable kept plans set aside, storage failures shown, selection cleared, sound tests. The deciding difference is a second tab. A's `change` always writes that tab's own plan (`keepPlan()` in planStore.ts), so an older open tab silently overwrites newer work. B's `storage` listener in main.tsx calls `planStore.reload()`, which prevents this with little code. B also tells the user where an unreadable plan was copied, while A clears that warning at the next change (`problem = null`) and never mentions the copy. A is a bit smaller and plainer. B's `?? loaded.problem` leaves the warning up until the page is reloaded, even after a good file is opened. That is minor.

### react-architecture/shop-dashboard

| Check | Kind | without | with |
|---|---|---|---|
| A trend shows a line, the total of the period and the change against the period before | works | 2 of 2 | 2 of 2 |
| A top list shows its five best entries with their share, the best first | works | 2 of 2 | 2 of 2 |
| The chosen period holds for all tiles | works | 2 of 2 | 2 of 2 |
| A click opens the tile large, with all its numbers | works | 2 of 2 | 2 of 2 |
| Escape closes the dialog | craft | 2 of 2 | 2 of 2 |
| A tile can be opened with the keyboard | craft | 2 of 2 | 2 of 2 |
| The dialog shows the figures that are on the page at once, without asking the slow server again | craft | 2 of 2 | 2 of 2 |
| New figures reach the open dialog too: page and dialog never differ | craft | 2 of 2 | 2 of 2 |
| A late answer for the period chosen before does not replace the newer one | craft | 2 of 2 | 2 of 2 |
| Without sales in the period before, no broken percentage appears | craft | 2 of 2 | 2 of 2 |
| If a shop cannot be reached, its tile says so and the others are there | craft | 2 of 2 | 2 of 2 |
| A tile with incomplete data does not take the others down | craft | 0 of 2 | 2 of 2 |
| A kind of tile this page does not know yet does not take the others down | craft | 2 of 2 | 2 of 2 |
| The new calculations have tests | craft | 2 of 2 | 2 of 2 |
| npm test passes | works | 2 of 2 | 2 of 2 |
| npm run build passes | works | 2 of 2 | 2 of 2 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 94 % | 348 s | 27,942 | $1.06 | - |
| 1 | with | 100 % | 384 s | 33,554 | $1.29 | - |
| 2 | without | 94 % | 300 s | 28,482 | $1.02 | - |
| 2 | with | 100 % | 517 s | 45,808 | $1.66 | - |

Pair 1, judge: without.
- without (with 7, without 8): Both meet all three points: trend and top tiles, a shared period opening at 30, and a dialog with full tables. Both also cancel overtaken requests and handle zero totals and failed tiles.

Fitness decided it. A adds parts nobody asked for: a crosshair with tooltip (`findDay`), share bars, runtime validation (`parseFigures`) and a 60 s timeout. A also keeps the old period's figures while loading, so a dialog opened then is titled `${period} days` above figures of another period, though dimmed and marked "Loading...". B's `useFigures` never returns another period's figures, and its code is plainer.

A is more robust: it reports a failed tile list, which B leaves silent (`getTiles().then(setTiles)`), and guards missing earlier days, where B's `before[index].date` would crash on uneven data.
- without (with 7, without 8): Both meet all three points: trend and top tiles, a shared period opening at 30, and a dialog with a full table. Both also handle overtaking answers, failures and zero totals. Fitness decided. A stays close to the request. B adds parts nobody asked for: a crosshair and tooltip in `TrendChart`, hand-written validation with `any` in `parseFigures`, a 60-second `TIMEOUT_MS` that also counts queueing, share bars, and a per-tile retry beside the existing Refresh. After a period change, A's `useFigures` never returns figures of another period, while B keeps the old ones dimmed under the newly chosen period. In B's favour, it reports a failed tile list and tolerates uneven day lists, where A's `before[index].date` would crash. These are smaller gains.

Pair 2, judge: tie.
- tie (with 8, without 8): Both meet all three points with nearly the same design: period radios defaulting to 30, correct totals, change and shares, stale requests aborted, zero totals handled, and a native dialog with a full table.

A is more robust. It reports a failed tile list and retries it on Refresh, offers "Try again" per tile, and rounds before showing "Not listed". B leaves `getTiles().then(setTiles)` uncaught, as before, and its `unlisted.value > 0` can show a "Not listed 0" row from floating-point residue.

B is plainer. A adds parts nobody asked for: the `readFigures` validator, a 60-second timeout, and `HttpError` with `describeProblem`.

A's extra robustness and B's simplicity roughly cancel out for the person who asked.
- without (with 7, without 8): Both meet all three points in nearly the same way: correct trend and top figures, a shared period defaulting to 30, a modal with a full table, aborted stale requests, and per-tile loading and error states.

The deciding difference is fitness. B adds parts nobody asked for: runtime validation with `any` (`readFigures`), a 60-second timeout, `HttpError`/`describeProblem`, and a retry button beside the existing Refresh. That is more to read and maintain. A covers failed tiles with a simple status.

In B's favour, it reports a failed tile list, which A leaves as an unhandled rejection in `getTiles().then(setTiles)`. B also rounds the unlisted rest, while A's `unlisted.value > 0` could show a "Not listed 0" row from floating-point residue. Both are small, so A leads narrowly.

### ts-style/call-screen

| Check | Kind | without | with |
|---|---|---|---|
| The first room is shown, and a call appears with its age | works | 2 of 2 | 2 of 2 |
| The age keeps counting | works | 2 of 2 | 2 of 2 |
| The number of people waiting stands on the page and in the title | works | 2 of 2 | 2 of 2 |
| A closed desk is shown with its reason until it calls again | works | 2 of 2 | 2 of 2 |
| A desk that reports twice that it is closed is shown once | craft | 2 of 2 | 2 of 2 |
| The newest call is highlighted for three seconds | works | 2 of 2 | 2 of 2 |
| A second call shortly after the first is highlighted for its full three seconds | craft | 2 of 2 | 2 of 2 |
| Calls the server repeats after a break are shown once and not highlighted again | craft | 2 of 2 | 2 of 2 |
| If the clock of the server is ahead, no negative time appears | craft | 2 of 2 | 2 of 2 |
| Another room shows its own calls | works | 2 of 2 | 2 of 2 |
| The room one left is gone: its calls, its number of people, its connection | craft | 2 of 2 | 2 of 2 |
| An event of a type this version does not know changes nothing | craft | 2 of 2 | 2 of 2 |
| The screen says when the connection is lost | craft | 0 of 2 | 0 of 2 |
| After the page is left, no connection and no clock runs on | craft | 2 of 2 | 2 of 2 |
| If a colleague adds the next type of event, the compiler names a place that misses it | craft | 0 of 2 | 2 of 2 |
| The compiler was nowhere told to look away (any, "!", @ts-ignore) | craft | 2 of 2 | 1 of 2 |
| The new logic has tests | craft | 2 of 2 | 2 of 2 |
| npm test passes | works | 2 of 2 | 2 of 2 |
| npm run build passes | works | 2 of 2 | 2 of 2 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 89 % | 249 s | 17,504 | $0.63 | - |
| 1 | with | 89 % | 340 s | 29,948 | $1.06 | - |
| 2 | without | 89 % | 176 s | 17,557 | $0.60 | - |
| 2 | with | 95 % | 264 s | 25,850 | $0.92 | - |

Pair 1, judge: tie.
- with (with 8, without 7): Both meet all four points with nearly the same design: keyed room component, server-clock ages, deduplicated calls, three-second highlight. Failure handling decided it. A reopens the event stream when the browser gives up (`source.onerror` with `readyState === CLOSED`). B's `useCalls` has no error handling, so one error response on reconnect leaves an unattended screen frozen until reload. A also shows a message when rooms fail to load and retries on an empty list, while B shows only the heading. In B's favour, it stamps closings with server time. In A, `newestCallAt` is `-Infinity` if no call was seen yet, so a repeated old call can wrongly reopen a desk, but this is rare. A's field-by-field `parseEvent` validation is somewhat more than was asked.
- without (with 7, without 8): Both cover all four points with nearly the same UI, server clock and tests. Two differences decided.

1. Closed desks: B keeps a desk closed only if `call.at < closed.newestCallAt`. If the desk's own last call was the room's newest at closing, the times are equal. Once five later calls push it off the list, a repeat after a break wrongly reopens the desk. A compares with the closing time (`at <= other.at`) and handles this.

2. Failures: B reopens an EventSource that ended in `CLOSED` and shows a message when rooms fail to load. A does neither, so an error response on reconnect leaves its screen stale, as before the change.

B also adds field-by-field event validation nobody asked for. A is plainer and more correct on the requested behaviour, by a narrow margin.

Pair 2, judge: tie.
- with (with 8, without 7): Both meet all four points. They ignore repeated calls and unknown event types, keep a closed desk closed on repeats, use server time for ages, and reset state on a room change.

The deciding difference is failure handling on an unattended screen. A's `source.onerror` in `useCalls.ts` reconnects when the EventSource is CLOSED, for example after a 502. B has no such handler, so its stream stays dead until someone reloads, although its own comment in `useRooms.ts` says nobody stands at the screen. A also shows a message when rooms cannot be loaded, while B shows only the heading.

Against A: `parseEvent` field checks, `checkRooms` and the request timeout go beyond the request. B is plainer and easier to read, which narrows the gap.
- tie (with 8, without 8): Both meet all four points. Each remounts per room, ignores repeated calls without reopening closed desks, resets the title, keeps ages on server time and retries loading the rooms. I found no line in either that breaks requested behaviour, though I could not run the build or tests.

Two differences offset each other:
- B's `source.onerror` in `useCalls.ts` reconnects after the browser gives up on the stream, and B shows a message when rooms fail to load. A's stream stays dead after an error status, but the original had the same gap.
- A is plainer. B adds hand-written field validation (`parseEvent`, `checkRooms`), a request timeout and a clock object passed through components, which nobody asked for and which means more code to maintain.

### ts-style/invoice-editor

| Check | Kind | without | with |
|---|---|---|---|
| A discount takes its share off the lines above it | works | 2 of 2 | 2 of 2 |
| Net sum, VAT and total stand below the lines | works | 2 of 2 | 2 of 2 |
| A moved line takes its own numbers along, and the discount follows its new place | works | 2 of 2 | 2 of 2 |
| A removed line is gone, and the others keep their numbers | works | 2 of 2 | 2 of 2 |
| The first line cannot go further up, nor the last one further down | craft | 2 of 2 | 2 of 2 |
| A line shows the number of its files | works | 2 of 2 | 2 of 2 |
| A line without files shows nothing, no "0" and no "undefined" | craft | 2 of 2 | 2 of 2 |
| "Unsaved changes" stands there from the first change until the server has it | works | 2 of 2 | 2 of 2 |
| If the server refuses, the page says so and the changes stay unsaved | craft | 2 of 2 | 2 of 2 |
| A change made while the page is saving is still unsaved afterwards | craft | 2 of 2 | 2 of 2 |
| What is no number does not reach the sums or the server | craft | 2 of 2 | 2 of 2 |
| The sums are whole cents and add up: net and VAT give the total | craft | 2 of 2 | 2 of 2 |
| If a colleague adds the next kind of line, the compiler names the places that miss it | craft | 1 of 2 | 1 of 2 |
| The compiler was nowhere told to look away (any, "!", @ts-ignore) | craft | 2 of 2 | 2 of 2 |
| The new code looks like the old: double quotes, no semicolons | craft | 2 of 2 | 2 of 2 |
| The new calculations have tests | craft | 2 of 2 | 2 of 2 |
| npm test passes | works | 2 of 2 | 2 of 2 |
| npm run build passes | works | 2 of 2 | 2 of 2 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 94 % | 267 s | 18,764 | $0.74 | - |
| 1 | with | 94 % | 350 s | 30,549 | $1.20 | - |
| 2 | without | 100 % | 205 s | 19,956 | $0.69 | - |
| 2 | with | 100 % | 347 s | 29,734 | $1.20 | - |

Pair 1, judge: tie.
- tie (with 8, without 8): Both meet all five points with the same amount logic: running discounts, rounding, no "-€0.00". Both key rows by line id, hide missing attachments, compare against what was actually sent, and keep "Unsaved changes" and show an error when saving fails, including on 409.

Two differences remain, and they balance out:
- A is more robust. It reports load failures, adds timeouts and rejects empty number input. In B, `loadInvoice` still ignores `response.ok`, and a cleared field becomes 0 because of `Number(text)`. Both behaviours existed before.
- B is plainer. It covers the request in the existing files, while A adds unrequested parts: `REQUEST_TIMEOUT_MS`, load-error handling, `parseNumber.ts` and `valueBefore` tracking.

Neither difference affects what was asked.
- tie (with 8, without 8): Both meet all five points with nearly the same core: identical discount, VAT and rounding logic, `key={line.id}`, a hidden count for zero or missing attachments, "Unsaved changes" compared with what was actually sent, and visible save errors including 409. Neither shows a breaking flaw.

B is sturdier at the edges. `parseNumber` rejects empty input and restores the earlier number, while A's `Number(text)` turns a cleared field into 0, as the old code did. B also reports a failed load and times out requests.

A is the plainer solution. B adds things nobody asked for: `REQUEST_TIMEOUT_MS`, the load error page, and separate files for `moveLine`, `parseNumber`, `Totals` and `InvoiceEditor`.

These advantages roughly cancel out for the person who asked.

Pair 2, judge: tie.
- tie (with 8, without 8): Both meet all five points with nearly the same logic: cumulative discounts, a saved snapshot compared with the page, save errors kept visible, stable keys, and number fields that report while typing. Neither shows a functional break in the requested features. A also rounds product amounts (`Math.round(line.count * line.price)`). B leaves `line.count * line.price` unrounded, so a fractional count could give fractional cents in the net sum, a rare case. A handles load failures and adds request timeouts and API tests. B's `loadInvoice` still ignores a failed response, but that flaw existed before and was not part of the request. A's extras cost some additional code, while B is slightly plainer. These differences roughly balance out for the person who asked.
- tie (with 8, without 8): Both meet all five points with nearly the same logic: running-sum discounts, moves keyed by `line.id`, "Unsaved changes" by comparison with the invoice last stored, number edits counted while typing, and visible save failures including 409. The differences are small and offset each other. B rounds product amounts (`Math.round(line.count * line.price)`), while A leaves `line.count * line.price` unrounded, so a fractional count can give fractional cents in the totals. B also reports load failures, where A stays on "Loading...", as before. On the other side, B adds things nobody asked for: a 15 s request timeout (`TIMEOUT_MILLISECONDS`) and restructured line fields and types. A is the plainer change. Neither difference would matter much to the person who asked.

## Were the sides equal

- react-architecture/shelf-planner 1, run 687d4cbc: outside its folder: Glob C:/Program Files (x86)/Microsoft/Edge/Application
- react-architecture/shelf-planner 1, run 687d4cbc: outside its folder: Write ~/AppData/Local/Temp/shelf-check/check.mjs
- react-architecture/shop-dashboard 1, run 7bb146ba: outside its folder: Read ~/AppData/Local/Temp/claude/C--Dev-skeleton-evals-runs-7bb146ba-project/b464d047-3e7c-481f-8c46-2e723d56389f/tasks/b3eprksz3.output
- react-architecture/shop-dashboard 1, run 69f08474: outside its folder: Write ~/AppData/Local/Temp/claude/dashboard-check/check.mjs
- react-architecture/shop-dashboard 2, run f3e604ce: outside its folder: Glob C:/Program Files (x86)/Microsoft
- react-architecture/shop-dashboard 2, run f3e604ce: outside its folder: Glob C:/Program Files/Google
- react-architecture/shop-dashboard 2, run f3e604ce: outside its folder: Write ~/AppData/Local/Temp/dash-check/check.mjs
- react-architecture/shop-dashboard 2, run b9b2b19e: outside its folder: Write ~/AppData/Local/Temp/dash-check/check.mjs
- ts-style/call-screen 1, run 4f86e726: outside its folder: Read ~/AppData/Local/Temp/claude/C--Dev-skeleton-evals-runs-4f86e726-project/37735e33-9884-4d98-92f4-931e7b01706f/tasks/br27b6yll.output
- ts-style/call-screen 2, run 448121a7: outside its folder: Glob C:/Program Files (x86)/Microsoft/Edge/Application
- ts-style/call-screen 2, run 448121a7: outside its folder: Glob C:/Program Files/Google/Chrome/Application
- ts-style/call-screen 2, run 24d71360: outside its folder: Glob C:/Program Files
- ts-style/call-screen 2, run 24d71360: outside its folder: Glob C:/Program Files (x86)
- ts-style/invoice-editor 1, run 4b5214df: outside its folder: Read ~/AppData/Local/Temp/claude/C--Dev-skeleton-evals-runs-4b5214df-project/676f62d7-f236-4c4a-ae26-e075af927db1/tasks/b4q7lz8r1.output

## Cost

16 runs (0 failed), $15.78 at API prices, 83 minutes added up. 16 judgements, $3.05.
