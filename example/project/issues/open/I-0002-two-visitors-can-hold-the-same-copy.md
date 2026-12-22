---
id: I-0002
title: Two visitors can hold the same copy
domain: cart
severity: severe
found_in: T-0002
created: 2026-12-22T04:02:31+02:00
---

## Problem

Two visitors put the same book into their carts. Both can pay, and one of them gets nothing.

## Evidence

`Cart` in `shop/cart.py` knows only its own visitor.

## Why not fixed now

A cart has no place to see other carts; that needs a store shared by all of them, which is a task of its own.
