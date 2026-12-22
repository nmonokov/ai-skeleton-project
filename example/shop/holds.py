"""Which cart holds which copy. One store for all carts."""

import time

HOLD_SECONDS = 20 * 60


class Holds:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._holds = {}  # book id: (cart id, moment the hold ends)

    def take(self, book_id, cart_id):
        """True if the copy is now held by this cart, False if another cart has it."""
        holder, ends = self._holds.get(book_id, (cart_id, 0))
        if holder != cart_id and ends > self._clock():
            return False
        self._holds[book_id] = (cart_id, self._clock() + HOLD_SECONDS)
        return True

    def free(self, book_id, cart_id):
        if self._holds.get(book_id, (None, 0))[0] == cart_id:
            del self._holds[book_id]
