---
title: Deduplicate Global Event Listeners
impact: LOW
impactDescription: one listener instead of one per component
tags: client, event-listeners, subscription
---

## Deduplicate Global Event Listeners

A hook that attaches a `window` listener attaches one per call site. Ten
components using it means ten listeners doing the same work on every event.
Keep one listener at module level and fan out to the registered callbacks.

**Incorrect (N instances = N listeners):**

```jsx
function useKeyboardShortcut(key, callback) {
  useEffect(() => {
    const handler = (e) => {
      if (e.metaKey && e.key === key) callback();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [key, callback]);
}
```

**Correct (N instances = 1 listener):**

```jsx
// Module level: one registry, one listener, reference counted.
const callbacks = new Map();   // key -> Set of callbacks
let attached = null;

function onKeyDown(e) {
  if (!e.metaKey) return;
  const set = callbacks.get(e.key);
  if (set) set.forEach((cb) => cb());
}

function useKeyboardShortcut(key, callback) {
  useEffect(() => {
    if (!callbacks.has(key)) callbacks.set(key, new Set());
    callbacks.get(key).add(callback);

    if (!attached) {
      window.addEventListener('keydown', onKeyDown);
      attached = onKeyDown;
    }

    return () => {
      const set = callbacks.get(key);
      set.delete(callback);
      if (set.size === 0) callbacks.delete(key);
      if (callbacks.size === 0 && attached) {
        window.removeEventListener('keydown', attached);
        attached = null;
      }
    };
  }, [key, callback]);
}
```

The same shape applies to `resize`, `visibilitychange` and `online`/`offline`.

Note the cleanup: the listener is removed when the **last** subscriber leaves,
not the first. Getting that backwards is the usual bug in this pattern.
