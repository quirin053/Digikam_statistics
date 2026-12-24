import json
from datetime import date

import pytest

from digikam_statistics import geo
from digikam_statistics.kinship import Kinship
from digikam_statistics.stats import Filters, Statistics

from conftest import TODAY


def test_every_section_is_json_and_consistent(app):
    app.link_certain()
    statistics = app.statistics(Filters())
    for section in Statistics.SECTIONS:
        json.dumps(statistics.section(section), allow_nan=False)
    overview = statistics.overview()
    assert overview["total"] == 800 == overview["photos"] + overview["videos"]
    assert sum(y["photo"] + y["video"] for y in overview["years"]) == 800
    assert statistics.time()["cumulative"][-1]["value"] == 800
    assert sum(map(sum, statistics.time()["clock"]["values"])) == 800
    for tag in app.library.persons:
        json.dumps(statistics.person(tag), allow_nan=False)


def test_empty_selection(app):
    app.link_certain()
    statistics = app.statistics(Filters(year_from=1800, year_to=1801))
    for section in Statistics.SECTIONS:
        json.dumps(statistics.section(section), allow_nan=False)
    statistics.person(next(iter(app.library.persons)))


def test_filters(builder):
    anna, bert = builder.person("Anna"), builder.person("Bert")
    builder.photo("2019-01-01T10:00:00", [anna])
    second = builder.photo("2020-01-01T10:00:00", [anna, bert])
    third = builder.photo("2021-01-01T10:00:00", [bert], category=2)
    builder.db.execute("INSERT INTO ImageRelations VALUES (?, ?, 2)", (third, second))
    library = builder.load()

    def count(**filters):
        return Statistics(library, Filters(**filters)).overview()["total"]

    assert count() == 3
    assert count(year_from=2020) == 2
    assert count(year_to=2020) == 2
    assert count(person=anna) == 2
    assert count(kind="video") == 1
    assert count(skip_grouped=True) == 2
    assert count(root=1) == 3 and count(root=2) == 0


def test_pairs_and_matrix(builder):
    anna, bert, cleo = (builder.person(n) for n in ("Anna", "Bert", "Cleo"))
    for people in ([anna, bert], [anna, bert, cleo], [cleo]):
        builder.photo(persons=people)
    faces = Statistics(builder.load()).faces()
    assert faces["pairs"][0] == {"label": "Anna & Bert", "value": 2}
    matrix = faces["matrix"]
    row, column = matrix["rows"].index("Anna"), matrix["columns"].index("Bert")
    assert matrix["values"][row][column] == matrix["values"][column][row] == 2
    assert matrix["values"][row][row] is None


def test_streak_and_gap(builder):
    for when in ("2020-01-01", "2020-01-02", "2020-01-03", "2020-01-10"):
        builder.photo(f"{when}T10:00:00")
    time = Statistics(builder.load()).time()
    assert time["streak"] == {"days": 3, "from": "2020-01-01", "to": "2020-01-03"}
    assert time["gap"] == {"days": 6, "from": "2020-01-03", "to": "2020-01-10"}


@pytest.fixture
def family(builder, tree):
    """Vier Fotos mit bekannten Verwandten."""
    tags = {key: builder.person(key) for key in ("ilse", "thomas", "julia", "emma", "paul")}
    builder.photo("2020-05-14T10:00:00", [tags[k] for k in ("ilse", "thomas", "julia", "emma")])  # Julias 32. Geburtstag
    builder.photo("1990-01-01T10:00:00", [tags["julia"]])
    builder.photo("2009-02-14T10:00:00", [tags["paul"]])  # gestorben 2004
    builder.photo("2010-02-14T10:00:00")
    return Statistics(builder.load(), tree=tree, handles={t: f"_{k}" for k, t in tags.items()},
                      kinship=Kinship(tree), home="_lukas", today=TODAY), tags


def test_family(family):
    result = family[0].family()
    assert result["max_generations"] == 4
    assert result["family_photos"] == 3 and result["with_photos"] == 5
    assert result["birthday_photos"] == 1
    assert [(c["name"], c["date"]) for c in result["conflicts"]] == [("Paul Sommer", "2009-02-14")]
    ages = {a["label"]: a["value"] for a in result["ages"]}
    assert (ages["0–9"], ages["30–39"], ages["50–59"], ages["80–89"]) == (2, 1, 1, 1)
    assert sum(ages.values()) == 5
    assert {r["label"]: r["note"] for r in result["relations"]}["Julia Berger"] == "Schwester"
    assert {t["label"] for t in result["together"]} == {"Eltern und Kinder", "(Ur-)Großeltern und Enkel"}
    assert "Sabine Sommer" in {m["name"] for m in result["missing"]}


def test_person_with_family(family):
    statistics, tags = family
    julia = statistics.person(tags["julia"])
    assert julia["photos"] == 2
    parents = {p["name"]: p["together"] for p in julia["gramps"]["parents"]}
    assert parents == {"Thomas Berger": 1, "Sabine Sommer": 0}
    assert next(c for c in julia["companions"] if c["label"] == "emma")["note"] == "Tochter"
    ages = {a["label"]: a["value"] for a in julia["gramps"]["ages"] if a["value"]}
    assert ages == {"1": 1, "32": 1}


def test_two_digikam_persons_for_one_relative(builder, tree):
    young, old = builder.person("Emma (klein)"), builder.person("Emma")
    builder.photo("2017-01-01T10:00:00", [young])
    builder.photo("2020-01-01T10:00:00", [old])
    builder.photo("2020-01-02T10:00:00", [old, young])
    result = Statistics(builder.load(), tree=tree, handles={young: "_emma", old: "_emma"}, today=TODAY).family()
    assert result["with_photos"] == 1
    assert result["extremes"][0]["photos"] == 3


def test_upcoming_birthdays_across_new_year(builder, tree):
    martin, paul = builder.person("Martin"), builder.person("Paul")
    builder.photo("2000-01-01T10:00:00", [martin, paul])
    sabine = builder.person("Sabine")
    builder.photo("2000-01-01T10:00:00", [sabine])
    handles = {martin: "_martin", paul: "_paul", sabine: "_sabine"}
    result = Statistics(builder.load(), tree=tree, handles=handles, today=date(2025, 12, 20)).family()
    # Paul ist verstorben, Sabines Geburtstag liegt im nächsten Jahr.
    assert [(b["name"], b["date"], b["age"]) for b in result["birthdays"]] == [
        ("Martin Sommer", "2025-12-29", 59), ("Sabine Sommer", "2026-01-09", 64)]


@pytest.mark.parametrize("lat, lon, name", [
    (52.52, 13.40, "Deutschland"), (54.18, 7.89, "Deutschland"), (47.56, 7.59, "Schweiz"), (48.21, 16.37, "Österreich"),
    (-22.9, -43.2, "Brasilien"), (43.73, 7.42, "Monaco"), (40, -40, None),
])
def test_countries(lat, lon, name):
    assert geo.country(lat, lon) == name
