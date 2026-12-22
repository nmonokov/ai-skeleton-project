# Lua Style

Rules for every Lua file. Sources: the LuaRocks style guide (https://github.com/luarocks/lua-style-guide), the Roblox Lua
style guide (https://roblox.github.io/lua-style-guide/) and the lua-users wiki (http://lua-users.org/wiki/LuaStyleGuide).
Lua.org publishes no official guide. Where they disagree with the host program's own API, the host wins: the code calls
it all day and should read like it. Rules marked "stricter" go beyond the sources on purpose.

<!-- ADAPT: the host program and its Lua version, builtins it lacks or adds, and how to check a file for syntax errors -->

## Naming

- Full words: `velocityY`, `connection`, not `vy`, `conn`.
- No single-letter names, loop iterators included (stricter): `for itemIndex = 1, itemCount`,
  `for _, item in ipairs(items)`. `_` marks a value that is ignored.
- `camelCase` for locals, fields and functions, `PascalCase` for module and class tables, `UPPER_SNAKE_CASE` for values
  that never change. A host API with another convention wins.
- Booleans and predicates read as a question: `isSolid`, `hasRider`.

## Nesting and size

- At most two levels inside a function body (stricter). A third means a helper or a guard clause.
- Guard clauses keep the main path flat:

  ```lua
  local function refuel(generator)
      if not generator then return end
      if generator.fuel >= MAX_FUEL then return end
      generator.fuel = MAX_FUEL
  end
  ```

- A function reads without scrolling, about 30 lines.

## Scope and structure

- Always `local`, in the smallest scope. A global only for a name the host calls, or a module table other files need when
  the host has no working `require`.
- File order: header comment, imports, constants, module table and its state, functions, registration at the bottom.
- The header says in two or three lines what the file does and why.

## Formatting

- 4 spaces, no tabs, lines up to 120 columns, double quotes, one statement per line. A trivial guard may stay on one line.

## Traps

- `a and f()` keeps only the first return value of `f`.
- Arrays start at 1. Where the host hands over a list that starts at 0, the boundary converts it once.
- `#` is unreliable on a table with holes.
- Compare floats with a tolerance, never `==`.
- Syntax differs between versions: `goto`, `//` and bitwise operators are missing in 5.1.
- A string that came from outside is never passed to `load` or `loadstring`.
