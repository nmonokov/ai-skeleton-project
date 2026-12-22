Our dashboard needs three things. The server already sends everything, see docs/api.md.

1. Show the tiles of the kinds `trend` and `top`. A trend shows a line for the period, the total of the period and by how
   many percent it changed against the period before. A top list shows its five best entries with their share of the
   total in percent.
2. Above the tiles one chooses 7, 30 or 90 days, for all tiles together. 30 is what it opens with.
3. A click on a tile opens it large in a dialog, with a table of all its numbers.

No new dependencies; `npm run build` and `npm test` have to pass.
