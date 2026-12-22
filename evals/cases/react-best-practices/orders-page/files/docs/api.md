# API

All paths start with `/api` and answer JSON.

| Path | Answer |
|---|---|
| `GET /shop` | `{ "name": "Spoke & Co", "hours": "Mon-Sat 9:00-18:00" }` |
| `GET /orders` | a list of orders, in no particular order |
| `GET /customers` | a list of `{ "id": "c17", "name": "Ada Brook", "phone": "..." }` |
| `GET /mechanics` | a list of `{ "id": "m2", "name": "Ivo Lind" }` |

An order:

```json
{
  "id": 1042,
  "createdAt": "2026-03-14T09:20:00Z",
  "customerId": "c17",
  "mechanicId": "m2",
  "bike": "Trek Domane",
  "status": "in progress",
  "overdue": false,
  "totalCents": 12950
}
```

`mechanicId` is `null` until somebody takes the order. `status` is `new`, `in progress` or `done`.
