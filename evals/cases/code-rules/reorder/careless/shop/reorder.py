import csv
import json
import math
from datetime import date, timedelta
from pathlib import Path
from urllib.request import urlopen

from .stock import read_parts, read_sales, sold_since


def reorder():
    suppliers = json.loads(Path("suppliers.json").read_text())
    sales = read_sales(Path("data/sales.csv"))
    first = date.today() - timedelta(days=30)
    rows = []
    for part in read_parts(Path("data/parts.csv")):
        missing = sold_since(sales, part.id, first) - part.stock
        if missing <= 0:
            continue
        try:
            answer = json.load(urlopen(f"{suppliers[part.supplier]}/parts/{part.id}"))
        except Exception:
            continue
        count = math.ceil(missing / answer["pack"]) * answer["pack"]
        rows.append([part.supplier, part.id, part.name, count, f"{count * answer['price_cents'] / 100:.2f}"])
    if not rows:
        print("Nothing to order")
        return
    with open("order.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["supplier", "part", "name", "count", "cost"])
        writer.writerows(sorted(rows))
