"""The database of the shop, one SQLite file. Every module gets its connection from here."""

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL, price_cents INTEGER NOT NULL,
    sold INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS cart_items (
    cart_id TEXT NOT NULL, book_id INTEGER NOT NULL REFERENCES books (id), PRIMARY KEY (cart_id, book_id));
CREATE TABLE IF NOT EXISTS accounts (
    email TEXT PRIMARY KEY, password TEXT NOT NULL, failures INTEGER NOT NULL DEFAULT 0,
    locked_until REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, email TEXT NOT NULL REFERENCES accounts (email));
"""
SAMPLE = [
    ("The Glass Lighthouse", "Ines Moreau", 900), ("Bread for Beginners", "Tom Hale", 450),
    ("The Second Lighthouse", "Tom Hale", 300), ("Winter Letters", "Zoë Lindqvist", 700),
    ("A Map of Quiet Places", "Ruth Okafor", 1250), ("Atlas of Harbours, 12 volumes", "Emil Sorge", 124000),
]


def connect(path):
    """A connection with all tables in place. `:memory:` gives an empty shop for a test."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def add_book(db, title, author, price_cents):
    with db:
        return db.execute("INSERT INTO books (title, author, price_cents) VALUES (?, ?, ?)",
                          (title, author, price_cents)).lastrowid


def fill_with_samples(db):
    """Give an empty shop some books to look at."""
    if db.execute("SELECT 1 FROM books").fetchone() is None:
        for book in SAMPLE:
            add_book(db, *book)
