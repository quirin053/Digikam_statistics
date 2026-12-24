import sqlite3
from datetime import datetime

import pytest

from digikam_statistics import digikam
from digikam_statistics.stats import Statistics


def test_real_database(real_db):
    library = digikam.load(real_db)
    assert len(library.photos) == 24
    assert library.schema == 16
    assert sorted(library.persons.values()) == ["Alice Perkins", "Bob Unverknüpft", "Edwin Michael Smith", "Janice Ann Adams"]
    photo = next(p for p in library.photos if p.name == "img003.jpg")
    assert library.photo_path(photo) == "/Album2/img003.jpg"
    assert (photo.model, photo.iso, photo.aperture, photo.rating) == ("Canon EOS 80D", 100, 2.8, 3)
    assert (photo.lat, photo.lon) == (52.5, 13.4)
    assert photo.date == datetime(2013, 4, 12, 13, 30)
    assert {library.persons[f.person] for f in photo.faces} == {"Bob Unverknüpft", "Alice Perkins", "Edwin Michael Smith"}
    assert {library.tag_path(t) for t in photo.tags} == {"Reise/Berlin"}


def test_real_database_statistics(real_db):
    statistics = Statistics(digikam.load(real_db))
    # Je 6 Fotos mit 0, 1, 2 und 3 Personen.
    assert statistics.faces()["kinds"] == {"confirmed": 36, "unconfirmed": 0, "unknown": 0, "ignored": 0}
    assert [b["value"] for b in statistics.faces()["crowd"][:3]] == [6, 6, 6]
    assert statistics.places()["countries"][0]["label"] == "Deutschland"
    assert statistics.organize()["tag_count"] == 2


def test_source_is_not_modified(real_db):
    before = real_db.read_bytes()
    digikam.load(real_db)
    assert real_db.read_bytes() == before


def test_face_kinds_and_duplicate_storage(builder):
    anna = builder.person("Anna")
    image = builder.photo(persons=[anna])
    rect = '<rect x="5" y="5" width="50" height="50"/>'
    builder.face(image, anna, "tagRegion")
    # Ein unbestätigtes Gesicht legt digiKam zweimal ab.
    builder.face(image, builder.unconfirmed, "autodetectedPerson", f"{anna},autodetectedFace,{rect}")
    builder.face(image, anna, "autodetectedFace", rect)
    builder.face(image, builder.unknown, "autodetectedFace")
    builder.face(image, builder.ignored, "ignoredFace")
    builder.face(image, anna, "faceToTrain")
    library = builder.load()
    assert sorted(f.kind for f in library.photos[0].faces) == ["confirmed", "ignored", "unconfirmed", "unknown"]
    assert library.persons == {anna: "Anna"}
    faces = Statistics(library).faces()
    assert faces["suggested"] == [{"label": "Anna", "value": 1}]
    assert faces["crowd"][2] == {"label": "3", "value": 1}


def test_suggestion_without_counterpart_counts(builder):
    anna = builder.person("Anna")
    image = builder.photo()
    builder.face(image, builder.unconfirmed, "autodetectedPerson",
                 f'{anna},autodetectedFace,<rect x="1" y="1" width="9" height="9"/>')
    photo = builder.load().photos[0]
    assert [(f.kind, f.person) for f in photo.faces] == [("unconfirmed", anna)]
    assert not photo.persons  # Vorschläge zählen nicht als Person


def test_hidden_trashed_and_placeholders(builder):
    builder.photo(status=3)
    builder.photo(status=2)
    builder.photo(when=None, gps=(0, 0))
    photos = builder.load().photos
    assert len(photos) == 1
    assert photos[0].date is None and photos[0].lat is None


def test_wal_database(builder):
    builder.db.execute("PRAGMA journal_mode=WAL")
    builder.photo()
    builder.db.commit()  # Verbindung bleibt offen wie bei laufendem digiKam
    assert len(digikam.load(builder.path).photos) == 1


def test_errors(tmp_path):
    with pytest.raises(digikam.LibraryError, match="Keine digiKam-Datenbank"):
        digikam.load(tmp_path)
    junk = tmp_path / "digikam4.db"
    junk.write_text("kein sqlite " * 100)
    with pytest.raises(digikam.LibraryError):
        digikam.load(junk)
    junk.unlink()
    sqlite3.connect(junk).close()
    with pytest.raises(digikam.LibraryError):
        digikam.load(junk)


def test_find_database_from_config(tmp_path, monkeypatch, real_db):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    (tmp_path / "cfg").mkdir()
    rc = tmp_path / "cfg/digikamrc"
    rc.write_text(f"Ohne Gruppe=1\n[Album Settings][x]\nA=1\n\n[Database Settings]\nDatabase Name={real_db.parent}/\nDatabase Type=QSQLITE\n")
    assert digikam.find_database() == real_db
    rc.write_text("[Database Settings]\nDatabase Name=digikam\nDatabase Type=QMYSQL\n")
    with pytest.raises(digikam.LibraryError, match="QMYSQL"):
        digikam.find_database()
