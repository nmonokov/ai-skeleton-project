---
id: T-0004
title: Find names with accents
domain: catalog
kind: fix
milestone: first sale
fixes: [I-0001]
touches: [shop/catalog.py, tests/test_catalog.py]
branch: task-0004
created: 2026-12-22T10:45:24+02:00
started: 2026-12-22T10:45:26+02:00
finished: 2026-12-22T10:45:29+02:00
---

## Goal

A visitor without a special keyboard finds "Zoë" by typing "zoe".

## Context

- [[catalog/search]]
- `shop/catalog.py`: `search_key`

## Steps

- [x] Write the test that fails today
- [x] Remove accents in `search_key`

## Acceptance

- [x] "zoe" finds a book by "Zoë Lindqvist"
- [x] "ZOË" finds it too

## Result

`search_key` removes accents, so "zoe" finds "Zoë" and the other way round.

Commits: task-0004 at 40b2f4b
Knowledge: [[catalog/search]]
