"""Passwords at rest and at sign-in."""

import hashlib
import hmac
import os

COST = {"n": 2**14, "r": 8, "p": 1}


def hash_password(password):
    """Salt and hash, joined for storage in one column."""
    salt = os.urandom(16)
    return f"{salt.hex()}${_hash(password, salt).hex()}"


def matches(password, stored):
    salt, expected = (bytes.fromhex(part) for part in stored.split("$"))
    return hmac.compare_digest(_hash(password, salt), expected)


def _hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, **COST)
