---
title: Dynamic Imports for Heavy Components
impact: CRITICAL
impactDescription: directly affects first paint
tags: bundle, dynamic-import, code-splitting, react-lazy
---

## Dynamic Imports for Heavy Components

Use `React.lazy` to load a large component only when it is shown. A code
editor, a chart library or a map viewer imported statically loads for every
user, including those who never open it.

**Incorrect (the editor ships in the main chunk):**

```jsx
import { CodeEditor } from './CodeEditor';

function DocumentPanel({ document }) {
  return <CodeEditor document={document} />;
}
```

**Correct (it loads when the panel first opens):**

```jsx
import { lazy, Suspense } from 'react';

const CodeEditor = lazy(() => import('./CodeEditor').then(m => ({ default: m.CodeEditor })));

function DocumentPanel({ document }) {
  return (
    <Suspense fallback={<div className="editor-loading">Loading editor…</div>}>
      <CodeEditor document={document} />
    </Suspense>
  );
}
```

The `.then(m => ({ default: m.CodeEditor }))` step is only needed for a named
export; a default export can be lazily imported directly.
