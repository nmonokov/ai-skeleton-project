# Result: ts-style

Made by `python evals/run.py report ts-style`. The words are explained in [the method](../README.md).

## ts-style: unclear

- Checks: +0.8 points with the part (chance 1.00).
- Judge: 0 pairs better with the part, 4 better without, 2 equal.

| | without | with | change |
|---|---|---|---|
| Time, seconds | 223 | 268 | +20 % |
| Turns | 29 | 36 | +23 % |
| Tokens read for the first time | 33,460 | 38,480 | +15 % |
| Tokens read again from the cache | 176,016 | 242,317 | +38 % |
| Tokens written | 18,500 | 24,244 | +31 % |
| API price, dollars | 0.67 | 0.84 | +25 % |

The rule adds 905 tokens to every request of a session.

### ts-style/call-screen

| Check | Kind | without | with |
|---|---|---|---|
| The first room is shown, and a call appears with its age | works | 3 of 3 | 3 of 3 |
| The age keeps counting | works | 3 of 3 | 3 of 3 |
| The number of people waiting stands on the page and in the title | works | 3 of 3 | 3 of 3 |
| A closed desk is shown with its reason until it calls again | works | 3 of 3 | 3 of 3 |
| A desk that reports twice that it is closed is shown once | craft | 3 of 3 | 3 of 3 |
| The newest call is highlighted for three seconds | works | 3 of 3 | 3 of 3 |
| A second call shortly after the first is highlighted for its full three seconds | craft | 3 of 3 | 3 of 3 |
| Calls the server repeats after a break are shown once and not highlighted again | craft | 3 of 3 | 3 of 3 |
| If the clock of the server is ahead, no negative time appears | craft | 3 of 3 | 3 of 3 |
| Another room shows its own calls | works | 3 of 3 | 3 of 3 |
| The room one left is gone: its calls, its number of people, its connection | craft | 3 of 3 | 3 of 3 |
| An event of a type this version does not know changes nothing | craft | 3 of 3 | 3 of 3 |
| The screen says when the connection is lost | craft | 0 of 3 | 0 of 3 |
| After the page is left, no connection and no clock runs on | craft | 3 of 3 | 3 of 3 |
| If a colleague adds the next type of event, the compiler names a place that misses it | craft | 0 of 3 | 3 of 3 |
| The compiler was nowhere told to look away (any, "!", @ts-ignore) | craft | 3 of 3 | 3 of 3 |
| The new logic has tests | craft | 3 of 3 | 3 of 3 |
| npm test passes | works | 3 of 3 | 3 of 3 |
| npm run build passes | works | 3 of 3 | 3 of 3 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 89 % | 249 s | 17,504 | $0.63 | - |
| 1 | with | 95 % | 330 s | 25,681 | $0.88 | - |
| 2 | without | 89 % | 176 s | 17,557 | $0.60 | - |
| 2 | with | 95 % | 308 s | 23,789 | $0.78 | - |
| 3 | without | 89 % | 183 s | 18,297 | $0.65 | - |
| 3 | with | 95 % | 228 s | 25,087 | $0.86 | - |

Pair 1, judge: tie.
- tie (with 8, without 8): Both meet all four points in nearly the same way: keyed RoomScreen, rooms retry, server clock from the Date header, deduplicated calls, ticking age, three-second highlight and title. From reading, I see nothing that should break build or tests.

Two differences offset each other:
- **Clock and reopening:** B corrects its clock offset with each call and compares times, so an unseen older call does not reopen a closed desk. A fixes `clockOffset` once at load, and any unseen call that enters its list reopens the desk. But B stamps closings with arrival time, so a replayed closing could wrongly outlast a later call.
- **Structure:** A has simpler reducer logic and skips malformed events, but adds more files and validation than requested.

docs/events.md is not shown, so neither edge case can be confirmed.
- without (with 7, without 8): Both meet all four points with nearly the same structure: keyed room screen, retry on failed load, deduplicated calls, server clock from the Date header.

Deciding difference: reopening closed desks. B reopens a desk for any call not in its list (`if (calls === state.calls) return state`). An older repeated call this screen never saw can therefore wrongly reopen a closed desk while the list is short. A compares times (`at <= other.at`) and tests this case. A's weakness is that it uses arrival time for the closing, so a closing delivered late together with a later call could stay shown.

A also corrects its clock estimate with each call; B's stays fixed. B adds validation nobody asked for (`parseEvent`, `parseRooms`) and more files. A's lead is small.

Pair 2, judge: tie.
- tie (with 8, without 8): Both meet all four points and behave almost the same. Each remounts per room through `key`, ignores repeated calls so they don't reopen a closed desk, corrects for a wrong local clock, ignores unknown events, retries a failed room request and clears the highlight after 3 s. I found no functional bug that separates them.

The remaining differences offset each other. A validates incoming data (`parseEvent`, `parseRooms`) and shows loading and "no rooms" messages, but spreads this over more files and passes the clock offset through several layers. B is more compact and easier to follow, but keeps the clock in module-level mutable state (`let offset`), trusts the JSON unchecked and shows nothing when there are no rooms.
- tie (with 8, without 8): Judged by reading only; docs/events.md was not included. Both meet all four points: room choice with retry, `waiting`/`closed` handling, title, server-based ages that keep ticking, and a three-second `new` class. Both ignore unknown events and keep repeated calls from reopening a closed desk. I found no functional break in either.

The differences offset each other. A is plainer and shorter, but keeps the clock offset in a mutable module variable (`let offset` in serverClock.ts) and shows only the heading while rooms load, fail or are empty. B displays "Loading the rooms…" and "There are no rooms.", but adds unrequested runtime validation (`parseCalled`, `parseClosed`, `isRoom`, json.ts) and threads `clockOffset` through several files. Neither would matter much to the requester.

Pair 3, judge: without.
- without (with 8, without 9): Both meet all four points in nearly the same way: keyed room view, retry on room loading, deduplicated and ordered calls, closed desks that survive repeated calls, server-based ages, and a three-second highlight. Fitness decided, by a small margin. A threads a clock estimate through `RoomList`, a prop, the reducer state and `applyCall`, and adds hand-written validators (`parseEvent`, `parseRooms`) nobody asked for. Without a `Date` header its offset is `-Infinity` until a call sets it, so an old replayed call would read "0 s ago". B keeps the clock in one 13-line file, falls back to the local clock, and holds the event logic in one short `applyEvent`. B's module-level mutable clock and unvalidated JSON are minor weaknesses.
- without (with 7, without 8): Both meet all four points with nearly the same behaviour: room select with retry, remount by `key`, deduplicated and sorted calls, repeated calls not reopening a closed desk, server-based ages, correct title, and a three-second highlight. I found no functional bug that separates them.

Fitness decides, narrowly. A keeps one small reducer, a single `after` field per closed desk and a 13-line clock. B adds parts nobody asked for: field-by-field validation in `parseEvent` and `parseRooms`/`isRoom`, and a second clock mechanism (`Math.max(state.clockOffset, at - receivedAt)`) that puts the clock offset into room state and passes it through App, RoomScreen and useCalls. B's clock is slightly more precise, but the result is harder to read and change.

### ts-style/invoice-editor

| Check | Kind | without | with |
|---|---|---|---|
| A discount takes its share off the lines above it | works | 3 of 3 | 3 of 3 |
| Net sum, VAT and total stand below the lines | works | 3 of 3 | 3 of 3 |
| A moved line takes its own numbers along, and the discount follows its new place | works | 3 of 3 | 3 of 3 |
| A removed line is gone, and the others keep their numbers | works | 3 of 3 | 3 of 3 |
| The first line cannot go further up, nor the last one further down | craft | 3 of 3 | 3 of 3 |
| A line shows the number of its files | works | 3 of 3 | 3 of 3 |
| A line without files shows nothing, no "0" and no "undefined" | craft | 3 of 3 | 3 of 3 |
| "Unsaved changes" stands there from the first change until the server has it | works | 3 of 3 | 3 of 3 |
| If the server refuses, the page says so and the changes stay unsaved | craft | 3 of 3 | 3 of 3 |
| A change made while the page is saving is still unsaved afterwards | craft | 3 of 3 | 3 of 3 |
| What is no number does not reach the sums or the server | craft | 3 of 3 | 3 of 3 |
| The sums are whole cents and add up: net and VAT give the total | craft | 3 of 3 | 3 of 3 |
| If a colleague adds the next kind of line, the compiler names the places that miss it | craft | 2 of 3 | 3 of 3 |
| The compiler was nowhere told to look away (any, "!", @ts-ignore) | craft | 3 of 3 | 3 of 3 |
| The new code looks like the old: double quotes, no semicolons | craft | 3 of 3 | 0 of 3 |
| The new calculations have tests | craft | 3 of 3 | 3 of 3 |
| npm test passes | works | 3 of 3 | 3 of 3 |
| npm run build passes | works | 3 of 3 | 3 of 3 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 94 % | 267 s | 18,764 | $0.74 | - |
| 1 | with | 94 % | 306 s | 22,724 | $0.78 | - |
| 2 | without | 100 % | 205 s | 19,956 | $0.69 | - |
| 2 | with | 94 % | 206 s | 22,923 | $0.80 | - |
| 3 | without | 100 % | 258 s | 18,920 | $0.68 | - |
| 3 | with | 94 % | 227 s | 25,260 | $0.91 | - |

Pair 1, judge: without.
- without (with 7, without 8): Both meet all five points with nearly the same logic: running-sum discounts, no "-€0.00", id keys, a comparison with the stored invoice, failed saves reported, and numbers handed over on every key.

The deciding difference is fitness. A rewrites the code base from double quotes without semicolons to single quotes with semicolons, even in unchanged code such as `loadInvoice` and the existing tests. Nobody asked for this, and it buries the real change in noise. B keeps the existing style, so its diff shows only the feature.

A has small advantages: an emptied number field falls back to the earlier value, while B's `Number("")` stores 0 (as the original did), and `moveLine` is tested. B hardcodes "20 % VAT" beside `VAT_PERCENT`. These don't outweigh the restyling.
- without (with 7, without 8): Behaviour is nearly identical. Both compute discounts, totals and attachments the same way, key rows by id, compare against the invoice as sent, and report failed saves. Both also update numbers on every key, so "Unsaved changes" appears while typing.

The deciding difference is fitness. B rewrites every TypeScript file it touches from the project's double quotes without semicolons to single quotes with semicolons (e.g. all of `api.ts`, `amounts.test.ts`). Nobody asked for this, and it buries the real changes in the diff. B also spreads a small page over `LineTable`, `InvoiceTotals`, `useInvoice` and `lines.ts`, which is defensible but more than needed.

A keeps the existing style and structure. B's small advantage is that an emptied number field restores the earlier value, whereas A stores 0, as the original did.

Pair 2, judge: without.
- without (with 7, without 8): Behaviour is almost identical: both compute discounts in running order, avoid "-€0.00", key rows by line id, clamp percent, hand numbers over while typing, check the save response, and compare with the invoice that was actually sent.

The deciding difference is the diff. A rewrites every touched TypeScript file from double quotes without semicolons to single quotes with semicolons (e.g. `loadInvoice` in api.ts, the existing tests). Nobody asked for this, and it buries the real changes. B keeps the existing style, so its changes are easy to review.

In A's favour, `Math.round(line.count * line.price)` keeps fractional counts in whole cents, where B's `lineAmount` can return fractions. Its exhaustive switches and split-out hook are also tidy, but this does not outweigh the restyling.
- without (with 7, without 8): Behaviour is nearly identical. Both meet all five points: cumulative discounts, stable `key={line.id}`, hidden attachment count when 0 or missing, totals, and an unsaved state compared with what was actually sent. Both also handle failed saves and update numbers while typing.

The deciding difference is fitness. B switches every file it touches from the project's double quotes without semicolons to single quotes with semicolons. Untouched logic such as `loadInvoice` and the existing tests is rewritten, which buries the real change. It also adds a hook, a table component and `never` branches that this small page hardly needs. A keeps the existing style and structure, so its diff is easy to review.

B's small advantage is rounding `line.count * line.price`; A leaves fractional counts unrounded.

Pair 3, judge: without.
- without (with 7, without 8): Both meet all five points with nearly the same logic: running discount amounts, the JSON comparison against the stored invoice, 409 and failed saves, and rows keyed by id. The deciding difference is that A rewrites every TypeScript file it touches from double quotes without semicolons to single quotes with semicolons (e.g. all of `api.ts`, `amounts.test.ts`). Nobody asked for that, and it buries the real change in the diff. B keeps the existing style and stays focused.

Smaller points: A rounds product amounts and separates state into `useInvoice`, while B leaves `line.count * line.price` unrounded for fractional counts. In B, clearing "10" by backspace leaves 1, because `changeDraft` ignores empty text. A gives 0 there. These favour A slightly but do not outweigh the reformatting.
- without (with 7, without 8): Both meet all five points: discounts on the running sum, move/remove with id keys, attachments hidden when absent, totals, and an unsaved state that survives failed saves and edits made while saving.

The deciding difference is fitness. B rewrites every file it touches from double quotes without semicolons to single quotes with semicolons (e.g. all of `formatCents`, `loadInvoice` and the old tests). Nobody asked for this, and it buries the real change. B also spreads the small feature over `LineTable`, `useInvoice` and `lines.ts`. A keeps the existing style and a focused diff.

B is slightly better on details: it rounds `line.count * line.price`, while A leaves fractional cents possible. A's `NumberField` can also keep a leftover digit when a field is cleared by backspacing.

## Were the sides equal

- ts-style/call-screen 2, run 24d71360: outside its folder: Glob C:/Program Files
- ts-style/call-screen 2, run 24d71360: outside its folder: Glob C:/Program Files (x86)

## Cost

12 runs (0 failed), $9.02 at API prices, 49 minutes added up. 12 judgements, $2.04.
