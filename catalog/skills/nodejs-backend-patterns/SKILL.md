---
name: nodejs-backend-patterns
description: "Shapes for common pieces of a small Node.js backend: a route, a client module for an outside service, a lock around a long operation, an atomic file write, polling with a shared cache, an event log. Use when adding any of these, so that new code matches the code around it instead of inventing a second way to do the same thing."
---

# Backend patterns

Before writing one of these, find the project's existing example and copy its shape. The sketches below are for the first
one.

<!-- ADAPT: for each pattern the file in this project to copy from; delete the patterns the project does not need -->

## 1. A route

```js
app.get('/api/orders/:id', route(async (req) => {
  const id = parseId(req.params.id);        // throws a 400
  return orders.find(id);                   // one domain call, returns a plain object
}));
```

`route()` is the one wrapper that sends the result and turns a thrown error into a status and a body. More than a few lines
of logic belong in the domain module.

## 2. A channel module

One module per way out of the process.

- It knows the protocol and nothing about the product's features.
- It sets the timeout and turns the service's errors into ours.
- It exports functions, so a test can replace the module at one boundary.

## 3. A lock around a long operation

```js
let running = null;

export async function exclusive(name, work) {
  if (running) throw fail(409, `Busy: ${running.name}`, 'busy');
  running = { name, since: Date.now() };
  try {
    return await work();
  } finally {
    running = null;
  }
}
```

- Released in `finally`, always.
- Work already inside the lock calls inner functions that do not take it again; otherwise it blocks itself.
- A lock held far too long is reported once in the log and shown to the user. A person decides to break it.
- This one covers one process. Several instances need the lock in something they share, such as the database.

## 4. An atomic file write

```js
const temporary = `${target}.${process.pid}.tmp`;
await fs.writeFile(temporary, data);
await fs.rename(temporary, target);         // atomic on the same file system
```

A crash halfway leaves the old file whole. `rename` replaces the target silently: when others write to the same folder, use
`fs.link` and then `fs.unlink`, which fails with `EEXIST` instead of destroying their file. Read back a write that must not
go wrong.

## 5. Polling and caching

- One poller reads the outside service; every client reads its last result. Five open tabs do not mean five polls.
- Start the next poll after the last one ends, not on a fixed interval, or slow answers pile up.
- Stable and expensive: cache it, and say what makes the entry stale.
- A live answer goes out with `Cache-Control: no-store`.
- When the source fails, serve the last value marked with its age. Do not present it as current.

## 6. The event log

One function records what happened while nobody was watching: a scheduled job, a backup, a write, a failure of any of them.
One line in the user's terms: what happened and what it means for them.

## Left out on purpose

Dependency injection containers, repository class hierarchies, message queues, Redis, GraphQL. Each needs a reason from this
project, not from a guideline.
