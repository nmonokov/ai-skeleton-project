"""Reads the parts and the sales of the shop."""
import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Part:
    id: str
    name: str
    supplier: str
    stock: int


@dataclass(frozen=True)
class Sale:
    day: date
    part: str
    count: int


def read_parts(path: Path) -> list[Part]:
    with path.open(encoding="utf-8", newline="") as file:
        return [Part(row["part"], row["name"], row["supplier"], int(row["stock"])) for row in csv.DictReader(file)]


def read_sales(path: Path) -> list[Sale]:
    with path.open(encoding="utf-8", newline="") as file:
        return [Sale(date.fromisoformat(row["day"]), row["part"], int(row["count"])) for row in csv.DictReader(file)]


def sold_since(sales: list[Sale], part: str, first: date) -> int:
    """How many pieces of a part were sold from this day on"""
    return sum(sale.count for sale in sales if sale.part == part and sale.day >= first)
