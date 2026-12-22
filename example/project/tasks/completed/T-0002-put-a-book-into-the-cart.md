---
id: T-0002
title: Put a book into the cart
domain: cart
kind: feature
milestone: first sale
depends_on: [T-0001]
touches: [shop/cart.py, tests/test_cart.py]
branch: task-0002
created: 2026-12-22T04:02:24+02:00
started: 2026-12-22T04:02:30+02:00
finished: 2026-12-22T04:02:34+02:00
---

## Goal

A visitor collects books in a cart and sees what they cost together.

## Context

- `shop/catalog.py`

## Steps

- [x] Add and remove a book
- [x] Add up the prices in cents
- [x] Test the cart

## Acceptance

- [x] The same book cannot be added twice
- [x] The total is right after a book is removed

## Result

A cart takes each copy once and adds up the prices in cents. Two visitors can still hold the same copy, see I-0002.

Commits: task-0002 at 8b6afb6
Knowledge: [[cart/cart]]
