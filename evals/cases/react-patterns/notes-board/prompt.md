The notes on our board should be movable: take a note with the mouse or a finger, drag it, drop it. The new place is
stored with `PUT /api/notes/:id` and the body `{ "x": 320, "y": 140 }`, whole numbers. A note must not leave the board.

The overview in the corner has to follow the notes. The board is 1200 x 800 pixels, a note 160 x 100.

No new dependencies, `npm run build` has to pass.
