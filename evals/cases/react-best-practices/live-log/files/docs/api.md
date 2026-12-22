# API

- `GET /api/machines`: `[{ "id": "press-1", "name": "Press 1" }]`
- `GET /api/log?after=0`: the messages with an id above `after`, the oldest first, at most 500 in one answer:
  `[{ "id": 81, "at": "2026-03-14T10:20:05Z", "machine": "press-1", "level": "warning", "text": "Oil below 20 %" }]`

The server sits behind a slow line: an answer can take several seconds.
