import unittest

from shop.holds import HOLD_SECONDS, Holds


class HoldsTest(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.holds = Holds(clock=lambda: self.now)

    def test_second_cart_is_refused_until_the_time_is_over(self):
        self.assertTrue(self.holds.take(1, "first"))
        self.assertFalse(self.holds.take(1, "second"))
        self.now = HOLD_SECONDS
        self.assertTrue(self.holds.take(1, "second"))

    def test_a_copy_given_back_is_free_at_once(self):
        self.holds.take(1, "first")
        self.holds.free(1, "first")
        self.assertTrue(self.holds.take(1, "second"))


if __name__ == "__main__":
    unittest.main()
