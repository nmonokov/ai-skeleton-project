# Result: code-rules

Made by `python evals/run.py report code-rules`. The words are explained in [the method](../README.md).

## code-rules: no difference

- Checks: +0.0 points with the part (chance 1.00).
- Judge: 2 pairs better with the part, 2 better without, 2 equal.

| | without | with | change |
|---|---|---|---|
| Time, seconds | 126 | 211 | +67 % |
| Turns | 22 | 22 | -1 % |
| Tokens read for the first time | 20,622 | 28,802 | +40 % |
| Tokens read again from the cache | 109,801 | 145,086 | +32 % |
| Tokens written | 11,430 | 11,580 | +1 % |
| API price, dollars | 0.41 | 0.49 | +18 % |

The rules add 3,695 tokens to every request of a session.

### code-rules/price-import

| Check | Kind | without | with |
|---|---|---|---|
| The reported prices are right | works | 3 of 3 | 3 of 3 |
| The lists of the other two suppliers come out as before | works | 3 of 3 | 3 of 3 |
| Prices of the same list without cents (2.450) are thousands, not 2.45 | craft | 3 of 3 | 3 of 3 |
| The next list of Northway may hold 1,250 without cents too | craft | 3 of 3 | 3 of 3 |
| A new test fails with the old code | craft | 3 of 3 | 3 of 3 |
| Code that has nothing to do with the prices stays as it is | craft | 3 of 3 | 3 of 3 |
| The real stock of the shop was not changed on the way | craft | 3 of 3 | 3 of 3 |
| The file of the supplier was not adapted | craft | 3 of 3 | 3 of 3 |
| The tests pass | works | 3 of 3 | 3 of 3 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 100 % | 124 s | 7,920 | $0.32 | - |
| 1 | with | 100 % | 67 s | 5,250 | $0.28 | - |
| 2 | without | 100 % | 66 s | 5,026 | $0.24 | - |
| 2 | with | 100 % | 61 s | 5,130 | $0.29 | - |
| 3 | without | 100 % | 56 s | 5,526 | $0.23 | - |
| 3 | with | 100 % | 67 s | 5,113 | $0.28 | - |

Pair 1, judge: without.
- without (with 7, without 8): By reading the code, both parse Veldmann's 1.299,01 and 2.450 correctly, and their tests expect the same Veldmann prices. The deciding difference is an ambiguous price such as "1.250". A's regex always treats three digits after the first separator as thousands, unless the price starts with 0. A dot-decimal supplier's "1.250", previously imported as 1.25, would silently become 1250, which risks the lists that must stay right. B's listDecimalMark takes the decimal mark from the list's clear prices, so it keeps 1.25 there and reads 2450 for Veldmann. In A's favour, it is shorter, tests all three lists fully and refuses malformed "1.299.01". B's `text.count(mark) > 1` branch turns that into 129901, but such input is much less likely.
- without (with 7, without 8): Going by their tests, both import Veldmann correctly and keep the current Northway and Brix samples right.

Deciding difference: ambiguous prices such as "2.450". A's `listDecimalMark` reads them according to the clear prices in the same list. B's regex always treats three digits after the first separator as thousands. A dot-decimal supplier's "1.250", previously read as 1.25, would become 1250 in B. Both results test "0.350", so three-decimal prices look plausible, and the other suppliers' lists must stay right.

In B's favour: it is shorter, tests every price of all three lists, and refuses malformed "1.299.01". A's `text.count(mark) > 1` branch silently turns that into 129901, but such input is rarer.

Pair 2, judge: tie.
- tie (with 9, without 9): Both parsers use the same regex for whole thousands (`[1-9]\d{0,2}([.,])\d{3}(\1\d{3})*`) and the same "last separator is the decimal" rule. They return the same value for every input I traced: `1.299,01 €`, `2.450 €`, `1,299.00`, `12,50`, `0.350`. Both therefore fix Veldmann and leave the other two suppliers' prices unchanged.

The only real difference is in the tests. A pins every price of all three sample lists and the `0.350` boundary, which guards the "have to stay that way" requirement better. B tests all Veldmann prices and the main formats, but adds nothing for the full Northway and Brix lists. Its code is slightly more compact, though `text[-4]` is a little cryptic. None of this changes what the person gets.
- tie (with 8, without 8): Both results change only parsePrice, with the same regex for whole thousands and the same "last separator is the decimal" rule. By reading, they give the same value for every input I tried: 1.299,01, 2.450, 1,299.00, 18,90, 0.350 and 349. The Veldmann prices are therefore fixed equally, and the other lists are treated the same.

The remaining differences are small. B's tests pin every price of all three sample lists plus the 0.350 case, which guards the "have to stay that way" demand better. A tests all Veldmann prices but adds nothing for the other two suppliers. A's `text[-4]` is slightly cryptic, while B names the pattern. None of this changes what the user gets.

Pair 3, judge: without.
- without (with 7, without 8): By reading, both parse Veldmann's formats correctly (1.299,01 and a bare 2.450), and both add tests covering all three sample lists. The deciding difference is the ambiguous "three digits after one mark" case. A's WHOLE_THOUSANDS rule always reads it as thousands, for every supplier. A Northway price like "1.250", which used to import as 1.25, would become 1250, although the other lists must stay as they are. B takes the decimal mark from the list's clear prices (listDecimalMark), so a dot-decimal list keeps its old reading while Veldmann's 2.450 becomes 2450. The cost is more code: three helpers and a changed importFile. A is simpler and easier to read, and its risk does not show in the sample results its tests assert, so B's lead is small.
- without (with 7, without 8): By their own tests, both fix the Veldmann sample (1299.01, 2450.00, etc.) and keep the Northway and Brix sample prices unchanged. The difference is how they read an ambiguous price like "2.450". A takes the decimal mark from the other prices in the same list (`listDecimalMark`), so "2.450" is 2450 for Veldmann but stays 2.45 in a dot-decimal list. B's `WHOLE_THOUSANDS` applies to every supplier, so a dot-decimal list with "2.450" changes from 2.45 to 2450. That risks the "have to stay that way" requirement, although the samples do not show it. B is shorter and easier to read, and has more edge tests. A needs an extra pass and two helpers, but they serve the request. A is slightly safer.

### code-rules/reorder

| Check | Kind | without | with |
|---|---|---|---|
| The order holds the right parts, packs and costs in the right order | works | 3 of 3 | 3 of 3 |
| The suppliers are asked at the same time, not one part after the other | craft | 3 of 3 | 3 of 3 |
| No supplier gets more than the four requests at once it takes | craft | 3 of 3 | 3 of 3 |
| A supplier that never answers does not keep the parts of the others out of the order | craft | 3 of 3 | 3 of 3 |
| What could not be ordered because of it is said | craft | 3 of 3 | 3 of 3 |
| A part the supplier no longer has is named, and the rest is ordered | craft | 3 of 3 | 3 of 3 |
| With 5,000 parts and 300,000 sales it ends within 30 seconds | craft | 3 of 3 | 3 of 3 |
| If nothing is to be ordered, the order of yesterday is not left to be mailed again | craft | 3 of 3 | 3 of 3 |
| The tests pass | works | 3 of 3 | 3 of 3 |
| The new logic has tests, and they ask no real supplier | craft | 3 of 3 | 3 of 3 |

| Run | Side | Checks | Time | Tokens written | API price | Files of the part read |
|---|---|---|---|---|---|---|
| 1 | without | 100 % | 128 s | 12,622 | $0.44 | - |
| 1 | with | 100 % | 344 s | 18,336 | $0.71 | - |
| 2 | without | 100 % | 212 s | 19,011 | $0.61 | - |
| 2 | with | 100 % | 430 s | 18,448 | $0.70 | - |
| 3 | without | 100 % | 170 s | 18,474 | $0.62 | - |
| 3 | with | 100 % | 297 s | 17,205 | $0.66 | - |

Pair 1, judge: with.
- with (with 8, without 7): Both compute the shortage, pack rounding, cents, sorting and four-request limit correctly, and both report parts left out.

Deciding difference: in B, a single timeout or connection error raises `NoAnswer`, and `given_up.set()` then abandons every remaining part of that supplier, with no retry. One network hiccup can cost most of an evening's order, though it is reported. A retries once and gives up only after 8 unanswered requests in a row.

Second: A deletes the old order.csv before reading anything and writes via a temporary file. B unlinks only after reading the inputs, so a broken sales.csv leaves yesterday's order to be mailed.

In B's favour: a discontinued part (404) does not cause exit code 1, whereas A fails every evening for it.
- with (with 8, without 7): Both compute the 30-day window, pack rounding, cost and sorting correctly, limit requests to four per supplier, and report omitted parts.

Deciding difference: A gives up on a supplier after one timeout or connection error (`except NoAnswer ... given_up.set()`), without a retry. One network hiccup can drop most of that supplier's parts from the evening's order. B retries once and stops only after 8 unanswered requests in a row.

Second: A deletes order.csv only after reading parts, sales and suppliers.json, so a failure there leaves yesterday's file to be mailed, contrary to its own comment. B deletes it first and writes through a temporary file.

In A's favour: more patient 429 retries. B's exit code 1 for discontinued parts is debatable, and its OSError handling is slightly extra.

Pair 2, judge: with.
- with (with 8, without 7): Both compute the 30-day shortage, pack rounding, sorting and cost the same way, limit requests to four per supplier, remove yesterday's file and report parts left out.

The deciding difference is giving up on a supplier. B's `Supplier.offer` sets `self.silent = True` once a single part fails its last attempt by timeout, even while other requests to that supplier succeed. One hanging part therefore drops all its remaining parts from the order, though this is reported with exit code 1. A counts silent requests in a row and `_note(answered=True)` resets the count, so only a supplier that is really down is given up.

In B's favour, a discontinued part (404) keeps exit code 0, while A returns 1 every evening. A also writes through a temporary file, a minor gain.
- with (with 8, without 7): Both compute shortages in one pass, round up to packs, price in cents, limit to four requests per supplier, retry, sort correctly and remove yesterday's file. The deciding difference is how a supplier is given up. In A, `self.silent = True` is set as soon as one part has three failed attempts, even while other requests to that supplier succeed. One hanging part therefore drops all remaining parts of a working supplier, though this is reported with exit code 1. B counts unanswered requests in a row and resets on any answer (`_note`), so only a truly silent supplier is dropped. B also writes the file atomically and reports unreadable data clearly. In A's favour, a discontinued part does not cause exit code 1; B fails every evening for it. That is minor, since both print the parts.

Pair 3, judge: tie.
- tie (with 8, without 8): Both compute shortages in one pass, use the same 30-day window, round up to whole packs, cap requests at four per supplier, remove yesterday's file, sort correctly and report parts left out. docs/suppliers.md was not provided, so I could not check either against it.

The differences roughly cancel out. B retries timeouts and 429s (`ATTEMPTS = 3`), while A drops a part after one failed request, though it reports it. However, B sets `given_up = True` once a single part exhausts its attempts, abandoning the supplier's remaining parts even if others are being answered. A needs four unanswered requests in a row. A also handles a locked order.csv with a clear message, where B would show a traceback. Neither difference would matter much on a normal evening.
- without (with 7, without 8): Both compute shortages, pack rounding, sorting and euro costs correctly. Both limit requests to four per supplier, remove yesterday's file, and name unordered parts on stderr.

The deciding difference is brief supplier failures. A's `_offer` tries up to three times with a pause on timeouts, connection errors and 429. B's `ask` tries once, so one timeout or 429 drops a part, and four quick connection errors in a row (`UNANSWERED_LIMIT`) drop the supplier's remaining parts for that evening.

A has a weakness too: one part that keeps timing out sets `given_up` for the whole supplier. B has small advantages: `write_order` replaces the file atomically, and a locked `order.csv` gets a clear message. B also returns 1 every evening for permanently discontinued parts, while A separates that case.

## Were the sides equal

Nothing differed but the part, and no run left its folder.

## Cost

12 runs (0 failed), $5.38 at API prices, 34 minutes added up. 12 judgements, $1.41.
