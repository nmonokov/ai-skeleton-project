---
id: I-0002
title: Saving during a storm loses the cargo
domain: saves
severity: blocking
found_in: T-0009
---

## Problem

A save written while the storm runs has an empty hold. Loading it loses every crate.

## Evidence

`tests/test_storm_save.py::test_hold_survives` fails in 3 of 10 runs.

## Why not fixed now

The hold is still changing in T-0007.
