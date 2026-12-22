import unittest

from shop.cart import AlreadyInCart, Cart
from shop.catalog import Book

LIGHTHOUSE = Book(1, "The Glass Lighthouse", "Ines Moreau", 900)
BREAD = Book(2, "Bread for Beginners", "Tom Hale", 450)


class CartTest(unittest.TestCase):
    def test_total_after_a_book_is_removed(self):
        cart = Cart()
        cart.add(LIGHTHOUSE)
        cart.add(BREAD)
        self.assertEqual(cart.total_cents, 1350)
        cart.remove(LIGHTHOUSE)
        self.assertEqual(cart.total_cents, 450)

    def test_one_copy_is_added_once(self):
        cart = Cart()
        cart.add(BREAD)
        with self.assertRaises(AlreadyInCart):
            cart.add(BREAD)


if __name__ == "__main__":
    unittest.main()
