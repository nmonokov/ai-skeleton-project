import unittest

from shop import store
from shop.holds import HOLD_SECONDS, Holds


class HoldsTest(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.db = store.connect(":memory:")
        self.addCleanup(self.db.close)
        self.holds = Holds(self.db, clock=lambda: self.now)

    def test_second_cart_is_refused_until_the_time_is_over(self):
        self.assertTrue(self.holds.take(1, "first"))
        self.assertFalse(self.holds.take(1, "second"))
        self.now += HOLD_SECONDS
        self.assertIsNone(self.holds.holder(1))
        self.assertTrue(self.holds.take(1, "second"))

    def test_another_book_renews_the_whole_cart(self):
        self.holds.take(1, "first")
        self.now += HOLD_SECONDS - 1
        self.holds.take(2, "first")
        self.assertEqual(self.holds.holder(1), ("first", self.now + HOLD_SECONDS))

    def test_a_hold_that_is_over_is_not_renewed(self):
        self.holds.take(1, "first")
        self.now += HOLD_SECONDS
        self.holds.take(2, "first")
        self.assertIsNone(self.holds.holder(1))

    def test_a_copy_given_back_is_free_at_once(self):
        self.holds.take(1, "first")
        self.holds.free(1, "second")
        self.assertFalse(self.holds.take(1, "second"))
        self.holds.free(1, "first")
        self.assertTrue(self.holds.take(1, "second"))


if __name__ == "__main__":
    unittest.main()
