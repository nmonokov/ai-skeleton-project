import unittest
from datetime import date

from shop.reorder import Line, missing_parts, order_lines
from shop.stock import Part, Sale

TODAY = date(2026, 5, 31)
PAD = Part("NW-1", "Brake pad", "northway", 4)
BELL = Part("B-1", "Bell", "brix", 0)
ADDRESSES = {"northway": "northway", "brix": "brix"}


class MissingParts(unittest.TestCase):
    def test_counts_the_last_30_days(self):
        sales = [Sale(date(2026, 5, 1), "NW-1", 5), Sale(date(2026, 4, 30), "NW-1", 50), Sale(TODAY, "NW-1", 2)]
        self.assertEqual(missing_parts([PAD], sales, TODAY), [(PAD, 3)])

    def test_enough_in_stock(self):
        self.assertEqual(missing_parts([PAD], [Sale(TODAY, "NW-1", 4)], TODAY), [])


class OrderLines(unittest.TestCase):
    def test_whole_packs(self):
        lines, problems = order_lines([(PAD, 11)], ADDRESSES, ask=lambda address, part: (10, 125))
        self.assertEqual(lines, [Line("northway", "NW-1", "Brake pad", 20, 2500)])
        self.assertEqual(problems, [])

    def test_a_silent_supplier_does_not_stop_the_others(self):
        def ask(address, part):
            if address == "brix":
                raise TimeoutError
            return 1, 100

        lines, problems = order_lines([(BELL, 1), (PAD, 1)], ADDRESSES, ask)
        self.assertEqual([line.part for line in lines], ["NW-1"])
        self.assertIn("B-1", problems[0])


if __name__ == "__main__":
    unittest.main()
