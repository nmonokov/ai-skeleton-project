---
name: react-patterns
description: "Decides where a new component, hook, store action or piece of state belongs in a React frontend, and how the parts talk to each other: state placement, when to extract a hook, gestures, dialogs, error boundaries, anti-patterns. Use when adding or restructuring anything in the frontend, when splitting a large component, or when deciding where a piece of state should live. For speed rather than structure, use react-best-practices, if the project has it."
---

# React patterns

Structure, not speed. The layers and import rules are in `.claude/rules/react-architecture.md`; this skill applies them to
the decisions you face while coding.

## Where a new piece goes

| You are adding | It goes to | Test |
|---|---|---|
| A rule or calculation | a function in the model | unit test |
| A change to shared data | a store action that calls the model | through the store |
| Something drawn | a component in the UI layer | only if it holds logic of its own |
| Behaviour two components need, or a gesture | a hook | browser test; the decision itself in the model |
| Storage or the API | a service | with a fake storage or client |

If the code you are about to write does not fit one row, it is two pieces.

<!-- ADAPT: the real folder for each row, with one existing file worth copying -->

## State placement

| Who reads it | Where it lives |
|---|---|
| One component | `useState` |
| A parent and its children | the parent, passed down |
| Distant components | the store, read through a narrow selector (`useStore(s => s.items[id])`), never the whole state |
| A gesture in progress | a ref or the DOM element, written to the store on release |
| The server owns it | the server cache, never a second copy in the store |
| It should survive a reload or be shared by link | the URL |

A small app with a shallow tree needs no store. Do not add one to avoid passing two props.

## When to extract a hook

Extract when the same behaviour appears twice, or when a component mixes behaviour with drawing. The hook owns its
listeners and timers from start to end and cleans them up.

A hook that takes twenty refs and setters and only moves lines out of a component is the same component in another file.
Find the piece of behaviour with a small contract instead.

## Splitting a large component

1. Move rules and calculations into the model.
2. Move each behaviour with its own start and end into a hook.
3. Split what is drawn along what changes together.

Extract with real types. `any` or `@ts-nocheck` hides a missing prop until run time.

## Dialogs and menus

Confirmation and input go through the app's own dialog, not `window.confirm`, `alert` or `prompt`. A destructive action
names what it deletes. One menu is open at a time; a click outside or Escape closes it and returns the focus.

## Errors

A failed request is a state of the screen, not a crash: show what failed and how to retry. An error boundary around each
independent part catches the rest. Never draw an error as an empty list.

## Anti-patterns

| Don't | Do |
|---|---|
| A `window` event to reach another component | a store action or a callback prop |
| Shared data in `useState` | the store |
| Two fields for one fact | one field, derive the other |
| `useEffect` to compute state from props | compute while rendering, or `useMemo` |
| `useEffect` to react to a click | do it in the handler |
| An array index as a key | a stable id |
| A fetch effect written again in every screen | one hook |
| A new dependency for a small helper | write the ten lines |
