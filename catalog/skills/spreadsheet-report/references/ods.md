# .ods with odfpy

Read in `odfpy` 1.4.1 source. The snippets ran on that version and produced a package that
`inspect_report.py` resolves. **Not verified:** that LibreOffice draws the chart. The
first report in this format needs a look by a person in LibreOffice before anyone relies on it.

## Cells

`odfpy` mirrors the XML: a table holds rows, a row holds cells, and a cell's value lives in
attributes while its displayed text is a paragraph.

```python
import datetime

from odf.opendocument import OpenDocumentSpreadsheet
from odf import table, text

document = OpenDocumentSpreadsheet()
sheet = table.Table(name="Sheet 1")

def cell(value):
    if isinstance(value, (int, float)):
        node = table.TableCell(valuetype="float", value=value)
    elif isinstance(value, datetime.date):
        node = table.TableCell(valuetype="date", datevalue=value.isoformat())
    else:
        node = table.TableCell(valuetype="string")
    node.addElement(text.P(text=str(value)))
    return node

for values in rows:
    row = table.TableRow()
    for value in values:
        row.addElement(cell(value))
    sheet.addElement(row)
document.spreadsheet.addElement(sheet)
```

Attribute names are the XML names without hyphens: `valuetype`, `datevalue`,
`cellrangeaddress`. A hyphenated name in `attributes={...}` raises
`AttributeError: Attribute ... is not allowed`. The one exception is `class`, a Python keyword,
which goes in `attributes={"class": ...}`.

Number formats (`#,##0 €`) need a `number:` style in `document.automaticstyles` and a cell style
that points at it; this file does not show how. Without them the cell still holds a number and
charts still work.

## Chart

A chart is a separate document embedded as an object and placed in a frame inside a cell.

```python
from odf.opendocument import OpenDocumentChart
from odf import chart, draw

embedded = OpenDocumentChart()
plot = chart.Chart(attributes={"class": "chart:bar"}, width="12cm", height="7cm")
area = chart.PlotArea(cellrangeaddress="'Sheet 1'.A2:'Sheet 1'.B4")
area.addElement(chart.Axis(dimension="x", name="primary-x"))
area.addElement(chart.Axis(dimension="y", name="primary-y"))
area.addElement(chart.Series(valuescellrangeaddress="'Sheet 1'.B2:'Sheet 1'.B4",
                             labelcelladdress="'Sheet 1'.B1",
                             attributes={"class": "chart:bar"}))
plot.addElement(area)
embedded.chart.addElement(plot)

href = document.addObject(embedded)          # returns "./Object 1"; use it as is
frame = draw.Frame(width="12cm", height="7cm", anchortype="paragraph")
frame.addElement(draw.Object(href=href))
holder = table.TableCell()
holder.addElement(frame)
row = table.TableRow()
row.addElement(holder)
sheet.addElement(row)                        # before document.save()
document.save(path)                          # write to a temp name, then os.replace
```

Chart classes: `chart:bar`, `chart:line`, `chart:circle`. Horizontal bars are not a plot-area
attribute: `chart:vertical` is allowed only in `style:chart-properties`, so they need a plot-area
style (not built or verified here). Range addresses quote a sheet name with spaces or non-Latin letters in
apostrophes and repeat it on both ends of the range.

## Reading back

`odfpy` can load a file (`odf.opendocument.load`), but for checks the standard library is enough:
the package is a zip, `content.xml` holds the tables, and `Object N/content.xml` each chart.
`inspect_report.py` does exactly that.

## Traps

- A row or cell may carry `number-rows-repeated` / `number-columns-repeated`; LibreOffice writes
  thousands of repeated empty rows. Expand with a cap when reading.
- `addObject` returns a path that already starts with `./`; prefixing another `./` breaks the link.
