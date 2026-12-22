# Coding Style Rules

Adapted from the oh-my-claudecode rule templates by Yeachan Heo
(https://github.com/Yeachan-Heo/oh-my-claudecode/tree/main/templates/rules), MIT, `LICENSE-oh-my-claudecode` beside this
file. The upstream text is shortened and its rules are narrowed where they did not hold in practice.

A rule for one language in this folder wins over this file.

## Names

- Full words: `connection`, not `conn`. Common short forms stay: `id`, `x`, `y`.
- A function is a verb, a value is a noun, a boolean reads as a question: `isOpen`, `hasAccess`.
- One name per concept across the project, the one the knowledge base uses.

## Functions and files

- A function does one thing and fits on a screen, up to about 40 lines.
- At most three levels of nesting. Check, return early, keep the main path flat.
- A file has one responsibility. Past about 300 lines, look for the split; 800 is the maximum.
- Organise by feature or domain, not by type.
- Split an oversized file in a task of its own, never in passing.

## Data

- Return a new value instead of changing the caller's data. A hot path or a language built on mutable data may change it in
  place, inside the module that owns the data.
- One source of truth per fact. The other views are derived.
- A setting or a tuning number lives in one named place, with its unit.

## Errors

- No empty `catch`. An error is handled, or passed on with what was being done.
- The user gets a message they can act on. The log gets the detail. Neither gets a secret.
- Never report success before the work has landed.
- Do not replace a specific error with a generic one: status, code and cause survive.

## Input

- Validate where outside data enters: requests, files, storage, other programs. Inside, trust your own types.
- A path built from outside input is resolved and checked to lie inside its folder.
- A validation library is a dependency like any other: the owner decides.

## Before work is done

- [ ] No debug output, except under a cleanup marker
- [ ] No commented-out code
- [ ] No hardcoded secret, path or address
- [ ] Imports, variables and functions this change left unused are gone

<!-- ADAPT: the formatter and linter commands, and any limit above that this project sets differently -->
