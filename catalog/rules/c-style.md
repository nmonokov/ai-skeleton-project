# C Style

For C written as an extension to a scripting language or an engine. A project written wholly in C drops the first section.

## When C is justified

- C enters after a measurement on the real target shows the script version over budget, with a prediction of what C saves.
- Every call across the boundary pays for moving its arguments and results. A C function called once per item can be slower
  than the script it replaced.
- The C side owns a whole job and crosses the boundary a few times per tick: one call does the work, then the script reads
  the few results it needs. Never one call per item.
- The data the job works on lives in C. The script keeps ids, not a second copy to sync.
- C does not call back into the script on a hot path.

## Memory and libraries

<!-- ADAPT: the host API header, its allocator and logging functions, and standard headers that fail on the target -->

- Allocate at load or when the data grows, never on the hot path. Check every allocation: on failure, log and return a
  safe value.
- `realloc` goes through a temporary, so a failure does not lose the old block.
- Every resource has a destroy path, and the unload calls it.
- Use the host's allocator and logging where it has them. A desktop simulator can hide a standard function that does not
  link on the device.

## Shape of a module

- One file per job: its state struct, its registration function, its wrappers.
- Names visible to the script carry the module's prefix (`particles_step`), so one search finds both sides.
- No global state, except the host's API pointer and what exists once by nature.
- Validate input at the boundary: range, null, `isfinite`. The inner loop trusts its own data.

## Style

- C11, 4 spaces, lines up to 120 columns. `snake_case` for identifiers, `UPPER_SNAKE_CASE` for macros and constants, full
  words.
- At most two levels of nesting with guard clauses. Functions of about 40 lines.
- Fixed-width integers where the size matters. `const` on what a function does not change. `static` on what the file does
  not export.
- Bounded string functions only, with the size taken from the buffer.

## Checks

- The code builds without warnings for every target. Building for one is not finished.
- Logic moved from the script to C keeps the accepted cases: before the old version goes, both get the same input and any
  difference is logged.
