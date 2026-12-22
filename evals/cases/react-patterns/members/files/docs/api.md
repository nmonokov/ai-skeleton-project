# API

- `GET /api/members`: `[{ "id": 7, "name": "Ada Brook", "status": "active", "loans": 2 }]`. `status` is `active` or
  `blocked`. Old records may lack a field.
- `DELETE /api/members/:id`: `204`. A member who still has books cannot be removed: `409 { "error": "Ada Brook still has 2
  books" }`.
