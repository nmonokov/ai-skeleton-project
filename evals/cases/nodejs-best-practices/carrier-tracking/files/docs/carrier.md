# The carrier's API

Base address in `CARRIER_URL`, our key in `CARRIER_KEY`. The key goes into the header `X-Api-Key` of every request.

`GET /v2/shipments/{trackingCode}`

```json
{
  "trackingCode": "RX 204/7",
  "events": [
    { "status": "in transit", "place": "Leipzig hub", "at": "2026-03-02T04:10:00Z" },
    { "status": "picked up", "place": "Berlin", "at": "2026-03-01T16:45:00Z" }
  ]
}
```

- The events come in no particular order. A parcel that was announced but not picked up yet has none.
- A tracking code the carrier does not know is answered with 404.
- An answer usually takes 200 to 800 ms. The carrier has a maintenance window on most nights.
