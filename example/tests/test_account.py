import unittest

from shop import store
from shop.account import ALLOWED_FAILURES, LOCK_SECONDS, Accounts, Refused, hash_password, matches

EMAIL, PASSWORD = "ines@example.org", "long enough"


class AccountsTest(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.db = store.connect(":memory:")
        self.addCleanup(self.db.close)
        self.accounts = Accounts(self.db, clock=lambda: self.now)
        self.accounts.create(EMAIL, PASSWORD)

    def refused(self, call, *arguments):
        with self.assertRaises(Refused) as caught:
            call(*arguments)
        return str(caught.exception)

    def test_sign_in_and_out(self):
        self.accounts.sign_in(" Ines@Example.org ", PASSWORD, "token")
        self.assertEqual(self.accounts.of("token"), EMAIL)
        self.accounts.sign_out("token")
        self.assertIsNone(self.accounts.of("token"))

    def test_unknown_address_and_wrong_password_read_the_same(self):
        self.assertEqual(self.refused(self.accounts.sign_in, "nobody@example.org", PASSWORD, "t"),
                         self.refused(self.accounts.sign_in, EMAIL, "something else", "t"))

    def test_five_wrong_passwords_lock_the_account_for_a_while(self):
        for _ in range(ALLOWED_FAILURES):
            self.refused(self.accounts.sign_in, EMAIL, "something else", "t")
        self.assertIn("Too many", self.refused(self.accounts.sign_in, EMAIL, PASSWORD, "t"))
        self.now += LOCK_SECONDS
        self.accounts.sign_in(EMAIL, PASSWORD, "t")

    def test_what_an_account_needs(self):
        self.assertIn("not an email", self.refused(self.accounts.create, "ines", PASSWORD))
        self.assertIn("at least 10", self.refused(self.accounts.create, "tom@example.org", "short"))
        self.assertIn("already", self.refused(self.accounts.create, EMAIL.upper(), PASSWORD))

    def test_same_password_gets_different_hashes(self):
        first, second = hash_password(PASSWORD), hash_password(PASSWORD)
        self.assertNotEqual(first, second)
        self.assertTrue(matches(PASSWORD, first) and matches(PASSWORD, second))


if __name__ == "__main__":
    unittest.main()
