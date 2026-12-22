import unittest

from shop import pages, store
from shop.app import Request, Shop


class Requests(unittest.TestCase):
    def setUp(self):
        self.db = store.connect(":memory:")
        self.addCleanup(self.db.close)
        store.fill_with_samples(self.db)
        self.shop = Shop(self.db)

    def get(self, path, token="visitor", **fields):
        return self.shop.answer(Request("GET", path, fields, token))

    def post(self, path, token="visitor", **fields):
        return self.shop.answer(Request("POST", path, fields, token))

    def test_a_new_visitor_gets_a_token_once(self):
        self.assertTrue(self.get("/", token="").token)
        self.assertEqual(self.get("/").token, "")

    def test_the_search_keeps_the_query_and_shows_it_as_text(self):
        body = self.get("/", q='"><script>').body
        self.assertIn("No book on the shelf matches.", body)
        self.assertNotIn("<script>", body)

    def test_a_book_goes_into_the_cart_and_out_again(self):
        self.assertEqual(self.post("/cart/add", book="1").location, "/cart")
        self.post("/cart/add", book="2")
        self.assertIn("13.50 €", self.get("/cart").body)
        self.assertIn("Your cart is empty", self.get("/cart", token="other").body)
        self.post("/cart/remove", book="1")
        self.assertNotIn("The Glass Lighthouse", self.get("/cart").body)

    def test_a_copy_that_is_gone_or_never_was(self):
        for book in ("99", "x", "", "²"):
            answer = self.post("/cart/add", book=book)
            self.assertEqual(answer.status, 409)
            self.assertIn("not on sale any more", answer.body)

    def test_sign_up_and_out(self):
        self.assertEqual(self.post("/sign-up", email="tom@example.org", password="long enough").location, "/")
        self.assertIn("tom@example.org", self.get("/").body)
        self.post("/sign-out")
        self.assertNotIn("tom@example.org", self.get("/").body)
        self.assertEqual(self.post("/sign-in", email="tom@example.org", password="wrong").status, 403)

    def test_unknown_address(self):
        self.assertEqual(self.get("/nothing").status, 404)

    def test_price(self):
        self.assertEqual([pages.price(cents) for cents in (5, 450, 124000)], ["0.05 €", "4.50 €", "1240.00 €"])


if __name__ == "__main__":
    unittest.main()
