#!/usr/bin/env python3
"""Print what a spreadsheet report holds: sheets, sizes, header and sample rows, number formats, charts.

Works on .xlsx (needs openpyxl) and .ods (standard library only). Use it to check a report a test or
the app produced without Excel or LibreOffice: it shows whether every chart's series point at rows that
hold numbers, which is where a report most often breaks.

Usage:
  python inspect_report.py report.xlsx [--rows 5]
  python inspect_report.py report.ods

Exit code 1 when a chart series points outside the sheet's data or at cells without numbers.
"""
import argparse
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

problems = []


def problem(message):
    problems.append(message)
    print("  PROBLEM: " + message)


# ---------- xlsx ----------

def xlsx_ref_cells(workbook, ref):
    """Resolve "'Sheet'!$B$2:$B$9" to a list of cell values, or None if the sheet is missing."""
    from openpyxl.utils.cell import range_boundaries
    sheet_name, _, cells = ref.rpartition("!")
    sheet_name = sheet_name.strip("'").replace("''", "'")
    if sheet_name not in workbook.sheetnames:
        return None
    sheet = workbook[sheet_name]
    min_col, min_row, max_col, max_row = range_boundaries(cells.replace("$", ""))
    return [cell.value for row in sheet.iter_rows(min_row=min_row, max_row=max_row,
                                                  min_col=min_col, max_col=max_col) for cell in row]


def xlsx_chart_title(chart):
    try:
        runs = chart.title.tx.rich.p[0].r
        return "".join(run.t for run in runs)
    except (AttributeError, IndexError, TypeError):
        return None


def inspect_xlsx(path, sample_rows):
    import warnings
    from openpyxl import load_workbook
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        workbook = load_workbook(path)
    for warning in caught:
        print("openpyxl warning: %s" % warning.message)
    for sheet in workbook.worksheets:
        print("\nsheet %r: %s, %d rows x %d cols, freeze=%s, filter=%s"
              % (sheet.title, sheet.dimensions, sheet.max_row, sheet.max_column,
                 sheet.freeze_panes, sheet.auto_filter.ref))
        for row in sheet.iter_rows(min_row=1, max_row=min(sheet.max_row, sample_rows + 1)):
            print("  " + " | ".join(
                "%r%s" % (cell.value, "" if cell.number_format == "General" else " [%s]" % cell.number_format)
                for cell in row))
        # openpyxl keeps loaded charts only in this private list; there is no public accessor
        for number, chart in enumerate(sheet._charts, 1):  # type: ignore[attr-defined]
            anchor = getattr(getattr(chart.anchor, "_from", None), "row", None)
            print("  chart %d: %s, title=%r, anchor row=%s, series=%d"
                  % (number, type(chart).__name__, xlsx_chart_title(chart),
                     None if anchor is None else anchor + 1, len(chart.series)))
            if not chart.series:
                problem("chart %d on %r has no series" % (number, sheet.title))
            for index, series in enumerate(chart.series, 1):
                values_ref = series.val.numRef.f if series.val and series.val.numRef else None
                categories = series.cat
                cat_ref = None
                if categories is not None:
                    cat_ref = (categories.numRef or categories.strRef).f if (categories.numRef or categories.strRef) else None
                title_ref = series.tx.strRef.f if series.tx and series.tx.strRef else None
                print("    series %d: values=%s categories=%s title=%s" % (index, values_ref, cat_ref, title_ref))
                if values_ref is None:
                    problem("chart %d series %d on %r has no value range" % (number, index, sheet.title))
                    continue
                values = xlsx_ref_cells(workbook, values_ref)
                if values is None:
                    problem("series %d of chart %d points at a missing sheet: %s" % (index, number, values_ref))
                elif not any(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values):
                    problem("series %d of chart %d holds no numbers: %s -> %r" % (index, number, values_ref, values[:5]))


# ---------- ods ----------

NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
    "chart": "urn:oasis:names:tc:opendocument:xmlns:chart:1.0",
    "xlink": "http://www.w3.org/1999/xlink",
}


def q(prefix, name):
    return "{%s}%s" % (NS[prefix], name)


def ods_rows(sheet):
    """Yield each row as a list of (value, value-type), expanding repeated rows and cells (capped)."""
    for row in sheet.iter(q("table", "table-row")):
        cells = []
        for cell in row:
            if cell.tag not in (q("table", "table-cell"), q("table", "covered-table-cell")):
                continue
            kind = cell.get(q("office", "value-type"))
            value = cell.get(q("office", "value")) or cell.get(q("office", "date-value"))
            if value is None:
                value = "".join(p.text or "" for p in cell.iter(q("text", "p"))) or None
            repeat = min(int(cell.get(q("table", "number-columns-repeated"), "1")), 50)
            cells += [(value, kind)] * repeat
        while cells and cells[-1][0] is None:
            cells.pop()
        for _ in range(min(int(row.get(q("table", "number-rows-repeated"), "1")), 1000)):
            yield cells


def ods_range_values(tables, address):
    """Resolve "'Sheet'.B2:'Sheet'.B9" (or "Sheet.B2:.B9") to (value, type) pairs, or None."""
    match = re.fullmatch(r"\$?'?(.+?)'?\.\$?([A-Z]+)\$?(\d+)(?::\$?'?(?:.+?)?'?\.\$?([A-Z]+)\$?(\d+))?", address.strip())
    if not match:
        return None
    name, col1, row1, col2, row2 = match.groups()
    name = name.replace("''", "'")
    if name not in tables:
        return None
    col2, row2 = col2 or col1, row2 or row1

    def col_index(letters):
        number = 0
        for letter in letters:
            number = number * 26 + ord(letter) - 64
        return number - 1

    rows = list(ods_rows(tables[name]))
    values = []
    for row in rows[int(row1) - 1:int(row2)]:
        for column in range(col_index(col1), col_index(col2) + 1):
            values.append(row[column] if column < len(row) else (None, None))
    return values


def inspect_ods(path, sample_rows):
    archive = zipfile.ZipFile(path)
    content = ET.fromstring(archive.read("content.xml"))
    tables = {t.get(q("table", "name")): t for t in content.iter(q("table", "table"))}
    for name, sheet in tables.items():
        rows = list(ods_rows(sheet))
        print("\nsheet %r: %d rows" % (name, len(rows)))
        for row in rows[:sample_rows + 1]:
            print("  " + " | ".join("%r%s" % (v, "" if k in (None, "string") else " [%s]" % k) for v, k in row))
        for number, obj in enumerate(sheet.iter(q("draw", "object")), 1):
            href = obj.get(q("xlink", "href"), "").lstrip("./").rstrip("/")
            try:
                chart_doc = ET.fromstring(archive.read(href + "/content.xml"))
            except KeyError:
                problem("object %r on %r has no content.xml" % (href, name))
                continue
            chart = next(chart_doc.iter(q("chart", "chart")), None)
            if chart is None:
                print("  object %d (%s): not a chart" % (number, href))
                continue
            title = next(chart.iter(q("chart", "title")), None)
            title_text = None if title is None else "".join(p.text or "" for p in title.iter(q("text", "p")))
            series_list = list(chart.iter(q("chart", "series")))
            print("  chart %d (%s): %s, title=%r, series=%d"
                  % (number, href, chart.get(q("chart", "class")), title_text, len(series_list)))
            if not series_list:
                problem("chart %d on %r has no series" % (number, name))
            for index, series in enumerate(series_list, 1):
                address = series.get(q("chart", "values-cell-range-address"))
                print("    series %d: values=%s label=%s"
                      % (index, address, series.get(q("chart", "label-cell-address"))))
                values = ods_range_values(tables, address) if address else None
                if values is None:
                    problem("series %d of chart %d: cannot resolve %r" % (index, number, address))
                elif not any(kind in ("float", "currency", "percentage") for _, kind in values):
                    problem("series %d of chart %d holds no numbers: %s -> %r" % (index, number, address, values[:5]))


def main():
    # A piped stdout on Windows defaults to the ANSI code page, which cannot print every character
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Inspect an .xlsx or .ods report")
    parser.add_argument("path")
    parser.add_argument("--rows", type=int, default=5, help="sample rows per sheet after the header (default 5)")
    args = parser.parse_args()
    path = Path(args.path)
    if path.suffix.lower() == ".xlsx":
        inspect_xlsx(path, args.rows)
    elif path.suffix.lower() == ".ods":
        inspect_ods(path, args.rows)
    else:
        parser.error("expected an .xlsx or .ods file")
    print("\n%s" % ("PROBLEMS: %d" % len(problems) if problems else "OK: every chart series points at numbers"))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
