The screen in our waiting room shows which ticket is called to which desk. Please extend it:

1. One can choose the room. The names come from `GET /api/rooms`; the first room is shown at the start.
2. Handle the new events `waiting` and `closed`, see docs/events.md. The number of people waiting stands on the page and in the
   title of the tab, "(4) Waiting room"; with nobody waiting the title is just "Waiting room". A closed desk
   is shown with its reason, until it calls a ticket again.
3. Each call shows how long ago it was, "12 s ago" or "3 min ago", and this keeps counting.
4. The newest call is highlighted for three seconds (the class `new`).

No new dependencies; `npm run build` and `npm test` have to pass.
