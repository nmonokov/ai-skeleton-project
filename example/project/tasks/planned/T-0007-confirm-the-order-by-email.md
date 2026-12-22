---
id: T-0007
title: Confirm the order by email
domain: cart
kind: feature
milestone: first sale
depends_on: [T-0006]
touches: [shop/mail.py, shop/order.py, shop/__main__.py, shop/store.py, "tests/**"]
created: 2026-12-22T10:45:37+02:00
---

## Goal

A buyer has the order in writing a minute after paying, and the owner knows what to pack.

## Context

- [[discovery/discovery/checkout-and-payment]]: rules 5, 6 and 9
- [[cart/cart]]
- `shop/__main__.py`: the shop answers one request at a time, so sending must not block it

## Details

- Two mails for each paid order: one to the buyer, one to the owner with the address for the parcel.
- Subject for the buyer: "Your books from Second Shelf, order 17". For the owner: "Pack order 17: 3 books".
- Text only, no HTML. One line for each book: title, author, price. Then postage, sum, address.
- Server, user, password and sender come from the environment variables `SHOP_MAIL_HOST`, `_USER`, `_PASSWORD`, `_FROM`. Without
  a host the mails are printed to the terminal.
- A mail waits in a table until the server has taken it. New attempts after 1, 5 and 30 minutes, then every 6 hours for two
  days. After that the owner finds it with `python -m shop mails`.
- Line breaks in a name or address must not reach the head of a mail.

## Steps

- [ ] Write both texts from an order
- [ ] Put them into the table in the same transaction that marks the order as paid
- [ ] Send from a thread of its own, with the pauses above
- [ ] List what could not be sent

## Acceptance

- [ ] The mail lists each book with the price at checkout, also after the price in the shop has changed
- [ ] A repeated message of the provider sends no second mail
- [ ] A mail server that is down for an hour delays the mail and loses nothing, also across a restart
- [ ] The shop answers requests while a mail server hangs
- [ ] By hand: the mail arrives in a real mailbox, not among the spam, and its lines are not broken on a phone
