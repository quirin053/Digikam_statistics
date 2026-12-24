"""Liest die digiKam-Hauptdatenbank (digikam4.db) ausschließlich lesend ein.

Das Schema und die Bedeutung der Gesichts-Einträge folgen dem digiKam-Quelltext
(core/libs/database: dbconfig.xml, coredbconstants.cpp, facetagsiface.cpp).
"""

from __future__ import annotations

import configparser
import os
import re
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import datetime
from functools import cached_property
from pathlib import Path

DB_NAME = "digikam4.db"

VISIBLE = 1  # DatabaseItem::Status
KINDS = {1: "photo", 2: "video", 3: "audio"}  # DatabaseItem::Category
GROUPED = 2  # DatabaseRelation::Type

CONFIRMED, UNCONFIRMED, UNKNOWN, IGNORED = "confirmed", "unconfirmed", "unknown", "ignored"

COLOR_LABELS = ["None", "Red", "Orange", "Yellow", "Green", "Blue", "Magenta", "Gray", "Black", "White"]
PICK_LABELS = ["None", "Rejected", "Pending", "Accepted"]


class LibraryError(Exception):
    """Fehler mit einer Meldung, die direkt angezeigt werden kann."""


@dataclass(slots=True)
class Face:
    kind: str
    person: int | None  # Tag-ID; bei unbestätigten Gesichtern der Vorschlag
    rect: tuple[int, int, int, int] | None


@dataclass(slots=True)
class Photo:
    id: int
    album: int
    name: str
    kind: str
    size: int
    rating: int = -1
    date: datetime | None = None
    width: int = 0
    height: int = 0
    format: str = ""
    make: str = ""
    model: str = ""
    lens: str = ""
    aperture: float | None = None
    focal35: float | None = None
    exposure: float | None = None
    iso: int | None = None
    lat: float | None = None
    lon: float | None = None
    duration: float = 0.0
    grouped: bool = False
    scanned: bool = False
    captioned: bool = False
    color: str = ""
    pick: str = ""
    tags: set[int] = field(default_factory=set)  # gewöhnliche Stichwörter
    persons: set[int] = field(default_factory=set)  # bestätigte Personen
    faces: list[Face] = field(default_factory=list)


@dataclass(slots=True)
class Album:
    id: int
    root: int
    path: str
    caption: str


@dataclass
class Library:
    path: Path
    uuid: str
    schema: int
    roots: dict[int, str]
    locations: dict[int, tuple[str, str]]  # Sammlung -> (identifier, specificPath)
    albums: dict[int, Album]
    tags: dict[int, tuple[str, int]]  # id -> (Name, Eltern-ID)
    persons: dict[int, str]  # Tag-ID -> Name
    photos: list[Photo]

    def tag_path(self, tag: int) -> str:
        parts: list[str] = []
        seen = set()
        while tag in self.tags and tag not in seen:
            seen.add(tag)
            name, tag = self.tags[tag]
            parts.append(name)
        return "/".join(reversed(parts))

    @cached_property
    def by_id(self) -> dict[int, Photo]:
        return {p.id: p for p in self.photos}

    def photo_path(self, photo: Photo) -> str:
        album = self.albums.get(photo.album)
        return f"{album.path.rstrip('/')}/{photo.name}" if album else photo.name


# --- Datenbank finden ------------------------------------------------------


def config_files() -> list[Path]:
    home = Path.home()
    paths = [
        Path(os.environ.get("XDG_CONFIG_HOME", home / ".config")) / "digikamrc",
        home / ".var/app/org.kde.digikam/config/digikamrc",  # Flatpak
        home / "snap/digikam/current/.config/digikamrc",
        home / "Library/Preferences/digikamrc",
    ]
    if sys.platform == "win32" and os.environ.get("LOCALAPPDATA"):
        paths.insert(0, Path(os.environ["LOCALAPPDATA"]) / "digikamrc")
    return paths


def _database_from_config(rc: Path) -> Path | None:
    parser = configparser.RawConfigParser(strict=False, allow_no_value=True)
    parser.optionxform = str  # type: ignore[assignment,method-assign]
    try:
        # KConfig erlaubt Einträge vor der ersten Gruppe, configparser nicht.
        parser.read_string("[<ohne Gruppe>]\n" + rc.read_text("utf-8", "replace"))
    except (OSError, configparser.Error):
        return None
    if not parser.has_section("Database Settings"):
        return None
    section = parser["Database Settings"]
    kind = section.get("Database Type") or "QSQLITE"
    if kind != "QSQLITE":
        raise LibraryError(
            f"digiKam verwendet laut {rc} eine {kind}-Datenbank. Unterstützt wird nur SQLite. "
            "In digiKam lässt sie sich über „Extras → Datenbankmigration“ nach SQLite kopieren."
        )
    name = section.get("Database Name") or section.get("Database File Path")
    if not name:
        return None
    path = Path(name.replace("$HOME", str(Path.home()))).expanduser()
    return path if path.name.endswith(".db") else path / DB_NAME


def find_database() -> Path | None:
    """Sucht die Datenbank über digikamrc und danach an üblichen Orten."""
    for rc in config_files():
        if rc.is_file():
            path = _database_from_config(rc)
            if path and path.is_file():
                return path
    for folder in ("Pictures", "Bilder", ".", "digikam", "Documents", "Dokumente"):
        path = Path.home() / folder / DB_NAME
        if path.is_file():
            return path
    return None


# --- Einlesen --------------------------------------------------------------

_RECT = re.compile(r'(x|y|width|height)="(-?\d+)')


def parse_region(text: str | None) -> tuple[int, int, int, int] | None:
    values = {k: int(v) for k, v in _RECT.findall(text or "")}
    if len(values) < 4 or values["width"] <= 0 or values["height"] <= 0:
        return None
    return values["x"], values["y"], values["width"], values["height"]


def parse_date(text: str | None) -> datetime | None:
    if not text:
        return None
    try:
        date = datetime.fromisoformat(str(text).rstrip("Z")).replace(tzinfo=None)
    except ValueError:
        return None
    # 0000/1970-01-01 00:00 sind typische Platzhalter leerer Kamera-Uhren.
    return None if date.year < 1800 or date == datetime(1970, 1, 1) else date


def _seconds(text: str | None) -> float:
    """Videodauer: digiKam speichert Millisekunden als Text."""
    try:
        return max(float(text or 0), 0.0) / 1000
    except ValueError:
        return 0.0


def _connect(path: Path) -> sqlite3.Connection:
    uri = path.resolve().as_uri()
    try:
        db = sqlite3.connect(uri + "?mode=ro", uri=True, timeout=15)
        db.execute("SELECT 1 FROM sqlite_master").fetchone()
        return db
    except sqlite3.OperationalError:
        # Schreibgeschützter Ordner mit WAL-Datenbank: SQLite kann keine
        # -shm-Datei anlegen. Ohne offenes WAL ist "immutable" gefahrlos.
        wal = Path(str(path) + "-wal")
        if wal.exists() and wal.stat().st_size:
            raise
        return sqlite3.connect(uri + "?mode=ro&immutable=1", uri=True)


def load(path: str | Path) -> Library:
    path = Path(path).expanduser()
    if path.is_dir():
        path = path / DB_NAME
    if not path.is_file():
        raise LibraryError(f"Keine digiKam-Datenbank gefunden: {path}")
    try:
        db = _connect(path)
    except sqlite3.Error as error:
        raise LibraryError(f"{path} lässt sich nicht öffnen: {error}") from error
    try:
        db.execute("BEGIN")  # eine Transaktion = ein konsistenter Stand
        return _read(db, path)
    except sqlite3.Error as error:
        raise LibraryError(f"{path} ist keine lesbare digiKam-Datenbank: {error}") from error
    finally:
        db.close()


def _read(db: sqlite3.Connection, path: Path) -> Library:
    settings = dict(db.execute("SELECT keyword, value FROM Settings"))
    roots, locations = {}, {}
    for i, label, identifier, specific in db.execute("SELECT id, label, identifier, specificPath FROM AlbumRoots"):
        roots[i] = label or specific or f"Sammlung {i}"
        locations[i] = (identifier or "", specific or "/")
    albums = {row[0]: Album(row[0], row[1], row[2] or "/", row[3] or "")
              for row in db.execute("SELECT id, albumRoot, relativePath, caption FROM Albums")}
    tags = {i: (name, pid or 0) for i, pid, name in db.execute("SELECT id, pid, name FROM Tags")}

    props: dict[str, dict[int, str]] = {}
    for tag, prop, value in db.execute("SELECT tagid, property, value FROM TagProperties"):
        props.setdefault(prop, {})[tag] = value or ""
    unknown = set(props.get("unknownPerson", ()))
    unconfirmed = set(props.get("unconfirmedPerson", ()))
    ignored = set(props.get("ignoredPerson", ()))
    special = unknown | unconfirmed | ignored
    persons = {t: tags[t][0] for t in props.get("person", ()) if t in tags and t not in special}
    internal = set(props.get("internalTag", ())) | special
    # Kinder des internen Wurzelstichworts gelten auch ohne eigene Eigenschaft als intern.
    hidden_roots = {t for t, (name, _) in tags.items() if name == "_Digikam_Internal_Tags_"}
    internal |= hidden_roots | {t for t, (_, pid) in tags.items() if pid in hidden_roots}
    by_internal_name = {tags[t][0]: t for t in internal if t in tags and t not in special}

    photos: dict[int, Photo] = {}
    query = """
        SELECT i.id, i.album, i.name, i.category, i.fileSize,
               n.rating, n.creationDate, n.width, n.height, n.format,
               m.make, m.model, m.lens, m.aperture, m.focalLength35, m.exposureTime, m.sensitivity,
               p.latitudeNumber, p.longitudeNumber, v.duration
        FROM Images i
        LEFT JOIN ImageInformation n ON n.imageid = i.id
        LEFT JOIN ImageMetadata m ON m.imageid = i.id
        LEFT JOIN ImagePositions p ON p.imageid = i.id
        LEFT JOIN VideoMetadata v ON v.imageid = i.id
        WHERE i.status = ? AND i.album IS NOT NULL AND i.category IN (1, 2, 3)
    """
    for r in db.execute(query, (VISIBLE,)):
        lat, lon = r[17], r[18]
        if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 == lon):
            lat = lon = None
        photos[r[0]] = Photo(
            id=r[0], album=r[1], name=r[2], kind=KINDS[r[3]], size=r[4] or 0,
            rating=-1 if r[5] is None else r[5], date=parse_date(r[6]),
            width=r[7] or 0, height=r[8] or 0, format=(r[9] or "").upper(),
            make=(r[10] or "").strip(), model=(r[11] or "").strip(), lens=(r[12] or "").strip(),
            aperture=r[13] or None, focal35=r[14] or None, exposure=r[15] or None, iso=r[16] or None,
            lat=lat, lon=lon, duration=_seconds(r[19]),
        )

    colors = {by_internal_name.get(f"Color Label {c}"): c for c in COLOR_LABELS}
    picks = {by_internal_name.get(f"Pick Label {p}"): p for p in PICK_LABELS}
    scanned = by_internal_name.get("Scanned for Faces")
    for image, tag in db.execute("SELECT imageid, tagid FROM ImageTags"):
        photo = photos.get(image)
        if photo is None:
            continue
        if tag in persons:
            photo.persons.add(tag)
        elif tag == scanned:
            photo.scanned = True
        elif tag in colors:
            photo.color = colors[tag]
        elif tag in picks:
            photo.pick = picks[tag]
        elif tag not in internal and tag in tags:
            photo.tags.add(tag)

    # digiKam legt unbestätigte Gesichter doppelt ab: als "autodetectedFace" am
    # Personenstichwort und als "autodetectedPerson" am Stichwort "Unbestätigt".
    # Letztere kommen deshalb zuletzt und zählen nur, wenn das Gegenstück fehlt.
    for image, tag, prop, value in db.execute(
            "SELECT imageid, tagid, property, value FROM ImageTagProperties "
            "WHERE property IN ('tagRegion', 'autodetectedFace', 'autodetectedPerson', 'ignoredFace') "
            "ORDER BY property = 'autodetectedPerson'"):
        photo = photos.get(image)
        if photo is None:
            continue
        face = _face(tag, prop, value, persons, unknown, unconfirmed, ignored)
        if prop == "autodetectedPerson" and any(f == face for f in photo.faces):
            continue
        if face is not None:
            photo.faces.append(face)
            if face.kind == CONFIRMED and face.person is not None:
                photo.persons.add(face.person)

    for (subject,) in db.execute("SELECT subject FROM ImageRelations WHERE type = ?", (GROUPED,)):
        if subject in photos:
            photos[subject].grouped = True
    # type 1 = Kommentar, 3 = Titel (DatabaseComment::Type)
    for (image,) in db.execute("SELECT DISTINCT imageid FROM ImageComments WHERE type IN (1, 3) AND comment <> ''"):
        if image in photos:
            photos[image].captioned = True

    return Library(
        path=path, uuid=settings.get("databaseUUID") or str(path), schema=int(settings.get("DBVersion") or 0),
        roots=roots, locations=locations, albums=albums, tags={t: v for t, v in tags.items() if t not in internal},
        persons=persons, photos=list(photos.values()),
    )


def _face(tag: int, prop: str, value: str, persons, unknown, unconfirmed, ignored) -> Face | None:
    if prop == "autodetectedPerson":
        # Wert: "<Tag-ID des Vorschlags>,autodetectedFace,<rect .../>"
        suggestion = (value or "").split(",", 1)[0]
        person = int(suggestion) if suggestion.isdigit() and int(suggestion) in persons else None
        return Face(UNCONFIRMED, person, parse_region(value))
    region = parse_region(value)
    if prop == "ignoredFace" or tag in ignored:
        return Face(IGNORED, None, region)
    if tag in unknown:
        return Face(UNKNOWN, None, region)
    if prop == "autodetectedFace":
        if tag in persons:
            return Face(UNCONFIRMED, tag, region)
        return None if tag in unconfirmed else Face(UNKNOWN, None, region)
    if tag in persons:
        return Face(CONFIRMED, tag, region)
    return None  # Regionen gewöhnlicher Stichwörter sind keine Gesichter
