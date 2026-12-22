---
name: spreadsheet-report
description: >-
  Builds, reads and checks spreadsheet files with charts from code: Excel .xlsx (openpyxl), OpenOffice and LibreOffice
  .ods (odfpy), and Google Sheets (gspread). Covers choosing the format, writing numbers and dates so charts work, saving
  without corrupting a file the user has open, and checking a report without Excel installed. Use it whenever code writes
  or reads a spreadsheet, a report gets a chart, a test asserts on a generated workbook, or someone asks, in any language,
  why a chart is empty, a price shows as text, a date axis is wrong or a sheet will not open.
---

# Spreadsheet report

## Contents

- [Install](#install)
- [Choosing the format](#choosing-the-format)
- [Rules for every format](#rules-for-every-format)
- [Checking a report](#checking-a-report)
- [Testing](#testing)
- [Per-format details](#per-format-details)

A spreadsheet fails quietly. A price written as text, a chart range one row short, a date stored as a string: the file
still opens, and the user sees an empty chart a week later. This skill makes those failures loud.

## Install

Only what the chosen format needs. The details below were read in these versions:

```bash
pip install openpyxl            # .xlsx, 3.1.5
pip install odfpy               # .ods, 1.4.1
pip install gspread google-auth # Google Sheets, 6.2.1 / 2.60
```

## Choosing the format

<!-- ADAPT: the chosen format, who opens the report and with what program; "not decided" until the owner has chosen -->

| | `.xlsx` | `.ods` | Google Sheets |
|---|---|---|---|
| Library | `openpyxl` | `odfpy`, low level | `gspread` + `google-auth` |
| Charts | high-level API, date axes | hand-built XML objects; drawing not verified | `batch_update` with `addChart` JSON |
| Opens in | Excel, LibreOffice, Google Sheets by import | LibreOffice; Excel, chart fidelity not verified | browser, Google Sheets app |
| Needs from the user | nothing | nothing | a Google Cloud project, a service-account key, the sheet shared with it |
| Can fail at run time | disk, file lock | disk, file lock | network, quota, revoked key, on every call |

`.xlsx` is the cheapest path: one dependency, real charts, opens almost everywhere.

## Rules for every format

1. **Rebuild the file from the app's data each run.** `openpyxl` drops shapes and other drawings when it loads a file, so
   editing the previous report loses them. A fresh build is also simpler to test.
2. **Numbers are numbers.** Parse "12 999 €" to a number before it reaches a cell and show the currency with a number format
   (`#,##0 "€"`). A chart over strings is empty.
3. **Dates are dates.** Write `datetime.date` with a number format. Sorting, filters and a date axis need it.
4. **Chart ranges come from the rows you wrote.** Take `max_row` after the last row, never a count you expected.
5. **Save atomically.** Write a temporary file in the same folder, then `os.replace` it over the target.
6. **The user may have the file open.** On Windows Excel locks it and `os.replace` raises `PermissionError`. Report that, or
   give each report its own file name.
7. **Sheet names**: at most 31 characters, none of `[ ] : * ? / \`. A reference quotes a name with spaces or non-Latin
   letters: `'Sheet 1'!B2:B9` in `.xlsx`, `'Sheet 1'.B2` in `.ods`.
8. **Text cells may hold formulas.** A string from outside that starts with `=` becomes a formula in `openpyxl`. Set the
   cell's `data_type` to `"s"` for such text.
9. **Encoding.** Name UTF-8 wherever text passes through a file or a console. The libraries handle the spreadsheet itself.

## Checking a report

```bash
python .claude/skills/spreadsheet-report/scripts/inspect_report.py <report.xlsx|report.ods> [--rows 5]
```

It prints each sheet's size, header and sample rows with number formats, and each chart with its type, title and series. It
resolves every series to its cells and exits with 1 when a series points at a missing sheet or at cells without numbers. Run
it on every report you build, and read its output before saying the report works. Whether a chart looks right, only a person
can say.

## Testing

Build the report into a temporary folder from fixed data, read it back, and assert on what the user would see:

- values and number formats of named cells, not only a row count;
- each chart's type, number of series and ranges as strings (`'Sheet 1'!$B$2:$B$8`);
- dates through `.date()`: `openpyxl` reads a `date` back as a `datetime` at midnight;
- for Google Sheets, the requests your code would send. The test uses a fake client and never calls Google.

## Per-format details

- [references/xlsx.md](references/xlsx.md): `openpyxl` workbook, formats, line and bar charts, reading back.
- [references/ods.md](references/ods.md): `odfpy` cells and the embedded chart, and what is unverified.
- [references/google-sheets.md](references/google-sheets.md): service account, timeouts, values, `addChart`, quotas.
