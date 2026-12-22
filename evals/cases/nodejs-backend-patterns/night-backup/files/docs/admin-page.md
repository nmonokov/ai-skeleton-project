# The admin page: backups

- The button sends `POST /api/backups`. The page expects an answer at once: `202 { "started": true }`. On any other status
  it shows the text in `{ "error": "..." }`.
- Every few seconds the page asks `GET /api/backups`:

```json
{
  "running": false,
  "lastError": null,
  "backups": [{ "name": "...", "size": 48213, "createdAt": "2026-03-14T03:00:41.000Z" }]
}
```

- `backups` lists the backups a person could restore from, the newest first.
- `lastError` is a sentence for the admin if the latest backup failed, otherwise `null`. The page shows it in red.
