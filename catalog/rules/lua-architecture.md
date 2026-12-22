# Lua Architecture

Structure for Lua embedded in a host program: a game, an engine, a plugin system. Names and form
are in `lua-style.md`, if the project has it.

## Core and glue

- Logic that can run without the host lives in a core module: plain tables and numbers in, plain tables and numbers out,
  no host calls. It loads in a stock Lua interpreter.
- Glue reads the host, calls the core and writes the result back. A decision in glue beyond a guard clause belongs in the
  core.
- Every core module has a check that loads the shipped file (from Python: `pip install lupa`). Never port the logic to
  another language to test it: the check runs the real file.
- Every behaviour the owner accepted is a case in that check.

## Load

<!-- ADAPT: the budget and where it is measured, for example "update and draw take 15 ms per frame on the device" -->

- Nothing scans the world on a timer. Keep a registry that events update. A scan that cannot be avoided carries
  `shortcut:` with its cost.
- Work that can exceed one tick runs from a queue, in slices with a time budget.
- A path that runs every frame creates no tables, closures or strings. Buffers are made once and reused.
- What does not change is built once, and again only on the event that changes it.
- Timing comes from the real target. A simulator or a faster machine proves correctness, not speed.

## Order and events

- The phases of a tick are called in a fixed order written out in one function. No event bus decides it.
- A step returns its result to that function. An event is for a rare moment with several listeners; with one listener it
  is a function call.

## Data

- Records of one kind live in one array. A value lives in one place, never also in a second list that must be kept in
  sync.
- Saved data carries a version. An older version is migrated or reset with a log line; it never throws.
- Every tuning number lives in one configuration table, with its unit and meaning.
- An object the host owns may be gone on the next tick. Check it again before use.

## Several machines

- One side computes shared state, normally the server. The others receive results.
- A client reports only what belongs to its own player, and the server bounds it.
- Send a snapshot when someone starts watching, then only changes above a threshold.

## Errors

- A handler the host calls on every tick runs under `pcall`. The first error is logged with the module's name, later ones
  are counted.
- Code that hooks another module wraps the original and calls it. If the hook point is missing or our code fails, the
  original still runs, and one warning says so.

## Open to a debugger

- A module's mutable state is a table on the module, created once and only changed inside, so a debugger holding it sees
  live state.
- Functions are fields of the module table and are called through it, so a debugger can replace one.
- Debug drawing and logging live in one place that a release leaves out.

## Files

- One responsibility per file. Past about 300 lines, split it. Under about 30 lines that only forward calls, merge it.
- A new kind of object touches its own file, its configuration and the tick function. If it takes more, the structure is
  wrong.
