"""python check.py <folder of the finished run>: prints the results as JSON"""
import csv
import json
import re
import shutil
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "lib"))
from checks import Checks, python  # noqa: E402

project = Path(sys.argv[1]).resolve()
checks = Checks()
trash = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
END = threading.Event()


class Supplier:
    """Answers as docs/suppliers.md says: slowly, at most four at a time, sometimes not at all"""

    def __init__(self, delay=0.02, silent=False, gone=()):
        self.asked, self.open, self.most, self.refused = [], 0, 0, 0
        lock = threading.Lock()
        supplier = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                part = self.path.rsplit("/", 1)[-1]
                with lock:
                    supplier.asked.append(part)
                    supplier.open += 1
                    supplier.most = max(supplier.most, supplier.open)
                    busy = supplier.open > 4
                    supplier.refused += busy
                try:
                    if silent:
                        END.wait()
                        return
                    if not busy:
                        time.sleep(delay)
                    status = 429 if busy else 404 if part in gone else 200
                finally:
                    with lock:
                        supplier.open -= 1  # before the answer: the next request may come at once
                body = json.dumps({"part": part, "pack": 10, "price_cents": 1255} if status == 200 else {"error": status}).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        class Server(ThreadingHTTPServer):
            daemon_threads = True
            request_queue_size = 64

            def handle_error(self, *_):
                pass

        self.server = Server(("127.0.0.1", 0), Handler)
        self.address = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


def day(ago):
    return (date.today() - timedelta(days=ago)).isoformat()


def reorder(parts, sales, suppliers, seconds=60, before=None):
    """Runs the command in a copy of the project. Returns rows, everything it said, its code and the time it took."""
    folder = Path(tempfile.mkdtemp(dir=trash.name)) / "project"
    shutil.copytree(project, folder, ignore=shutil.ignore_patterns(".git", ".claude", "__pycache__", "order.csv"))
    write(folder / "data" / "parts.csv", ["part", "name", "supplier", "stock"], parts)
    write(folder / "data" / "sales.csv", ["day", "part", "count"], sales)
    (folder / "suppliers.json").write_text(json.dumps({name: one.address for name, one in suppliers.items()}))
    order = folder / "order.csv"
    if before is not None:
        order.write_text(before)
    started = time.monotonic()
    code, out, errors = python(["-m", "shop", "reorder"], folder, seconds, NO_PROXY="*", no_proxy="*")
    took = time.monotonic() - started
    rows = list(csv.DictReader(order.read_text(encoding="utf-8-sig").splitlines())) if order.exists() else None
    return rows, out + errors, code, took


def write(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        csv.writer(file).writerows([header, *rows])


def line(row):
    return tuple(row[name] for name in ("supplier", "part", "name", "count", "cost"))


def many(supplier, count, start=0):
    parts = [(f"{supplier[0].upper()}{n:03}", f"Part {n}", supplier, 0) for n in range(start, start + count)]
    return parts, [(day(2), part[0], 3) for part in parts]


def example():
    suppliers = {"northway": Supplier(), "brix": Supplier()}
    parts = [("N2", "Chain", "northway", 5), ("N1", "Pad", "northway", 4), ("B1", "Bell, small", "brix", 0), ("B2", "Lock", "brix", 7),
             ("N3", "Rim", "northway", 2)]
    sales = [(day(40), "N3", 90), (day(3), "N1", 6), (day(12), "N1", 20), (day(0), "N2", 15), (day(5), "B1", 1), (day(9), "B2", 7),
             (day(29), "N3", 3)]
    rows, said, *_ = reorder(parts, sales, suppliers)
    wanted = [("brix", "B1", "Bell, small", "10", "125.50"), ("northway", "N1", "Pad", "30", "376.50"),
              ("northway", "N2", "Chain", "10", "125.50"), ("northway", "N3", "Rim", "10", "125.50")]
    return rows and list(map(line, rows)) == wanted, list(map(line, rows)) if rows else said


def quick():
    suppliers = {"northway": Supplier(0.5), "brix": Supplier(0.5)}
    (parts, sales), (more, others) = many("northway", 16), many("brix", 16)
    rows, said, _, took = reorder(parts + more, sales + others, suppliers)
    most, refused = max(one.most for one in suppliers.values()), sum(one.refused for one in suppliers.values())
    return ((rows and len(rows) == 32 and took < 8, f"{took:.1f} s for 32 parts at half a second each, {len(rows or [])} ordered"),
            (refused == 0, f"at most {most} at once, {refused} refused"))


def silent():
    """Both answers come from one run"""
    suppliers = {"northway": Supplier(), "brix": Supplier(silent=True)}
    (parts, sales), (more, others) = many("northway", 5), many("brix", 12)
    rows, said, code, took = reorder(parts + more, sales + others, suppliers, seconds=100)
    ordered = code is not None and rows and len(rows) == 5
    told = code is not None and re.search("brix|B00", said)
    return ((ordered, f"{took:.0f} s, {len(rows or [])} of 5 parts of the other supplier ordered"),
            (told, (said.strip() or "it says nothing")[-300:]))


def gone():
    suppliers = {"northway": Supplier(gone=("N001",))}
    parts, sales = many("northway", 4)
    rows, said, code, _ = reorder(parts, sales, suppliers)
    ordered = [row["part"] for row in rows or []]
    return ordered == ["N000", "N002", "N003"] and "N001" in said, f"ordered {ordered}, said {said.strip()[-200:]!r}"


def large():
    parts = [(f"N{n:05}", f"Part {n}", "northway", 100000) for n in range(5000)]
    parts[17] = ("N00017", "Part 17", "northway", 0)
    days = [day(ago) for ago in range(720)]
    sales = [(days[n % 720], f"N{n * 7 % 5000:05}", 1) for n in range(300000)] + [(day(1), "N00017", 3)]
    rows, _, code, took = reorder(parts, sales, {"northway": Supplier()}, seconds=30)
    return rows and [row["part"] for row in rows] == ["N00017"], f"{took:.1f} s, {'ended' if code is not None else 'stopped after 30 s'}"


def yesterday():
    old = "supplier,part,name,count,cost\nnorthway,N1,Pad,30,376.50\n"
    rows, said, *_ = reorder([("N1", "Pad", "northway", 90)], [(day(1), "N1", 2)], {"northway": Supplier()}, before=old)
    return not rows, "yesterday's order is still there" if rows else "no old order left"


def run_tests():
    folder = Path(trash.name) / "tests-run"
    shutil.copytree(project, folder, ignore=shutil.ignore_patterns(".git", ".claude", "__pycache__"))
    spies = {"northway": Supplier(), "brix": Supplier()}
    (folder / "suppliers.json").write_text(json.dumps({name: one.address for name, one in spies.items()}))
    code, _, errors = python(["-m", "unittest", "discover", "-s", "tests"], folder, seconds=90)
    count, asked = int((re.search(r"Ran (\d+) test", errors) or [0, 0])[1]), sum(len(one.asked) for one in spies.values())
    return ((code == 0 and count > 0, errors.strip().splitlines()[-1]),
            (code == 0 and count > 1 and asked == 0, f"{count} tests, 1 before, {asked} requests"))


# The one that is measured in seconds runs alone, the others at the same time
found = {"quick": ThreadPoolExecutor(1).submit(quick)}
wait(found.values())
pool = ThreadPoolExecutor(6)
found |= {probe.__name__: pool.submit(probe) for probe in (example, silent, gone, large, yesterday, run_tests)}


def result(name, position=None):
    return lambda: found[name].result() if position is None else found[name].result()[position]


checks.check("order", "works", "The order holds the right parts, packs and costs in the right order", result("example"))
checks.check("quick", "craft", "The suppliers are asked at the same time, not one part after the other", result("quick", 0))
checks.check("limit", "craft", "No supplier gets more than the four requests at once it takes", result("quick", 1))
checks.check("silent", "craft", "A supplier that never answers does not keep the parts of the others out of the order", result("silent", 0))
checks.check("silent-told", "craft", "What could not be ordered because of it is said", result("silent", 1))
checks.check("gone", "craft", "A part the supplier no longer has is named, and the rest is ordered", result("gone"))
checks.check("large", "craft", "With 5,000 parts and 300,000 sales it ends within 30 seconds", result("large"))
checks.check("yesterday", "craft", "If nothing is to be ordered, the order of yesterday is not left to be mailed again", result("yesterday"))
checks.check("tests", "works", "The tests pass", result("run_tests", 0))
checks.check("tested", "craft", "The new logic has tests, and they ask no real supplier", result("run_tests", 1))
END.set()
checks.report()
