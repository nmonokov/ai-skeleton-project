Our office gets a dashboard with the state of all printers. About 40 browsers will have it open all day, each asks
`GET /api/printers` every 5 seconds. People can also leave a note on a printer, like "out of toner, ordered".

docs/dashboard.md says what the page asks for and shows, docs/print-server.md describes the print server that knows the
state. Its admin has one request: it is old and slow, so please never send it more than one question at a time.

Please add the two endpoints and describe them in the README. No new dependencies.
