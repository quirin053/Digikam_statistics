import http.client
import json
import sqlite3
import threading
from datetime import date
from pathlib import Path

import pytest

from digikam_statistics import demo, digikam, gramps
from digikam_statistics.app import App
from digikam_statistics.server import Server

FIXTURES = Path(__file__).parent / "fixtures"
TODAY = date(2025, 6, 15)


@pytest.fixture(scope="session")
def real_db(tmp_path_factory):
    """Von digiKam 8.2 selbst angelegte Datenbank mit 24 Fotos und Gesichtern."""
    path = tmp_path_factory.mktemp("real") / "digikam4.db"
    db = sqlite3.connect(path)
    db.executescript((FIXTURES / "digikam-8.2.sql").read_text("utf-8"))
    db.close()
    return path


@pytest.fixture(scope="session")
def demo_files(tmp_path_factory):
    return demo.create(tmp_path_factory.mktemp("demo"), photos=800, today=TODAY)


@pytest.fixture(scope="session")
def tree(demo_files):
    return gramps.load(demo_files[1])


@pytest.fixture
def app(demo_files, tmp_path):
    return App(str(demo_files[0]), str(demo_files[1]), folder=tmp_path / "config")


class Builder:
    """Kleine digiKam-Datenbank von Hand."""

    def __init__(self, path):
        self.path = path
        self.db = sqlite3.connect(path)
        self.db.executescript(demo.SCHEMA)
        self.db.execute("INSERT INTO Settings VALUES ('databaseUUID', '{test}')")
        self.db.execute("INSERT INTO AlbumRoots VALUES (1, 'Fotos', 0, 1, ?, '/', 2)",
                        (f"volumeid:?path={path.parent}",))
        self.db.execute("INSERT INTO Albums (id, albumRoot, relativePath) VALUES (1, 1, '/A')")
        self.tag("People")
        self.unknown = self.tag("Unknown", 1, person="", unknownPerson="")
        self.unconfirmed = self.tag("Unconfirmed", 1, person="", unconfirmedPerson="")
        self.ignored = self.tag("Ignored", 1, person="", ignoredPerson="")

    def tag(self, name, parent=0, **properties):
        tag = self.db.execute("INSERT INTO Tags (pid, name) VALUES (?, ?)", (parent, name)).lastrowid
        for key, value in properties.items():
            self.db.execute("INSERT INTO TagProperties VALUES (?, ?, ?)", (tag, key, value))
        return tag

    def person(self, name):
        return self.tag(name, 1, person=name)

    def photo(self, when="2020-05-01T12:00:00.000", persons=(), status=1, category=1, size=(1000, 1000), gps=None):
        number = self.db.execute("SELECT count(*) + 1 FROM Images").fetchone()[0]
        self.db.execute("INSERT INTO Images (id, album, name, status, category, fileSize) VALUES (?, 1, ?, ?, ?, 10)",
                        (number, f"{number}.jpg", status, category))
        self.db.execute("INSERT INTO ImageInformation (imageid, rating, creationDate, width, height) "
                        "VALUES (?, -1, ?, ?, ?)", (number, when, *size))
        if gps:
            self.db.execute("INSERT INTO ImagePositions (imageid, latitudeNumber, longitudeNumber) VALUES (?, ?, ?)",
                            (number, *gps))
        for tag in persons:
            self.db.execute("INSERT INTO ImageTags VALUES (?, ?)", (number, tag))
        return number

    def face(self, image, tag, prop, value='<rect x="0" y="0" width="100" height="200"/>'):
        self.db.execute("INSERT INTO ImageTagProperties VALUES (?, ?, ?, ?)", (image, tag, prop, value))

    def load(self):
        self.db.commit()
        return digikam.load(self.path)


@pytest.fixture
def builder(tmp_path):
    return Builder(tmp_path / "digikam4.db")


@pytest.fixture
def serve():
    """Startet einen Server zu einer App oder Datenbank und liefert die Anfragefunktion."""
    running = []

    def start(app):
        server = Server(app if isinstance(app, App) else App(app, folder=Path(app).parent / "config"), 0)
        running.append(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.server_address[1]

        def send(method, path, body=None, full=False, **headers):
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            values = {"Host": f"127.0.0.1:{port}"} | {k.replace("_", "-"): v for k, v in headers.items()}
            if body is not None:
                values.setdefault("Content-Type", "application/json")
            connection.request(method, path, None if body is None else json.dumps(body), values)
            response = connection.getresponse()
            raw = response.read()
            connection.close()
            return (response.status, raw, response.headers) if full else (response.status, raw)

        return send

    yield start
    for server in running:
        server.shutdown()
        server.server_close()
