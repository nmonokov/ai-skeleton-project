---
name: nodejs-best-practices
description: "Rules for Node.js server code: layers, errors and status codes, what may block the event loop, timeouts on outbound calls, validation at the boundary, secrets, shutdown. Use when writing or changing server-side code, or when a request hangs, blocks other requests, or fails without saying why. For how to build a route, a client module, a lock or a safe file write, use nodejs-backend-patterns, if the project has it."
---

# Node.js best practices

## Decisions already made

<!-- ADAPT: framework, module system, Node version, database, validation, logger, one line each with the reason; "not decided" where nothing is chosen -->

Do not reopen these inside a task, and do not add a dependency to satisfy a general guideline. If one is needed, say why
twenty lines of our own are worse and ask the owner.

## 1. Layers

```
route    HTTP only: read the input, make one domain call, return the answer
domain   the rules of the product; knows nothing of requests and responses
channel  one module per way out of the process: database, another service, files
```

Ownership is single. One module answers one question, and one module may change one resource. Two implementations of the
same question will disagree.

## 2. Errors

- One place turns a thrown error into a status and a body. Handlers throw; they do not format errors.
- A deliberate failure carries a status, a message the user can act on, and a code the client can react to.
- Nothing fails silently. An operation that could not do its job tells its caller and the log. A backup that never ran must
  not look like one that did.
- The user gets the message, the log gets the detail and the cause (`new Error(text, { cause })`).

| Situation | Status |
|---|---|
| Bad input | 400 |
| Not signed in / not allowed | 401 / 403 |
| Not found | 404 |
| Conflicts with the current state | 409 |
| Our fault | 500, logged in full |
| A service we depend on failed or timed out | 502 / 504 |

## 3. The event loop

- No synchronous or CPU-heavy work on the request path when the input can grow: compression, image decoding, parsing a
  large file. Use the async API, a cache made ahead of time or a worker thread.
- A synchronous read of one small local file at startup is fine.
- `Promise.all` for independent work, `Promise.allSettled` when the rest still matters after a failure.
- Await every promise or give it a `catch`. An unhandled rejection ends the process.

## 4. Outbound calls

Every one carries a timeout: `fetch(url, { signal: AbortSignal.timeout(10_000) })`. A call without one holds up everything
queued behind it. Retry only what is safe to repeat, with a growing pause and a limit.

## 5. Validation

Validate where outside data enters: body, query, headers, file names, answers of other services.

- Query values are strings. Convert them, reject `NaN`, bound the result. `Number('')` is `0`.
- Resolve a path built from input and check that it still lies inside its folder.
- Pass arguments to a query or a child process as parameters or an array, never by joining strings.

## 6. Secrets

They come from the environment, are checked at startup, and appear in no log line, error message or repository.

## 7. Shutdown

On `SIGTERM`: stop accepting requests, finish or cancel the work in progress, release locks, close connections, exit. A
deadline ends a shutdown that hangs.
