"""The cart of one visitor."""

from shop.catalog import book_of


class Cart:
    """The rows of one cart in the database. The id is the visitor's token."""

    def __init__(self, db, cart_id):
        self._db = db
        self._id = cart_id

    def add(self, book_id):
        """Put an unsold copy in, once. False if there is no such copy on sale."""
        with self._db:
            on_sale = self._db.execute("SELECT 1 FROM books WHERE id = ? AND sold = 0", (book_id,)).fetchone()
            if on_sale:
                self._db.execute("INSERT OR IGNORE INTO cart_items VALUES (?, ?)", (self._id, book_id))
        return bool(on_sale)

    def remove(self, book_id):
        with self._db:
            self._db.execute("DELETE FROM cart_items WHERE cart_id = ? AND book_id = ?", (self._id, book_id))

    @property
    def books(self):
        """In the order they were put in. A copy sold in the meantime is left out."""
        rows = self._db.execute("SELECT books.* FROM cart_items JOIN books ON books.id = book_id "
                                "WHERE cart_id = ? AND sold = 0 ORDER BY cart_items.rowid", (self._id,))
        return [book_of(row) for row in rows]

    @property
    def total_cents(self):
        return sum(book.price_cents for book in self.books)
