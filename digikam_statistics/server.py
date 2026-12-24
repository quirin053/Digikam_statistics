"""Lokaler Webserver für die Oberfläche; nur vom eigenen Rechner erreichbar."""

from __future__ import annotations

import json
import shutil
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import files
from .app import App, UserError
from .geo import COUNTRIES_FILE
from .gramps import GrampsError
from .stats import Filters, Statistics

STATIC = Path(__file__).parent / "static"
TYPES = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml"}
MAX_BODY = 64 * 1024


def parse_filters(query: dict[str, list[str]]) -> Filters:
    def number(key: str) -> int | None:
        text = query.get(key, [""])[0]
        try:
            return int(text) if text else None
        except ValueError:
            raise UserError(f"Ungültiger Filterwert: {key}") from None

    kind = query.get("kind", [""])[0] or None
    if kind not in (None, "photo", "video", "audio"):
        raise UserError("Ungültiger Filterwert: kind")
    return Filters(number("from"), number("to"), number("root"), kind, number("person"),
                   query.get("grouped", [""])[0] == "skip")


class Handler(BaseHTTPRequestHandler):
    server: "Server"
    protocol_version = "HTTP/1.1"
    server_version = "digikam-statistics"

    def log_message(self, *_args) -> None:
        pass

    # Die Seite zeigt private Daten. Fremde Webseiten im selben Browser dürfen sie weder
    # lesen (DNS-Rebinding -> Host prüfen) noch etwas auslösen (CSRF -> Origin prüfen).
    def _trusted(self) -> bool:
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin in {f"http://{h}" for h in hosts})

    def do_GET(self) -> None:
        self._handle(self._get)

    def do_POST(self) -> None:
        self._handle(self._post)

    def _handle(self, action) -> None:
        try:
            if not self._trusted():
                self.close_connection = True
                self._json({"error": "Zugriff verweigert."}, 403)
                return
            action()
        except (UserError, GrampsError) as error:
            self._json({"error": str(error)}, 400)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            traceback.print_exc(file=sys.stderr)
            self._json({"error": "Interner Fehler. Einzelheiten stehen im Terminal."}, 500)

    def _get(self) -> None:
        url = urlsplit(self.path)
        query, app = parse_qs(url.query), self.server.app
        parts = url.path.strip("/").split("/")
        if parts[0] != "api":
            self._static(parts)
        elif parts[1:] == ["state"]:
            app.refresh()
            self._json(app.state())
        elif parts[1:] == ["links"]:
            self._json(app.link_table())
        elif parts[1:] == ["search"]:
            self._json({"rows": app.search(query.get("q", [""])[0])})
        elif parts[1:] == ["countries"]:
            self._send(COUNTRIES_FILE.read_bytes(), "application/json", {"Content-Encoding": "gzip"})
        elif len(parts) == 3 and parts[1] == "section" and parts[2] in Statistics.SECTIONS:
            self._json(app.statistics(parse_filters(query)).section(parts[2]))
        elif len(parts) == 3 and parts[1] == "person" and parts[2].isdigit():
            statistics = app.statistics(parse_filters(query))
            if int(parts[2]) not in statistics.library.persons:
                self._json({"error": "Diese Person gibt es in digiKam nicht."}, 404)
            else:
                self._json(statistics.person(int(parts[2])))
        elif len(parts) == 3 and parts[1] == "photo" and parts[2].isdigit():
            self._photo(int(parts[2]))
        else:
            self._json({"error": "Nicht gefunden."}, 404)

    def _photo(self, number: int) -> None:
        """Die Bilddatei selbst. Erreichbar sind nur Fotos, die in der Datenbank stehen."""
        library = self.server.app.library
        photo = library.by_id.get(number) if library else None
        file = files.locate(library, photo) if photo else None
        if file is None:
            self._json({"error": "Diese Bilddatei ist gerade nicht erreichbar."}, 404)
            return
        try:
            kind, stream = files.image_type(file), file.open("rb")
        except OSError:
            self._json({"error": "Diese Bilddatei lässt sich nicht lesen."}, 404)
            return
        with stream:
            if kind is None:
                self._json({"error": "Dieses Format kann der Browser nicht anzeigen."}, 415)
                return
            size = stream.seek(0, 2)
            stream.seek(0)
            self._headers(kind, size)
            shutil.copyfileobj(stream, self.wfile, 256 * 1024)

    def _post(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        if self.headers.get_content_type() != "application/json" or not 0 < length <= MAX_BODY:
            self.close_connection = True
            raise UserError("Ungültige Anfrage.")
        try:
            body = json.loads(self.rfile.read(length))
        except ValueError:
            raise UserError("Ungültige Anfrage.") from None
        if not isinstance(body, dict):
            raise UserError("Ungültige Anfrage.")
        app, path = self.server.app, urlsplit(self.path).path

        def text(key: str) -> str | None:
            value = body.get(key)
            if value is not None and not isinstance(value, str):
                raise UserError(f"Ungültiger Wert: {key}")
            return value

        if path == "/api/link":
            if not isinstance(body.get("person"), int):
                raise UserError("Ungültiger Wert: person")
            app.link(body["person"], text("handle"), text("status") or "linked")
        elif path == "/api/link-certain":
            self._json({"linked": app.link_certain()})
            return
        elif path == "/api/settings":
            app.set_paths(text("digikam"), text("gramps"))
        elif path == "/api/gramps-export":
            if not text("tree"):
                raise UserError("Bitte einen Stammbaum angeben.")
            app.export_gramps(body["tree"])
        elif path == "/api/home":
            app.set_home(text("handle"))
        elif path == "/api/reload":
            app.load_digikam()
            app.load_gramps()
        else:
            self._json({"error": "Nicht gefunden."}, 404)
            return
        self._json({"ok": True})

    def _static(self, parts: list[str]) -> None:
        name = parts[0] or "index.html"
        file = STATIC / name
        if len(parts) != 1 or file.suffix not in TYPES or file.parent != STATIC or not file.is_file():
            self._json({"error": "Nicht gefunden."}, 404)
            return
        self._send(file.read_bytes(), TYPES[file.suffix] + "; charset=utf-8")

    def _json(self, data: dict, status: int = 200) -> None:
        self._send(json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8", status=status)

    def _send(self, body: bytes, kind: str, extra: dict | None = None, status: int = 200) -> None:
        self._headers(kind, len(body), extra, status)
        self.wfile.write(body)

    def _headers(self, kind: str, length: int, extra: dict | None = None, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        # Fremde Seiten dürfen Fotos auch nicht über <img> einbinden.
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, app: App, port: int) -> None:
        self.app = app
        super().__init__(("127.0.0.1", port), Handler)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}/"
