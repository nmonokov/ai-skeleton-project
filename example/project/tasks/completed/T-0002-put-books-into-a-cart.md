---
id: T-0002
title: Put books into a cart
domain: cart
kind: feature
milestone: first sale
depends_on: [T-0001]
touches: [shop/cart.py, shop/app.py, shop/pages.py, shop/store.py, "tests/**"]
branch: task-0002
created: 2026-12-22T10:44:53+02:00
started: 2026-12-22T10:45:06+02:00
finished: 2026-12-22T10:45:11+02:00
---

## Goal

A visitor collects books in a cart and sees what they cost together.

## Context

- `CLAUDE.md`

## Details

- The cart belongs to the visitor's token, so it works without an account and survives a restart of the shop.
- Adding leads to the cart page. Adding the same copy again changes nothing and is no error.
- A copy that was sold in the meantime disappears from the cart and from its total.
- Adding a copy that is not on sale shows the shelf with the answer 409 and "This copy is not on sale any more."

## Steps

- [x] Store the books of each cart
- [x] Add and remove with buttons on the shelf and on the cart page
- [x] Show the cart with its total

## Acceptance

- [x] The total is right after a book is removed
- [x] The same copy cannot be in a cart twice
- [x] Two visitors have separate carts
- [x] A sold copy leaves the cart

## Result

Buttons on the shelf and in the cart, a cart for each visitor that survives a restart, the total in euros. Two visitors can still hold the same copy, see I-0002.

Commits: task-0002 at 7e2daca
Knowledge: [[cart/cart]]
