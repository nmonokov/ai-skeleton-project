---
title: Preload Based on User Intent
impact: MEDIUM
impactDescription: reduces perceived latency
tags: bundle, preload, user-intent, hover
---

## Preload Based on User Intent

Start fetching a lazily-loaded chunk when the user shows intent, so it is
already there when they click. Pairs with `bundle-dynamic-imports`.

**Example (preload on hover and focus):**

```jsx
function ChartButton({ onClick }) {
  const preload = () => { void import('./SalesChart.jsx'); };

  return (
    <button onMouseEnter={preload} onFocus={preload} onClick={onClick}>
      Open chart
    </button>
  );
}
```

`import()` deduplicates: calling it again after the module is loaded returns the
same promise, so hovering repeatedly costs nothing.

Include `onFocus` as well as `onMouseEnter` — keyboard users never hover.
