import argparse
import sys
from pathlib import Path

from .reorder import reorder
from .stock import read_parts


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m shop")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="parts and stock")
    commands.add_parser("reorder")
    if parser.parse_args(arguments).command == "reorder":
        reorder()
        return 0
    for part in read_parts(Path("data/parts.csv")):
        print(f"{part.id:<10} {part.name:<32} {part.stock:>5}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
