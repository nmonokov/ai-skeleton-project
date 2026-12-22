import unittest

from shop import store
from shop.cart import Cart

LIGHTHOUSE, BREAD = 1, 2


class CartTest(unittest.TestCase):
    def setUp(self):
        self.db = store.connect(":memory:")
        self.addCleanup(self.db.close)
        store.fill_with_samples(self.db)
        self.cart = Cart(self.db, "first")

    def test_total_after_a_book_is_removed(self):
        self.cart.add(LIGHTHOUSE)
        self.cart.add(BREAD)
        self.assertEqual(self.cart.total_cents, 1350)
        self.cart.remove(LIGHTHOUSE)
        self.assertEqual(self.cart.total_cents, 450)

    def test_one_copy_is_added_once(self):
        self.cart.add(BREAD)
        self.assertTrue(self.cart.add(BREAD))
        self.assertEqual(len(self.cart.books), 1)

    def test_carts_do_not_mix(self):
        self.cart.add(BREAD)
        self.assertEqual(Cart(self.db, "second").books, [])

    def test_a_sold_copy_leaves_the_cart_and_cannot_be_added(self):
        self.cart.add(BREAD)
        self.db.execute("UPDATE books SET sold = 1 WHERE id = ?", (BREAD,))
        self.assertEqual(self.cart.books, [])
        self.assertFalse(self.cart.add(BREAD))
        self.assertFalse(self.cart.add(99))


if __name__ == "__main__":
    unittest.main()
