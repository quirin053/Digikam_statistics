"""Kommandozeile: startet die Oberfläche."""

from __future__ import annotations

import argparse
import tempfile
import threading
import webbrowser
from pathlib import Path

from . import __version__
from .app import App
from .server import Server

PORT = 8765


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="digikam-statistics", description="Statistiken zur digiKam-Sammlung mit Gramps-Anbindung.")
    parser.add_argument("--digikam", metavar="PFAD", help="digikam4.db oder deren Ordner (sonst automatische Suche)")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--gramps", metavar="DATEI", help="Stammbaum als .gramps- oder .gpkg-Datei")
    source.add_argument("--gramps-tree", metavar="NAME", help="Stammbaum direkt aus Gramps exportieren")
    parser.add_argument("--port", type=int, help=f"Port der Oberfläche (Standard: {PORT})")
    parser.add_argument("--no-browser", action="store_true", help="Browser nicht öffnen")
    parser.add_argument("--demo", action="store_true", help="mit erfundenen Beispieldaten starten")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    if args.demo:
        if args.digikam or args.gramps or args.gramps_tree:
            parser.error("--demo lässt sich nicht mit eigenen Daten kombinieren")
        from . import demo
        with tempfile.TemporaryDirectory(prefix="digikam-statistics-") as folder:
            database, tree = demo.create(Path(folder))
            app = App(str(database), str(tree), folder=Path(folder) / "config")
            app.link_certain()
            demo.link_conflict(app)
            return _serve(app, args)
    return _serve(App(args.digikam, args.gramps, args.gramps_tree), args)


def _serve(app: App, args: argparse.Namespace) -> int:
    for message in app.errors.values():
        print(f"Hinweis: {message}")
    try:
        server = Server(app, args.port if args.port is not None else PORT)
    except OSError as error:
        if args.port is not None:
            print(f"Port {args.port} ist nicht verfügbar: {error}")
            return 1
        server = Server(app, 0)
    print(f"digiKam-Statistik läuft unter {server.url} (Beenden mit Strg+C)", flush=True)
    if not args.no_browser:
        threading.Timer(0.3, webbrowser.open, [server.url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
