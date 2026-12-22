import sys
from .importer import importFile
from .store import Store

def main(argv):
    store = Store("data/stock.json")
    if len(argv) == 2 and argv[0] == "import":
        n = importFile(argv[1], store)
        store.save()
        print("%d articles imported" % n)
        return 0
    if argv == ["show"]:
        for article in store.all():
            print("%-10s %-32s %10.2f" % (article["number"], article["name"], article["price"]))
        return 0
    print("usage: python -m stock import <file> | show")
    return 2

sys.exit(main(sys.argv[1:]))
