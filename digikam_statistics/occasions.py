"""Besondere Tage aus dem Stammbaum: Geburtstage, Hochzeiten, Taufen und Ähnliches.

Es zählen nur taggenaue Daten. „ca. 1950“ oder „Mai 1950“ ergeben keinen Jahrestag.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from .gramps import Family, Tree
from .links import alive

BIRTH, BIRTHDAY, WEDDING, ANNIVERSARY = "Geburt", "Geburtstag", "Hochzeit", "Hochzeitstag"

# Einmalige Ereignisse mit den Typnamen aus Gramps XML
EVENTS = {
    "Baptism": "Taufe", "Christening": "Taufe", "Adult Christening": "Erwachsenentaufe", "Blessing": "Segnung",
    "First Communion": "Erstkommunion", "Confirmation": "Konfirmation / Firmung", "Bar Mitzvah": "Bar Mitzwa",
    "Bas Mitzvah": "Bat Mitzwa", "Bat Mitzvah": "Bat Mitzwa", "Engagement": "Verlobung", "Graduation": "Abschluss",
    "Degree": "Abschluss", "Ordination": "Ordination", "Retirement": "Ruhestand", "Adopted": "Adoption",
}
# Übrige Standardtypen: Verwaltung, Trauer oder gesondert behandelt. Alles, was in keiner
# der beiden Listen steht, hat sich jemand selbst angelegt („Einschulung“) und zählt mit.
OTHER = {
    "", "Unknown", "Custom", "Birth", "Death", "Burial", "Cremation", "Cause Of Death", "Census", "Education", "Elected",
    "Emigration", "Immigration", "Medical Information", "Military Service", "Naturalization", "Nobility Title",
    "Number of Marriages", "Occupation", "Probate", "Property", "Religion", "Residence", "Will", "Marriage",
    "Marriage Settlement", "Marriage License", "Marriage Contract", "Marriage Banns", "Alternate Marriage",
    "Divorce", "Divorce Filing", "Annulment",
}
JUBILEES = {25: "Silberhochzeit", 50: "Goldene Hochzeit", 60: "Diamantene Hochzeit", 65: "Eiserne Hochzeit",
            70: "Gnadenhochzeit"}


@dataclass(frozen=True)
class Occasion:
    kind: str  # Art, z. B. „Geburtstag“
    title: str  # mit Zahl, z. B. „8. Geburtstag“
    handles: tuple[str, ...]  # wessen Tag es ist


def in_year(day: date, year: int) -> date:
    """Der Jahrestag von ``day``; der 29. Februar wird sonst am 1. März gefeiert."""
    try:
        return day.replace(year=year)
    except ValueError:
        return date(year, 3, 1)


class Calendar:
    """Findet zu einem Tag die Anlässe der abgebildeten Personen."""

    def __init__(self, tree: Tree) -> None:
        self.tree = tree
        self.births: dict[str, date] = {}
        self.single: dict[str, list[tuple[date, Occasion]]] = defaultdict(list)
        self.weddings: dict[str, list[tuple[date, Family]]] = defaultdict(list)
        for handle, person in tree.persons.items():
            if person.birth and person.birth.exact:
                self.births[handle] = person.birth.exact
            self._collect(person.events, (handle,))
        for family in tree.families.values():
            couple = tuple(family.parents)
            self._collect(family.events, couple)
            for day in dict.fromkeys(when.exact for kind, when in family.events if kind == "Marriage"):
                for handle in couple:
                    if day:
                        self.weddings[handle].append((day, family))

    def _collect(self, events: list, handles: tuple[str, ...]) -> None:
        for kind, when in events:
            if when.exact and kind not in OTHER:
                label = EVENTS.get(kind, kind)
                for handle in handles:
                    self.single[handle].append((when.exact, Occasion(label, label, handles)))

    def on(self, day: date, present) -> list[Occasion]:
        """Anlässe am ``day``, bei denen mindestens eine betroffene Person unter ``present`` ist."""
        found: dict[Occasion, None] = {}
        for handle in sorted(present):
            if not alive(self.tree, handle, day):
                continue
            born = self.births.get(handle)
            if born == day:
                found[Occasion(BIRTH, BIRTH, (handle,))] = None
            elif born and born < day == in_year(born, day.year):
                found[Occasion(BIRTHDAY, f"{day.year - born.year}. {BIRTHDAY}", (handle,))] = None
            for when, occasion in self.single.get(handle, ()):
                if when == day:
                    found[occasion] = None
            for wedding, family in self.weddings.get(handle, ()):
                if wedding == day:
                    found[Occasion(WEDDING, WEDDING, tuple(family.parents))] = None
                elif wedding < day == in_year(wedding, day.year) and self._together(family, day):
                    years = day.year - wedding.year
                    title = f"{years}. {ANNIVERSARY}" + (f" ({JUBILEES[years]})" if years in JUBILEES else "")
                    found[Occasion(ANNIVERSARY, title, tuple(family.parents))] = None
        return list(found)

    def _together(self, family: Family, day: date) -> bool:
        """Weder geschieden noch verwitwet. Eine Scheidung ohne Datum beendet die Zählung ganz."""
        if family.divorced and not (family.divorce and family.divorce.low and day < family.divorce.low):
            return False
        return all(alive(self.tree, p, day) for p in family.parents)

    def birthdays(self, handle: str, first: int | None, last: date) -> list[date] | None:
        """Alle erlebten Geburtstage ab Jahr ``first`` bis zum Tag ``last``; None, wenn das Ende unbekannt ist."""
        person, born = self.tree.persons[handle], self.births.get(handle)
        if born is None or (person.dead and not (person.death and person.death.high)):
            return None
        days = (in_year(born, y) for y in range(max(born.year + 1, first or 0), last.year + 1))
        return [d for d in days if d <= last and alive(self.tree, handle, d)]
