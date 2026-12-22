"""Answers requests. Knows nothing of sockets, so tests call `Shop.answer` directly."""

import secrets
from dataclasses import dataclass, field

from shop import pages
from shop.account import Accounts, Refused
from shop.cart import Cart
from shop.catalog import search


@dataclass
class Request:
    method: str
    path: str
    fields: dict = field(default_factory=dict)  # of the address for GET, of the form for POST
    token: str = ""  # the visitor's cookie


@dataclass
class Response:
    status: int
    body: str = ""
    location: str = ""
    token: str = ""  # a new cookie to set


class Shop:
    def __init__(self, db, accounts=None):
        self._db = db
        self._accounts = accounts or Accounts(db)
        self._routes = {
            ("GET", "/"): self._shelf, ("GET", "/cart"): self._cart, ("POST", "/cart/add"): self._add,
            ("POST", "/cart/remove"): self._remove, ("GET", "/sign-in"): self._sign_in_page,
            ("POST", "/sign-in"): self._sign_in, ("POST", "/sign-up"): self._sign_up,
            ("POST", "/sign-out"): self._sign_out,
        }

    def answer(self, request):
        route = self._routes.get((request.method, request.path))
        if route is None:
            return Response(404, pages.layout("Not found", '<p><a href="/">Back to the shelf</a></p>'))
        new_token = "" if request.token else secrets.token_urlsafe(24)
        request.token = request.token or new_token
        response = route(request)
        response.token = response.token or new_token
        return response

    def _page(self, request, title, body, notice=None, status=200):
        return Response(status, pages.layout(title, body, self._accounts.of(request.token), notice))

    def _shelf(self, request, notice=None, status=200):
        query = request.fields.get("q", "")
        found = search(self._db, query, _number(request.fields.get("page")) or 1)
        return self._page(request, "Books", pages.shelf(found, query), notice, status)

    def _cart(self, request):
        return self._page(request, "Your cart", pages.cart(Cart(self._db, request.token)))

    def _add(self, request):
        if Cart(self._db, request.token).add(_number(request.fields.get("book"))):
            return Response(303, location="/cart")
        return self._shelf(request, "This copy is not on sale any more.", 409)

    def _remove(self, request):
        Cart(self._db, request.token).remove(_number(request.fields.get("book")))
        return Response(303, location="/cart")

    def _sign_in_page(self, request):
        return self._page(request, "Sign in", pages.sign_in())

    def _sign_in(self, request, create=False):
        email, password = request.fields.get("email", ""), request.fields.get("password", "")
        try:
            if create:
                self._accounts.create(email, password)
            self._accounts.sign_in(email, password, request.token)
        except Refused as reason:
            return self._page(request, "Sign in", pages.sign_in(email), str(reason), 403)
        return Response(303, location="/")

    def _sign_up(self, request):
        return self._sign_in(request, create=True)

    def _sign_out(self, request):
        self._accounts.sign_out(request.token)
        return Response(303, location="/")


def _number(text):
    return int(text) if text and text.isascii() and text.isdigit() and len(text) < 10 else 0
