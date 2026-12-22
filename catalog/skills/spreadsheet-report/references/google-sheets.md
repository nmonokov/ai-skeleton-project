# Google Sheets with gspread

Read in `gspread` 6.2.1 source. Nothing here was run against Google: a real call needs the user's
key, which never enters the repository. Calls marked *Sheets API* are the REST
request bodies `gspread` passes through unchanged; check them against Google's API reference
before relying on a field.

## Contents

- [What the user sets up](#what-the-user-sets-up)
- [Client with a timeout](#client-with-a-timeout)
- [Writing values](#writing-values)
- [Chart](#chart)
- [Failures and quotas](#failures-and-quotas)
- [Testing](#testing)

## What the user sets up

1. A Google Cloud project with the Sheets API and the Drive API enabled.
2. A service account and its JSON key, saved in the user's config folder, outside the repository.
3. The target spreadsheet shared with the service account's e-mail as an editor. A service account
   that creates its own spreadsheet owns it, and the user cannot see it until it is shared.

Each of these is a step in the README and a check by a person: no test can confirm them.

## Client with a timeout

```python
import gspread

client = gspread.service_account(filename=key_path)   # default on Windows: %APPDATA%\gspread\service_account.json
client.set_timeout(30)                                # seconds; or (connect, read)
spreadsheet = client.open_by_key(spreadsheet_id)
```

The default timeout is `None`: without `set_timeout` a stalled request hangs the run for ever. `gspread.service_account_from_dict(info)` takes the key as a dict instead of a path.
`http_client=gspread.BackOffHTTPClient` retries rate-limit errors with backoff; it still needs the
timeout.

## Writing values

```python
sheet = spreadsheet.worksheet("Sheet 1")
sheet.clear()
sheet.update([header, *rows], "A1", value_input_option="USER_ENTERED")
```

In `gspread` 6 the values come first and the range second; older examples on the web have them
the other way round. Dates must be sent as text the sheet parses (`USER_ENTERED` with
`"2030-01-31"`) or as serial numbers; a `datetime.date` object is not JSON. Number formats go
through `sheet.format("B2:Z", {"numberFormat": {"type": "CURRENCY", "pattern": "#,##0 \"€\""}})`.

One `update` per sheet, not one per cell: every call is a request against the quota.

## Chart

*Sheets API.* A chart is an `addChart` request in `spreadsheet.batch_update(body)`:

```python
body = {"requests": [{"addChart": {"chart": {
    "spec": {
        "title": "Chart title",
        "basicChart": {
            "chartType": "LINE",
            "legendPosition": "BOTTOM_LEGEND",
            "axis": [{"position": "BOTTOM_AXIS"}, {"position": "LEFT_AXIS", "title": "Axis title"}],
            "domains": [{"domain": {"sourceRange": {"sources": [grid(sheet.id, 0, last_row, 0, 1)]}}}],
            "series": [{"series": {"sourceRange": {"sources": [grid(sheet.id, 0, last_row, c, c + 1)]}},
                        "targetAxis": "LEFT_AXIS"} for c in range(1, columns)],
            "headerCount": 1,
        },
    },
    "position": {"overlayPosition": {"anchorCell": {"sheetId": sheet.id, "rowIndex": 1, "columnIndex": columns + 1}}},
}}}]}

def grid(sheet_id, start_row, end_row, start_col, end_col):
    # zero-based, end exclusive
    return {"sheetId": sheet_id, "startRowIndex": start_row, "endRowIndex": end_row,
            "startColumnIndex": start_col, "endColumnIndex": end_col}
```

Charts persist in the spreadsheet. A daily run that adds one each time piles them up: delete the
old ones (`deleteEmbeddedObject` by `chartId`) or update them (`updateChartSpec`) instead.

## Failures and quotas

- `gspread.exceptions.APIError` carries the HTTP status. 429 is the per-minute quota; 403 is a
  sheet not shared with the service account or an API not enabled; 404 is a wrong key.
- Report each failure to the user. The data is still in the app, so the next run can write it again.

## Testing

Never call Google from a test. Wrap the client in the module your code owns, fake that
module in tests, and assert on the arguments it received: the values matrix, the `batch_update`
body, the range strings.
