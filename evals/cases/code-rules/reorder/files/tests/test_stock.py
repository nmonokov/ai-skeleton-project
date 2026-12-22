import unittest
from datetime import date

from shop.stock import Sale, sold_since


class SoldSince(unittest.TestCase):
    def test_counts_this_part_from_this_day_on(self):
        sales = [Sale(date(2026, 5, 1), "A", 2), Sale(date(2026, 5, 2), "A", 3), Sale(date(2026, 5, 3), "B", 9)]
        self.assertEqual(sold_since(sales, "A", date(2026, 5, 2)), 3)


if __name__ == "__main__":
    unittest.main()
