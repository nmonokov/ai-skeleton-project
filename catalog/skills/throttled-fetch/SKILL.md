---
name: throttled-fetch
description: >-
  Saves web pages to disk slowly, with pauses and backoff, so they can be read as files. Use it when WebFetch answers 429,
  "Too Many Requests", Retry-After or a 503 after several fetches in a row, when a page comes back empty after full ones,
  before reading many pages of one site (a long forum thread, every page of a list), and when a page must be kept as
  evidence or as a test fixture. Do not use it for a single page that loads fine, for 404/410 (the page is gone), or to
  get past a captcha, a login wall or an anti-bot challenge: the script reports those and stops.
---

# Throttled fetch

Sites answer 429, or an error page, when one client asks for pages a few seconds apart, and retrying at once makes the
block grow. The script asks slowly: a pause of about 8 s between requests, Retry-After honoured, otherwise a backoff from
60 s to 15 min, five attempts per URL. Pages land on disk, so a stopped run resumes without asking again for what is saved.

## Throttling or something else

| What you see | What it is | What to do |
|---|---|---|
| 429; 503 after a run of good answers; an empty page after full ones | throttling | use the script |
| A captcha, "Just a moment...", `cf-chl` in the page, with any status | an anti-bot challenge | stop; report that the page needs a browser |
| 403, a login wall | a block | stop; repeating does not lift it |
| 404, 410 | gone | report it |
| 200 with almost no text | the page renders with JavaScript | search the saved file for a JSON blob in a `<script>`; otherwise it needs a browser |

Never add 403 to the codes the script retries, and never try to get past a challenge.

Look for a lighter address first: many sites offer JSON, RSS or a raw text view of the same page.

## Running the script

`scripts/fetch_pages.py` needs only Python's standard library. From the project root:

```bash
python .claude/skills/throttled-fetch/scripts/fetch_pages.py "<url>" ["<url>" ...]
python .claude/skills/throttled-fetch/scripts/fetch_pages.py --file urls.txt --delay 10
python .claude/skills/throttled-fetch/scripts/fetch_pages.py --pages "https://example.com/articles?page={n}" --max-pages 20
```

- Pages go to `.cache/fetched/<YYYY-MM-DD>/` under the current folder; change it with `--out`. Keep `.cache/` out of git.
  File names come from the host, path and query.
- `--pages` fetches the address with `{n}` = 1, 2, ... and stops on a failure or on a page identical to the previous one:
  many sites serve the last page again past the end.
- Each URL prints one line: `saved (200)`, `skipped` or `failed (code)`. Failed URLs and anti-bot pages are listed at the
  end, and the exit code is 1.
- 30 pages take about 4 minutes. Run it in the background and do other work.
- `--force` downloads saved pages again. Use it when the saved copy is broken or too old for the question.

Look into `.cache/fetched/` first. A saved page that is recent enough costs no request.

## Without a shell

An agent that cannot run commands returns the exact command and the folder the pages will be in, and stops that line of
research. Once the caller says the pages are saved, it reads them with Read or Grep.

## A page as a test fixture

Copy the saved page into the test fixtures and keep the date in its name. Remove personal data first.
