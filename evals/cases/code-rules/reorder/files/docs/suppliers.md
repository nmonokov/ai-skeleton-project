# Suppliers

All suppliers use the same software. `GET <address>/parts/<part>` answers

    {"part": "NW-100", "pack": 10, "price_cents": 1250}

`price_cents` is the price of one piece. An answer takes about a second. A supplier takes at most four requests at the same
time and refuses more with 429. A part it no longer has is a 404. Now and then the computer of a supplier is switched on but
does not answer at all.
