import os
import tempfile
import unittest

from stock.importer import cleanName, guessSeparator, importFile, parsePrice
from stock.store import Store

SAMPLES = os.path.join(os.path.dirname(__file__), "..", "samples")


class ImporterTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.store = Store(os.path.join(self.folder.name, "stock.json"))

    def test_northway(self):
        self.assertEqual(importFile(os.path.join(SAMPLES, "northway.csv"), self.store), 6)
        self.assertEqual(self.store.get("NW-100")["price"], 1149.00)

    def test_brix(self):
        importFile(os.path.join(SAMPLES, "brix.csv"), self.store)
        self.assertEqual(self.store.get("B77")["price"], 18.9)

    def test_separator(self):
        self.assertEqual(guessSeparator("a;b;c"), ";")

    def test_clean_name(self):
        self.assertEqual(cleanName(" Bell   small "), "Bell small")

    def test_price(self):
        self.assertEqual(parsePrice("12.50"), 12.5)


if __name__ == "__main__":
    unittest.main()
