---
id: T-0006
title: Pay on the page of the provider
domain: cart
kind: feature
milestone: first sale
depends_on: [T-0005]
touches: [shop/payment.py]
created: 2026-12-22T04:02:47+02:00
reason: The contract with the payment provider is not signed yet
---

## Goal

A visitor pays for the cart on the provider's page and comes back to a confirmed order.

## Context

- [[cart/cart]]
- `shop/cart.py`

## Steps

- [ ] Create a payment with the total of the cart
- [ ] Handle the answer of the provider once, even if it comes twice
- [ ] Mark the books as sold

## Acceptance

- [ ] A paid order marks each copy as sold
- [ ] A failed payment frees the copies

## Progress

Nothing done yet.
