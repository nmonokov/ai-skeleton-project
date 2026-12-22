---
id: T-0009
title: Show the condition of a book
domain: catalog
kind: feature
milestone: first sale
touches: [shop/catalog.py, shop/pages.py, shop/store.py, "tests/**"]
created: 2026-12-22T10:45:40+02:00
---

## Goal

A visitor knows before buying how worn a copy is, and can leave out what is too worn.

## Context

- [[catalog/search]]
- `shop/store.py`: the table of books and the samples
- `shop/pages.py`: `shelf`

## Details

| Condition | Explanation on the page |
|---|---|
| like new | No marks. Could be a gift. |
| good | Read once or twice, clean pages. |
| worn | Creased back, a name on the first page, all pages there. |
| reading copy | Notes or stains. For reading, not for the shelf. |

- The books already in the database get "good"; the owner corrects them later.
- The filter is one list, "At least": each choice includes the better ones. It is kept when the page is turned and when a new
  word is searched.
- The order of a search stays by price. Condition does not change it.
- The explanation opens with a tap on the word; a hint that needs a mouse is not enough.

## Steps

- [ ] Add the condition to the table without losing the books of an existing file
- [ ] Filter the search by it
- [ ] Show the word, its explanation and the filter on the shelf and in the cart

## Acceptance

- [ ] A shop file from before the change opens, and its books are "good"
- [ ] "At least good" shows "like new" and "good", also on the second page
- [ ] A condition that does not exist in the address is ignored
- [ ] By hand: the explanation opens on a phone and with the keyboard alone
