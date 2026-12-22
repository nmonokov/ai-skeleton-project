# React Architecture

Where things live in the frontend and who may import whom. Names and form are in `ts-style.md`, if
the project has it.

## Layers

| Layer | Holds | May import |
|---|---|---|
| Model | types, rules and calculations in plain TypeScript: data in, data out | nothing from React, the DOM or the store |
| Store | shared state, actions that call the model | model |
| Services | storage, the API client | model |
| UI | components and their hooks | model, store |
| App | wiring: loading, saving, routes, error boundaries | everything |

<!-- ADAPT: the folder of each layer, the state library, the project's own layers if they differ -->

- A decision about the product lives in the model and has a unit test. A component draws and forwards.
- A handler longer than about 15 lines hides logic that belongs in the model or a store action.
- Components talk through props and store actions, never through `window` events.

## State

- One source of truth. A component keeps in `useState` only what nobody else reads: a draft, a hover flag, an open menu.
- A relation is stored once (`item.folderId`, not also `folder.itemIds`). The other view is derived.
- Values that change on every pointer move live in a ref or on the DOM element and reach the store once, on release.
- Server data belongs to one cache with one owner. It is not copied into the store.

## Data

- A saved document carries a version. One that does not read is refused with a message the user sees; loading never throws
  an unhandled error.
- Before the first release there is no old data, so there are no migrations. After it, each format change brings a
  migration and its test.
- Saving is debounced, never runs inside a pointer handler, and shows its failure on screen.

## Screen

- The order of layers above the content (panels, menus, dialogs) is one closed list. Every `z-index` derives from it.
- A pointer gesture has one owner: the hook that started it ends it on `pointerup` and on `pointercancel`.
- An error boundary surrounds each independent part. A broken item shows a placeholder and never takes down the screen.

## Files

- One responsibility per file. A component over about 200 lines splits into children or hooks.
- Barrel `index.ts` files stand only at a layer root and never re-export internals.
- A type used in one module sits beside it. A shared concept has one type in the model.

## Tests

- Model: unit tests. Store actions: tests through the store. Behaviour only a browser shows: a browser test.
- A component test exists where the component holds behaviour the model does not show.
