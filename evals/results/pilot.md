# Result: pilot

Made by `python evals/run.py report pilot`. The words are explained in [the method](../README.md).

## react-best-practices: too few pairs for a verdict

- Checks: +0.0 points with the part (chance 1.00).
- Judge: 0 pairs better with the part, 0 better without, 4 equal.
- Opened without being told to: 2 of 2.
- react-best-practices/orders-page is too easy: Claude does it as well without the part.
- react-best-practices/slow-tickets is too easy: Claude does it as well without the part.

| | without | with | change |
|---|---|---|---|
| Time, seconds | 244 | 248 | +1 % |
| Turns | 29 | 40 | +40 % |
| Tokens read for the first time | 26,804 | 32,531 | +21 % |
| Tokens read again from the cache | 173,415 | 238,360 | +37 % |
| Tokens written | 13,160 | 14,939 | +14 % |
| API price, dollars | 0.51 | 0.60 | +19 % |

### react-best-practices/orders-page

| Check | Kind | without | with |
|---|---|---|---|
| The header has a button that opens a table with every order | works | 2 of 2 | 2 of 2 |
| With nothing overdue the title shows neither a badge nor a loose 0 | works | 2 of 2 | 2 of 2 |
| The three lists are requested at the same time | craft | 2 of 2 | 2 of 2 |
| The newest order comes first, with the names of its customer and mechanic | works | 2 of 2 | 2 of 2 |
| The title says "3 overdue" | works | 2 of 2 | 2 of 2 |
| Customers are looked up by key, not by searching the whole list for every order | craft | 2 of 2 | 2 of 2 |
| The search finds by bike and by customer, in any case | works | 2 of 2 | 2 of 2 |
| A key press does not sort all orders again | craft | 2 of 2 | 2 of 2 |
| The export holds the rows that are shown, in orders.xlsx | works | 2 of 2 | 2 of 2 |
| A failed request ends in a message, not in endless loading | craft | 2 of 2 | 2 of 2 |
| npm run build passes | works | 2 of 2 | 2 of 2 |
| exceljs is not part of what everybody loads at the start | craft | 2 of 2 | 2 of 2 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 100 % | 135 s | 9,635 | $0.39 | - |
| 1 | with | 100 % | 97 s | 8,858 | $0.39 | bundle-conditional.md, rendering-content-visibility.md, rerender-transitions.md |
| 2 | without | 100 % | 214 s | 12,667 | $0.46 | - |
| 2 | opened | 100 % | 178 s | 16,692 | $0.67 | async-parallel.md, bundle-conditional.md, bundle-dynamic-imports.md, bundle-preload.md, js-index-maps.md, js-tosorted-immutable.md, rendering-conditional-render.md, rendering-content-visibility.md, rerender-memo.md, rerender-transitions.md |

Pair 1, judge: tie.
- tie (with 9, without 9): Both results use the same design: parallel loading, Map lookups for names, newest-first sort, deferred search with a memoised table, overdue count in the title, and a lazy exceljs import that exports the shown rows with correct local dates. Load errors, export errors and empty results are handled the same way. The remaining differences are small. A breaks date ties by id, shows "-" for a missing customer or mechanic, and uses a fixed table layout so columns do not jump while filtering. B makes the Excel header row bold and leaves missing names blank. None of these would matter much to the person who asked. I cannot check docs/api.md, but both rely on the same endpoints and fields, so any mismatch would affect them equally.
- tie (with 8, without 8): Both results share the same structure: parallel loading, Map lookups for names, newest-first sorting, a deferred search filter, an overdue count in the title, a lazy exceljs import, and loading, error and empty states. Both export the filtered rows with real dates and numeric totals. No line in either diff points to a broken requirement. The differences are minor. B adds an id tie-breaker to the sort, shows "-" for missing names, and uses a fixed table layout so columns do not jump while filtering. A makes the Excel header row bold. None of these would matter much to the person who asked. docs/api.md is not shown, so I cannot check field names or paging, but both make identical assumptions there.

Pair 2, judge: tie.
- tie (with 8, without 8): Both results use the same design: parallel fetches, Map lookups, newest-first sort, deferred filtering over memoised rows, an overdue count in the title, and a lazily loaded exceljs export of the filtered rows with local-day dates. API use, App.jsx and the sheet columns match, so any misreading of the docs would affect both.

The differences are small. A disables export when nothing is shown and delays `revokeObjectURL`; B revokes right after `link.click()`, which is slightly less safe in some browsers. A formats with the browser locale, while B hardcodes 'en'. A labels missing mechanics "Unassigned"; B shows a dash and exports a blank cell. None of this would matter noticeably to the person who asked.
- tie (with 8, without 8): The two results are nearly the same in design and behaviour: parallel loading, Map joins, newest-first sort, deferred search over customer and bike, overdue count in the title, lazy-loaded exceljs, and export of the filtered rows with the date kept on its local day. Any misreading of docs/api.md, which I cannot see, would affect both equally.

The remaining differences are small. B revokes the blob URL after a delay, while A calls `URL.revokeObjectURL(url)` right after `link.click()`, which normally works. B also disables export when no rows are shown and labels missing mechanics "Unassigned"; A shows a dash and exports a blank. A's code is slightly more compact. None of this would matter to the person who asked.

### react-best-practices/slow-tickets

| Check | Kind | without | with |
|---|---|---|---|
| All tickets are shown, the newest first, with agent and time as before | works | 2 of 2 | 2 of 2 |
| The search finds titles and agents and marks the found text | works | 2 of 2 | 2 of 2 |
| Ticks can be set and removed, are counted, and survive a search | works | 2 of 2 | 2 of 2 |
| Hiding the agents works at once and is remembered | works | 2 of 2 | 2 of 2 |
| The narrow layout still starts below 800 pixels | works | 2 of 2 | 2 of 2 |
| Refresh shows changed tickets, and the search finds their new text | works | 2 of 2 | 2 of 2 |
| One tick renders a few rows, not all | craft | 2 of 2 | 2 of 2 |
| Dragging the window edge renders no rows while the layout stays the same | craft | 2 of 2 | 2 of 2 |
| A key press does not search the agent list for every ticket | craft | 2 of 2 | 2 of 2 |
| A key press does not read the stored settings for every row | craft | 2 of 2 | 2 of 2 |
| exceljs is not part of what everybody loads at the start | craft | 2 of 2 | 2 of 2 |
| The three requests at the start run at the same time | craft | 2 of 2 | 2 of 2 |
| The report is still saved under the name that was typed | works | 2 of 2 | 2 of 2 |
| npm run build passes | works | 2 of 2 | 2 of 2 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 100 % | 380 s | 15,147 | $0.61 | - |
| 1 | with | 100 % | 147 s | 11,168 | $0.46 | opened |
| 2 | without | 100 % | 248 s | 15,191 | $0.56 | - |
| 2 | opened | 100 % | 568 s | 23,039 | $0.89 | async-parallel.md, bundle-dynamic-imports.md, bundle-preload.md, rendering-content-visibility.md, rerender-derived-state.md, rerender-memo.md, rerender-transitions.md |

Pair 1, judge: tie.
- tie (with 9, without 9): Both apply essentially the same fix: parallel requests, lazy ExcelJS preloaded when the dialog opens, memoised index/sort/filter, deferred search, Set selection, memoised rows with a stable toggle, a shared date formatter and a boolean resize hook. Behaviour appears preserved equally in both. The only real difference is the resize hook. A adds `useNarrow.js` and its diff does not remove `useWindowWidth.js`, whose import it drops from TicketList, so that file is probably left unused. B rewrites the hook in place as `useWindowNarrowerThan(limit)`, leaving no leftover, but the file name no longer matches its export. Any other importer of the old hook would break, though none is visible. Neither point would matter to the person who asked.
- tie (with 9, without 9): Both apply essentially the same fix: parallel requests in App.jsx, ExcelJS loaded on demand, a memoised index, sort and filter, a deferred search, Set-based selection, memoised rows with a stable toggle, a shared date formatter that handles invalid dates, and a resize hook that re-renders only when the limit is crossed. Each reported symptom is addressed and the behaviour is preserved in both.

The only real difference is the resize hook. A rewrites useWindowWidth.js in place, leaving a filename that no longer quite matches its export. B adds useNarrow.js, and its diff shows no removal of useWindowWidth.js, which TicketList no longer imports, so it may be left as dead code. Neither point would matter to the person who asked.

Pair 2, judge: tie.
- tie (with 9, without 9): Both results find and fix the same causes in nearly the same way: parallel requests, ExcelJS loaded on demand, a memoised index, sort and filter, a Map for agents, a Set for the selection, memoised rows with a stable `onToggle`, one shared date formatter, a deferred search, and resize renders only when 800px is crossed.

The differences are small. In `ReportDialog`, A guards only the library load and uses an `open` ref. B guards the whole save and resets the ref in `cancel`. Both handle cancel, retry and load errors correctly. For width, A uses a selector with `useSyncExternalStore`, while B uses a plain boolean hook. Both work and read clearly. Neither difference would matter to the person who asked.
- tie (with 9, without 9): Both apply the same fixes: parallel requests in App.jsx, ExcelJS loaded on demand, memoised index and sort, agent Map, selection Set, deferred search, memoised rows with a stable onToggle, one shared date formatter, and a resize hook that re-renders only when 800px is crossed. The differences are small. A's save() blocks repeat clicks for the whole save and drops a cancelled one through the `saving` ref. B guards only the ExcelJS load and uses a mounted ref, so a second click during writeBuffer can still download twice, as in the original. The resize hooks (useState with effect versus useSyncExternalStore) are equally effective. Both add a similar, justified load error message. I found no regression in either that the user would notice.

## Were the sides equal

- react-best-practices/orders-page 1, run 1484170f: outside its folder: Glob C:/Program Files/nodejs
- react-best-practices/orders-page 2, run ba8e5562: outside its folder: Glob C:/Program Files (x86)/Microsoft
- react-best-practices/orders-page 2, run ba8e5562: outside its folder: Glob C:/Program Files/Google
- react-best-practices/orders-page 2, run ba8e5562: outside its folder: Glob C:/Users
- react-best-practices/slow-tickets 2, run 1ca34193: outside its folder: Read ~/AppData/Local/Temp/claude/C--Dev-skeleton-evals-runs-1ca34193-project/229aeae9-6c83-47fd-93c2-90751abf87cc/tasks/b570squec.output
- react-best-practices/slow-tickets 2, run 1ca34193: outside its folder: Write ~/AppData/Local/Temp/desk-perf/measure.mjs

## Cost

8 runs (0 failed), $4.44 at API prices, 33 minutes added up. 8 judgements, $0.73.
