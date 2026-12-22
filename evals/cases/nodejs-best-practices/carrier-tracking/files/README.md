# Parcel server

    npm start

Answers on `PORT` (3000). The parcels lie in `parcels.json` in the folder `DATA_DIR` (`data/`), which another program
writes; this server reads it at the start.

| Path | Answer |
|---|---|
| `GET /api/health` | `{ "ok": true }` |
| `GET /api/parcels/:id` | one parcel |

An error is answered as `{ "error": "..." }`. The support tool shows this text to the support team.
