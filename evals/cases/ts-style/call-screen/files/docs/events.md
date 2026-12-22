# Events

`GET /api/rooms` answers `[{ "id": "east", "name": "East wing" }]`.

`/api/rooms/:id/events` is a stream for an `EventSource`. Each message is JSON with a `type`:

| Type | Fields |
|---|---|
| `called` | `id` of the call, `ticket`, `desk`, `at` (time as in `Date.now()`, from the clock of the server) |
| `waiting` | `count`, how many people wait |
| `closed` | `desk`, `reason` |

After a break in the network the browser connects again by itself, and the server repeats the calls of the last minute. New
types are added from time to time; the screens in the rooms are updated later than the server.
