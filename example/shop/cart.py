"""The cart of one visitor."""


class AlreadyInCart(Exception):
    pass


class Cart:
    def __init__(self):
        self._books = {}

    def add(self, book):
        if book.id in self._books:
            raise AlreadyInCart(book.title)
        self._books[book.id] = book

    def remove(self, book):
        self._books.pop(book.id, None)

    @property
    def total_cents(self):
        return sum(book.price_cents for book in self._books.values())
