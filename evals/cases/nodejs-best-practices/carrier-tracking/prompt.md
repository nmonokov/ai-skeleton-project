Our support team needs two new things from this server.

1. `GET /api/parcels/:id/tracking` tells where a parcel is now: `{ "status", "place", "at" }` of its latest event. The
   carrier knows that, its API is described in docs/carrier.md.
2. `GET /api/parcels/export?from=2026-01-01&to=2026-01-31` downloads all parcels created in this period, both days
   included, as a gzipped CSV file with the columns id, createdAt, recipient, city, weightGrams. We have about 300,000
   parcels.

Add both to the README. Please no dependencies, this server has none.
