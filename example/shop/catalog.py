"""The books on sale and the search."""

import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Book:
    """One physical copy. Two copies of the same title are two books."""

    id: int
    title: str
    author: str
    price_cents: int
    sold: bool = False


def search_key(text):
    """The text without accents and letter case. Both sides of a comparison go through it."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(letter for letter in decomposed if not unicodedata.combining(letter)).casefold()


def search(books, query):
    """Unsold books whose title or author contains the query, cheapest first."""
    wanted = search_key(query)
    found = [book for book in books
             if not book.sold and (wanted in search_key(book.title) or wanted in search_key(book.author))]
    return sorted(found, key=lambda book: book.price_cents)
