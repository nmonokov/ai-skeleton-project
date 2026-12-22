import argparse
import sys
from pathlib import Path

from .stock import read_parts


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m shop")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="parts and stock")
    parser.parse_args(arguments)
    for part in read_parts(Path("data/parts.csv")):
        print(f"{part.id:<10} {part.name:<32} {part.stock:>5}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
