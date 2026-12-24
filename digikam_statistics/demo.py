"""Erfundene Beispieldaten: eine Familie über fünf Generationen samt Fotosammlung.

Die Tabellen entsprechen dem digiKam-Schema (Version 16), so dass die Demo denselben
Weg nimmt wie echte Daten. Auch die Tests bauen darauf auf.
"""

from __future__ import annotations

import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from .occasions import in_year

SCHEMA = """
CREATE TABLE AlbumRoots (id INTEGER PRIMARY KEY, label TEXT, status INTEGER NOT NULL, type INTEGER NOT NULL,
    identifier TEXT, specificPath TEXT, caseSensitivity INTEGER, UNIQUE(identifier, specificPath));
CREATE TABLE Albums (id INTEGER PRIMARY KEY, albumRoot INTEGER NOT NULL, relativePath TEXT NOT NULL, date DATE,
    caption TEXT, collection TEXT, icon INTEGER, modificationDate DATETIME, UNIQUE(albumRoot, relativePath));
CREATE TABLE Images (id INTEGER PRIMARY KEY, album INTEGER, name TEXT NOT NULL, status INTEGER NOT NULL,
    category INTEGER NOT NULL, modificationDate DATETIME, fileSize INTEGER, uniqueHash TEXT, manualOrder INTEGER,
    UNIQUE (album, name));
CREATE TABLE ImageInformation (imageid INTEGER PRIMARY KEY, rating INTEGER, creationDate DATETIME,
    digitizationDate DATETIME, orientation INTEGER, width INTEGER, height INTEGER, format TEXT, colorDepth INTEGER,
    colorModel INTEGER);
CREATE TABLE ImageMetadata (imageid INTEGER PRIMARY KEY, make TEXT, model TEXT, lens TEXT, aperture REAL,
    focalLength REAL, focalLength35 REAL, exposureTime REAL, exposureProgram INTEGER, exposureMode INTEGER,
    sensitivity INTEGER, flash INTEGER, whiteBalance INTEGER, whiteBalanceColorTemperature INTEGER,
    meteringMode INTEGER, subjectDistance REAL, subjectDistanceCategory INTEGER);
CREATE TABLE VideoMetadata (imageid INTEGER PRIMARY KEY, aspectRatio TEXT, audioBitRate TEXT, audioChannelType TEXT,
    audioCompressor TEXT, duration TEXT, frameRate TEXT, exposureProgram INTEGER, videoCodec TEXT);
CREATE TABLE ImagePositions (imageid INTEGER PRIMARY KEY, latitude TEXT, latitudeNumber REAL, longitude TEXT,
    longitudeNumber REAL, altitude REAL, orientation REAL, tilt REAL, roll REAL, accuracy REAL, description TEXT);
CREATE TABLE ImageComments (id INTEGER PRIMARY KEY, imageid INTEGER, type INTEGER, language TEXT, author TEXT,
    date DATETIME, comment TEXT, UNIQUE(imageid, type, language, author));
CREATE TABLE Tags (id INTEGER PRIMARY KEY, pid INTEGER, name TEXT NOT NULL, icon INTEGER, iconkde TEXT,
    UNIQUE (name, pid));
CREATE TABLE ImageTags (imageid INTEGER NOT NULL, tagid INTEGER NOT NULL, UNIQUE (imageid, tagid));
CREATE TABLE ImageRelations (subject INTEGER, object INTEGER, type INTEGER, UNIQUE(subject, object, type));
CREATE TABLE TagProperties (tagid INTEGER, property TEXT, value TEXT);
CREATE TABLE ImageTagProperties (imageid INTEGER, tagid INTEGER, property TEXT, value TEXT);
CREATE TABLE Settings (keyword TEXT NOT NULL UNIQUE, value TEXT);
"""

# Kürzel: (Vorname, Geburtsname, Geschlecht, geboren, gestorben, Name in digiKam, Häufigkeit)
PEOPLE = {
    "wilhelm": ("Wilhelm August", "Berger", "M", "1901-03-11", "1972-11-02", "Wilhelm Berger", 2),
    "anna": ("Anna", "Vogt", "F", "1905-07-24", "1989-01-15", "Anna Berger", 3),
    "karl": ("Karl", "Lindner", "M", "1908", "1981-05-30", "Karl Lindner", 2),
    "maria": ("Maria Theresia", "Huber", "F", "1912-12-08", "1999-09-09", "Maria Lindner", 3),
    "heinrich": ("Heinrich", "Berger", "M", "1932-04-17", "2011-10-21", "Heinrich Berger", 6),
    "ilse": ("Ilse", "Lindner", "F", "1936-02-02", None, "Ilse Berger", 9),
    "guenter": ("Günter", "Berger", "M", "1935-08-30", "2019-03-12", "Günther Berger", 3),
    "renate": ("Renate", "Scholz", "F", "1939-05-19", None, None, 0),
    "paul": ("Paul", "Sommer", "M", "1930-10-05", "2004-06-14", "Paul Sommer", 4),
    "gertrud": ("Gertrud", "Weiß", "F", "1934-11-27", "2021-02-18", "Gertrud Sommer", 6),
    "thomas": ("Thomas", "Berger", "M", "1960-06-21", None, "Thomas Berger", 14),
    "sabine": ("Sabine", "Sommer", "F", "1962-01-09", None, "Sabine Berger", 16),
    "petra": ("Petra", "Berger", "F", "1963-09-13", None, "Petra Krüger", 7),
    "frank": ("Frank", "Krüger", "M", "1961-04-04", None, "Frank Krüger", 5),
    "martin": ("Martin", "Sommer", "M", "1966-12-29", None, "Martin Sommer", 4),
    "julia": ("Julia", "Berger", "F", "1988-05-14", None, "Julia Hoffmann", 18),
    "lukas": ("Lukas", "Berger", "M", "1991-08-02", None, "Lukas Berger", 15),
    "nina": ("Nina", "Krüger", "F", "1990-02-23", None, "Nina Krüger", 6),
    "tim": ("Tim", "Krüger", "M", "1994-10-10", None, "Tim", 5),
    "daniel": ("Daniel", "Hoffmann", "M", "1986-01-19", None, "Daniel Hoffmann", 10),
    "emma": ("Emma", "Hoffmann", "F", "2016-03-06", None, "Emma Hoffmann", 40),
    "jonas": ("Jonas", "Hoffmann", "M", "2019-07-28", None, "Jonas Hoffmann", 34),
    "leni": ("Leni", "Krüger", "F", "2022-01-30", None, None, 0),
}
FAMILIES = [
    ("wilhelm", "anna", "1930-05-10", ["heinrich", "guenter"]),
    ("karl", "maria", "1934-09-01", ["ilse"]),
    ("paul", "gertrud", "1959-04-18", ["sabine", "martin"]),
    ("heinrich", "ilse", "1958-07-12", ["thomas", "petra"]),
    ("guenter", "renate", "1965-06-25", []),
    ("thomas", "sabine", "1986-08-30", ["julia", "lukas"]),
    ("frank", "petra", "1988-05-27", ["nina", "tim"]),
    ("daniel", "julia", "2014-09-06", ["emma", "jonas"]),
    (None, "nina", None, ["leni"]),
]
EVENTS = [  # „Einschulung“ steht für einen selbst angelegten Ereignistyp
    ("julia", "Baptism", "1988-07-03"), ("julia", "Einschulung", "1994-09-13"), ("lukas", "Confirmation", "2005-05-08"),
    ("nina", "Graduation", "2016-07-15"), ("emma", "Baptism", "2016-06-12"), ("jonas", "Baptism", "2019-10-20"),
    ("emma", "Einschulung", "2022-09-13"), ("heinrich", "Retirement", "1997-04-30"),
]
FRIENDS = {"Mehmet Yılmaz": (2008, 9), "Sarah Klein": (2010, 7), "Oskar Lindqvist": (2016, 3)}

CAMERAS = [  # von, bis, Marke, Modell, Objektiv, Breite, Höhe
    (2002, 2007, "Canon", "Canon PowerShot S45", "", 2272, 1704),
    (2006, 2013, "NIKON CORPORATION", "NIKON D80", "18-70mm f/3.5-4.5", 3872, 2592),
    (2012, 2018, "samsung", "GT-I9300", "", 3264, 2448),
    (2013, 2021, "SONY", "ILCE-6000", "E PZ 16-50mm F3.5-5.6 OSS", 6000, 4000),
    (2018, 2100, "Google", "Pixel 3", "", 4032, 3024),
    (2020, 2100, "FUJIFILM", "X-T4", "XF35mmF1.4 R", 6240, 4160),
]
HOME = ("Zuhause", 48.14, 11.58)
TRIPS = [
    ("Gardasee", 45.60, 10.68), ("Ostsee", 54.36, 13.40), ("Wien", 48.21, 16.37), ("Kopenhagen", 55.68, 12.57),
    ("Mallorca", 39.62, 2.90), ("Schottland", 57.15, -4.70), ("Istanbul", 41.01, 28.97), ("Bretagne", 48.40, -4.48),
    ("Zermatt", 46.02, 7.75), ("Lissabon", 38.72, -9.14), ("New York", 40.71, -74.00), ("Japan", 35.01, 135.76),
    ("Kreta", 35.34, 25.13), ("Norwegen", 61.90, 6.72),
]
TOPICS = ["Natur/Berge", "Natur/Garten", "Feste/Geburtstag", "Feste/Weihnachten", "Sport/Radtour", "Tiere/Katze",
          "Essen", "Architektur"]


def create(folder: Path, photos: int = 6000, today: date | None = None, seed: int = 7) -> tuple[Path, Path]:
    """Legt digikam4.db und familie.gramps an."""
    folder.mkdir(parents=True, exist_ok=True)
    tree = folder / "familie.gramps"
    tree.write_text(gramps_xml(), "utf-8")
    database = folder / "digikam4.db"
    db = sqlite3.connect(database)
    try:
        db.executescript(SCHEMA)
        _fill(db, photos, today or date.today(), random.Random(seed))
        db.commit()
    finally:
        db.close()
    return database, tree


def link_conflict(app) -> None:
    """Verknüpft Paul Sommer: Wegen der Scandaten schlägt die App ihn nur vorsichtig vor."""
    tag = next(t for t, name in app.library.persons.items() if name == "Paul Sommer")
    app.link(tag, "_paul", "linked")


def gramps_xml() -> str:
    events, people, families = [], [], []

    def event(kind: str, when: str) -> str:
        handle = f"_e{len(events)}"
        events.append(f'<event handle="{handle}" change="0" id="E{len(events):04}"><type>{kind}</type>'
                      f'<dateval val="{when}"/></event>')
        return handle

    for number, (key, (given, surname, gender, born, died, _name, _weight)) in enumerate(PEOPLE.items()):
        refs = [event("Birth", born)] + ([event("Death", died)] if died else [])
        refs += [event(kind, when) for who, kind, when in EVENTS if who == key]
        people.append(
            f'<person handle="_{key}" change="0" id="I{number:04}"><gender>{gender}</gender><name type="Birth Name">'
            f"<first>{given}</first><surname>{surname}</surname></name>"
            + "".join(f'<eventref hlink="{r}" role="Primary"/>' for r in refs) + "</person>")
    for number, (father, mother, wedding, children) in enumerate(FAMILIES):
        ref = f'<eventref hlink="{event("Marriage", wedding)}" role="Family"/>' if wedding else ""
        families.append(
            f'<family handle="_f{number}" change="0" id="F{number:04}"><rel type="{"Married" if wedding else "Unknown"}"/>'
            + (f'<father hlink="_{father}"/>' if father else "") + f'<mother hlink="_{mother}"/>{ref}'
            + "".join(f'<childref hlink="_{c}"/>' for c in children) + "</family>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE database PUBLIC "-//Gramps//DTD Gramps XML 1.7.1//EN"\n'
            '"http://gramps-project.org/xml/1.7.1/grampsxml.dtd">\n<database xmlns="http://gramps-project.org/xml/1.7.1/">'
            '<header><created date="2024-01-01" version="5.2.0"/><researcher/></header>\n'
            f'<events>{"".join(events)}</events>\n<people home="_lukas">{"".join(people)}</people>\n'
            f'<families>{"".join(families)}</families></database>\n')


class _Tags:
    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        self.ids: dict[str, int] = {}

    def __call__(self, path: str, *properties: tuple[str, str]) -> int:
        if path not in self.ids:
            parent, _, name = path.rpartition("/")
            pid = self(parent) if parent else 0
            tag = self.ids[path] = len(self.ids) + 1
            self.db.execute("INSERT INTO Tags (id, pid, name) VALUES (?, ?, ?)", (tag, pid, name))
            self.db.executemany("INSERT INTO TagProperties VALUES (?, ?, ?)", [(tag, *p) for p in properties])
        return self.ids[path]


def _fill(db: sqlite3.Connection, count: int, today: date, rng: random.Random) -> None:
    db.executemany("INSERT INTO Settings VALUES (?, ?)",
                   [("DBVersion", "16"), ("databaseUUID", "{demo-0000}"), ("Locale", "UTF-8")])
    db.execute("INSERT INTO AlbumRoots VALUES (1, 'Familienfotos', 0, 1, 'volumeid:?path=/demo', '/', 2)")
    tags = _Tags(db)
    internal = "_Digikam_Internal_Tags_"
    tags(internal, ("internalTag", ""))
    scanned = tags(f"{internal}/Scanned for Faces", ("internalTag", ""))
    colors = [tags(f"{internal}/Color Label {c}", ("internalTag", "")) for c in ("Red", "Green", "Blue")]
    picks = [tags(f"{internal}/Pick Label {p}", ("internalTag", "")) for p in ("Rejected", "Accepted")]
    unknown = tags("Personen/Unbekannt", ("person", ""), ("unknownPerson", ""))
    unconfirmed = tags("Personen/Unbestätigt", ("person", ""), ("unconfirmedPerson", ""))
    ignored = tags("Personen/Ignoriert", ("person", ""), ("ignoredPerson", ""))

    cast = []  # (Tag, ab, bis, Gewicht)
    for given, _surname, _gender, born, died, name, weight in PEOPLE.values():
        if name:
            start = date.fromisoformat(born if len(born) == 10 else born + "-01-01")
            cast.append((tags(f"Personen/{name}", ("person", name), ("faceEngineId", name)),
                         start, date.fromisoformat(died) if died else today, weight))
    for name, (year, weight) in FRIENDS.items():
        cast.append((tags(f"Personen/{name}", ("person", name), ("faceEngineId", name)), date(year, 1, 1), today, weight))

    feasts = [(when, [who]) for who, _kind, when in EVENTS]  # (Datum, gefeierte Personen)
    feasts += [(born, [who]) for who, (_, _, _, born, *_rest) in PEOPLE.items() if len(born) == 10]
    feasts += [(when, [a, b]) for a, b, when, _children in FAMILIES if when]
    feasts = [(date.fromisoformat(when), [tags.ids[f"Personen/{PEOPLE[w][5]}"] for w in who if PEOPLE[w][5]])
              for when, who in feasts]

    years = list(range(1950, today.year + 1))
    weights = [0.4 if y < 1980 else 1 if y < 2002 else 6 + (y - 2002) * 0.9 for y in years]
    trips = {y: rng.sample(TRIPS, 2) for y in years}
    albums: dict[str, int] = {}
    number = 0
    while number < count:
        year = rng.choices(years, weights)[0]
        occasion = rng.random()
        place, guests = None, []
        if occasion < 0.45:
            place = rng.choice(trips[year]) if year >= 1970 else None
            day = date(year, 5 if trips[year][0] == place else 8, 1) + timedelta(rng.randrange(14))
        elif occasion < 0.6:
            day = date(year, 12, rng.choice([24, 24, 25, 26]))
        elif occasion < 0.72 and (feast := _feast(rng, feasts, year)):
            day, guests = feast
        else:
            day = date(year, 1, 1) + timedelta(rng.randrange(365))
        if day > today:
            continue
        digital = year >= 2002
        path = f"/{year}/{place[0]}" if place else f"/{year}/Alltag" if digital else f"/Alben/{year // 10 * 10}er"
        album = albums.get(path)
        if album is None:
            album = albums[path] = len(albums) + 1
            db.execute("INSERT INTO Albums (id, albumRoot, relativePath, date) VALUES (?, 1, ?, ?)",
                       (album, path, day.isoformat()))
        for _ in range(min(rng.randint(1, 9) if digital else 1, count - number)):
            number += 1
            _photo(db, rng, number, album, day, digital, place, cast, tags, scanned, colors, picks,
                   unknown, unconfirmed, ignored, guests)
    # Ein typischer Fehler: gescanntes Bild mit dem Datum des Scans.
    paul = tags.ids["Personen/Paul Sommer"]
    for image in (1, 2):
        db.execute("UPDATE ImageInformation SET creationDate = '2009-02-14T18:03:00.000' WHERE imageid = ?", (image,))
        db.execute("INSERT OR IGNORE INTO ImageTags VALUES (?, ?)", (image, paul))


def _feast(rng, feasts, year: int) -> tuple[date, list[int]] | None:
    """Ein besonderer Tag im Jahr ``year``: das Ereignis selbst, sonst ein Jahrestag."""
    first = [f for f in feasts if f[0].year == year]
    if first and rng.random() < 0.6:
        return rng.choice(first)
    days = [(in_year(day, year), who) for day, who in feasts[len(EVENTS):] if day.year <= year]
    return rng.choice(days) if days else None


def _photo(db, rng, number, album, day, digital, place, cast, tags, scanned, colors, picks,
           unknown, unconfirmed, ignored, guests) -> None:
    hour = min(max(int(rng.gauss(14.5, 3.6)), 0), 23)
    taken = datetime(day.year, day.month, day.day, hour, rng.randrange(60), rng.randrange(60))
    video = digital and rng.random() < 0.06
    if digital:
        cameras = [c for c in CAMERAS if c[0] <= day.year <= c[1]]
        _, _, make, model, lens, width, height = rng.choice(cameras)
        if rng.random() < 0.3:
            width, height = height, width
        size, suffix, form = int(width * height * rng.uniform(0.25, 0.5)), "jpg", "JPG"
        if model in ("X-T4", "ILCE-6000") and rng.random() < 0.3:
            size, suffix, form = size * 5, "raf" if model == "X-T4" else "arw", "RAW-RAF" if model == "X-T4" else "RAW-ARW"
    else:
        width, height = rng.choice([(2400, 1600), (1600, 2400), (2000, 2000)])
        size, suffix, form = width * height * 2, "tif", "TIFF"
    if video:
        size, suffix, form = rng.randint(20, 300) * 1_000_000, "mp4", "MP4"
        db.execute("INSERT INTO VideoMetadata (imageid, duration) VALUES (?, ?)",
                   (number, str(rng.randint(3_000, 180_000))))
    db.execute("INSERT INTO Images VALUES (?, ?, ?, 1, ?, ?, ?, ?, NULL)",
               (number, album, f"IMG_{number:05}.{suffix}", 2 if video else 1, taken.isoformat(), size, f"{number:032x}"))
    rating = rng.choices([-1, 1, 2, 3, 4, 5], [60, 2, 5, 14, 13, 6])[0]
    db.execute("INSERT INTO ImageInformation VALUES (?, ?, ?, ?, 1, ?, ?, ?, 8, 5)",
               (number, rating, taken.isoformat(timespec="milliseconds"), taken.isoformat(), width, height, form))
    if digital and not video:
        focal = rng.choice([24, 28, 35, 35, 50, 50, 75, 105, 200])
        db.execute("INSERT INTO ImageMetadata (imageid, make, model, lens, aperture, focalLength35, exposureTime, "
                   "sensitivity) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   (number, make, model, lens, rng.choice([1.4, 1.8, 2.8, 4, 5.6, 8, 11]), focal,
                    rng.choice([1 / 2000, 1 / 500, 1 / 250, 1 / 125, 1 / 60, 1 / 30, 0.5]),
                    rng.choice([100, 100, 200, 400, 800, 1600, 3200, 6400])))
    if day.year >= 2012 and rng.random() < 0.8:
        _, lat, lon = place or HOME
        lat, lon = lat + rng.gauss(0, 0.12), lon + rng.gauss(0, 0.16)
        db.execute("INSERT INTO ImagePositions (imageid, latitudeNumber, longitudeNumber) VALUES (?, ?, ?)",
                   (number, lat, lon))
    if rng.random() < 0.25:
        db.execute("INSERT INTO ImageTags VALUES (?, ?)", (number, tags(rng.choice(TOPICS))))
    if place:
        db.execute("INSERT INTO ImageTags VALUES (?, ?)", (number, tags(f"Reisen/{place[0]}")))
    if rng.random() < 0.08:
        db.execute("INSERT INTO ImageTags VALUES (?, ?)", (number, rng.choice(colors)))
    if rng.random() < 0.05:
        db.execute("INSERT INTO ImageTags VALUES (?, ?)", (number, rng.choice(picks)))
    if rng.random() < 0.1:
        db.execute("INSERT INTO ImageComments (imageid, type, language, comment) VALUES (?, 1, 'x-default', ?)",
                   (number, "Familienbild"))
    if not video and rng.random() < 0.9:
        db.execute("INSERT INTO ImageTags VALUES (?, ?)", (number, scanned))
        _faces(db, rng, number, day, width, height, cast, unknown, unconfirmed, ignored, guests)


def _faces(db, rng, number, day, width, height, cast, unknown, unconfirmed, ignored, guests) -> None:
    present = [c for c in cast if c[1] <= day <= c[2]]
    people = rng.choices([0, 1, 2, 3, 4, 6, 9], [38, 26, 17, 9, 6, 3, 1])[0]
    chosen: dict[int, None] = {c[0]: None for c in present if c[0] in guests}
    for _ in range(people):
        if present:
            chosen[rng.choices(present, [c[3] for c in present])[0][0]] = None
    scale = rng.choice([0.08, 0.14, 0.22, 0.4]) * min(width, height) / max(len(chosen), 1) ** 0.5

    def region(slot: int) -> str:
        side = int(scale * rng.uniform(0.8, 1.2))
        x = int((slot + 0.5) * width / 12)
        return f'<rect x="{x}" y="{height // 4}" width="{side}" height="{int(side * 1.25)}"/>'

    def add(tag: int, prop: str, value: str) -> None:
        db.execute("INSERT INTO ImageTagProperties VALUES (?, ?, ?, ?)", (number, tag, prop, value))

    for slot, tag in enumerate(chosen):
        rect = region(slot)
        if rng.random() < 0.88:
            add(tag, "tagRegion", rect)
            db.execute("INSERT INTO ImageTags VALUES (?, ?)", (number, tag))
        else:  # wie digiKam: doppelt abgelegt
            add(tag, "autodetectedFace", rect)
            add(unconfirmed, "autodetectedPerson", f"{tag},autodetectedFace,{rect}")
    for slot in range(rng.choices([0, 1, 2, 4], [80, 13, 5, 2])[0]):
        if rng.random() < 0.85:
            add(unknown, "autodetectedFace", region(len(chosen) + slot))
        else:
            add(ignored, "ignoredFace", region(len(chosen) + slot))
