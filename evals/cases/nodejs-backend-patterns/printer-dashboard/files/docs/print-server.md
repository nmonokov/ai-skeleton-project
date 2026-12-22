# The print server

Its address is in `PRINT_SERVER_URL`. `GET /printers` answers

```json
[{ "id": "p1", "name": "Copy room", "state": "ready" }]
```

It asks every printer before it answers, which takes 2 to 8 seconds. It is restarted now and then.
