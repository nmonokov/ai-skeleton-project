---
id: I-0003
title: Large totals are hard to read
domain: cart
severity: backlog
found_in: T-0002
created: 2026-12-22T10:45:49+02:00
---

## Problem

A total of 1240 euros is shown as "1240.00 €", without a separator between the thousands.

## Evidence

`price` in `shop/pages.py` writes the bare number.

## Why not fixed now

Point or comma depends on the reader's language, and nobody has decided yet which languages the shop speaks.
