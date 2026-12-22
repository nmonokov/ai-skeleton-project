# The dashboard

`GET /api/printers`

```json
{
  "printers": [{ "id": "p1", "name": "Copy room", "state": "ready", "note": "out of toner, ordered" }],
  "updatedAt": "2026-03-14T10:20:05.000Z",
  "problem": null
}
```

- `updatedAt` is when the print server told us this state. It should be at most about 30 seconds old.
- `problem` is a sentence for the people in the office if the state cannot be refreshed, otherwise `null`. The page then
  shows the old state in grey with the sentence above it.
- `note` is `""` if there is none.

`PUT /api/printers/:id/note` with `{ "text": "..." }` stores a note, `""` removes it. The answer is `{ "ok": true }`, or
another status with `{ "error": "..." }`, which the page shows. Notes survive a restart: they lie in `notes.json` in the
folder `DATA_DIR` (`data/`).
