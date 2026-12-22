---
title: Search
summary: "How a visitor finds a book, and what counts as a match."
domain: catalog
owns: [search, book record]
sources: [shop/catalog.py]
tasks: [T-0001, T-0004]
---

## What it is

A visitor types a part of a title or a name and gets the matching books, cheapest first.

## How it works

`search` in `shop/catalog.py` compares the query with title and author of each unsold book. Both sides go through
`search_key` first, which
removes accents and letter case.

## Reuse

Compare any text a visitor types through `search_key`:

```python
search_key(query) in search_key(book.title)  # shop/catalog.py
```

## Decisions

- A book is one copy, not a product with a stock: used books differ in condition and price.
- The search walks through the list in memory. A few thousand books need no index.
