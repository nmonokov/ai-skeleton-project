import unittest

from shop.catalog import Book, search

BOOKS = [
    Book(1, "The Glass Lighthouse", "Ines Moreau", 900),
    Book(2, "Bread for Beginners", "Tom Hale", 450),
    Book(3, "The Second Lighthouse", "Tom Hale", 300, sold=True),
]


class Search(unittest.TestCase):
    def test_part_of_a_title(self):
        self.assertEqual([book.id for book in search(BOOKS, "glass")], [1])

    def test_part_of_an_author(self):
        self.assertEqual([book.id for book in search(BOOKS, "hale")], [2])

    def test_accents_do_not_matter(self):
        books = [Book(4, "Winter Letters", "Zoë Lindqvist", 700)]
        self.assertEqual([len(search(books, query)) for query in ("zoe", "ZOË")], [1, 1])

    def test_sold_books_are_left_out(self):
        self.assertEqual([book.id for book in search(BOOKS, "lighthouse")], [1])


if __name__ == "__main__":
    unittest.main()
