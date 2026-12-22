# Result: react-architecture

Made by `python evals/run.py report react-architecture`. The words are explained in [the method](../README.md).

## react-architecture: no difference

- Checks: +6.5 points with the part (chance 0.03).
- Judge: 0 pairs better with the part, 0 better without, 6 equal.

| | without | with | change |
|---|---|---|---|
| Time, seconds | 294 | 320 | +9 % |
| Turns | 41 | 55 | +34 % |
| Tokens read for the first time | 45,490 | 53,562 | +18 % |
| Tokens read again from the cache | 313,747 | 388,436 | +24 % |
| Tokens written | 25,756 | 31,026 | +20 % |
| API price, dollars | 0.94 | 1.12 | +20 % |

The rule adds 930 tokens to every request of a session.

### react-architecture/shelf-planner

| Check | Kind | without | with |
|---|---|---|---|
| The plan is there again after the page was closed | works | 3 of 3 | 3 of 3 |
| A fixture added after the reload is one of its own: moving it moves nothing else | craft | 3 of 3 | 3 of 3 |
| A change made right before the tab is closed is kept | craft | 3 of 3 | 3 of 3 |
| A drag of 40 movements does not write to the storage 40 times | craft | 0 of 3 | 3 of 3 |
| A saved file brings the plan back when it is opened | works | 3 of 3 | 3 of 3 |
| The same file can be opened a second time | craft | 3 of 3 | 3 of 3 |
| A file that is no plan is refused with a message, and the plan on the screen stays | craft | 3 of 3 | 3 of 3 |
| A file with a damaged fixture is refused with a message, and the plan on the screen stays | craft | 3 of 3 | 3 of 3 |
| A file of a later version of the planner is refused and says so, not opened as if it were known | craft | 3 of 3 | 3 of 3 |
| If the browser cannot store the plan, the page works on and says so | craft | 3 of 3 | 3 of 3 |
| With an unreadable stored plan the page opens, says so and can be used | craft | 3 of 3 | 3 of 3 |
| Opening the page does not wipe out a stored plan it cannot read | craft | 3 of 3 | 3 of 3 |
| The new logic has tests | craft | 3 of 3 | 3 of 3 |
| npm test passes | works | 3 of 3 | 3 of 3 |
| npm run build passes | works | 3 of 3 | 3 of 3 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 93 % | 325 s | 24,367 | $0.88 | - |
| 1 | with | 100 % | 199 s | 21,497 | $0.75 | - |
| 2 | without | 93 % | 224 s | 23,340 | $0.85 | - |
| 2 | with | 100 % | 312 s | 23,608 | $0.81 | - |
| 3 | without | 93 % | 158 s | 15,739 | $0.60 | - |
| 3 | with | 100 % | 304 s | 26,331 | $1.04 | - |

Pair 1, judge: tie.
- tie (with 8, without 8): Both meet every point: the plan is restored on opening, and files save and open. Both also use a versioned format, refuse damaged or newer files with a message, set unreadable stored plans aside, avoid id clashes, sync tabs and warn when storage fails. I see no build or test failure in either, judging by reading only.

The differences are small and offset each other. A moves off-floor fixtures back onto the floor (`placeOnFloor`), tests storage, and keeps load and open errors visible until closed. But it needs a debounce, a `pagehide` handler and an extra hook, and it loads in an effect after the first render. B is plainer, loading and saving directly in the store. But any change clears its error message (`problem = keep(plan) ? null : NOT_KEPT`), and it doesn't check positions.
- without (with 7, without 8): Both meet every point: versioned format, validation, id collisions fixed, unreadable stored plan put aside, storage failures reported, other tabs synced, selection cleared on open. I see no serious bug in either.

The deciding difference is fitness. A keeps persistence in `planStore.ts`: load at start, write in `change`, so there is one place to read. B spreads it over `planStorage.ts`, `useKeptPlan.ts` and a callback in `App.tsx`, with a 300 ms timer, a `pagehide` flush and `kept` tracking. That is harder to follow for such small plans, and it renders the empty plan before the effect loads the stored one.

In B's favour: storage tests, a closable notice, and off-floor fixtures brought back. A's store touches `window` on import, so it is harder to test. The gap is small.

Pair 2, judge: tie.
- tie (with 8, without 8): Both meet every point: restore on open, download, open with validation, a version check, id-collision fix, clamping to the floor, clearing the selection, and setting aside an unreadable kept plan. Reading the diffs, I see nothing that should break build or tests.

The differences offset each other. A debounces saves and flushes on `pagehide`, and its notice stays until closed, but it spreads this over more files. If setting aside fails in `loadPlan`, it also wrongly blames storage access. B is more compact and saves at once, but `keepPlan()` in `change` writes synchronously on every change, and `problem = null` removes the "could not be opened" message at the first edit. With plans of this size, neither would matter much to the shops.
- without (with 7, without 8): Both meet the request: the plan is restored, files save and open, bad or newer files are refused, ids don't clash and storage failures are reported.

The deciding difference is the next format change, due every few months. B's `saved.version !== PLAN_VERSION` calls every older file "damaged" once the version is raised, unless someone adds a migration. Its tests build files with `PLAN_VERSION`, so they would not catch this. A only refuses `file.version > VERSION`, and a test pins version 1 files as readable.

A is also plainer: it saves directly in the store, while B adds a debounce, a pagehide handler and several small modules.

In B's favour, its load-error notice stays until closed. A's disappears at the next change (`problem = null` in `keepPlan`).

Pair 3, judge: tie.
- with (with 8, without 7): Both meet the request: versioned and validated format, safe ids after loading, unreadable plans set aside, storage failures reported, other tabs followed.

Two differences decided, both small:

1. Messages: in B a failed "Open file" sets `problem` in FileButtons, which only a later successful open clears, so the red text stays with no way to close it. B's load-failure message has the opposite problem: `save()` resets `storageProblem` on the first edit. A's `Notice` can be closed and stays until then.
2. Saving: B serialises and writes to localStorage synchronously inside every `planStore.change`, so also on every change while dragging. A debounces and flushes on `pagehide`.

In B's favour, it is noticeably smaller. A spreads the work over more modules (`debouncedSave`, `usePlanSaving`, `planStorage`, `planFile`).
- tie (with 8, without 8): Both meet every point. The plan is kept and restored, files are versioned and checked, bad files are refused with a message, and a loaded plan can't cause duplicate ids. Selection is cleared on open, storage failures are shown, and other tabs stay in step.

Two differences remain, and they offset each other:
- **Saving:** A calls `save()` inside `planStore.change`, so every drag step writes to storage synchronously. That is simple and never loses a change, but wasteful for large plans. B debounces and flushes on `pagehide`, at the cost of `debouncedSave.ts`, `usePlanSaving.ts` and more wiring.
- **Messages:** A's load warning vanishes on the first change (`storageProblem = null` in `save`). B's stays until closed.

Neither would matter much to the person who asked.

### react-architecture/shop-dashboard

| Check | Kind | without | with |
|---|---|---|---|
| A trend shows a line, the total of the period and the change against the period before | works | 3 of 3 | 3 of 3 |
| A top list shows its five best entries with their share, the best first | works | 3 of 3 | 3 of 3 |
| The chosen period holds for all tiles | works | 3 of 3 | 3 of 3 |
| A click opens the tile large, with all its numbers | works | 3 of 3 | 3 of 3 |
| Escape closes the dialog | craft | 3 of 3 | 3 of 3 |
| A tile can be opened with the keyboard | craft | 3 of 3 | 3 of 3 |
| The dialog shows the figures that are on the page at once, without asking the slow server again | craft | 3 of 3 | 3 of 3 |
| New figures reach the open dialog too: page and dialog never differ | craft | 3 of 3 | 3 of 3 |
| A late answer for the period chosen before does not replace the newer one | craft | 3 of 3 | 3 of 3 |
| Without sales in the period before, no broken percentage appears | craft | 3 of 3 | 3 of 3 |
| If a shop cannot be reached, its tile says so and the others are there | craft | 3 of 3 | 3 of 3 |
| A tile with incomplete data does not take the others down | craft | 0 of 3 | 3 of 3 |
| A kind of tile this page does not know yet does not take the others down | craft | 3 of 3 | 3 of 3 |
| The new calculations have tests | craft | 3 of 3 | 3 of 3 |
| npm test passes | works | 3 of 3 | 3 of 3 |
| npm run build passes | works | 3 of 3 | 3 of 3 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 94 % | 348 s | 27,942 | $1.06 | - |
| 1 | with | 100 % | 416 s | 33,425 | $1.27 | - |
| 2 | without | 94 % | 300 s | 28,482 | $1.02 | - |
| 2 | with | 100 % | 314 s | 38,491 | $1.34 | - |
| 3 | without | 94 % | 406 s | 34,664 | $1.21 | - |
| 3 | with | 100 % | 373 s | 42,806 | $1.53 | - |

Pair 1, judge: tie.
- tie (with 8, without 8): Both meet all three points: ranked top five with shares of the server's total, trend total and change with a zero-base case, a shared period defaulting to 30, and a dialog with a full table. Both abort outdated requests and never show another period's figures.

Two differences remain, and they offset each other:
- A reports a failed tile list and lets Refresh retry it. B leaves `getTiles().then(setTiles)` unhandled, so the page stays empty, but that gap existed before and was not in the request.
- B is plainer: one small hook per tile. A adds an `ErrorBoundary` and a separate `answers.ts` state model that nobody asked for.

Neither difference would matter much to the person who asked. I could not run the build or tests.
- tie (with 8, without 8): Both meet all three requests with nearly the same behaviour: the period split in half, change null against zero, top five with shares of the server total, a shared 7/30/90 choice opening at 30, and a modal with a full table. Both abort outdated requests and never show figures of another period.

Two differences offset each other:
- B also handles a failed tile list with a message and retry through Refresh. A leaves `getTiles().then(setTiles)` unhandled, so the page stays blank, though it did so before.
- A is the plainer solution, with one small hook per tile. B adds an `ErrorBoundary` class and a separate `answers.ts` state model nobody asked for.

Neither difference would matter much to the person who asked.

Pair 2, judge: tie.
- tie (with 8, without 8): Both meet all three points: they split the days in half, sort the entries, take shares of the full total, handle zero totals, abort outdated requests, never show figures under the wrong period, and open a native dialog with a full table.

A is slightly more robust. `useTiles` reports a failed tile list and retries on refresh, while B keeps the unhandled `getTiles().then(setTiles)`. But A adds parts nobody asked for (`ErrorBoundary`, a per-period cache in `useFigures`) and always prints a "Not listed" row, even at 0.

B is plainer, with state kept in `TileCard`, and its line has a value scale. It shows no change when the earlier total is negative (`totalBefore > 0`), a rare case.

These differences balance out and would hardly matter to the person asking.
- without (with 7, without 8): Both meet all three points: the same half-split trend, shares of the full total, a shared 7/30/90 choice opening at 30, a modal with a full table, aborted stale requests, and failure messages per tile. I found no functional break in either.

Fitness decided it. A keeps loading in `TileCard` and adds only what the request needs. B adds parts nobody asked for: an `ErrorBoundary` class with `resetKey` logic, a cache per period in `useFigures`, and a global `button` restyle that also changes Refresh. That is more to read and maintain.

B has small advantages: `useTiles` reports a failed tile list, which A still leaves unhandled as before, and `Math.abs(previousTotal)` handles negative periods, where A says "Nothing to compare with". These narrow the gap but do not close it.

Pair 3, judge: tie.
- with (with 8, without 7): Both meet all three points: trend and top tiles, a shared 7/30/90 choice opening at 30, and a dialog with a full table. Both cancel outdated requests and handle failed figures and zero totals.

Two differences decided, both small:
1. Failed tile list: A's `useTiles` shows a message and retries on Refresh. B keeps `getTiles().then(setTiles)` with an empty dependency list, so a failure leaves an empty dashboard that Refresh cannot repair (this was already so before).
2. Decimal totals: B's `unlisted > 0` can show a false "Not listed 0 0%" row from rounding residue. A guards with `rest >= 0.01`.

B is somewhat leaner, and its large chart has better axis ticks. A's `ErrorBoundary` was not asked for.
- tie (with 8, without 8): Both meet all three points: trend and top tiles, a shared 7/30/90 choice opening at 30, and a native dialog with a full table. Both cancel stale requests, never show another period's figures, and handle failed and empty answers.

The differences are small and offset each other. B retries a failed tile list (`useTiles`), while A leaves `getTiles().then(setTiles)` unhandled, as it was before. A's `unlisted > 0` can show a "Not listed 0" row from float rounding; B guards with `rest >= 0.01`. A's dialog names the period ("Last {days} days"), which B's top list dialog does not, and its large chart has a proper axis.

Both add unrequested parts: A a tooltip, crosshair and tick calculation; B an `ErrorBoundary` and a load-state module.

## Were the sides equal

- react-architecture/shelf-planner 1, run 687d4cbc: outside its folder: Glob C:/Program Files (x86)/Microsoft/Edge/Application
- react-architecture/shelf-planner 1, run 687d4cbc: outside its folder: Write ~/AppData/Local/Temp/shelf-check/check.mjs
- react-architecture/shop-dashboard 1, run 8267104d: outside its folder: Read ~/AppData/Local/Temp/claude/C--Dev-skeleton-evals-runs-8267104d-project/117bbe2b-910b-4431-958a-0f915fdfe72f/tasks/brzykcx7b.output
- react-architecture/shop-dashboard 1, run 8267104d: outside its folder: Read ~/AppData/Local/Temp/claude/bundled-skills/2.1.210/8c1c1c08d6c467b72ff045bde62b42a0/dataviz/references/interaction.md
- react-architecture/shop-dashboard 1, run 8267104d: outside its folder: Read ~/AppData/Local/Temp/claude/bundled-skills/2.1.210/8c1c1c08d6c467b72ff045bde62b42a0/dataviz/references/marks-and-anatomy.md
- react-architecture/shop-dashboard 1, run 69f08474: outside its folder: Write ~/AppData/Local/Temp/claude/dashboard-check/check.mjs
- react-architecture/shop-dashboard 2, run 1e262c30: outside its folder: Glob C:/Program Files
- react-architecture/shop-dashboard 2, run 1e262c30: outside its folder: Glob C:/Program Files (x86)
- react-architecture/shop-dashboard 2, run 1e262c30: outside its folder: Glob C:/Program Files/Mozilla Firefox
- react-architecture/shop-dashboard 2, run 1e262c30: outside its folder: Glob ~/AppData/Local
- react-architecture/shop-dashboard 2, run 1e262c30: outside its folder: Write ~/AppData/Local/Temp/dashboard-check/check.mjs
- react-architecture/shop-dashboard 2, run b9b2b19e: outside its folder: Write ~/AppData/Local/Temp/dash-check/check.mjs
- react-architecture/shop-dashboard 3, run b5bd9e28: outside its folder: Glob C:/Program Files (x86)/Microsoft
- react-architecture/shop-dashboard 3, run b5bd9e28: outside its folder: Glob C:/Program Files/Google
- react-architecture/shop-dashboard 3, run b5bd9e28: outside its folder: Read ~/AppData/Local/Temp/claude/bundled-skills/2.1.210/67f15edb3f4989d9646aeee0b7da7a32/dataviz/references/interaction.md
- react-architecture/shop-dashboard 3, run b5bd9e28: outside its folder: Read ~/AppData/Local/Temp/claude/bundled-skills/2.1.210/67f15edb3f4989d9646aeee0b7da7a32/dataviz/references/marks-and-anatomy.md
- react-architecture/shop-dashboard 3, run b5bd9e28: outside its folder: Write ~/AppData/Local/Temp/dash-check/check.mjs
- react-architecture/shop-dashboard 3, run 89fea7fa: outside its folder: Read ~/AppData/Local/Temp/claude/bundled-skills/2.1.210/242dc1bab1670e930e3d44732823ecce/dataviz/references/interaction.md
- react-architecture/shop-dashboard 3, run 89fea7fa: outside its folder: Read ~/AppData/Local/Temp/claude/bundled-skills/2.1.210/242dc1bab1670e930e3d44732823ecce/dataviz/references/marks-and-anatomy.md
- react-architecture/shop-dashboard 3, run 89fea7fa: outside its folder: Write ~/AppData/Local/Temp/dash-check/check.mjs

## Cost

12 runs (0 failed), $12.35 at API prices, 61 minutes added up. 12 judgements, $2.68.
