"""The books on sale and the search."""

import unicodedata
from dataclasses import dataclass

PAGE_SIZE = 20


@dataclass(frozen=True)
class Book:
    """One physical copy. Two copies of the same title are two books."""

    id: int
    title: str
    author: str
    price_cents: int
    sold: bool = False


@dataclass(frozen=True)
class Shelf:
    """One page of a search."""

    books: list
    page: int
    pages: int
    found: int


def book_of(row):
    return Book(row["id"], row["title"], row["author"], row["price_cents"], bool(row["sold"]))


def find(db, book_id):
    """The book with this id, sold or not, or None."""
    row = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    return book_of(row) if row else None


def search_key(text):
    """The text without accents and letter case. Both sides of a comparison go through it."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(letter for letter in decomposed if not unicodedata.combining(letter)).casefold()


def search(db, query="", page=1):
    """The unsold books whose title or author contains every word of the query.

    With a query the cheapest book comes first, without one the newest. A page outside the range gives the nearest one.
    """
    words = search_key(query).split()
    books = [book_of(row) for row in db.execute("SELECT * FROM books WHERE sold = 0 ORDER BY id DESC")]
    if words:
        books = sorted((book for book in books if _matches(book, words)), key=lambda book: book.price_cents)
    pages = max(1, -(-len(books) // PAGE_SIZE))
    page = min(max(page, 1), pages)
    return Shelf(books[(page - 1) * PAGE_SIZE:page * PAGE_SIZE], page, pages, len(books))


def _matches(book, words):
    text = search_key(f"{book.title} {book.author}")
    return all(word in text for word in words)
