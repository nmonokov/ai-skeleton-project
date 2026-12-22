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

`Cart` in `shop/cart.py` keeps books by their id. A copy can be in a cart once. The total is added up each time somebody
asks for it. The book record comes from [[catalog/search]].

## Reuse

None yet.

## Decisions

- Prices are whole cents: floats lose cents when they are added.
