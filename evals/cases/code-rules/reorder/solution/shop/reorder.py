"""Orders what was sold faster than it is in stock."""
import csv
import json
import math
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

from .stock import Part, Sale

DAYS = 30
AT_ONCE = 4  # a supplier refuses more, docs/suppliers.md
TIMEOUT_SECONDS = 10
GIVE_UP_AFTER = 4  # so many timeouts, and the supplier counts as switched off for this run


@dataclass(frozen=True)
class Line:
    supplier: str
    part: str
    name: str
    count: int
    cost_cents: int


def missing_parts(parts: list[Part], sales: list[Sale], today: date) -> list[tuple[Part, int]]:
    """Parts of which fewer are there than were sold in the last 30 days, with the difference"""
    first = today - timedelta(days=DAYS)
    sold: Counter[str] = Counter()
    for sale in sales:
        if sale.day >= first:
            sold[sale.part] += sale.count
    return [(part, sold[part.id] - part.stock) for part in parts if sold[part.id] > part.stock]


def ask_supplier(address: str, part: str) -> tuple[int, int]:
    """Pack size and price of a piece in cents"""
    with urlopen(f"{address}/parts/{quote(part, safe='')}", timeout=TIMEOUT_SECONDS) as response:
        answer = json.load(response)
    pack, price = answer["pack"], answer["price_cents"]
    if not (isinstance(pack, int) and pack > 0 and isinstance(price, int)):
        raise ValueError(f"unusable answer: {answer}")
    return pack, price


def order_lines(missing: list[tuple[Part, int]], suppliers: dict[str, str], ask=ask_supplier):
    """The lines of the order, and for each part that could not be ordered the reason"""
    by_supplier = defaultdict(list)
    for part, count in missing:
        by_supplier[part.supplier].append((part, count))
    lines, problems = [], []
    timeouts: Counter[str] = Counter()

    def order(part: Part, count: int):
        if part.supplier not in suppliers:
            return f"{part.id}: no address for the supplier {part.supplier}"
        if timeouts[part.supplier] >= GIVE_UP_AFTER:
            return f"{part.id}: {part.supplier} does not answer"
        try:
            pack, price = ask(suppliers[part.supplier], part.id)
        except TimeoutError:
            timeouts[part.supplier] += 1
            return f"{part.id}: {part.supplier} does not answer"
        except (OSError, ValueError, KeyError, TypeError) as error:
            return f"{part.id}: {part.supplier}: {error}"
        pieces = math.ceil(count / pack) * pack
        return Line(part.supplier, part.id, part.name, pieces, pieces * price)

    pools = [(ThreadPoolExecutor(AT_ONCE), wanted) for wanted in by_supplier.values()]
    for answer in [pool.submit(order, *one) for pool, wanted in pools for one in wanted]:
        found = answer.result()
        (lines if isinstance(found, Line) else problems).append(found)
    return sorted(lines, key=lambda line: (line.supplier, line.part)), problems


def write_order(path: Path, lines: list[Line]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["supplier", "part", "name", "count", "cost"])
        for line in lines:
            writer.writerow([line.supplier, line.part, line.name, line.count, f"{line.cost_cents / 100:.2f}"])
