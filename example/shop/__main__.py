"""Runs the shop on this computer: python -m shop [database file]. Without a file the shop forgets everything."""

import sys
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, urlsplit

from shop import store
from shop.app import Request, Shop

PORT = 8000
LARGEST_FORM = 10_000


def handler(shop):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            address = urlsplit(self.path)
            self._answer("GET", address.path, address.query)

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            if size > LARGEST_FORM:
                self.send_error(413)
                return
            self._answer("POST", urlsplit(self.path).path, self.rfile.read(size).decode("utf-8", "replace"))

        def _answer(self, method, path, fields):
            cookie = SimpleCookie(self.headers.get("Cookie")).get("visitor")
            response = shop.answer(Request(method, path, dict(parse_qsl(fields)), cookie.value if cookie else ""))
            body = response.body.encode()
            self.send_response(response.status)
            if response.location:
                self.send_header("Location", response.location)
            if response.token:
                self.send_header("Set-Cookie", f"visitor={response.token}; Path=/; HttpOnly; SameSite=Lax")
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler


def main():
    db = store.connect(sys.argv[1] if len(sys.argv) > 1 else ":memory:")
    store.fill_with_samples(db)
    print(f"Second Shelf is open at http://localhost:{PORT}")
    HTTPServer(("127.0.0.1", PORT), handler(Shop(db))).serve_forever()


if __name__ == "__main__":
    main()
