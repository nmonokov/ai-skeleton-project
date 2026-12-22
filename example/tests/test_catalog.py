import unittest

from shop import store
from shop.catalog import PAGE_SIZE, search


class Search(unittest.TestCase):
    def setUp(self):
        self.db = store.connect(":memory:")
        self.addCleanup(self.db.close)
        store.fill_with_samples(self.db)

    def titles(self, *query):
        return [book.title for book in search(self.db, *query).books]

    def test_every_word_has_to_match(self):
        self.assertEqual(self.titles("lighthouse"), ["The Second Lighthouse", "The Glass Lighthouse"])
        self.assertEqual(self.titles("hale light"), ["The Second Lighthouse"])
        self.assertEqual(self.titles("hale moreau"), [])

    def test_accents_and_case_do_not_matter(self):
        self.assertEqual([self.titles(query) for query in ("zoe", "ZOË")], [["Winter Letters"]] * 2)

    def test_sold_books_are_left_out(self):
        self.db.execute("UPDATE books SET sold = 1 WHERE author = 'Tom Hale'")
        self.assertEqual(self.titles("hale"), [])

    def test_newest_first_without_a_query(self):
        self.assertEqual(self.titles(" ")[0], store.SAMPLE[-1][0])

    def test_pages(self):
        for number in range(PAGE_SIZE + 1):
            store.add_book(self.db, f"Series {number}", "Many", 100)
        first, last, beyond = (search(self.db, "series", page) for page in (1, 2, 9))
        self.assertEqual((len(first.books), len(last.books), last.pages, last.found), (PAGE_SIZE, 1, 2, PAGE_SIZE + 1))
        self.assertEqual(beyond, last)


if __name__ == "__main__":
    unittest.main()
