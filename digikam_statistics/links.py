"""Verknüpfung von digiKam-Personen mit Gramps-Personen: Speicher und Vorschläge.

Gespeichert wird in einer eigenen JSON-Datei; digiKam- und Gramps-Daten bleiben
unverändert.
"""

from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

from .digikam import Library
from .gramps import Tree


def config_dir() -> Path:
    override = os.environ.get("DIGIKAM_STATISTICS_HOME")
    if override:
        return Path(override)
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"]) / "digikam-statistics"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "digikam-statistics"


class JsonFile:
    """Kleine JSON-Datei, die nur vollständig ersetzt wird."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.data: dict = {}
        if path.is_file():
            data = json.loads(path.read_text("utf-8"))
            if not isinstance(data, dict):
                raise ValueError(f"{path} hat ein unerwartetes Format.")
            self.data = data

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fresh = self.path.with_suffix(".tmp")
        fresh.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), "utf-8")
        os.replace(fresh, self.path)


class Links:
    """Zuordnung Tag-ID -> Gramps-Handle für eine digiKam-Datenbank."""

    def __init__(self, store: JsonFile, library: Library) -> None:
        self.store = store
        books = store.data.setdefault("libraries", {})
        if library.uuid not in books:
            books[library.uuid] = {"path": str(library.path), "links": self._adopt(books, library)}
        self.links: dict[str, dict] = books[library.uuid]["links"]
        self.library = library

    @staticmethod
    def _adopt(books: dict, library: Library) -> dict:
        """Neu angelegte Datenbank am selben Ort: Tag-IDs sind neu, Namen nicht."""
        old = [b for b in books.values() if b.get("path") == str(library.path)]
        if not old:
            return {}
        by_name: dict[str, list[int]] = defaultdict(list)
        for tag, name in library.persons.items():
            by_name[name].append(tag)
        return {str(by_name[link["name"]][0]): link for link in old[-1]["links"].values()
                if len(by_name.get(link["name"], ())) == 1}

    def handles(self, tree: Tree | None) -> dict[int, str]:
        """Gültige Verknüpfungen; verwaiste (Person nicht mehr im Baum) fehlen."""
        if tree is None:
            return {}
        return {int(tag): link["handle"] for tag, link in self.links.items()
                if link.get("handle") in tree.persons and int(tag) in self.library.persons}

    def status(self, tag: int, tree: Tree | None) -> str:
        link = self.links.get(str(tag))
        if link is None:
            return "open"
        if link.get("handle") is None:
            return "none"
        return "linked" if tree and link["handle"] in tree.persons else "orphan"

    def set(self, tag: int, handle: str | None, tree: Tree) -> None:
        """Verknüpft; ``handle=None`` merkt sich „nicht im Stammbaum“."""
        person = tree.persons[handle] if handle else None
        self.links[str(tag)] = {
            "name": self.library.persons[tag], "handle": handle,
            "gramps_id": person.id if person else None, "gramps_name": person.name if person else None,
        }

    def clear(self, tag: int) -> None:
        self.links.pop(str(tag), None)

    def save(self) -> None:
        self.store.save()


# --- Vorschläge ------------------------------------------------------------

_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "æ": "ae", "ø": "oe", "å": "aa"})


def tokens(name: str) -> list[str]:
    text = unicodedata.normalize("NFC", name).casefold().translate(_UMLAUTS)
    text = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return re.findall(r"[^\W_]+", text)


@dataclass(frozen=True, slots=True)
class Suggestion:
    handle: str
    score: float  # Namensähnlichkeit, vermindert bei unpassenden Fotodaten
    similarity: float  # nur der Name
    reason: str


# Bestandteil eines Namens -> (Rubrik, Gewicht)
_CALL, _OTHER, _NICK = ("given", 1.0), ("given", 0.8), ("given", 0.75)
_BIRTH, _ALT, _MARRIED = ("surname", 1.0), ("surname", 0.98), ("surname", 0.92)


class Matcher:
    """Findet zu digiKam-Namen passende Personen im Stammbaum."""

    def __init__(self, tree: Tree) -> None:
        self.tree = tree
        self.names: dict[str, dict[str, dict[str, float]]] = {}
        self.index: dict[str, set[str]] = defaultdict(set)
        for handle, person in tree.persons.items():
            parts: dict[str, dict[str, float]] = {"given": {}, "surname": {}}

            def add(text: str, kind: tuple[str, float]) -> None:
                for token in tokens(text):
                    slot = parts[kind[0]]
                    slot[token] = max(slot.get(token, 0), kind[1])

            first = tokens(person.given)
            add(person.call or (first[0] if first else ""), _CALL)
            for text, kind in [(person.given, _OTHER), (person.nick, _NICK), (person.surname, _BIRTH),
                               *((g, _OTHER) for g in person.other_given),
                               *((s, _ALT) for s in person.other_surnames),
                               *((tree.persons[p].surname, _MARRIED) for p in tree.partners(handle))]:
                add(text, kind)
            self.names[handle] = parts
            for slot in parts.values():
                for token in slot:
                    self.index[token].add(handle)
        self.by_initial: dict[str, list[str]] = defaultdict(list)
        for token in self.index:
            self.by_initial[token[0]].append(token)

    def _variants(self, token: str) -> dict[str, float]:
        """Der Namensteil selbst sowie ähnlich geschriebene (Meier/Meyer)."""
        found = {token: 1.0} if token in self.index else {}
        if len(token) >= 4:
            for other in self.by_initial.get(token[0], ()):
                if other != token and abs(len(other) - len(token)) <= 2:
                    ratio = SequenceMatcher(None, token, other).ratio()
                    if ratio >= 0.8:
                        found[other] = ratio * 0.95
        return found

    def suggest(self, name: str, dates: list[date], limit: int = 5) -> list[Suggestion]:
        parts = tokens(name)
        if not parts:
            return []
        variants = [self._variants(p) for p in parts]
        candidates = {h for v in variants for t in v for h in self.index[t]}
        found = []
        for handle in candidates:
            score = self._score(self.names[handle], variants)
            if score < 0.35:
                continue
            factor, reason = self._plausible(handle, dates)
            found.append(Suggestion(handle, round(score * factor, 3), round(score, 3), reason))
        found.sort(key=lambda s: (-s.score, self.tree.persons[s.handle].name, s.handle))
        return found[:limit]

    @staticmethod
    def _score(names: dict[str, dict[str, float]], variants: list[dict[str, float]]) -> float:
        best = {"given": 0.0, "surname": 0.0}
        explained = 0.0
        for options in variants:
            # Jeder Namensteil zählt nur in der Rubrik, in der er am besten passt.
            value, slot = max(((weight * names[s][t], s) for t, weight in options.items()
                               for s in ("given", "surname") if t in names[s]), default=(0.0, ""))
            if slot:
                best[slot] = max(best[slot], value)
                explained += 1
        coverage = explained / len(variants)
        if not best["given"]:  # nur der Nachname passt: kein brauchbarer Hinweis
            return 0.0
        if not best["surname"]:
            return 0.5 * best["given"] * coverage
        return (0.5 * best["given"] + 0.5 * best["surname"]) * (0.4 + 0.6 * coverage)

    def _plausible(self, handle: str, dates: list[date]) -> tuple[float, str]:
        """Passen die Aufnahmedaten zur Lebenszeit?"""
        if not dates:
            return 1.0, ""
        outside = sum(1 for d in dates if not alive(self.tree, handle, d)) / len(dates)
        if outside > 0.5:
            return 0.4, "Fotos liegen außerhalb der Lebenszeit"
        if outside > 0.1:
            return 0.8, f"{outside * 100:.0f} % der Fotos liegen außerhalb der Lebenszeit"
        return 1.0, ""


MAX_AGE = 110


def alive(tree: Tree, handle: str, day: date) -> bool:
    """Ob die Person an diesem Tag gelebt haben kann. Unbekanntes gilt als möglich."""
    person = tree.persons[handle]
    if person.birth:
        if person.birth.low and day < person.birth.low:
            return False
        if person.birth.high and not person.death and day.year - person.birth.high.year > MAX_AGE:
            return False
    return not (person.death and person.death.high and day > person.death.high)


def is_certain(suggestions: list[Suggestion]) -> bool:
    """Eindeutig genug für die Sammelübernahme."""
    if not suggestions or suggestions[0].score < 0.88:
        return False
    return len(suggestions) == 1 or suggestions[0].score - suggestions[1].score >= 0.1
