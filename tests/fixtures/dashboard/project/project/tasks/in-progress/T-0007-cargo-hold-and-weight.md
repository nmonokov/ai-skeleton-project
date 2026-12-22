---
id: T-0007
title: Cargo hold and weight
domain: boats
kind: feature
milestone: Playable harbour
depends_on: [T-0002]
touches: [src/boats/**]
branch: task/T-0007-cargo-hold
---

# Cargo hold and weight

## Goal

A boat carries crates, and a full hold makes it **slower to turn**. The player sees the weight before leaving the quay.

## Context

- [[boats/movement]] owns wind force and sail angle
- [[world/tides|the tide clock]] decides when a heavy boat can leave
- [[boats/ballast]] does not exist yet
- [[discovery/ideas/night-sailing]]: what a heavy boat does without wind
- `src/boats/movement.py`

## Details

| Hold | Turning speed |
|---|---|
| empty | full |
| full | half |

- A crate weighs 1; the hold takes 12.

## Steps

- [x] Add `Hold` with a capacity in crates
- [x] Load and unload at a quay
- [x] Weight changes the turning speed
- [ ] Show the weight in the interface
  - The number, then the bar
  - Red only when the boat cannot leave
- [ ] Save and load the hold, together with T-0008
- [ ] Test a full hold in a storm, see I-0002

## Acceptance

1. A full hold turns at half the speed of an empty one.
2. Leaving is refused above the limit, with the reason on screen.

## Progress

| Part | State |
|---|---|
| Hold | done |
| Interface | *started* |

```python
def turning_speed(boat):
    return boat.base_turn * (1 - 0.5 * boat.hold.share)  # <b>not html</b>
```

> Next action: the weight label in `src/interface/dock.py`.
