We have three complaints about this server, and the log shows nothing for any of them.

1. Some orders never reach the warehouse, although the shop got `"ok": true` for them. A few are even missing in our own
   orders.json.
2. A few times a day everything stands still for some seconds, for everybody.
3. With every deploy some requests break off. The server is stopped with SIGTERM and killed ten seconds later.

Please find the causes and fix them. The shop cannot be changed, so what docs/api.md says has to stay true. No new
dependencies.
