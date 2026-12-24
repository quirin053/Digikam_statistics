import json
from datetime import date
from pathlib import Path

import pytest

from digikam_statistics import digikam, files, gramps
from digikam_statistics.gramps import Family, GDate, Person, Tree
from digikam_statistics.occasions import Calendar
from digikam_statistics.stats import Filters, Statistics

from conftest import TODAY


def exact(text):
    return GDate(date.fromisoformat(text), date.fromisoformat(text), text)


def small_tree(**family):
    persons = {
        "anna": Person("anna", "I1", "F", "Anna", birth=exact("1950-02-28"), events=[("Einschulung", exact("1956-09-01"))]),
        "bert": Person("bert", "I2", "M", "Bert", birth=exact("1948-02-29"), death=exact("2010-03-05"), dead=True,
                       events=[("Census", exact("1960-01-01")), ("Burial", exact("2010-03-05"))]),
        "cleo": Person("cleo", "I3", "F", "Cleo", birth=GDate(date(1980, 5, 1), date(1980, 5, 31), "05/1980"),
                       events=[("Baptism", exact("1980-06-15"))]),
    }
    wedding = [("Marriage", exact("1975-06-07")), ("Engagement", exact("1974-12-24"))]
    persons["anna"].parent_in = persons["bert"].parent_in = ["f"]
    return Tree(Path("x"), persons, {"f": Family("f", ["bert", "anna"], ["cleo"], True, events=wedding, **family)}, None)


def titles(tree, day, *present):
    return [o.title for o in Calendar(tree).on(date.fromisoformat(day), present)]


@pytest.mark.parametrize("day, present, expected", [
    ("1950-02-28", ["anna"], ["Geburt"]),
    ("1958-02-28", ["anna"], ["8. Geburtstag"]),
    ("1958-02-28", ["bert"], []),  # Bert ist zu sehen, aber es ist Annas Tag
    ("1952-02-29", ["bert"], ["4. Geburtstag"]),
    ("1953-03-01", ["bert"], ["5. Geburtstag"]),  # kein Schaltjahr
    ("1952-03-01", ["bert"], []),
    ("2011-03-01", ["bert"], []),  # verstorben
    ("1990-05-15", ["cleo"], []),  # Geburtstag nur auf den Monat genau bekannt
    ("1980-06-15", ["cleo"], ["Taufe"]),
    ("1956-09-01", ["anna"], ["Einschulung"]),  # selbst angelegter Typ
    ("1960-01-01", ["bert"], []),  # Volkszählung
    ("2010-03-05", ["bert"], []),
    ("1974-12-24", ["anna", "bert"], ["Verlobung"]),
    ("1975-06-07", ["anna", "bert"], ["Hochzeit"]),
    ("1975-06-07", ["cleo"], []),  # nur Gast
    ("1976-06-07", ["anna"], ["1. Hochzeitstag"]),
    ("2000-06-07", ["bert"], ["25. Hochzeitstag (Silberhochzeit)"]),
    ("2010-06-07", ["anna"], []),  # verwitwet
])
def test_occasions(day, present, expected):
    assert titles(small_tree(), day, *present) == expected


def test_divorce_ends_anniversaries():
    divorced = small_tree(divorced=True, divorce=exact("1990-01-10"))
    assert titles(divorced, "1989-06-07", "anna") == ["14. Hochzeitstag"]
    assert titles(divorced, "1990-06-07", "anna") == []
    assert titles(small_tree(divorced=True), "1976-06-07", "anna") == []


def test_possible_birthdays():
    calendar = Calendar(small_tree())
    assert len(calendar.birthdays("bert", None, TODAY)) == 62  # zuletzt am 1. März 2010
    assert len(calendar.birthdays("anna", 2020, date(2022, 12, 31))) == 3
    assert calendar.birthdays("cleo", None, TODAY) is None


def test_events_from_gramps(demo_files, tmp_path):
    tree = gramps.load(demo_files[1])
    assert [k for k, _ in tree.persons["_emma"].events] == ["Birth", "Baptism", "Einschulung"]
    xml = demo_files[1].read_text("utf-8").replace("<type>Marriage</type>", "<type>Divorce</type>", 1)
    (tmp_path / "x.gramps").write_text(xml, "utf-8")
    family = gramps.load(tmp_path / "x.gramps").families["_f0"]
    assert family.divorced and family.divorce.exact == date(1930, 5, 10) and family.wedding is None


@pytest.fixture
def party(builder, tree):
    tags = {key: builder.person(key) for key in ("emma", "julia", "daniel")}
    emma, julia, daniel = tags.values()
    builder.photo("2024-03-06T10:00:00", [emma, julia])  # Emmas 8. Geburtstag
    builder.photo("2024-03-06T11:00:00", [emma])
    builder.photo("2024-03-06T12:00:00", [julia])  # Emma ist nicht zu sehen
    builder.photo("2014-09-06T12:00:00", [julia, daniel])  # Hochzeit
    builder.photo("2024-03-07T10:00:00", [emma])
    builder.face(builder.photo("2023-03-06T10:00:00"), emma, "autodetectedFace")  # nur ein Vorschlag

    def statistics(**filters):
        return Statistics(library, Filters(**filters), tree=tree, handles={t: f"_{k}" for k, t in tags.items()}, today=TODAY)

    library = builder.load()
    return statistics, tags


def test_special_days(party):
    statistics, tags = party
    result = statistics().special()
    json.dumps(result, allow_nan=False)
    assert (result["total"], result["days"]) == (3, 2)
    assert {k["label"]: k["value"] for k in result["kinds"]} == {"Geburtstag": 2, "Hochzeit": 1}
    first, second = result["events"]
    assert (first["title"], first["date"], [p["id"] for p in first["photos"]]) == ("8. Geburtstag", "2024-03-06", [1, 2])
    assert [p["name"] for p in second["persons"]] == ["Daniel Hoffmann", "Julia Berger"]
    emma = next(r for r in result["birthdays"] if r["person"] == tags["emma"])
    assert (emma["with"], emma["of"], emma["photos"]) == (1, 9, 2)


def test_special_days_respect_filters(party):
    statistics, tags = party
    result = statistics(year_from=2023, year_to=2024).special()
    assert result["total"] == 2
    assert next(r for r in result["birthdays"] if r["person"] == tags["emma"])["of"] == 2
    own = statistics().person(tags["julia"])["gramps"]["events"]
    assert [e["title"] for e in own] == ["Hochzeit"]  # nicht Emmas Geburtstag


def test_placeholder_dates_are_ignored(builder):
    anna = builder.person("Anna")
    tree = Tree(Path("x"), {"a": Person("a", "I1", "F", "Anna", birth=exact("1950-01-01"))}, {}, None)
    builder.photo("1960-01-01T00:00:00", [anna])
    builder.photo("1961-01-01T15:00:00", [anna])
    assert Statistics(builder.load(), tree=tree, handles={anna: "a"}, today=TODAY).special()["total"] == 1


# --- Bilddateien ---

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 20


def test_folders(monkeypatch):
    monkeypatch.setattr(files, "_mounts", lambda: [("/dev/a", "/"), ("/dev/b", "/media/Meine Platte")])
    monkeypatch.setattr(files, "_device", lambda uuid: "/dev/b" if uuid == "AB-12" else None)
    assert files.folders("volumeid:?path=/b/Fotos%20%26%20C++&fileuuid=1", "/") == [(Path("/b/Fotos & C++"), True)]
    assert files.folders("volumeid:?uuid=AB-12", "/Bilder") == [(Path("/media/Meine Platte/Bilder"), True)]
    assert files.folders("volumeid:?uuid=fremd", "/Bilder") == [(Path("/Bilder"), False), (Path("/media/Meine Platte/Bilder"), False)]
    assert files.folders("networkshareid:?mountpath=/a&mountpath=/b", "/x") == [(Path("/a/x"), True), (Path("/b/x"), True)]


def test_guessed_volume_needs_matching_size(builder, tmp_path, monkeypatch):
    builder.photo()
    builder.db.execute("UPDATE AlbumRoots SET identifier = 'volumeid:?uuid=weg'")
    library = builder.load()
    monkeypatch.setattr(files, "_mounts", lambda: [("/dev/a", str(tmp_path / "eins")), ("/dev/b", str(tmp_path / "zwei"))])
    for name, size in (("eins", 11), ("zwei", 10)):  # laut Datenbank 10 Byte
        (tmp_path / name / "A").mkdir(parents=True)
        (tmp_path / name / "A" / "1.jpg").write_bytes(b"x" * size)
    assert files.locate(library, library.photos[0]) == tmp_path / "zwei" / "A" / "1.jpg"


def test_photo_stays_inside_the_collection(builder, tmp_path):
    builder.photo()
    builder.db.execute("UPDATE Images SET name = '../../geheim.png'")
    (tmp_path / "geheim.png").write_bytes(PNG)
    library = builder.load()
    assert files.locate(library, library.photos[0]) is None


def test_photo_endpoint(serve, builder, tmp_path):
    for _ in range(4):
        builder.photo()
    builder.load()
    (tmp_path / "A").mkdir()
    (tmp_path / "A" / "1.jpg").write_bytes(PNG)
    (tmp_path / "A" / "2.jpg").write_bytes(b"<svg onload='alert(1)'/>")
    (tmp_path / "A" / "3.jpg").write_bytes(b"")
    request = serve(str(builder.path))
    status, body, headers = request("GET", "/api/photo/1", full=True)
    assert (status, body, headers["Content-Type"]) == (200, PNG, "image/png")
    assert headers["Cross-Origin-Resource-Policy"] == "same-origin"
    assert request("GET", "/api/photo/2")[0] == request("GET", "/api/photo/3")[0] == 415
    for path in ("/api/photo/4", "/api/photo/99", "/api/photo/x", "/api/photo/1/../2"):
        assert request("GET", path)[0] == 404, path
    assert request("GET", "/api/photo/1", Host="evil.example")[0] == 403


def test_real_database_knows_its_folder(real_db):
    library = digikam.load(real_db)
    assert files.folders(*library.locations[1]) == [(Path("/home/test/pics"), True)]
