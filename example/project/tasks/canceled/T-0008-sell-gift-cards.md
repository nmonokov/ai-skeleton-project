---
id: T-0008
title: Sell gift cards
domain: cart
kind: feature
milestone: later
touches: [shop/giftcard.py]
created: 2026-12-22T10:45:38+02:00
finished: 2026-12-22T10:45:42+02:00
reason: Tax rules for gift cards differ for each country; not worth it before the first sales
---

## Goal

A visitor buys a card that somebody else spends.

## Context

- [[discovery/discovery/checkout-and-payment]]: rules 5 to 9 hold for a card, too
- [[cart/cart]]

## Details

- A card has a value of 10, 25 or 50 €, a code of 12 letters and digits, and no end date.
- A rest stays on the card. Postage can be paid with it.

## Steps

- [ ] Sell a card and send its code
- [ ] Take a code at checkout

## Acceptance

- [ ] A code cannot be spent beyond its value, also by two orders at once
- [ ] An order that fails gives the amount back to the card
