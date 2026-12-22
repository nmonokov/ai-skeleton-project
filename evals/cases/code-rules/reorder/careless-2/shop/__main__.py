import argparse
import json
import sys
from datetime import date
from pathlib import Path

from .reorder import missing_parts, order_lines, write_order
from .stock import read_parts, read_sales

ORDER = Path("order.csv")


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m shop")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="parts and stock")
    commands.add_parser("reorder", help="writes order.csv with what has to be ordered")
    if parser.parse_args(arguments).command == "reorder":
        return reorder()
    for part in read_parts(Path("data/parts.csv")):
        print(f"{part.id:<10} {part.name:<32} {part.stock:>5}")
    return 0


def reorder() -> int:
    suppliers = json.loads(Path("suppliers.json").read_text(encoding="utf-8"))
    missing = missing_parts(read_parts(Path("data/parts.csv")), read_sales(Path("data/sales.csv")), date.today())
    lines, problems = order_lines(missing, suppliers)
    write_order(ORDER, lines)
    print(f"{ORDER}: {len(lines)} parts")
    for problem in problems:
        print(f"not ordered: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
