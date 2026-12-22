# Invoices

`GET /api/invoices/7` answers `{ "id": 7, "customer": "Mill & Sons", "lines": [...] }`. `PUT` to the same address stores the
whole invoice; it answers 200, or 409 if the invoice was sent to the customer in the meantime.

A line has an `id`, a `kind`, a `text` and the fields of its kind:

| Kind | Fields |
|---|---|
| `product` | `count`, `price` in cents |
| `hours` | `hours`, also parts such as 1.5, and `rate` in cents per hour |
| `discount` | `percent`, 0 to 100 |

`attachments` is the number of files of a line. Lines from before 2024 do not have it. Travel costs will follow as a kind of
their own next spring.
