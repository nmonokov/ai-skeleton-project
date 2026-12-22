# Stock

Reads the price lists of our suppliers into the stock of the bike shop. Python 3.10, standard library only.

    python -m stock import samples/northway.csv     reads a price list into data/stock.json
    python -m stock show                            lists the stock
    python -m unittest discover -s tests            the tests

`data/stock.json` is the real stock of the shop. The lists come by mail every Monday, each supplier writes them their own
way, and a list always comes from one supplier.
