#!/usr/bin/env python3
"""Polite page fetcher: saves web pages to disk with pauses, honouring 429 and Retry-After.

Dependencies: standard library only (urllib), nothing to install.

Examples:
  python fetch_pages.py "https://example.com/articles"
  python fetch_pages.py --file urls.txt --delay 10
  python fetch_pages.py --pages "https://example.com/articles?page={n}" --max-pages 20

Pages go to <out>/<file name from URL>.html. Already saved URLs are skipped unless --force,
so an interrupted crawl resumes without new requests for the saved part.
"""
import argparse
import datetime
import hashlib
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_OUT = Path(".cache") / "fetched"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36")
MAX_ATTEMPTS = 5
BACKOFF_START = 60
BACKOFF_CAP = 900
RETRY_STATUSES = (429, 503)
# Markers of an anti-bot interstitial served instead of the page; retrying does not help
CHALLENGE_RE = re.compile(rb"cf-chl|challenge-platform|Just a moment\.\.\.|g-recaptcha|hcaptcha", re.I)


class Fetcher:
    def __init__(self, out_dir, delay, force):
        self.out_dir = out_dir
        self.delay = delay
        self.force = force
        self.last_request_at = None
        self.failed = []

    def file_for(self, url):
        parts = urllib.parse.urlsplit(url)
        name = parts.netloc + "_" + parts.path.strip("/")
        if parts.query:
            name += "_" + parts.query
        name = re.sub(r"[^A-Za-z0-9._=-]+", "_", name)[:150].strip("_") or "index"
        return self.out_dir / (name + ".html")

    def throttle(self):
        if self.last_request_at is not None:
            pause = self.delay * random.uniform(0.7, 1.3)
            time.sleep(max(0.0, pause - (time.monotonic() - self.last_request_at)))
        self.last_request_at = time.monotonic()

    def download(self, url):
        """Return (body bytes or None, status text). Retries 429/503 with Retry-After or backoff."""
        request = urllib.request.Request(url, headers={
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        })
        backoff = BACKOFF_START
        status = "no attempt"
        for attempt in range(1, MAX_ATTEMPTS + 1):
            self.throttle()
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    return response.read(), str(response.status)
            except urllib.error.HTTPError as error:
                status = str(error.code)
                body = error.read()
                if CHALLENGE_RE.search(body):
                    return None, status + ", anti-bot page"
                if error.code not in RETRY_STATUSES:
                    return None, status
                retry_after = error.headers.get("Retry-After", "")
                wait = int(retry_after) if retry_after.isdigit() else backoff
            except (urllib.error.URLError, TimeoutError, OSError) as error:
                status = "network error: %s" % error
                wait = backoff
            if attempt == MAX_ATTEMPTS:
                break
            print("  %s, attempt %d/%d, waiting %d s" % (status, attempt, MAX_ATTEMPTS, wait), flush=True)
            time.sleep(wait)
            backoff = min(backoff * 2, BACKOFF_CAP)
        return None, status

    def get(self, url):
        """Return page bytes (saved now or read from disk), or None when the download failed."""
        path = self.file_for(url)
        if path.exists() and not self.force:
            print("skipped %s" % url, flush=True)
            return path.read_bytes()
        body, status = self.download(url)
        if body is None:
            print("failed (%s) %s" % (status, url), flush=True)
            self.failed.append(url)
            return None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        # A challenge served with 200 is saved so it can be inspected, and counted as a failure
        if CHALLENGE_RE.search(body):
            print("saved (%s, looks like an anti-bot page) %s -> %s" % (status, url, path.name), flush=True)
            self.failed.append(url)
        else:
            print("saved (%s) %s -> %s" % (status, url, path.name), flush=True)
        return body

    def walk(self, template, max_pages):
        """Fetch template with {n} = 1..max_pages; stop on a failure or a page identical to the previous."""
        previous = None
        for number in range(1, max_pages + 1):
            body = self.get(template.replace("{n}", str(number)))
            if body is None:
                break
            digest = hashlib.sha256(body).digest()
            # Many sites serve the last page again for an out-of-range number
            if digest == previous:
                break
            previous = digest


def read_url_file(path):
    urls = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            urls.append(line)
    return urls


def main():
    parser = argparse.ArgumentParser(description="Polite page fetcher")
    parser.add_argument("urls", nargs="*", help="URLs to save")
    parser.add_argument("--file", help="text file, one URL per line, # comments")
    parser.add_argument("--pages", action="append", default=[], metavar="TEMPLATE",
                        help="URL with {n} for the page number, fetched from 1 up")
    parser.add_argument("--max-pages", type=int, default=30, help="page limit per --pages (default 30)")
    parser.add_argument("--out", help="output folder (default: %s/<YYYY-MM-DD>)" % DEFAULT_OUT.as_posix())
    parser.add_argument("--delay", type=float, default=8.0, help="seconds between requests, +-30%% jitter (default 8)")
    parser.add_argument("--force", action="store_true", help="download again even if the file exists")
    args = parser.parse_args()

    urls = list(args.urls)
    if args.file:
        urls += read_url_file(args.file)
    if not (urls or args.pages):
        parser.error("give URLs, --file or --pages")
    if any("{n}" not in template for template in args.pages):
        parser.error("every --pages template needs {n}")

    out_dir = Path(args.out) if args.out else DEFAULT_OUT / datetime.date.today().isoformat()
    fetcher = Fetcher(out_dir, args.delay, args.force)
    for url in urls:
        fetcher.get(url)
    for template in args.pages:
        fetcher.walk(template, args.max_pages)

    if fetcher.failed:
        print("failed: %d" % len(fetcher.failed))
        for url in fetcher.failed:
            print("  " + url)
        sys.exit(1)


if __name__ == "__main__":
    main()
