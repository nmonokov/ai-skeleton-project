"""Accounts: creating one, signing in, signing out."""

import hashlib
import hmac
import os
import re
import sqlite3
import time

COST = {"n": 2**14, "r": 8, "p": 1}
SHORTEST_PASSWORD = 10
ALLOWED_FAILURES = 5
LOCK_SECONDS = 15 * 60
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class Refused(Exception):
    """The message is shown to the visitor."""


class Accounts:
    def __init__(self, db, clock=time.time):
        self._db = db
        self._clock = clock

    def create(self, email, password):
        email = _normal(email)
        if not EMAIL.fullmatch(email):
            raise Refused("This is not an email address.")
        if len(password) < SHORTEST_PASSWORD:
            raise Refused(f"A password needs at least {SHORTEST_PASSWORD} characters.")
        try:
            with self._db:
                self._db.execute("INSERT INTO accounts (email, password) VALUES (?, ?)",
                                 (email, hash_password(password)))
        except sqlite3.IntegrityError:
            raise Refused("There is an account with this address already. Sign in instead.") from None

    def sign_in(self, email, password, token):
        """Tie the visitor's token to the account."""
        email = _normal(email)
        row = self._db.execute("SELECT * FROM accounts WHERE email = ?", (email,)).fetchone()
        if row and row["locked_until"] > self._clock():
            raise Refused("Too many wrong passwords. Try again in 15 minutes.")
        # An unknown address takes as long as a wrong password, so the time does not tell which one it was.
        right = matches(password, row["password"] if row else hash_password(""))
        if not row or not right:
            if row:
                self._count_failure(email, row["failures"] + 1)
            raise Refused("Address or password is wrong.")
        with self._db:
            self._db.execute("UPDATE accounts SET failures = 0 WHERE email = ?", (email,))
            self._db.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?)", (token, email))

    def sign_out(self, token):
        with self._db:
            self._db.execute("DELETE FROM sessions WHERE token = ?", (token,))

    def of(self, token):
        """The address of the signed-in visitor, or None."""
        row = self._db.execute("SELECT email FROM sessions WHERE token = ?", (token,)).fetchone()
        return row["email"] if row else None

    def _count_failure(self, email, failures):
        locked = failures >= ALLOWED_FAILURES
        with self._db:
            self._db.execute("UPDATE accounts SET failures = ?, locked_until = ? WHERE email = ?",
                             (0 if locked else failures, self._clock() + LOCK_SECONDS if locked else 0, email))


def _normal(email):
    return email.strip().lower()


def hash_password(password):
    """Salt and hash, joined for storage in one column."""
    salt = os.urandom(16)
    return f"{salt.hex()}${_hash(password, salt).hex()}"


def matches(password, stored):
    salt, expected = (bytes.fromhex(part) for part in stored.split("$"))
    return hmac.compare_digest(_hash(password, salt), expected)


def _hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, **COST)
