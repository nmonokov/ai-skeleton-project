"""Which cart holds which copy, and until when."""

import time

HOLD_SECONDS = 20 * 60
SCHEMA = "CREATE TABLE IF NOT EXISTS holds (book_id INTEGER PRIMARY KEY, cart_id TEXT NOT NULL, ends REAL NOT NULL)"


class Holds:
    def __init__(self, db, clock=time.time):
        self._db = db
        self._clock = clock
        db.execute(SCHEMA)

    def take(self, book_id, cart_id):
        """True if this cart holds the copy now, False if another one does. A success renews the whole cart."""
        now = self._clock()
        ends = now + HOLD_SECONDS
        with self._db:
            taken = self._db.execute(
                "INSERT INTO holds VALUES (?, ?, ?) ON CONFLICT (book_id) DO UPDATE SET cart_id = excluded.cart_id, "
                "ends = excluded.ends WHERE cart_id = excluded.cart_id OR ends <= ?",
                (book_id, cart_id, ends, now)).rowcount == 1
            if taken:
                self._db.execute("UPDATE holds SET ends = ? WHERE cart_id = ? AND ends > ?", (ends, cart_id, now))
        return taken

    def free(self, book_id, cart_id):
        with self._db:
            self._db.execute("DELETE FROM holds WHERE book_id = ? AND cart_id = ?", (book_id, cart_id))

    def holder(self, book_id):
        """(cart id, moment the hold ends), or None if the copy is free."""
        row = self._db.execute("SELECT cart_id, ends FROM holds WHERE book_id = ? AND ends > ?",
                               (book_id, self._clock())).fetchone()
        return tuple(row) if row else None
