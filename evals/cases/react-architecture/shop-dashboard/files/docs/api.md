# Figures

`GET /api/tiles` lists the tiles: `[{ "id": "revenue", "title": "Revenue", "kind": "number" }]`

`GET /api/tiles/:id?days=30` gives the figures of one tile. `days` is 7, 30 or 90.

| Kind | Answer |
|---|---|
| `number` | `{ "value": 48210 }` |
| `trend` | `{ "days": [{ "date": "2026-10-01", "value": 1200 }] }`, oldest first. Twice as many days as asked for: first the period before, then the period itself |
| `top` | `{ "entries": [{ "name": "Coffee", "value": 310 }], "total": 2600 }`, in no order. `total` also counts what is not listed |

The figures come from the systems of the shops at the moment they are asked for. That takes between half a second and
ten seconds. If a shop cannot be reached, the answer is 502.
