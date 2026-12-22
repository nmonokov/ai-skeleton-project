import unittest

from shop.password import hash_password, matches


class Password(unittest.TestCase):
    def test_same_password_gets_different_hashes(self):
        self.assertNotEqual(hash_password("long enough"), hash_password("long enough"))

    def test_only_the_right_password_matches(self):
        stored = hash_password("long enough")
        self.assertTrue(matches("long enough", stored))
        self.assertFalse(matches("long enougH", stored))


if __name__ == "__main__":
    unittest.main()
