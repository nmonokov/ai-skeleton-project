---
title: Tides
summary: How the water level changes and who asks for it.
domain: world
owns: [tide, water level, tide clock]
sources: [src/world/tides.py]
tasks: [T-0004]
---

## What it is

The water level follows a sine curve over 12 game hours.

## How it works

`TideClock.level(now)` returns the level. The map ([[world/tile-map]]) asks once per second.

## Reuse

```python
# src/world/tides.py
level = clock.level(now)
```

## Decisions

- The level is computed, never stored: a save needs only the time ([[saves/format]]).
