---
id: I-0003
title: Large totals are hard to read
domain: cart
severity: backlog
found_in: T-0002
created: 2026-12-22T04:02:53+02:00
---

## Problem

A total of 1234567 cents is shown without a separator between the thousands.

## Evidence

`total_cents` returns the bare number, and nothing formats it.

## Why not fixed now

No page shows a total yet; the format belongs to the first one that does.
