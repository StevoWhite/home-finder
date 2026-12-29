"""A small web server for the page. It only listens on your own computer."""

import json
import threading
from dataclasses import asdict
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .match import WANTS, find_homes
from .models import Person
from .store import HomeStore

WEB = Path(__file__).parent.parent / "web"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript",
         ".jpg": "image/jpeg", ".woff2": "font/woff2", ".svg": "image/svg+xml"}


def read_person(query: str) -> Person:
    """Build a Person from the page's settings, keeping every number in a sensible range."""
    raw = parse_qs(query)

    def number(name, default, high):
        try:
            return min(high, max(0, int(float(raw.get(name, [default])[0]))))
        except (ValueError, OverflowError):
            return default

    def choices(name):
        return [x for x in raw.get(name, [""])[0].split(",") if x]

    base = Person(salary=75000)
    beds = frozenset(int(x) for x in choices("beds") if x in ("0", "1", "2", "3"))
    return Person(
        salary=number("salary", base.salary, 1_000_000),
        food=number("food", base.food, 10_000),
        transport=number("transport", base.transport, 10_000),
        other=number("other", base.other, 10_000),
        saved=number("saved", base.saved, 1_000_000),
        savings_share=number("savings", 20, 60) / 100,
        has_car=raw.get("car", ["1"])[0] != "0",
        beds=beds or base.beds,
        areas=frozenset(choices("areas")),
        wants=frozenset(x for x in choices("wants") if x in WANTS),
    )


def search(homes, store, lock, query: str) -> dict:
    budget, matches = find_homes(homes, read_person(query))
    with lock:
        saved, drops = store.saved_ids(), store.price_drops()
    return {
        "budget": asdict(budget),
        "areas": sorted({x.area for x in homes}),
        "homes": [asdict(m) | {"fit": m.fit.name.lower(), "label": m.fit.label,
                               "saved": m.listing.id in saved, "drop": drops.get(m.listing.id, 0)}
                  for m in matches],
    }


def make_server(homes, store: HomeStore, port: int = 8010) -> ThreadingHTTPServer:
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlsplit(self.path)
            if url.path == "/api/search":
                return self.send_json(search(homes, store, lock, url.query))
            file = (WEB / (url.path.lstrip("/") or "index.html")).resolve()
            if WEB.resolve() not in file.parents or file.suffix not in TYPES or not file.is_file():
                return self.send_json({"error": "Not found"}, 404)
            self.reply(200, TYPES[file.suffix], file.read_bytes())

        def do_POST(self):
            # Asking for JSON stops other websites from sending this request by form.
            if self.path != "/api/save" or self.headers.get("Content-Type") != "application/json":
                return self.send_json({"error": "Not found"}, 404)
            try:
                size = min(int(self.headers.get("Content-Length", 0)), 10_000)
                body = json.loads(self.rfile.read(size))
                home_id, saved = str(body["id"]), bool(body["saved"])
            except (ValueError, KeyError, TypeError):
                return self.send_json({"error": "Bad request"}, 400)
            with lock:
                known = store.set_saved(home_id, saved, date.today().isoformat())
            self.send_json({"saved": saved} if known else {"error": "Unknown home"}, 200 if known else 404)

        def send_json(self, data, status=200):
            self.reply(status, "application/json", json.dumps(data).encode())

        def reply(self, status, kind, body):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
