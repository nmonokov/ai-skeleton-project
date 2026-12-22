# What the shop relies on

`POST /api/orders` with `{ "sku": "B-12", "quantity": 2, "email": "ada@example.com" }`

- `200 { "ok": true, "id": "..." }`: the warehouse has the order. The shop shows "On its way".
- Any other status with `{ "error": "..." }`: the order was not taken. The shop shows the text and a button to order
  again.

`GET /api/orders/:id` answers the stored order.

`GET /api/reports/:month`, for example `2026-03`, answers `{ "month", "orders", "pieces", "seal" }`. The accounting
department compares the seal with its own, so it must never change for the same numbers.

`GET /api/health` answers `{ "ok": true }`. The load balancer asks it every second.
