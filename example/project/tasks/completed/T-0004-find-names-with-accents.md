---
id: T-0004
title: Find names with accents
domain: catalog
kind: fix
milestone: first sale
fixes: [I-0001]
touches: [shop/catalog.py, tests/test_catalog.py]
branch: task-0004
created: 2026-12-22T04:02:40+02:00
started: 2026-12-22T04:02:41+02:00
finished: 2026-12-22T04:02:44+02:00
---

## Goal

A visitor without a special keyboard finds "Zoë" by typing "zoe".

## Context

- [[catalog/search]]
- `shop/catalog.py`

## Steps

- [x] Remove accents in `search_key`
- [x] Test a name with an accent

## Acceptance

- [x] "zoe" finds a book by "Zoë Lindqvist"
- [x] "zoë" finds it too

## Result

`search_key` removes accents, so "zoe" finds "Zoë" and the other way round.

Commits: task-0004 at d7e8e6c
Knowledge: [[catalog/search]]
