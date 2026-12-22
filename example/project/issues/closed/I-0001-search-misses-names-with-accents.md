---
id: I-0001
title: Search misses names with accents
domain: catalog
severity: minor
found_in: T-0001
created: 2026-12-22T04:02:29+02:00
closed: 2026-12-22T04:02:44+02:00
---

## Problem

A search for "Zoe" does not find books by "Zoë Lindqvist".

## Evidence

`search_key("Zoë")` gives "zoë", which does not contain "zoe".

## Why not fixed now

Found after the search was merged.

## Resolution

Fixed by T-0004.
