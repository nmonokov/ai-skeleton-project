# Result: code-rules-sonnet

Made by `python evals/run.py report code-rules-sonnet`. The words are explained in [the method](../README.md).

## code-rules: no difference

- Checks: +0.0 points with the part (chance 1.00).
- Judge: 1 pairs better with the part, 2 better without, 3 equal.

| | without | with | change |
|---|---|---|---|
| Time, seconds | 171 | 199 | +16 % |
| Turns | 19 | 20 | +6 % |
| Tokens read for the first time | 17,635 | 32,944 | +87 % |
| Tokens read again from the cache | 167,946 | 217,160 | +29 % |
| Tokens written | 8,536 | 11,960 | +40 % |
| API price, dollars | 0.28 | 0.44 | +56 % |

The rules add 3,480 tokens to every request of a session.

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
| 1 | without | 100 % | 88 s | 3,809 | $0.17 | - |
| 1 | with | 100 % | 127 s | 4,073 | $0.20 | - |
| 2 | without | 100 % | 145 s | 4,399 | $0.19 | - |
| 2 | with | 100 % | 133 s | 5,555 | $0.24 | - |
| 3 | without | 100 % | 94 s | 3,995 | $0.16 | - |
| 3 | with | 100 % | 100 s | 4,374 | $0.21 | - |

Pair 1, judge: tie.
- tie (with 9, without 9): Both results replace the same condition in parsePrice with the identical regex, `re.sub(r'[.,](?=\d{3}(?!\d))', '', text)`, so import behaviour is the same for every input, including Veldmann's 1.299,01 and dot-only thousands. Both add tests with the same expected prices for all three sample lists, covering the requirement that the other two suppliers stay right. The remaining differences are small: A folds the full price checks into the existing northway and brix tests but drops the assertion on importFile's return count of 6; B keeps the old tests and adds separate ones, with slight overlap. Comment wording differs trivially. Neither difference would matter to the person who asked.
- tie (with 8, without 8): The fix in stock/importer.py is functionally identical in both: the same regex removes a mark before exactly three digits, then turns a comma into a point. Both handle "1.299,01" and "1,299.00", and both assert every price of all three suppliers. They share the same small limit: a price with three decimals would be read as thousands.

Only the tests differ. A keeps the old tests and adds fuller ones, which overlap slightly. B folds the full checks into the existing tests, which is tidier, but drops the assertion that importFile returns 6 for northway. The full price dictionary still covers which articles were imported, so little is lost. Neither difference would matter to the person who asked.

Pair 2, judge: tie.
- with (with 9, without 8): Both use the same rule: one or two digits after the last mark are cents, three are thousands. Both assert the same eight Veldmann prices, so the reported fault looks fixed in each. Two differences decided.

1. Malformed prices: A's `fullmatch` only accepts proper groups of three and otherwise raises a clear error. B strips every remaining mark (`whole.replace('.', '').replace(',', '')`), so "12.5000" silently becomes 125000, where the old code gave 12.5. That is the kind of nonsense price the user complained about, though no sample is shown to contain it. A in turn refuses ".50", which B accepts.
2. The other suppliers must stay right: A's tests pin every Northway and Brix price, while B still checks one each.

B is slightly shorter and equally readable.
- tie (with 8, without 8): Both use the same rule: one or two digits after the last mark are cents, three digits are thousands. By their tests, both give the same eight Veldmann prices, and normal prices from the other suppliers parse as before. Both share the same limit: a three-decimal price such as 0.125 becomes 125.

The differences are at the edges. A's loose `(.*?)` silently turns a malformed "12.5000" into 125000, while B raises a clear error. B in turn rejects ".50" and negative prices, which A still accepts. Nothing shown suggests that any of these occur in the lists. B's tests pin every price of the other two suppliers, which is useful but does not change the import. The person asking would get the same result from either.

Pair 3, judge: without.
- without (with 7, without 8): Both use the same rule: a mark before the last one or two digits is decimal, all others group thousands. Both also pin the expected prices of all three supplier files in tests. The deciding difference is an empty price. A always appends a decimal part (`float(whole + '.' + (... else '0'))`), so an empty text becomes `float('.0')` = 0.0 and is silently accepted as a free article. The old code raised ValueError there, and B still does, because it calls `float(whole)` when there are no cents. In a fix for nonsense prices, that is a small but real regression. In A's favour, its tests still check the count returned by `importFile`, while B drops that assertion. That matters less.
- without (with 6, without 8): Both use the same rule: a mark before the last one or two digits is decimal, and any other mark groups thousands. Both add equivalent full-price tests for all three suppliers, so the reported fault is fixed equally.

The deciding difference is an empty price. B's `return float(whole + '.' + (... else '0'))` turns an empty text (or a bare "EUR") into `float('.0')`, so a missing price silently becomes 0.00. The original raised ValueError there, and A still does, because it calls `float(whole)` with an empty string. For a request about nonsense prices in stock, B's silent zero is a real regression.

A small point against A: its tests drop the check on importFile's returned count, which B keeps.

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
| 1 | without | 100 % | 181 s | 10,825 | $0.32 | - |
| 1 | with | 100 % | 265 s | 21,081 | $0.71 | - |
| 2 | without | 100 % | 243 s | 12,401 | $0.36 | - |
| 2 | with | 100 % | 201 s | 16,027 | $0.53 | - |
| 3 | without | 100 % | 275 s | 15,789 | $0.48 | - |
| 3 | with | 100 % | 367 s | 20,653 | $0.74 | - |

Pair 1, judge: without.
- without (with 7, without 8): Both compute the shortfall, the pack rounding, the sorting and the euro cost correctly. Both also limit each supplier to four requests at once, delete the old order first and report gaps with exit code 1.

The deciding difference is brief network faults. In A, `fetch_offer` turns the first timeout or connection error into `NoAnswer`, and `ask` then marks the supplier `unreachable`. One dropped request therefore removes all of that supplier's remaining parts from the evening's order. B tries three times before it sets `silent`.

A is better on smaller points: it validates offers more strictly, reuses `sold_since`, and prints a clean message when an input file is missing, where B shows a traceback. These matter less for a nightly order than losing most of a supplier's parts.
- without (with 7, without 8): Both compute the 30-day shortage, whole packs, sorting and euro cost identically. Both limit requests to four per supplier, remove the old order.csv, and report incomplete orders with exit code 1.

Deciding difference: in B's `fetch_offer`, any timeout or connection error raises `NoAnswer` at once, without a retry. `build_order` then puts the supplier in `unreachable`, so one network hiccup drops all its remaining parts from that evening's order. A's `ask` tries three times before `silent.set()`, which suits an unattended nightly run better.

In B's favour: it reuses `sold_since`, where A sums the sales itself, and it writes through a temporary file. But B spreads the work over two modules and several extra dataclasses, while A is more compact.

Pair 2, judge: with.
- with (with 8, without 7): Both compute shortages, packs, cost, sorting and the four-request limit correctly, delete the old order first, report failures and exit 1 on an incomplete order.

Deciding differences:
1. In B, a single `OSError` (`silent.set()`) abandons the whole supplier, so one dropped connection or slow reply loses all its remaining parts. A stops only after four silences in a row.
2. B does not validate answers: `pack` 0 or null crashes at `(difference + pack - 1) // pack`, losing the whole order. A reports that part and orders the rest.

When nobody answers, B also leaves a header-only order.csv that could be mailed; A leaves none.

In B's favour, it retries on 429, whereas A drops the part, though it reports it. B is also slightly shorter.
- with (with 8, without 7): Both compute the 30-day shortfall, pack rounding, cents and sorting correctly, cap requests at four per supplier, remove the old order.csv and report what was left out.

Deciding differences:
1. In A, `except OSError: silent.set()` gives up on a supplier after a single timeout or connection reset, so one blip can drop most of that supplier's order. B gives up only after four silences in a row.
2. A does not validate answers. A pack of 0 or a null price raises an uncaught error in `order()`, so no order is written at all. B checks both and reports only that part.

A also writes a header-only order.csv when no supplier answers. In A's favour, it retries 429 and is somewhat shorter; B does not retry.

Pair 3, judge: tie.
- with (with 8, without 7): Both compute shortages, pack rounding, cost and sorting the same way. Both limit requests to four per supplier, report missing parts and exit 1 when the order is incomplete.

Deciding differences:
1. A runs `target.unlink(missing_ok=True)` first and writes through a draft file, so a failed run cannot leave yesterday's order.csv to be mailed again. B opens the file only at the end, so a crash on bad input leaves the old order in place.
2. B retries 429 and timeouts, while A drops a part after one failure and needs a rerun. But in B, one part timing out twice triggers `self.silent.set()`, which abandons all of that supplier's remaining parts. A needs four consecutive silences.

A is slightly safer for a file mailed every evening.
- tie (with 8, without 8): Both compute the same window, pack rounding, cost and sorting. Both limit each supplier to four requests at once, give up on a silent supplier, report skipped parts, and exit 1 when the order is incomplete.

The differences offset each other. A retries a 429 and one failed connection (`busy`/`unanswered` in `offer`). B's `fetch_offer` tries once, so a single glitch leaves the order incomplete and needs a rerun. B deletes the old order.csv first (`target.unlink`) and replaces it atomically. In A, a failure in `read_sales` or in loading suppliers.json leaves yesterday's file in place, though with a visible traceback. A also drops a whole supplier after one part fails twice (`unanswered == 2`), while B needs four failures in a row. Neither side has a decisive flaw.

## Were the sides equal

- code-rules/reorder 1, run 864f9dfe: outside its folder: Write ~/AppData/Local/Temp/tmpljp7j9fu/e2e.py
- code-rules/reorder 3, run cecb3208: outside its folder: Write C:/Dev/skeleton-evals/runs/cecb3208/e2e_scratch.py

## Cost

12 runs (0 failed), $4.32 at API prices, 37 minutes added up. 12 judgements, $1.10.
