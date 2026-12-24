"""Liest Gramps-Stammbäume (Gramps XML, .gramps oder .gpkg) und steuert den Export."""

from __future__ import annotations

import calendar
import gzip
import os
import shutil
import subprocess
import tarfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path


class GrampsError(Exception):
    """Fehler mit einer Meldung, die direkt angezeigt werden kann."""


@dataclass(frozen=True, slots=True)
class GDate:
    """Ein Datum als Zeitraum [low, high]; ``None`` heißt nach dieser Seite offen."""

    low: date | None
    high: date | None
    label: str

    @property
    def exact(self) -> date | None:
        return self.low if self.low is not None and self.low == self.high else None

    @property
    def year(self) -> int | None:
        point = self.low or self.high
        return point.year if point else None


@dataclass
class Person:
    handle: str
    id: str
    gender: str  # M, F, X oder U
    given: str = ""
    call: str = ""
    nick: str = ""
    surname: str = ""
    other_surnames: list[str] = field(default_factory=list)
    other_given: list[str] = field(default_factory=list)
    birth: GDate | None = None
    death: GDate | None = None
    dead: bool = False
    parent_in: list[str] = field(default_factory=list)
    child_of: list[str] = field(default_factory=list)
    events: list[tuple[str, GDate]] = field(default_factory=list)  # alle datierten Ereignisse

    @property
    def name(self) -> str:
        return " ".join(p for p in (self.given or self.nick, self.surname) if p) or f"[{self.id}]"


@dataclass
class Family:
    handle: str
    parents: list[str]
    children: list[str]
    married: bool = False
    wedding: GDate | None = None
    divorced: bool = False
    divorce: GDate | None = None
    events: list[tuple[str, GDate]] = field(default_factory=list)


@dataclass
class Tree:
    path: Path
    persons: dict[str, Person]
    families: dict[str, Family]
    home: str | None

    def parents(self, handle: str) -> list[str]:
        return self._unique(p for f in self.persons[handle].child_of for p in self.families[f].parents)

    def children(self, handle: str) -> list[str]:
        return self._unique(c for f in self.persons[handle].parent_in for c in self.families[f].children)

    def partners(self, handle: str) -> list[str]:
        return self._unique(p for f in self.persons[handle].parent_in
                            for p in self.families[f].parents if p != handle)

    def siblings(self, handle: str) -> list[str]:
        return self._unique(c for p in self.parents(handle) for c in self.children(p) if c != handle)

    @staticmethod
    def _unique(items) -> list[str]:
        return list(dict.fromkeys(items))


# --- Datumsangaben ---------------------------------------------------------


def _bounds(text: str) -> tuple[date, date] | None:
    """'1920', '1920-05' oder '1920-05-07' als ersten und letzten möglichen Tag."""
    try:
        parts = [int(p) for p in text.strip().split("-")]
    except ValueError:
        return None
    parts = (parts + [0, 0])[:3]
    year, month, day = parts
    if not 1 <= year <= 9999 or not 0 <= month <= 12:
        return None
    first_month, last_month = (month, month) if month else (1, 12)
    last = calendar.monthrange(year, last_month)[1]
    if not month or not 1 <= day <= last:
        return date(year, first_month, 1), date(year, last_month, last)
    return date(year, month, day), date(year, month, day)


def _shift(day: date, years: int) -> date:
    year = min(max(day.year + years, 1), 9999)
    return day.replace(year=year, day=min(day.day, calendar.monthrange(year, day.month)[1]))


def parse_date(node: ET.Element) -> GDate | None:
    """Wertet das erste Datumselement unter ``node`` aus."""
    for child in node:
        tag = child.tag
        if tag not in ("dateval", "daterange", "datespan"):
            continue
        if child.get("cformat") not in (None, "", "Gregorian"):
            # Andere Kalender nur grob: Der julianische weicht nur um Tage ab,
            # die übrigen haben eine eigene Jahreszählung.
            if child.get("cformat") not in ("Julian", "Swedish"):
                return None
            text = (child.get("val") or child.get("start") or "")[:4]
            low = _bounds(text)
            return GDate(low[0], low[1], text) if low else None
        if tag == "dateval":
            text = child.get("val", "")
            bounds = _bounds(text)
            if bounds is None:
                return None
            kind = child.get("type")
            low, high = bounds
            if kind == "before":
                return GDate(None, low, f"vor {_label(text)}")
            if kind == "after":
                return GDate(high, None, f"nach {_label(text)}")
            if kind == "from":
                return GDate(low, None, f"ab {_label(text)}")
            if kind == "to":
                return GDate(None, high, f"bis {_label(text)}")
            if kind == "about" or child.get("quality"):
                return GDate(_shift(low, -2), _shift(high, 2), f"ca. {_label(text)}")
            return GDate(low, high, _label(text))
        start, stop = _bounds(child.get("start", "")), _bounds(child.get("stop", ""))
        if start and stop:
            word = "zwischen {} und {}" if tag == "daterange" else "{} bis {}"
            return GDate(start[0], stop[1], word.format(_label(child.get("start")), _label(child.get("stop"))))
        return None
    return None


def _label(text: str) -> str:
    parts = [p for p in text.split("-") if p.strip("0")]
    return ".".join(reversed(parts)) if len(parts) == 3 else "/".join(reversed(parts))


# --- XML -------------------------------------------------------------------


def _open_xml(path: Path) -> bytes:
    try:
        raw = path.read_bytes()
        if tarfile.is_tarfile(path):  # .gpkg: Archiv mit data.gramps und Medien
            with tarfile.open(path) as archive:
                member = next((m for m in archive if m.isfile() and Path(m.name).name == "data.gramps"), None)
                if member is None:
                    raise GrampsError(f"{path} enthält keine data.gramps.")
                raw = archive.extractfile(member).read()  # type: ignore[union-attr]
        if raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
    except (OSError, EOFError, tarfile.TarError) as error:
        raise GrampsError(f"{path} lässt sich nicht lesen: {error}") from error
    if raw[:16] == b"SQLite format 3\x00":
        raise GrampsError(
            f"{path} ist eine interne Gramps-Datenbank. Bitte in Gramps über „Stammbäume → Exportieren → "
            "Gramps XML“ eine .gramps-Datei erzeugen oder den Stammbaum über seinen Namen verbinden."
        )
    return raw


def load(path: str | Path) -> Tree:
    path = Path(path).expanduser()
    if not path.is_file():
        raise GrampsError(f"Gramps-Datei nicht gefunden: {path}")
    try:
        root = ET.fromstring(_open_xml(path))
    except ET.ParseError as error:
        raise GrampsError(f"{path} ist kein gültiges Gramps-XML: {error}") from error
    for node in root.iter():  # der Namensraum enthält die Formatversion
        node.tag = node.tag.rpartition("}")[2]
    if root.tag != "database":
        raise GrampsError(f"{path} ist kein Gramps-XML (gefunden: <{root.tag}>).")

    events = {e.get("handle"): (e.findtext("type", ""), parse_date(e)) for e in root.iterfind("events/event")}
    persons = {}
    for node in root.iterfind("people/person"):
        person = _person(node, events)
        persons[person.handle] = person
    families = {}
    for node in root.iterfind("families/family"):
        family = _family(node, events, persons)
        families[family.handle] = family
    # Aus den Familien statt aus childof/parentin ableiten, dann ist beides stimmig.
    for family in families.values():
        for handle in family.parents:
            persons[handle].parent_in.append(family.handle)
        for handle in family.children:
            persons[handle].child_of.append(family.handle)
    people = root.find("people")
    home = people.get("home") if people is not None else None
    return Tree(path, persons, families, home if home in persons else None)


def _own_events(node: ET.Element, events: dict, roles: tuple) -> list[tuple[str, GDate | None]]:
    return [events[ref.get("hlink")] for ref in node.iterfind("eventref")
            if ref.get("hlink") in events and ref.get("role") in roles]


def _person(node: ET.Element, events: dict) -> Person:
    person = Person(node.get("handle", ""), node.get("id", ""), node.findtext("gender", "U"))
    for name in node.iterfind("name"):
        given = (name.findtext("first") or "").strip()
        surnames = [" ".join(p for p in (s.get("prefix", ""), (s.text or "").strip()) if p)
                    for s in name.iterfind("surname")]
        surname = " ".join(s for s in surnames if s)
        person.call = person.call or (name.findtext("call") or "").strip()
        person.nick = person.nick or (name.findtext("nick") or "").strip()
        if name.get("alt") != "1" and not (person.given or person.surname):
            person.given, person.surname = given, surname
        else:
            person.other_surnames += [surname] if surname else []
            person.other_given += [given] if given else []
    found: dict[str, GDate | None] = {}
    for kind, when in _own_events(node, events, (None, "Primary")):
        person.dead = person.dead or kind in ("Death", "Burial", "Cremation")
        if found.get(kind) is None:
            found[kind] = when
        if when:
            person.events.append((kind, when))
    person.birth = found.get("Birth")
    if person.birth is None:
        baptism = found.get("Baptism") or found.get("Christening")
        if baptism and baptism.high:  # getauft wird meist im ersten Lebensjahr
            low = _shift(baptism.low, -1) if baptism.low else None
            person.birth = GDate(low, baptism.high, f"get. {baptism.label}")
    person.death = found.get("Death")
    if person.death is None:
        burial = found.get("Burial") or found.get("Cremation")
        if burial and burial.high:
            low = _shift(burial.low, -1) if burial.low else None
            person.death = GDate(low, burial.high, f"begr. {burial.label}")
    return person


def _family(node: ET.Element, events: dict, persons: dict[str, Person]) -> Family:
    def links(tag: str) -> list[str]:
        return [n.get("hlink", "") for n in node.iterfind(tag) if n.get("hlink") in persons]

    family = Family(node.get("handle", ""), links("father") + links("mother"), links("childref"))
    rel = node.find("rel")
    family.married = rel is not None and rel.get("type") == "Married"
    for kind, when in _own_events(node, events, (None, "Family", "Primary")):
        if kind == "Marriage":
            family.married = True
            family.wedding = family.wedding or when
        elif kind in ("Divorce", "Annulment"):
            family.divorced = True
            family.divorce = family.divorce or when
        if when:
            family.events.append((kind, when))
    return family


# --- Direkte Verbindung über die Gramps-Kommandozeile ----------------------


def list_trees() -> list[str]:
    """Namen der Stammbäume in den üblichen Datenbankordnern von Gramps."""
    home = Path.home()
    data = Path(os.environ.get("XDG_DATA_HOME", home / ".local/share"))
    folders = [data / "gramps/grampsdb", home / ".gramps/grampsdb",
               home / ".var/app/org.gramps_project.Gramps/data/gramps/grampsdb"]
    if os.environ.get("GRAMPSHOME"):
        folders.insert(0, Path(os.environ["GRAMPSHOME"]) / "gramps/grampsdb")
    if os.environ.get("APPDATA"):
        folders.append(Path(os.environ["APPDATA"]) / "gramps/grampsdb")
    names = []
    for folder in folders:
        for file in sorted(folder.glob("*/name.txt")):
            try:
                names.append(file.read_text("utf-8").strip())
            except (OSError, UnicodeDecodeError):
                continue
    return list(dict.fromkeys(n for n in names if n))


def gramps_command() -> list[str] | None:
    if os.environ.get("GRAMPS_COMMAND"):
        return os.environ["GRAMPS_COMMAND"].split()
    if shutil.which("gramps"):
        return ["gramps"]
    if shutil.which("flatpak") and (Path.home() / ".var/app/org.gramps_project.Gramps").is_dir():
        return ["flatpak", "run", "--filesystem=home", "org.gramps_project.Gramps"]
    return None


def export_tree(name: str, target: Path) -> Path:
    """Exportiert den Stammbaum ``name`` mit Gramps selbst nach ``target``."""
    command = gramps_command()
    if command is None:
        raise GrampsError("Das Programm „gramps“ wurde nicht gefunden. Bitte eine .gramps-Datei verwenden "
                          "oder GRAMPS_COMMAND setzen.")
    target.parent.mkdir(parents=True, exist_ok=True)
    fresh = target.with_name(target.stem + ".neu.gramps")
    fresh.unlink(missing_ok=True)
    # Ohne Bildschirm: Manche Gramps-Plugins öffnen sonst schon beim Start einen
    # Hinweisdialog, auf den der Export endlos warten würde.
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    try:
        result = subprocess.run([*command, f"--open={name}", f"--export={fresh}", "--format=gramps", "--yes"],
                                capture_output=True, text=True, errors="replace", timeout=180,
                                stdin=subprocess.DEVNULL, env=env)
    except subprocess.TimeoutExpired:
        raise GrampsError("Gramps hat nach drei Minuten nicht geantwortet.") from None
    except OSError as error:
        raise GrampsError(f"Gramps ließ sich nicht ausführen: {error}") from error
    output = result.stdout + result.stderr
    # Der Rückgabewert ist auch bei Fehlern 0, maßgeblich ist die Datei.
    if not fresh.is_file():
        if "locked" in output.lower() or "gesperrt" in output.lower():
            raise GrampsError(f"Der Stammbaum „{name}“ ist gesperrt. Bitte Gramps schließen und erneut versuchen.")
        lines = [line for line in output.splitlines() if "error" in line.lower() or "fehler" in line.lower()]
        raise GrampsError(f"Gramps konnte „{name}“ nicht exportieren. " + (lines[-1].strip() if lines else ""))
    os.replace(fresh, target)
    return target
