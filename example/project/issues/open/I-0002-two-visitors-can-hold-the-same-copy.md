---
id: I-0002
title: Two visitors can hold the same copy
domain: cart
severity: severe
found_in: T-0002
created: 2026-12-22T10:45:16+02:00
---

## Problem

Two visitors put the same book into their carts. Both could pay, and one of them would get nothing.

## Evidence

`Cart.add` in `shop/cart.py` asks only whether the copy is sold, not whether another cart has it.

## Why not fixed now

How long a cart may keep a copy depends on the payment, which a discovery has to settle first.
