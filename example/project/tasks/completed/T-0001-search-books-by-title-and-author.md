---
id: T-0001
title: Search books by title and author
domain: catalog
kind: feature
milestone: first sale
touches: [shop/catalog.py, tests/test_catalog.py]
branch: task-0001
created: 2026-12-22T04:02:24+02:00
started: 2026-12-22T04:02:25+02:00
finished: 2026-12-22T04:02:28+02:00
---

## Goal

A visitor finds a book by a part of its title or author.

## Context

- `shop/`

## Steps

- [x] Describe a book as data
- [x] Search titles and authors
- [x] Test the search

## Acceptance

- [x] A part of a title finds the book
- [x] A part of an author's name finds the book
- [x] Sold books are not shown

## Result

Visitors search unsold books by a part of the title or the author. `Book` in `shop/catalog.py` is the record every other module uses.

Commits: task-0001 at 161ee85
Knowledge: [[catalog/search]]
