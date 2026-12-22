"""The HTML of the shop. Every text from outside goes through `escape`."""

from html import escape
from urllib.parse import urlencode

STYLE = """
body { font: 1rem/1.5 system-ui, sans-serif; max-width: 44rem; margin: 2rem auto; padding: 0 1rem; color: #2b211c; }
nav { display: flex; gap: 1rem; align-items: baseline; } nav b { margin-right: auto; }
table { width: 100%; border-collapse: collapse; } td { padding: .5rem 0; border-bottom: 1px solid #ddd; }
td.price { text-align: right; white-space: nowrap; } td form { text-align: right; }
.notice { background: #fff3d6; padding: .5rem 1rem; } label { display: block; margin: .5rem 0; }
"""


def price(cents):
    return f"{cents // 100}.{cents % 100:02} €"


def layout(title, body, email=None, notice=None):
    account = (f'<span>{escape(email)}</span>{button("/sign-out", "Sign out")}' if email
               else '<a href="/sign-in">Sign in</a>')
    message = f'<p class="notice" role="status">{escape(notice)}</p>' if notice else ""
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f"<title>{escape(title)} - Second Shelf</title><style>{STYLE}</style>"
            f'<nav><b><a href="/">Second Shelf</a></b><a href="/cart">Cart</a>{account}</nav>'
            f"<h1>{escape(title)}</h1>{message}{body}</html>")


def button(action, text, **fields):
    hidden = "".join(f'<input type="hidden" name="{name}" value="{escape(str(value))}">'
                     for name, value in fields.items())
    return f'<form method="post" action="{action}">{hidden}<button>{escape(text)}</button></form>'


def shelf(found, query):
    """The search field, the books of one page and the links to its neighbours."""
    form = (f'<form><label>Title or author <input name="q" value="{escape(query)}" autofocus></label>'
            f"<button>Search</button></form>")
    if not found.books:
        return f"{form}<p>{'No book on the shelf matches.' if query else 'The shelf is empty.'}</p>"
    rows = "".join(_row(book, button("/cart/add", "Put into the cart", book=book.id)) for book in found.books)
    count = f"<p>{found.found} {'book' if found.found == 1 else 'books'}, page {found.page} of {found.pages}</p>"
    return f"{form}{count}<table>{rows}</table>{_neighbours(found, query)}"


def cart(content):
    if not content.books:
        return '<p>Your cart is empty. <a href="/">Look at the shelf</a></p>'
    rows = "".join(_row(book, button("/cart/remove", "Remove", book=book.id)) for book in content.books)
    return f'<table>{rows}</table><p>Together: <strong>{price(content.total_cents)}</strong></p>'


def sign_in(email=""):
    fields = (f'<label>Email <input name="email" type="email" value="{escape(email)}" required></label>'
              '<label>Password <input name="password" type="password" required></label>')
    return (f'<form method="post" action="/sign-in">{fields}<button>Sign in</button> '
            f'<button formaction="/sign-up">Create an account</button></form>')


def _row(book, action):
    return (f'<tr><td>{escape(book.title)}<br><small>{escape(book.author)}</small></td>'
            f'<td class="price">{price(book.price_cents)}</td><td>{action}</td></tr>')


def _neighbours(found, query):
    links = [(found.page - 1, "Previous page"), (found.page + 1, "Next page")]
    return " ".join(f'<a href="/?{escape(urlencode({"q": query, "page": page}))}">{text}</a>'
                    for page, text in links if 1 <= page <= found.pages)
