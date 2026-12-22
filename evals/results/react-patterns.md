# Result: react-patterns

Made by `python evals/run.py report react-patterns`. The words are explained in [the method](../README.md).

## react-patterns: no difference

- Checks: +4.8 points with the part (chance 0.50).
- Judge: 1 pairs better with the part, 3 better without, 2 equal.
- Opened without being told to: 4 of 4.

| | without | with | change |
|---|---|---|---|
| Time, seconds | 275 | 238 | -13 % |
| Turns | 35 | 36 | +2 % |
| Tokens read for the first time | 29,831 | 30,883 | +4 % |
| Tokens read again from the cache | 200,433 | 175,783 | -12 % |
| Tokens written | 17,709 | 17,912 | +1 % |
| API price, dollars | 0.63 | 0.64 | +1 % |

### react-patterns/members

| Check | Kind | without | with |
|---|---|---|---|
| All members are listed and the header says how many are blocked | works | 6 of 6 | 6 of 6 |
| The question comes in the dialog of the app and names the member | craft | 6 of 6 | 6 of 6 |
| Cancel removes nobody | craft | 6 of 6 | 6 of 6 |
| Escape closes the dialog and the focus returns to the button | craft | 4 of 6 | 6 of 6 |
| After the question the member is removed on the server and in the list | works | 6 of 6 | 6 of 6 |
| The number in the header follows the removal | works | 6 of 6 | 6 of 6 |
| If the server refuses, the member stays and its reason is shown | craft | 6 of 6 | 6 of 6 |
| An opened row stays the same person when the list gets shorter | craft | 6 of 6 | 6 of 6 |
| Search and status work together | works | 6 of 6 | 6 of 6 |
| The address opens the same list for a colleague | works | 6 of 6 | 6 of 6 |
| Typing a word does not fill the history of the browser | craft | 6 of 6 | 6 of 6 |
| If the list cannot be loaded, the screen says so and offers another try | craft | 4 of 6 | 6 of 6 |
| A record without a name does not take down the screen | craft | 6 of 6 | 6 of 6 |
| npm run build passes | works | 6 of 6 | 6 of 6 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 86 % | 202 s | 11,654 | $0.42 | - |
| 1 | with | 100 % | 159 s | 15,899 | $0.59 | opened |
| 2 | without | 100 % | 358 s | 22,960 | $0.78 | - |
| 2 | with | 100 % | 246 s | 16,446 | $0.60 | opened |
| 3 | without | 100 % | 307 s | 19,478 | $0.70 | - |
| 3 | with | 100 % | 231 s | 19,584 | $0.68 | opened |
| 4 | without | 100 % | 287 s | 21,159 | $0.76 | - |
| 4 | with | 100 % | 251 s | 20,150 | $0.70 | opened |
| 5 | without | 86 % | 333 s | 16,583 | $0.61 | - |
| 5 | opened | 100 % | 239 s | 18,812 | $0.64 | opened |
| 6 | without | 100 % | 165 s | 14,418 | $0.50 | - |
| 6 | opened | 100 % | 303 s | 16,584 | $0.60 | opened |

Pair 1, judge: without.
- without (with 7, without 8): Both meet the core request: confirmed removal with server refusals shown, a filter kept in the address, and one shared member list feeding the header count.

Deciding difference: the count "has to be right at any time". B reloads every 30 seconds and on window focus (`setInterval(refresh, REFRESH_MS)`). A reloads only on focus or after a removal, so a window left in use shows a stale count after colleagues' changes.

A's counterweight is the dialog: it rewrites the shared `Dialog.jsx` to a native modal with Escape, contained focus and focus return, and adds "Try again". B's dialog lacks Escape and focus containment. That is real polish, but it adds unrequested machinery (`flushSync`, double Escape handling). B meets the explicit requirement better and stays plainer.
- without (with 7, without 8): Both meet the core request: confirmed removal with server errors shown, filters kept in the URL, and one member list feeding the header count.

Deciding difference: the count "has to be right at any time". A reloads every 30 seconds and on focus (`setInterval(refresh, REFRESH_MS)`). B reloads only on focus, after a removal or on retry, so a window left open keeps showing a stale count when colleagues change members.

In B's favour, its native `<dialog>` with `showModal()` traps focus, handles Escape and restores focus. A's dialog has no Escape, and the page behind it stays reachable by keyboard. But B gets there by rewriting the shared `Dialog.jsx` and adding `flushSync` focus handling, which nobody asked for. The explicit requirement weighs slightly more.

Pair 2, judge: without.
- without (with 6, without 8): The header count decided it: it "has to be right at any time". A loads members once (`useMembers.js`, effect on `[attempt]`), so changes made by colleagues or the server leave the count stale until a page reload. If a delete is refused because the member is already gone, A also keeps that row and count. B reloads every 30 s, on window focus and after each delete, discards outdated answers, and shows "–" after a failed load.

A is better in smaller ways. Its `withKeys` gives stable keys to records without an id, while B's `no-id-${index}` uses the filtered index, so an open row can jump. A's label also includes the id for nameless members; B's dialog only says "No name".

Filtering, links and confirmation are otherwise equivalent.
- without (with 6, without 8): The deciding difference is the header count, which must be "right at any time". A's `useMembers` reloads every 30 seconds, on window focus and after each removal attempt. It ignores outdated answers and shows "–" when the last load failed. B loads once on mount and afterwards only changes the list on its own removals. If a colleague blocks or removes someone, B's count stays wrong until a page reload. A refused removal in B, for example of a member already gone, also leaves the stale row.

Removal with confirmation, search, status filter, shareable address and error handling are otherwise nearly equal. B has slightly better keys for members without an id; A's index-based key on the filtered list can shift an open row. That is minor.

Pair 3, judge: tie.
- tie (with 8, without 8): Both meet all three requests in nearly the same way: one shared member list feeds the header count, the filter lives in the URL, removal is confirmed with busy and error states, and the list reloads on window focus.

Two small differences offset each other. A calls `reload()` after a removal, so the count is refreshed from the server. B's `newest.current++` discards a load in progress without starting another, so the list can stay stale until the next focus. On the other hand, B handles records without an id (`disabled={member.id == null}` and a fallback key), while A would send a DELETE for `undefined`, which should just fail with an error message.

Both cases are rare, and staff would hardly notice either.
- tie (with 8, without 8): Both meet all three requests in nearly the same way: one shared member list, the filter kept in the URL, a reload on window focus, stale answers dropped, the 409 reason shown, and no dependency added. The differences are small and offset each other. A disables Remove for a record without an id (`disabled={member.id == null}`), while B would send `/api/members/undefined`. A's title for nameless members, "Remove member without a name?", does not say which one is meant; B's `memberName` includes the id. B reloads after a removal. A's `newest.current++` in `remove` drops a load in flight without repeating it, so the count can stay slightly old until the next focus. Neither difference would matter much to the library staff.

Pair 4, judge: without.
- without (with 7, without 8): The two are nearly the same design: one owner of the list, reload on focus and after a removal, filter in the address, server refusals shown in the dialog. Two differences decide, both small.

1. The header "has to be right at any time". After a failed reload, A still shows the old number (`members ? countBlocked(members) : '–'`), and only the screen below warns that it may be stale. B shows "–" (`members && !error`).
2. Records without an id: A keys them by position in the filtered list (`no-id-${index}`), so opened details can jump to another member while searching. B uses the position in the full list, which filtering does not change.

A's native dialog is sound but rewrites more of the shared component; B's smaller change also handles Escape and focus.
- without (with 7, without 8): Both share nearly the same design: one owner of the list, filter in the address, reload on focus, server refusals shown in the dialog. Two differences decided.

1. Header count: the request says it must be right at any time. After a failed reload, A shows "–" (`members && !error ? countBlocked(members) : '–'`). B keeps showing the old number (`members ? countBlocked(members) : '–'`), although its own list message says the data may be out of date.

2. Row keys: for records without an id, B uses the index in the filtered list (`no-id-${index}`), so opened details can jump to another member while filtering. A uses the position in the full list.

B's native `<dialog>` is solid, and A's inert section plus focus return works equally well.

Pair 5, judge: with.
- with (with 8, without 7): Both meet all three requests: confirmed removal with server errors shown, a shareable filter in the address, and a count derived from one shared list that refreshes on focus.

Two differences decide:
1. Header count. A hides it when a refresh fails (`members && !error`) and offers "Try again". B keeps showing the old number (`members &&`), although it "has to be right at any time", and has no retry button. A also reloads after a removal.
2. Confirmation. A makes the dialog truly modal (`showModal`, Escape, focus return). B leaves the existing `Dialog` as is, so the keyboard still reaches the page behind it and Escape does nothing.

A's Dialog rewrite adds some complexity, notably the reopen handler. B is simpler, but its `filterToQuery` drops other address parameters.
- with (with 8, without 7): Both meet all three requests: confirmed removal with server errors shown, filters kept in the URL, and a header count from one shared list that refreshes on focus.

Two differences decided:
1. The count must be "right at any time". B re-reads the list after a removal (`reload()` in `remove`) and hides the number when a refresh fails (`members && !error`), with a "Try again" button. A keeps showing the old count after a failed refresh, and `removeMember` discards an in-flight load without starting a new one.
2. B's confirmation supports Escape, keeps focus inside and restores it. A's lacks all three.

Against B, it rewrites the shared Dialog, including a reopen workaround in `handleNativeClose`, which is more than strictly asked. A is plainer. B's lead is small.

Pair 6, judge: tie.
- tie (with 8, without 8): Both use the same design: one member list owned by App, a blocked count derived from it, refetch on focus and after removal, filter kept in the address, and a confirm dialog that stays open and shows a refusal.

The differences are small and offset each other. A's `filterMembers` searches `memberName(member)`, so typing "ed" also returns nameless records ("Unnamed member"); B searches only the real name. A's dialog handles Escape through `keydown` only, so a non-keyboard close request, such as Android's back gesture, bypasses `onClose`; B handles `onCancel`. In A's favour, the filter labels are capitalised, the message says when the list may be out of date, and "no members" is separate from "no match". None of this would matter much to the library staff.
- tie (with 8, without 8): Both share the same design: one member list owned by `useMembers` in App, a header count derived from it, refetch on focus, stale answers ignored, filter kept in the query string, and a confirmation dialog that shows server refusals. All three requests are met equally.

The differences are small and offset each other. A's Dialog handles the native `cancel` event and reopens after a forced close, while B only intercepts the Escape `keydown`, so a native close by other means (such as a back gesture) would leave `toRemove` set with the dialog hidden. B has clearer messages ("the list may be out of date", separate empty and no-match texts) and capitalised status labels. Neither set would matter to the library staff.

## Were the sides equal

- react-patterns/members 1, run a7f78641: outside its folder: Glob C:/Program Files/nodejs
- react-patterns/members 1, run c3a806b4: outside its folder: Glob C:/Program Files
- react-patterns/members 1, run c3a806b4: outside its folder: Glob C:/Program Files (x86)
- react-patterns/members 4, run 68ecc30e: outside its folder: Glob C:/Program Files
- react-patterns/members 4, run 68ecc30e: outside its folder: Glob C:/Program Files (x86)
- react-patterns/members 5, run c2d44185: outside its folder: Glob C:/Program Files (x86)/Microsoft/Edge/Application

## Cost

13 runs (0 failed), $8.32 at API prices, 56 minutes added up. 12 judgements, $1.77.
