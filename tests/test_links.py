from datetime import date

import pytest

from digikam_statistics.app import App, UserError
from digikam_statistics.links import Links, JsonFile, Matcher, is_certain, tokens


def best(tree, name, dates=()):
    found = Matcher(tree).suggest(name, list(dates))
    return (found[0].handle if found else None), is_certain(found)


@pytest.mark.parametrize("name, handle, certain", [
    ("Lukas Berger", "_lukas", True), ("Berger, Lukas", "_lukas", True),
    ("Sabine Berger", "_sabine", True),  # Ehename
    ("Sabine Sommer", "_sabine", True),  # Geburtsname
    ("Günther Berger", "_guenter", True), ("Guenter Berger", "_guenter", True),
    ("Petra Krueger", "_petra", True), ("Tim", "_tim", False),  # nur Vorname: nie automatisch
    ("Mehmet Yılmaz", None, False), ("Berger", None, False),
])
def test_suggestions(tree, name, handle, certain):
    assert best(tree, name) == (handle, certain)


def test_lifetime_separates_namesakes(tree):
    # Fotos lange nach dem Tod sprechen gegen den Verstorbenen.
    found, certain = best(tree, "Wilhelm Berger", [date(2015, 1, 1)] * 5)
    assert found == "_wilhelm" and not certain
    assert best(tree, "Wilhelm Berger", [date(1960, 1, 1)]) == ("_wilhelm", True)


def test_tokens():
    assert tokens("Müller-Lüdenscheidt, José") == ["mueller", "luedenscheidt", "jose"]


def test_link_lifecycle(app, demo_files, tmp_path):
    ids = {name: tag for tag, name in app.library.persons.items()}
    assert app.link_certain() > 10
    rows = {r["name"]: r for r in app.link_table()["rows"]}
    assert rows["Sabine Berger"]["linked"]["name"] == "Sabine Sommer"
    app.link(ids["Tim"], "_tim", "linked")
    app.link(ids["Sarah Klein"], None, "none")
    app.link(ids["Lukas Berger"], None, "open")
    again = App(str(demo_files[0]), str(demo_files[1]), folder=tmp_path / "config")
    status = {r["name"]: r["status"] for r in again.link_table()["rows"]}
    assert (status["Tim"], status["Sarah Klein"], status["Lukas Berger"]) == ("linked", "none", "open")
    with pytest.raises(UserError):
        app.link(ids["Tim"], "_niemand", "linked")
    with pytest.raises(UserError):
        app.link(9999, "_tim", "linked")


def test_linked_person_is_not_offered_as_certain_again(app):
    ids = {name: tag for tag, name in app.library.persons.items()}
    app.link(ids["Tim"], "_lukas", "linked")
    row = next(r for r in app.link_table()["rows"] if r["name"] == "Lukas Berger")
    assert row["suggestions"][0]["taken"] and not row["certain"]


def test_links_survive_rebuilt_database(app):
    """Neue Datenbank am selben Ort: Zuordnung über den eindeutigen Namen."""
    ids = {name: tag for tag, name in app.library.persons.items()}
    app.link(ids["Tim"], "_tim", "linked")
    library = app.library
    library.uuid = "{neu}"
    library.persons = {tag + 1000: name for tag, name in library.persons.items()}
    links = Links(JsonFile(app.store.path), library)
    assert links.handles(app.tree) == {ids["Tim"] + 1000: "_tim"}


def test_bad_paths_keep_previous_state(app, tmp_path):
    before = app.library.path
    with pytest.raises(UserError):
        app.set_paths(str(tmp_path / "fehlt.db"), None)
    with pytest.raises(UserError):
        app.set_paths(None, str(tmp_path / "fehlt.gramps"))
    assert app.library.path == before and app.tree and not app.errors
    app.set_paths(None, "")
    assert app.tree is None and not app.errors
