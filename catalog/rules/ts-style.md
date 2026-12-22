# TypeScript and React Style

Names and form for every `.ts` and `.tsx` file.

## Naming

- Full words: `item`, `selection`, not `it`, `sel`. Short forms that stay: `id`, `x`, `y`, `e` in a one-line handler, `i`
  in a loop of up to three lines.
- `camelCase` for values and functions, `PascalCase` for components and types, `UPPER_SNAKE_CASE` for module constants.
- Booleans read as a question: `isEditing`, `canResize`.
- A handler prop is `onX`, the function behind it `handleX`.
- A hook starts with `use`. A file that exports one component or hook carries its name.

## Types

- `strict` stays on. No `any`, no `@ts-nocheck`: use `unknown` and narrow, or write the type. An `any` a library forces
  carries a comment naming the library.
- One type per concept. A second shape of the same thing is a defect: merge them.
- Variants are a union with a `kind` field. A `switch` over it ends with an exhaustive check:
  `const unreachable: never = item`.
- No non-null assertion (`!`) on data from storage or the network. Check it.

## Nesting and size

- At most three levels inside a function body. Deeper means a helper or an early return.
- A function fits on a screen, about 40 lines.

## React form

- Function components and hooks only. The props interface stands beside the component.
- Keys are stable ids, never array indexes for items that move, sort or disappear.
- `useEffect` only syncs with something outside React: the DOM, storage, timers, listeners. Compute derived values while
  rendering.
- An effect that subscribes, starts a timer or adds a listener returns its cleanup.
- Dependency arrays are complete. A disabled hook lint rule carries its reason.
- Declare state and refs above the code that reads them.
- `{count > 0 ? <Badge /> : null}`, not `{count && <Badge />}`, which draws a `0`.

## Formatting

- The formatter decides. Without one: 2 spaces, single quotes, semicolons, lines up to 120 columns.
- Imports: packages, then project modules, then styles.
- No `console.log`, except under a cleanup marker. `console.error` stays where the app reports a real failure.
