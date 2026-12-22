---
id: I-0001
title: Search misses names with accents
domain: catalog
severity: minor
found_in: T-0001
created: 2026-12-22T10:45:04+02:00
closed: 2026-12-22T10:45:29+02:00
---

## Problem

A search for "zoe" does not find books by "Zoë Lindqvist".

## Evidence

`search_key("Zoë")` gives "zoë", which does not contain "zoe".

## Why not fixed now

Found when the owner tried the finished search; the task was already merged.

## Resolution

Fixed by T-0004.
