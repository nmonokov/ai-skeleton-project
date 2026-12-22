---
title: Search
summary: "How a visitor finds a book, and what counts as a match."
domain: catalog
owns: [search, shelf, book record]
sources: [shop/catalog.py]
tasks: [T-0001, T-0004]
---

## What it is

The shelf shows the books on sale, page by page. A visitor narrows it with words from title or author.

## How it works

`search` in `shop/catalog.py` reads the unsold books and compares each word of the query with title and author. Both sides
go through `search_key`, which removes accents and letter case. `search` returns a `Shelf`: the books of one page and the
counts the page shows. `PAGE_SIZE` is 20.

## Reuse

Compare any text a visitor types through `search_key`:

```python
search_key(query) in search_key(book.title)  # shop/catalog.py
```

## Decisions

- A book is one copy, not a product with a stock: used books differ in condition and price.
- The search walks through all books in Python. A few thousand need no index.
- Cheapest first with a query, newest first without: a visitor who searches compares, one who browses looks for news.
