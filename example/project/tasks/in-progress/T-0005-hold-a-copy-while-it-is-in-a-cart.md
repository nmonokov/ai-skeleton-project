---
id: T-0005
title: Hold a copy while it is in a cart
domain: cart
kind: feature
milestone: first sale
fixes: [I-0002]
touches: [shop/holds.py, shop/cart.py, shop/app.py, shop/pages.py, "tests/**"]
branch: task-0005
created: 2026-12-22T10:45:34+02:00
started: 2026-12-22T10:45:51+02:00
---

## Goal

A copy in one cart cannot be put into another, and every visitor sees how long the cart is theirs.

## Context

- [[discovery/discovery/checkout-and-payment]]: rules 1 to 3
- [[cart/cart]]
- `shop/cart.py`, `shop/app.py`: `_add` and `_cart` show the new messages
- `shop/pages.py`: `_row` gets a book without a button

## Details

| Moment | What the visitor sees |
|---|---|
| the copy is in another cart | on the shelf "In another cart" where the button was |
| another visitor was faster by a second | the shelf with 409 and "Somebody else took this copy a moment ago." |
| the cart holds its books | "Yours until 14:35", in the time of the shop's computer |
| the hold is over, the copy still free | the book stays in the cart, marked "No longer held", with a button "Hold again" |
| the hold is over, the copy taken or sold | the book is gone, and one line names it: "Sold to somebody else: ..." |

- The own copies stay visible on the shelf, with "In your cart".
- Looking at the cart does not start the time again. "Hold again" does, as if the book were put in anew.
- A book without a hold does not count in the total.
- Two requests in the same moment: the database decides, in one statement.
- Holds are stored, so a restart of the shop loses none.

## Steps

- [x] Keep the holds of all carts in the database
- [x] End a hold by comparing the time
- [ ] Let `Cart` take and free holds, and leave books without one out of the total
- [ ] Show the state of each copy on the shelf
- [ ] Show the end of the time, "Hold again" and lost copies in the cart

## Acceptance

- [ ] A second visitor cannot add a held copy, and reads why
- [ ] A copy removed from a cart is free at once
- [ ] After 20 minutes the copy is free without any action
- [ ] Another book in the cart starts the time again for all
- [ ] A cart whose copy went to somebody else names the title
- [ ] By hand: two browsers side by side show the same copy correctly after each click and a reload

## Progress

Done: `Holds` in `shop/holds.py` keeps the holds in the database, renews the whole cart and ends them by time. Its tests pass.

State: `Cart` does not use it yet, so the shop behaves as before.

Next: give `Cart` the holds and call `take` in `add`, `free` in `remove`. Then the shelf, then the cart page. [[cart/cart]] has to say
that a book without a hold is not in the total.

Open: nothing.
