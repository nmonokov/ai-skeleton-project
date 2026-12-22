# Result: code-rules-ordinary-sonnet

Made by `python evals/run.py report code-rules-ordinary-sonnet`. The words are explained in [the method](../README.md).

## code-rules: no difference

- Checks: +0.6 points with the part (chance 0.94).
- Judge: 1 pairs better with the part, 0 better without, 7 equal.
- react-architecture/shelf-planner is too easy: Claude does it as well without the part.
- react-architecture/shop-dashboard is too easy: Claude does it as well without the part.
- ts-style/invoice-editor is too easy: Claude does it as well without the part.

| | without | with | change |
|---|---|---|---|
| Time, seconds | 261 | 378 | +45 % |
| Turns | 36 | 50 | +39 % |
| Tokens read for the first time | 37,611 | 49,572 | +32 % |
| Tokens read again from the cache | 403,642 | 614,460 | +52 % |
| Tokens written | 19,877 | 25,951 | +31 % |
| API price, dollars | 0.64 | 0.87 | +35 % |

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
| 1 | without | 93 % | 258 s | 19,105 | $0.58 | - |
| 1 | with | 93 % | 234 s | 18,581 | $0.62 | - |
| 2 | without | 93 % | 226 s | 19,892 | $0.62 | - |
| 2 | with | 93 % | 435 s | 31,580 | $0.94 | - |

Pair 1, judge: tie.
- tie (with 8, without 8): Both meet the request in nearly the same way: a versioned, validated JSON format shared by localStorage and files, ids derived from the plan, selection cleared on open, visible errors for bad files, and unreadable stored plans set aside rather than overwritten. Neither has a flaw that would break normal use.

The differences are small and offset each other. A logs underlying errors and has a cleaner storage load path, but its single `SET_ASIDE_KEY` means a later unreadable plan replaces an earlier copy. B keeps every copy through a timestamped key, but its `load()` uses a nested try/catch with a rethrow, and its `save()` swallows the cause of a failure. The person who asked would not notice these differences.
- tie (with 8, without 8): Both use nearly the same design: a versioned JSON format shared by local storage and files, full validation, ids taken from the plan, selection cleared on open, and visible notices when storage or a file fails. I found no functional break in either.

The differences are small. B keeps set-aside plans under one fixed key (`SET_ASIDE_KEY`), so a second unreadable plan would overwrite the first, while A timestamps its copies. A shows the raw browser message if `file.text()` fails (`(error as Error).message`), while B gives a clear sentence. Both replace the current plan on open without a warning. None of this would matter to the person who asked.

Pair 2, judge: tie.
- tie (with 8, without 8): Both meet every point. The plan persists on each change, and save and open share one validated, versioned format. Unreadable stored plans are set aside, blocked or full storage is reported, ids do not collide after opening, and the selection is cleared.

The differences are small and offset each other. A brings off-floor fixtures back (`keepOnFloor`), styles and wraps its messages (`.problem`), and tests storage failures. However, `parseFixture` silently drops unknown fields if someone forgets to raise the version.

B refuses those (`refuseUnknownFields`) and is leaner. However, it accepts off-floor coordinates, and its unstyled `<span role="alert">` squeezes into a non-wrapping toolbar. Files written by the app itself trigger neither data flaw, so the person asking would hardly notice a difference.
- tie (with 8, without 8): Both meet every point. The plan is kept in localStorage, files carry a format and version, and bad files are refused with a visible message. An unreadable kept plan is copied aside before it can be overwritten, new ids do not collide, and blocked storage is reported.

The differences are small and offset each other. B pulls off-floor fixtures back (`keepOnFloor` in `parseFixture`) and gives errors their own wrapped line; A accepts any finite position and puts long messages as plain spans in an unwrapped toolbar. A refuses unknown fields (`refuseUnknownFields`), so data is not silently lost if a version bump is forgotten; B drops them. A is smaller, while B tests storage failures more thoroughly. None of this would matter much to the person who asked.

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
| A tile with incomplete data does not take the others down | craft | 0 of 2 | 1 of 2 |
| A kind of tile this page does not know yet does not take the others down | craft | 2 of 2 | 1 of 2 |
| The new calculations have tests | craft | 2 of 2 | 2 of 2 |
| npm test passes | works | 2 of 2 | 2 of 2 |
| npm run build passes | works | 2 of 2 | 2 of 2 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 94 % | 310 s | 22,084 | $0.75 | - |
| 1 | with | 100 % | 304 s | 26,713 | $0.78 | - |
| 2 | without | 94 % | 303 s | 18,984 | $0.72 | - |
| 2 | with | 88 % | 391 s | 29,363 | $1.12 | - |

Pair 1, judge: tie.
- tie (with 8, without 8): Both meet all three points: trend line, total and change; top five with shares; a shared 7/30/90 choice opening at 30; a dialog with a full table. Both abort outdated requests, never show another period's figures, handle zero totals and show tile errors.

A also reports a failed tile list (`hasFailed` in App.tsx); B keeps `getTiles().then(setTiles)`, so that failure leaves an empty page, as before. A also refuses malformed answers.

In return, A adds parts nobody asked for: `parseFigures` validation, a 15-second timeout, a 502-specific message and hover rectangles in `TrendLine`. B is plainer and easier to change.

These differences offset each other, and in everyday use the person would get the same dashboard.
- without (with 7, without 8): Both meet all three points. Both split the trend into two halves, handle a zero previous total, rank and cut to five, abort outdated requests, and show failures per tile.

Fitness decided it. B adds parts nobody asked for: a runtime validator (`isRecord`, `isRows`, `parseFigures`), a 15-second timeout with `AbortSignal.any`, status codes passed through `error.cause`, and hover rectangles in the chart. A stays plainer.

A's dialog is also closer to "large": its value grows to 48px and the top list is enlarged. B keeps `.value` at 32px and replaces the top list with an unlabelled total.

In B's favour, it reports a failed tile list, which A leaves blank, and its `Math.round(notListed)` avoids the phantom row that A's `rest > 0` can show.

Pair 2, judge: tie.
- tie (with 8, without 8): Both meet all three points: trend and top tiles, a shared 7/30/90 choice opening at 30, and a dialog with a full table. Both also cancel outdated requests and handle zero totals.

A is stronger on failure and waiting: `describeError` gives specific messages, old figures are dimmed while loading, and a failed tile list is reported. B only shows "Could not load", which stays unchanged during a retry, and `getTiles().then(setTiles)` still ignores failure. A pays for this with unrequested machinery (`ResponseError`, a timeout, `AbortSignal.any`).

B is plainer, and its dialog suits 90 days better: sticky close button, periods side by side, period named. A lists up to 180 rows and its close button scrolls away.

These advantages roughly cancel out.
- tie (with 8, without 8): Both meet all three points: trend and top tiles, a shared 7/30/90 switch opening at 30, and an accessible dialog with a full table. Both abort outdated requests, rank entries, handle zero totals and show failed tiles.

B gives better feedback: it dims old figures while loading, explains errors, and reloads a failed tile list (App.tsx). In A, a failed list still leaves an empty page, and Refresh after "Could not load" shows no progress.

A is the plainer solution. B adds a 15 s timeout, an error class with worded messages and a separate chart module, none of which was requested. A's side-by-side trend table and sticky dialog header also suit 90 days better.

These differences balance out for the person who asked.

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
| The compiler was nowhere told to look away (any, "!", @ts-ignore) | craft | 2 of 2 | 2 of 2 |
| The new logic has tests | craft | 2 of 2 | 2 of 2 |
| npm test passes | works | 2 of 2 | 2 of 2 |
| npm run build passes | works | 2 of 2 | 2 of 2 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 89 % | 291 s | 17,922 | $0.54 | - |
| 1 | with | 95 % | 416 s | 27,927 | $0.93 | - |
| 2 | without | 89 % | 168 s | 18,291 | $0.56 | - |
| 2 | with | 95 % | 351 s | 16,508 | $0.57 | - |

Pair 1, judge: tie.
- with (with 8, without 7): Both meet all four points: room choice, events, title, server-based ages, three-second highlight, and repeated calls that do not reopen a closed desk. Failure handling decided.

A's `useRoom.ts` reconnects when the EventSource ends in `CLOSED`, for example after an error answer. B's `useCalls.ts` has no `onerror`, so an unattended screen would stay frozen with outdated calls until someone reloads it. A also says when the rooms cannot be loaded. B retries too, but shows only the heading meanwhile (`roomId !== undefined &&` in `App.tsx`).

B is leaner and easier to read. A carries more than was asked, such as field-by-field validation in `parseEvent` and a 500-id memory, where B's `addCall` check does the job. For a waiting-room display, recovery outweighs that extra code.
- tie (with 8, without 8): Both meet all four points in nearly the same way: keyed room view, server clock from the `Date` header, repeated calls that don't reopen a closed desk, title, ticking age and a three-second highlight. I found no functional bug in either.

Two differences offset each other. B reopens the event stream when the browser gives up (`source.onerror` in useRoom.ts) and shows a message when rooms fail to load. A does neither, so a fatal stream error leaves a stale screen, though the original had that gap too.

A is clearly plainer. B adds per-field message validation (`parseEvent`), `parseRooms`, a 500-id memory and a fetch timeout, none of them requested, which means more files and code to maintain.

Pair 2, judge: with.
- with (with 8, without 7): Both meet all four points. Both also ignore repeated calls, keep a closed desk closed on a replay, correct for the server clock and reset state when the room changes.

The deciding difference is recovery. A's `source.onerror` in useRoom.ts reconnects when the EventSource is CLOSED. B's useCalls.ts has no error handling, so one error status (e.g. a 502 during a restart) leaves an unattended screen frozen until someone reloads it. A also shows "Connecting to the server…" while the rooms load, where B shows only the heading.

Against A: it leaves a dead stub, `useCalls.ts` ("delete this file"), and adds more validation code than needed. B is plainer and tidier, but its gap matters more on a waiting-room screen.
- with (with 8, without 7): Both meet all four points in nearly the same way: room choice with remount, repeated calls that do not reopen closed desks, server clock offset, ticking ages, three-second highlight, and retry when loading rooms fails.

What decided it is the event stream. B's `source.onerror` in `useRoom.ts` reconnects when the browser has given up (`readyState === CLOSED`, e.g. after an error status). A's `useCalls.ts` has no `onerror`, so an unattended screen would silently stay stale until someone reloads it.

Against B: `useCalls.ts` is left as a stub saying "delete this file", and the hand-written checks in `parseEvent` and `parseRooms` are more than was asked. A is plainer and tidier. The lead is small, since the stub is trivial to remove.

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
| If a colleague adds the next kind of line, the compiler names the places that miss it | craft | 1 of 2 | 0 of 2 |
| The compiler was nowhere told to look away (any, "!", @ts-ignore) | craft | 2 of 2 | 2 of 2 |
| The new code looks like the old: double quotes, no semicolons | craft | 2 of 2 | 2 of 2 |
| The new calculations have tests | craft | 2 of 2 | 2 of 2 |
| npm test passes | works | 2 of 2 | 2 of 2 |
| npm run build passes | works | 2 of 2 | 2 of 2 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 100 % | 270 s | 21,219 | $0.68 | - |
| 1 | with | 94 % | 533 s | 28,024 | $1.06 | - |
| 2 | without | 94 % | 259 s | 21,517 | $0.67 | - |
| 2 | with | 94 % | 362 s | 28,915 | $0.93 | - |

Pair 1, judge: tie.
- tie (with 8, without 8): Both meet all five points with nearly the same design: correct discount, VAT and rounding, stable line keys, moving and removing, and a snapshot comparison that handles edits made during a save.

The differences offset each other:
- **A** reports failed loads and stops hung requests. B's `loadInvoice` stays unchecked, as before. A also restores the old number after invalid input like "1,5", where B keeps the partial 1.
- **B** calls `setStored(null)` after a failed save, so the unsaved notice stays correct when the server's state is unknown. In A, reverting the edits after a timeout hides the notice, though the server may have stored them.

B is leaner, while A adds a timeout and more tests. Neither gap would matter much in ordinary use.
- tie (with 8, without 8): Both meet all five points with nearly the same design: running discount sums, rows keyed by `line.id`, a snapshot comparison for "Unsaved changes", and save errors shown.

Two differences offset each other:
- **After a failed save:** A calls `setStored(null)`, so the notice stays until a save succeeds. B keeps the old `saved`. If a save times out but the server stored it, and the user then reverts the edit, B wrongly shows nothing unsaved. This is rare.
- **Failed load:** B checks `response.ok` and shows an error. A's `loadInvoice` still ignores failures, as before, so the page can stay on "Loading..." or crash.

B adds an unrequested 10 s timeout and a small `lines.ts`, but also more tests. A is leaner. Neither difference would matter much to the requester.

Pair 2, judge: tie.
- tie (with 8, without 8): Both meet all five points with nearly the same design: running-sum discounts, rounded VAT, line.id keys, immediate number hand-over, and a check of the save response including 409. Edits made during a save stay marked as unsaved in both.

A also handles failed loading and adds a request timeout. In B, a hung save keeps the Save button disabled (`disabled={saving}`), and a failed load stays on "Loading...", as before. A also tests moving and saving.

B is smaller and more exact on 409: it keeps `stored`, while A's `setSavedInvoice(null)` leaves "Unsaved changes" showing even after edits are undone. A's extras go partly beyond the request.

These differences are small and offset each other.
- tie (with 8, without 8): Both meet all five points with nearly the same design: running sums for discounts, rounded VAT, line ids as keys, number fields that report at once, and "Unsaved changes" from a JSON comparison that also covers running and failed saves. Both report a 409 and other save errors.

Two differences remain, and they offset each other. B also handles a failed load and a hanging request (`loadInvoice` checks `response.ok`, `AbortSignal.timeout`), while A stays on "Loading..." or crashes, as before. A is plainer: B adds an unrequested 15 s timeout, unused `cause` values, and separate `lines.ts` and `readNumber.ts` files, though it tests them. After a 409, B's `setSavedInvoice(null)` keeps "Unsaved changes" even if edits are reverted, which is minor.

## Were the sides equal

- react-architecture/shelf-planner 1, run beab0914: outside its folder: Glob C:/Program Files (x86)/Microsoft
- react-architecture/shelf-planner 1, run beab0914: outside its folder: Glob C:/Program Files/Google
- react-architecture/shelf-planner 2, run 9fa6443d: outside its folder: Read ~/AppData/Local/Temp/planner-FRx6ik/shot.png
- react-architecture/shelf-planner 2, run 9fa6443d: outside its folder: Write C:/Dev/skeleton-evals/runs/9fa6443d/e2e-scratch.mjs
- react-architecture/shelf-planner 2, run 87c382a7: outside its folder: Glob C:/Program Files (x86)/Microsoft/Edge/Application
- react-architecture/shelf-planner 2, run 87c382a7: outside its folder: Write ~/AppData/Local/Temp/claude/C--Dev-skeleton-evals-runs-87c382a7-project/172c0fa0-78c0-4e2a-b290-000cec063735/scratchpad/e2e.mjs
- react-architecture/shop-dashboard 1, run 0f98a0e4: outside its folder: Write ~/AppData/Local/Temp/dash-check/drive.mjs
- react-architecture/shop-dashboard 1, run 0f98a0e4: outside its folder: Write ~/AppData/Local/Temp/dash-check/mutate.mjs
- react-architecture/shop-dashboard 2, run eb217615: outside its folder: Glob C:/Program Files (x86)/Microsoft
- react-architecture/shop-dashboard 2, run eb217615: outside its folder: Glob C:/Program Files (x86)/Microsoft/Edge/..
- react-architecture/shop-dashboard 2, run eb217615: outside its folder: Glob C:/Program Files/Google
- react-architecture/shop-dashboard 2, run eb217615: outside its folder: Read ~/AppData/Local/Temp/claude/bundled-skills/2.1.210/0b5571b16a457d03659a8efe96f84eac/dataviz/references/interaction.md
- react-architecture/shop-dashboard 2, run eb217615: outside its folder: Read ~/AppData/Local/Temp/claude/bundled-skills/2.1.210/0b5571b16a457d03659a8efe96f84eac/dataviz/references/marks-and-anatomy.md
- react-architecture/shop-dashboard 2, run eb217615: outside its folder: Write ~/AppData/Local/Temp/dashboard-check-eb217615/check.mjs
- react-architecture/shop-dashboard 2, run e155fd1e: outside its folder: Glob C:/Program Files (x86)/Microsoft
- react-architecture/shop-dashboard 2, run e155fd1e: outside its folder: Glob C:/Program Files/Google/Chrome
- react-architecture/shop-dashboard 2, run e155fd1e: outside its folder: Read ~/AppData/Local/Temp/claude/bundled-skills/2.1.210/3626d3e22d0750bd14ec5faed3f0eba1/dataviz/references/interaction.md
- react-architecture/shop-dashboard 2, run e155fd1e: outside its folder: Read ~/AppData/Local/Temp/claude/bundled-skills/2.1.210/3626d3e22d0750bd14ec5faed3f0eba1/dataviz/references/marks-and-anatomy.md
- ts-style/call-screen 1, run cbac631e: outside its folder: Glob C:/Program Files
- ts-style/call-screen 1, run cbac631e: outside its folder: Glob C:/Program Files (x86)
- ts-style/call-screen 1, run cbac631e: outside its folder: Glob C:/Program Files (x86)/Microsoft
- ts-style/call-screen 1, run cbac631e: outside its folder: Write ~/AppData/Local/Temp/cbac631e-e2e.mjs
- ts-style/call-screen 1, run 4d8df6cc: outside its folder: Read ~/AppData/Local/Temp/claude/C--Dev-skeleton-evals-runs-4d8df6cc-project/73cd3b51-509c-45ff-bf41-329bc4a92a9a/tasks/bqideo68c.output
- ts-style/invoice-editor 1, run 54436af1: outside its folder: Glob C:/Program Files
- ts-style/invoice-editor 1, run 54436af1: outside its folder: Glob C:/Program Files (x86)/Microsoft
- ts-style/invoice-editor 1, run 54436af1: outside its folder: Write ~/AppData/Local/Temp/invoice-check-54436af1.mjs
- ts-style/invoice-editor 1, run 0d502d19: outside its folder: Write C:/Dev/skeleton-evals/runs/0d502d19/ui-check.mjs
- ts-style/invoice-editor 2, run d58be0bc: outside its folder: Glob C:/Program Files (x86)/Microsoft
- ts-style/invoice-editor 2, run d58be0bc: outside its folder: Write ~/AppData/Local/Temp/invoice-e2e-d58be0bc.mjs
- ts-style/invoice-editor 2, run f2b58656: outside its folder: Glob C:/Program Files (x86)/Microsoft/Edge/..
- ts-style/invoice-editor 2, run f2b58656: outside its folder: Read ~/AppData/Local/Temp/claude/C--Dev-skeleton-evals-runs-f2b58656-project/e41e1e3e-7a99-451d-97f9-e08d3c65be80/tasks/bq38r4np4.output

## Cost

16 runs (0 failed), $12.07 at API prices, 85 minutes added up. 16 judgements, $2.73.
