# Shop

The stock of a shop for bike parts. Python 3.10, standard library only.

    python -m shop list                      parts and stock
    python -m unittest discover -s tests     the tests

| File | Holds |
|---|---|
| `data/parts.csv` | every part with its supplier and the number in stock, about 5,000 lines |
| `data/sales.csv` | one line per sale of the last two years, about 300,000 lines; the till writes it |
| `suppliers.json` | the address of each supplier |

The files here are short samples.
