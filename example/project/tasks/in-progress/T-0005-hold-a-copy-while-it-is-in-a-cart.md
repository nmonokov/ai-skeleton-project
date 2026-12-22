---
id: T-0005
title: Hold a copy while it is in a cart
domain: cart
kind: feature
milestone: first sale
fixes: [I-0002]
touches: [shop/cart.py, shop/holds.py]
branch: task-0005
created: 2026-12-22T04:02:46+02:00
started: 2026-12-22T04:02:54+02:00
---

## Goal

A copy in one cart cannot be put into another. After 20 minutes it is free again.

## Context

- [[cart/cart]]
- `shop/cart.py`

## Steps

- [x] Keep the holds of all carts in one store
- [ ] Refuse a copy that another cart holds
- [x] Free a copy after 20 minutes
- [ ] Say in the cart that the time is over

## Acceptance

- [ ] A second visitor is told that the copy is taken
- [ ] A hold ends after 20 minutes without any action
- [ ] A copy removed from a cart is free at once

## Progress

Done: `Holds` in `shop/holds.py` keeps the holds of all carts and ends them after 20 minutes; its tests pass.

State: `Cart` does not use it yet, so the shop behaves as before.

Next: give `Cart` an id and the store, call `take` in `add` and `free` in `remove`. Then update [[cart/cart]].

Open: a server restart empties the store, because it lives in memory. Good enough until there is a database?
