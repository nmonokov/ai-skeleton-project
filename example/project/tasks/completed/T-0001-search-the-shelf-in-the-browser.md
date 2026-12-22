---
id: T-0001
title: Search the shelf in the browser
domain: catalog
kind: feature
milestone: first sale
touches: ["shop/**", "tests/**"]
branch: task-0001
created: 2026-12-22T10:44:52+02:00
started: 2026-12-22T10:44:55+02:00
finished: 2026-12-22T10:45:00+02:00
---

## Goal

A visitor opens the shop, sees the books on sale and finds one by a part of its title or author.

## Context

- `CLAUDE.md`: Python without packages, money in cents

## Details

- Each word of the query has to occur in title or author; the order does not matter. Letter case is ignored.
- Without a query the newest book comes first, with one the cheapest.
- 20 books on a page. A page number that does not exist shows the nearest page that does.
- Each visitor gets a random token as a cookie at the first request. The cart and the sign-in will need it.
- `python -m shop` starts with a few invented books if the database is empty, and opens port 8000 on this computer only.

| Case | The page says |
|---|---|
| nothing matches | No book on the shelf matches. |
| no book on sale at all | The shelf is empty. |

## Steps

- [x] Create the database with the table of books and the invented ones
- [x] Search by words, sort and cut into pages
- [x] Pick the route of a request apart from the network code, so that tests need no server
- [x] Make the page with search field, books, prices and links to the next page

## Acceptance

- [x] Two words from title and author find the book in either order
- [x] Sold books never appear
- [x] The 21st match stands on the second page
- [x] A query with HTML in it is shown as text
- [x] By hand: the page is readable on a phone without zooming

## Result

The shop opens in the browser: shelf, search, pages of 20 books. `Book` in `shop/catalog.py` is the record every other module uses. A search for "zoe" misses "Zoë", see I-0001.

Commits: task-0001 at 83a88e6
Knowledge: [[catalog/search]]
