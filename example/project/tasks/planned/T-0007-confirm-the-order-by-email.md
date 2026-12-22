---
id: T-0007
title: Confirm the order by email
domain: cart
kind: feature
milestone: first sale
depends_on: [T-0006]
touches: [shop/mail.py]
created: 2026-12-22T04:02:47+02:00
---

## Goal

A buyer has the order in writing.

## Context

- [[cart/cart]]

## Steps

- [ ] Write the text of the email
- [ ] Send it once per paid order

## Acceptance

- [ ] The email lists each book with its price
- [ ] A repeated answer of the provider sends no second email
