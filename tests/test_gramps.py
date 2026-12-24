import gzip
import io
import tarfile
import xml.etree.ElementTree as ET
from datetime import date

import pytest

from digikam_statistics import gramps
from digikam_statistics.kinship import Kinship, blood_label


def parse(xml):
    return gramps.parse_date(ET.fromstring(f"<event>{xml}</event>"))


def test_dates():
    assert parse('<dateval val="1920-05-07"/>').exact == date(1920, 5, 7)
    month = parse('<dateval val="1920-02"/>')
    assert (month.low, month.high, month.exact) == (date(1920, 2, 1), date(1920, 2, 29), None)
    assert parse('<dateval val="1920" type="about"/>').low == date(1918, 1, 1)
    before = parse('<dateval val="1920" type="before"/>')
    assert (before.low, before.high) == (None, date(1920, 1, 1))
    between = parse('<daterange start="1920" stop="1925-03"/>')
    assert (between.low, between.high) == (date(1920, 1, 1), date(1925, 3, 31))
    assert parse('<dateval val="5680-01-01" cformat="Hebrew"/>') is None
    assert parse('<dateval val="0000-05-07"/>') is None
    assert parse('<datestr val="im Krieg"/>') is None


def test_formats(demo_files, tmp_path):
    raw = demo_files[1].read_bytes()
    packed = tmp_path / "a.gramps"
    packed.write_bytes(gzip.compress(raw))
    package = tmp_path / "a.gpkg"
    with tarfile.open(package, "w:gz") as archive:
        info = tarfile.TarInfo("data.gramps")
        content = gzip.compress(raw)
        info.size = len(content)
        archive.addfile(info, io.BytesIO(content))
    for path in (packed, package):
        tree = gramps.load(path)
        assert len(tree.persons) == 23
        assert tree.home == "_lukas"


def test_load_errors(tmp_path):
    file = tmp_path / "x.gramps"
    for content in (b"<html/>", b"nix", b"SQLite format 3\x00"):
        file.write_bytes(content)
        with pytest.raises(gramps.GrampsError):
            gramps.load(file)


@pytest.mark.parametrize("person, label, category", [
    ("lukas", "Selbst", "self"), ("thomas", "Vater", "parent"), ("julia", "Schwester", "sibling"),
    ("ilse", "Großmutter", "grandparent"), ("wilhelm", "Urgroßvater", "grandparent"),
    ("petra", "Tante", "blood"), ("frank", "Onkel (angeheiratet)", "inlaw"), ("guenter", "Großonkel", "blood"),
    ("nina", "Cousine", "blood"), ("leni", "Cousine (1 Gen. jünger)", "blood"), ("emma", "Nichte", "blood"),
    ("daniel", "Schwager", "inlaw"),
])
def test_relations_of_lukas(tree, person, label, category):
    relation = Kinship(tree).relation("_lukas", f"_{person}")
    assert (relation.label, relation.category) == (label, category)


def test_other_relations(tree):
    kin = Kinship(tree)
    assert kin.relation("_thomas", "_sabine").label == "Ehefrau"
    assert kin.relation("_thomas", "_paul").label == "Schwiegervater"
    assert kin.relation("_paul", "_thomas").label == "Schwiegersohn"
    assert kin.relation("_anna", "_emma").label == "Ururenkelin"
    assert kin.relation("_emma", "_anna").label == "Ururgroßmutter"
    assert kin.relation("_wilhelm", "_paul").category == "none"
    assert blood_label(3, 3, "M") == "Cousin 2. Grades"
    assert blood_label(4, 1, "F") == "Urgroßtante"


def test_generations(tree):
    kin = Kinship(tree)
    assert kin.generations(["_ilse", "_thomas", "_julia", "_emma"]) == 4
    assert kin.generations(["_ilse", "_emma"]) == 2
    assert kin.generations(["_thomas", "_sabine"]) == 1


def test_cyclic_tree_terminates(tree):
    persons = {h: gramps.Person(h, h, "U") for h in "ab"}
    persons["a"].parent_in, persons["a"].child_of = ["f"], ["g"]
    persons["b"].parent_in, persons["b"].child_of = ["g"], ["f"]
    families = {"f": gramps.Family("f", ["a"], ["b"]), "g": gramps.Family("g", ["b"], ["a"])}
    kin = Kinship(gramps.Tree(None, persons, families, None))
    assert kin.relation("a", "b").category == "parent"
    assert kin.generations(["a", "b"]) >= 1


def fake_gramps(tmp_path, monkeypatch, body):
    script = tmp_path / "gramps"
    script.write_text("#!/bin/sh\n" + body)
    script.chmod(0o755)
    monkeypatch.setenv("GRAMPS_COMMAND", str(script))


def test_export(tmp_path, monkeypatch, demo_files):
    target = tmp_path / "out" / "baum.gramps"
    fake_gramps(tmp_path, monkeypatch, f'for a in "$@"; do case "$a" in --export=*) cp "{demo_files[1]}" "${{a#--export=}}";; esac; done')
    assert len(gramps.load(gramps.export_tree("Familie", target)).persons) == 23
    before = target.read_bytes()
    fake_gramps(tmp_path, monkeypatch, 'echo "Database is locked, cannot open it!"; exit 0')
    with pytest.raises(gramps.GrampsError, match="gesperrt"):
        gramps.export_tree("Familie", target)
    assert target.read_bytes() == before


def test_export_runs_without_display(tmp_path, monkeypatch):
    """Mit DISPLAY kann ein Plugin-Dialog Gramps beim Start anhalten."""
    monkeypatch.setenv("DISPLAY", ":0")
    fake_gramps(tmp_path, monkeypatch, 'echo "error display=[$DISPLAY]"')
    with pytest.raises(gramps.GrampsError, match=r"display=\[\]"):
        gramps.export_tree("Familie", tmp_path / "x.gramps")
