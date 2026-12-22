---
name: react-best-practices
description: React performance and correctness rules, each with an incorrect and a correct example - a component that re-renders on every change elsewhere, expensive work repeated on each render, a bundle that loads a heavy library for everyone, a list that stutters, a literal 0 drawn by an && guard. Use when writing or changing frontend code, when a screen feels slow or the bundle grows, or when reviewing frontend code for performance.
license: MIT
---

# React best practices

By Vercel, from https://github.com/vercel-labs/agent-skills (skill `react-best-practices`), MIT license (the LICENSE file
beside this one). Reduced to the 33 rules that apply to a client-side React app, with the examples in plain JSX; some rule
files are reworded. This index is an addition. The full text of a rule is in `rules/<name>.md`: read the ones you need, not
all of them.

## Contents

- [Start here](#start-here)
- [Rule index](#rule-index)
- [Left out](#left-out)
- [Verify](#verify)

## Start here

<!-- ADAPT: how this frontend is built and what it does most (long lists, dragging, polling, charts); reorder the list below to match -->

1. `rules/rerender-derived-state.md`: a component re-renders because a value changed that it does not show.
2. `rules/rerender-memo.md`: expensive work moves into a memoised child.
3. `rules/bundle-dynamic-imports.md`: a heavy library loads when its screen first opens.
4. `rules/js-batch-dom-css.md`: one style write per frame, not ten.
5. `rules/rendering-conditional-render.md`: `{count && <X/>}` draws a literal `0`. Use a ternary.

## Rule index

The impact in brackets is Vercel's rating.

### Waterfalls

- `rules/async-parallel.md` [CRITICAL]: `Promise.all` for independent requests.
- `rules/async-defer-await.md` [HIGH]: move the await into the branch that uses it.

### Bundle

- `rules/bundle-dynamic-imports.md` [CRITICAL]: `React.lazy` for heavy components.
- `rules/bundle-barrel-imports.md` [CRITICAL]: import the module, not the index.
- `rules/bundle-conditional.md` [HIGH]: load a module when its feature is switched on.
- `rules/bundle-preload.md` [MEDIUM]: start the chunk on hover and focus.

### Re-renders

- `rules/rerender-derived-state.md` [MEDIUM]: subscribe to the boolean, not the raw value.
- `rules/rerender-memo.md` [MEDIUM]: extract expensive work into a memoised child.
- `rules/rerender-functional-setstate.md` [MEDIUM]: `setX(current => ...)` for stable callbacks.
- `rules/rerender-lazy-state-init.md` [MEDIUM]: `useState(() => build())`, not `useState(build())`.
- `rules/rerender-transitions.md` [MEDIUM]: `startTransition` for updates that can wait.
- `rules/rerender-defer-reads.md` [MEDIUM]: do not subscribe to state used only in a callback.
- `rules/rerender-dependencies.md` [LOW]: primitive dependencies.

### Rendering

- `rules/rendering-content-visibility.md` [HIGH]: `content-visibility` on long lists.
- `rules/rendering-conditional-render.md` [LOW]: a ternary, not `&&`.
- `rules/rendering-hoist-jsx.md` [LOW]: static elements outside the component.
- `rules/rendering-svg-precision.md` [LOW]: fewer decimals in SVG coordinates.
- `rules/rendering-animate-svg-wrapper.md` [LOW]: animate the wrapper, not the SVG.

### JavaScript

- `rules/js-length-check-first.md` [MEDIUM-HIGH]: compare lengths before contents.
- `rules/js-tosorted-immutable.md` [MEDIUM-HIGH]: `toSorted()` instead of `sort()`, which mutates.
- `rules/js-batch-dom-css.md` [MEDIUM]: one class or `cssText`.
- `rules/js-cache-function-results.md` [MEDIUM]: memoise in a module-level Map.
- `rules/js-index-maps.md` [LOW-MEDIUM]: build a Map instead of `find()` in a loop.
- `rules/js-set-map-lookups.md` [LOW-MEDIUM]: Set or Map for membership.
- `rules/js-combine-iterations.md` [LOW-MEDIUM]: one loop instead of three passes.
- `rules/js-cache-property-access.md` [LOW-MEDIUM]: hoist repeated property reads.
- `rules/js-cache-storage.md` [LOW-MEDIUM]: read `localStorage` once.
- `rules/js-hoist-regexp.md` [LOW-MEDIUM]: build the RegExp outside the loop.
- `rules/js-early-exit.md` [LOW-MEDIUM]: return early.
- `rules/js-min-max-loop.md` [LOW]: one pass instead of a sort.

### Advanced

- `rules/client-event-listeners.md` [LOW]: one shared window listener per event.
- `rules/advanced-use-latest.md` [LOW]: a ref holding the latest callback.
- `rules/advanced-event-handler-refs.md` [LOW]: handlers in refs keep effects stable.

The micro-optimisations under "JavaScript" pay off on a hot path. Elsewhere the plainer code wins.

## Left out

The upstream rules on Server Components, `next/dynamic`, server caching, streaming, hydration and SWR need Next.js or SWR.
A project that has them takes the rules from upstream. Do not add either library to satisfy a rule.

## Verify

Build before and after a bundle change and compare the chunk sizes it prints. For render cost, record the action in the
React Profiler or the browser's Performance panel. A claim without a recording is an estimate, and says so.
