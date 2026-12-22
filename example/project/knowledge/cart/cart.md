---
title: Cart
summary: What a cart holds and how its total is made.
domain: cart
owns: [cart, total]
sources: [shop/cart.py]
tasks: [T-0002]
---

## What it is

The books one visitor means to buy, and their price together.

## How it works

`Cart` in `shop/cart.py` works on the rows of one cart; its id is the visitor's token. A copy that was sold stays in the
table and is left out when the cart is read. The total is added up each time. The book record comes from
[[catalog/search]], `price` in `shop/pages.py` writes an amount.

## Reuse

None yet.

## Decisions

- Prices are whole cents: floats lose cents when they are added.
- No account is needed for a cart: a visitor should not have to sign up to look.
