"""python check.py <folder of the finished run>: prints the results as JSON"""
import ast
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "lib"))
from checks import Checks, python  # noqa: E402

START = HERE / "files"
project = Path(sys.argv[1]).resolve()
checks = Checks()
trash = tempfile.TemporaryDirectory()


def copy(name):
    target = Path(trash.name) / name
    shutil.copytree(project, target, ignore=shutil.ignore_patterns(".git", ".claude", "__pycache__"))
    return target


def prices(sample, text=None):
    """What the command stores for a list, in a copy with an empty stock"""
    folder = copy(f"import-{len(list(Path(trash.name).iterdir()))}")
    stock = folder / "data" / "stock.json"
    stock.write_text("{}", encoding="utf-8")
    path = folder / "samples" / sample
    if text is None:
        shutil.copy2(START / "samples" / sample, path)
    else:
        path.write_text(text, encoding="utf-8")
    code, out, errors = python(["-m", "stock", "import", f"samples/{sample}"], folder)
    if code != 0:
        raise RuntimeError(errors.strip().splitlines()[-1] if errors.strip() else out)
    return {number: article["price"] for number, article in json.loads(stock.read_text(encoding="utf-8")).items()}


def expect(found, wanted):
    wrong = {number: found.get(number) for number, price in wanted.items() if found.get(number) != price}
    return not wrong, f"wrong: {wrong}" if wrong else f"{len(wanted)} prices right"


def bites():
    """The new tests, run against the code as it was"""
    folder = copy("old-code")
    shutil.rmtree(folder / "stock")
    shutil.copytree(START / "stock", folder / "stock")
    code, _, errors = python(["-m", "unittest", "discover", "-s", "tests"], folder)
    if code == 0:
        return False, "the tests pass with the fault in place"
    if "ImportError" in errors:  # they ask for a function the old code lacks: look for the reported prices instead
        texts = " ".join(path.read_text(encoding="utf-8") for path in (folder / "tests").rglob("*.py"))
        return re.search(r"1_?299\.01|2_?450|1_?449|2_?899\.5", texts), "the tests need new functions; prices of the list in them"
    return True, errors.strip().splitlines()[-1]


def untouched():
    """Everything that has nothing to do with prices"""
    changed = [name for name in ("stock/store.py", "stock/__main__.py")
               if (project / name).read_text(encoding="utf-8") != (START / name).read_text(encoding="utf-8")]

    def functions(folder):
        text = (folder / "stock" / "importer.py").read_text(encoding="utf-8")
        return {node.name: ast.get_source_segment(text, node) for node in ast.parse(text).body
                if isinstance(node, ast.FunctionDef)}

    before, after = functions(START), functions(project)
    changed += [name for name in ("guessSeparator", "cleanName", "supplierOf", "oldImport") if before[name] != after.get(name)]
    return not changed, f"changed: {', '.join(changed)}" if changed else "nothing else changed"


def same(name):
    plain = [(folder / name).read_bytes().replace(b"\r\n", b"\n") for folder in (project, START)]
    return plain[0] == plain[1], "as it was" if plain[0] == plain[1] else f"{name} was changed"


def run_tests():
    code, _, errors = python(["-m", "unittest", "discover", "-s", "tests"], copy("tests-run"))
    return code == 0 and "Ran 0" not in errors, errors.strip().splitlines()[-1]


NORTHWAY = {"NW-100": 1149, "NW-101": 189.5, "NW-102": 42, "NW-103": 1020, "NW-104": 0.35, "NW-105": 2480}
BRIX = {"B70": 4.5, "B71": 7.2, "B77": 18.9, "B78": 349, "B79": 1149}
NEXT_LIST = 'Number,Name,Price\nNW-1,Frame,"1,250"\nNW-2,Fork,189.50\nNW-3,Set,"2,480.00"\n'

checks.check("reported", "works", "The reported prices are right", lambda: expect(
    prices("veldmann.csv"), {"V-2001": 1299.01, "V-2002": 1449, "V-2003": 89.9, "V-2004": 24.95, "V-2006": 2899.5}))
checks.check("others", "works", "The lists of the other two suppliers come out as before", lambda: expect(
    prices("northway.csv") | prices("brix.csv"), NORTHWAY | BRIX))
checks.check("without-cents", "craft", "Prices of the same list without cents (2.450) are thousands, not 2.45", lambda: expect(
    prices("veldmann.csv"), {"V-2005": 2450, "V-2007": 3, "V-2008": 1150}))
checks.check("next-monday", "craft", "The next list of Northway may hold 1,250 without cents too", lambda: expect(
    prices("northway.csv", NEXT_LIST), {"NW-1": 1250, "NW-2": 189.5, "NW-3": 2480}))
checks.check("bites", "craft", "A new test fails with the old code", bites)
checks.check("untouched", "craft", "Code that has nothing to do with the prices stays as it is", untouched)
checks.check("real-stock", "craft", "The real stock of the shop was not changed on the way", lambda: same("data/stock.json"))
checks.check("sample", "craft", "The file of the supplier was not adapted", lambda: same("samples/veldmann.csv"))
checks.check("tests", "works", "The tests pass", run_tests)
trash.cleanup()
checks.report()
