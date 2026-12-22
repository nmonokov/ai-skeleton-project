# .xlsx with openpyxl

Read in `openpyxl` 3.1.5 source. Every snippet below ran on that version.

## Contents

- [Workbook and rows](#workbook-and-rows)
- [Formats and layout](#formats-and-layout)
- [Line chart over dates](#line-chart-over-dates)
- [Bar chart](#bar-chart)
- [Saving](#saving)
- [Reading back](#reading-back)
- [Traps](#traps)

## Workbook and rows

```python
from openpyxl import Workbook

workbook = Workbook()
sheet = workbook.active
sheet.title = "Sheet 1"
sheet.append(["Date", "Product A", "Product B"])
for day, values in rows:                 # day: datetime.date, values: list[int | None]
    sheet.append([day, *values])
other = workbook.create_sheet("Sheet 2")
```

`append` writes the next row. `None` leaves a cell empty, which a line chart shows as a gap: the
right thing for a missing value, as long as the report says why.

## Formats and layout

```python
for (cell,) in sheet.iter_rows(min_row=2, max_col=1):
    cell.number_format = "DD.MM.YYYY"
for row in sheet.iter_rows(min_row=2, min_col=2):
    for cell in row:
        cell.number_format = '#,##0 "€"'
sheet.freeze_panes = "B2"                 # header row and first column stay visible
sheet.auto_filter.ref = sheet.dimensions  # filter arrows on the header
sheet.column_dimensions["A"].width = 12
```

Column widths are in characters, not pixels, and `openpyxl` never measures text: set the widths
you need or the user sees `###` in narrow date cells.

## Line chart over dates

```python
from openpyxl.chart import LineChart, Reference
from openpyxl.chart.axis import DateAxis

last = sheet.max_row                        # after the last append, never an expected count
chart = LineChart()
chart.title = "Chart title"
chart.y_axis.title = "Axis title"
chart.x_axis = DateAxis(crossAx=100)        # 100 is the id openpyxl gives the y axis
chart.x_axis.number_format = "dd.mm"
chart.x_axis.majorTimeUnit = "days"
chart.add_data(Reference(sheet, min_col=2, max_col=sheet.max_column, min_row=1, max_row=last),
               titles_from_data=True)       # row 1 names each series
chart.set_categories(Reference(sheet, min_col=1, min_row=2, max_row=last))
chart.width, chart.height = 24, 12          # centimetres
sheet.add_chart(chart, "E2")
```

`titles_from_data=True` takes the series name from the first row of the data range, so the data
range starts at row 1 and the categories at row 2. Mixing those up shifts every point by a day.

## Bar chart

```python
from openpyxl.chart import BarChart, Reference

chart = BarChart()
chart.type = "bar"                          # horizontal bars; "col" for vertical
chart.title = "Chart title"
chart.add_data(Reference(other, min_col=2, min_row=1, max_row=other.max_row), titles_from_data=True)
chart.set_categories(Reference(other, min_col=1, min_row=2, max_row=other.max_row))
other.add_chart(chart, "D2")
```

## Saving

```python
import os

temp = target.with_name(target.name + ".tmp")
workbook.save(temp)
os.replace(temp, target)    # PermissionError if Excel holds target open
```

`Workbook(write_only=True)` streams rows and keeps memory flat, and its sheets still take
`add_chart`. A daily report of hundreds of rows does not need it.

## Reading back

```python
from openpyxl import load_workbook

workbook = load_workbook(path)              # data_only=True returns cached formula results
sheet = workbook["Sheet 1"]
sheet["B2"].value, sheet["B2"].number_format
charts = sheet._charts                      # private, the only list of loaded charts
series = charts[0].series[0]
series.val.numRef.f                         # "'Sheet 1'!$B$2:$B$8"
(series.cat.numRef or series.cat.strRef).f  # categories range
series.tx.strRef.f                          # series name cell
```

## Traps

- Dates come back as `datetime.datetime` at midnight.
- `data_only=True` gives `None` for a formula cell in a file `openpyxl` itself wrote: only Excel or
  LibreOffice compute and cache formula results. Write values, not formulas, for anything a test
  or a message reads.
- Loading and saving a workbook drops shapes, and `openpyxl` warns about it. Rebuild instead.
- A chart range stores the sheet name as text. Rename a sheet before you build charts on it, never
  after, or the series point at a sheet that no longer exists.
- Printing `€` or non-Latin text to a piped console on Windows raises `UnicodeEncodeError`
  (cp1252). Set `PYTHONIOENCODING=utf-8` or call `sys.stdout.reconfigure(encoding="utf-8")`.
