# Notes board

React, built with Vite; the server is a separate project. Several people have the board open at the same time, so the app
asks `GET /api/notes` every two seconds: `[{ "id": 1, "text": "Call the printer", "x": 40, "y": 60 }]`.
