"""Verwandtschaftsgrade auf Deutsch, berechnet aus einem Gramps-Stammbaum."""

from __future__ import annotations

from dataclasses import dataclass

from .gramps import Tree

SELF, PARTNER, PARENT, SIBLING, GRANDPARENT, BLOOD, INLAW, NONE = (
    "self", "partner", "parent", "sibling", "grandparent", "blood", "inlaw", "none")

CATEGORY_LABELS = {
    PARTNER: "Paare", PARENT: "Eltern und Kinder", SIBLING: "Geschwister",
    GRANDPARENT: "(Ur-)Großeltern und Enkel", BLOOD: "Weitere Blutsverwandte",
    INLAW: "Angeheiratete", NONE: "Nicht verwandt",
}


@dataclass(frozen=True, slots=True)
class Relation:
    label: str
    category: str
    distance: int  # grobe Nähe zum Sortieren
    generation: int | None  # 0 gleiche Generation, positiv älter, negativ jünger


UNRELATED = Relation("Nicht verwandt", NONE, 99, None)


def _pick(gender: str, male: str, female: str, neutral: str) -> str:
    return {"M": male, "F": female}.get(gender, neutral)


def _great(count: int, word: str) -> str:
    """Setzt ``count``-mal „Ur“ vor das Wort: Großvater -> Ururgroßvater."""
    return "Ur" + "ur" * (count - 1) + word[0].lower() + word[1:] if count > 0 else word


def blood_label(up: int, down: int, gender: str, half: bool = False) -> str:
    """Bezeichnung einer Person, die ``up`` Generationen hinauf und ``down`` hinab liegt."""
    if up == down == 0:
        return "Selbst"
    if down == 0:
        if up == 1:
            return _pick(gender, "Vater", "Mutter", "Elternteil")
        return _great(up - 2, _pick(gender, "Großvater", "Großmutter", "Großelternteil"))
    if up == 0:
        if down == 1:
            return _pick(gender, "Sohn", "Tochter", "Kind")
        return _great(down - 2, _pick(gender, "Enkel", "Enkelin", "Enkelkind"))
    if up == down == 1:
        word = _pick(gender, "Bruder", "Schwester", "Geschwister")
        return "Halb" + word.lower() if half else word
    if down == 1 or up == 1:
        steps = max(up, down) - 2
        word = (_pick(gender, "Onkel", "Tante", "Onkel/Tante") if down == 1
                else _pick(gender, "Neffe", "Nichte", "Neffe/Nichte"))
        return _great(steps - 1, "Groß" + word.lower()) if steps else word
    word = _pick(gender, "Cousin", "Cousine", "Cousin/Cousine")
    degree, removed = min(up, down) - 1, up - down
    label = word if degree == 1 else f"{word} {degree}. Grades"
    if removed:
        label += f" ({abs(removed)} Gen. {'älter' if removed > 0 else 'jünger'})"
    return label


class Kinship:
    def __init__(self, tree: Tree) -> None:
        self.tree = tree
        self._ancestors: dict[str, dict[str, int]] = {}
        self._cache: dict[tuple[str, str], Relation] = {}

    def ancestors(self, handle: str) -> dict[str, int]:
        """Alle Vorfahren samt kürzestem Abstand, die Person selbst mit 0."""
        found = self._ancestors.get(handle)
        if found is None:
            found, level, depth = {handle: 0}, [handle], 0
            while level:
                depth += 1
                level = [p for h in level for p in self.tree.parents(h) if p not in found]
                for parent in level:
                    found.setdefault(parent, depth)
            self._ancestors[handle] = found
        return found

    def _blood(self, a: str, b: str) -> tuple[int, int] | None:
        first, second = self.ancestors(a), self.ancestors(b)
        if len(second) < len(first):
            common = [h for h in second if h in first]
        else:
            common = [h for h in first if h in second]
        if not common:
            return None
        return min(((first[h], second[h]) for h in common), key=lambda p: (p[0] + p[1], abs(p[0] - p[1])))

    def _half(self, a: str, b: str) -> bool:
        first, second = set(self.tree.parents(a)), set(self.tree.parents(b))
        return len(first) >= 2 and len(second) >= 2 and len(first & second) == 1

    def relation(self, a: str, b: str) -> Relation:
        """Was ist ``b`` für ``a``?"""
        key = (a, b)
        if key not in self._cache:
            self._cache[key] = self._relation(a, b)
        return self._cache[key]

    def _relation(self, a: str, b: str) -> Relation:
        gender = self.tree.persons[b].gender
        if a == b:
            return Relation("Selbst", SELF, 0, 0)
        if b in self.tree.partners(a):
            married = any(self.tree.families[f].married for f in self.tree.persons[a].parent_in
                          if b in self.tree.families[f].parents)
            label = _pick(gender, "Ehemann", "Ehefrau", "Ehepartner") if married else \
                _pick(gender, "Partner", "Partnerin", "Partner")
            return Relation(label, PARTNER, 1, 0)
        blood = self._blood(a, b)
        if blood:
            up, down = blood
            if up == down == 1:
                category = SIBLING
            elif 0 in blood:
                category = PARENT if up + down == 1 else GRANDPARENT
            else:
                category = BLOOD
            return Relation(blood_label(up, down, gender, up == down == 1 and self._half(a, b)),
                            category, up + down, up - down)
        return self._inlaw(a, b, gender)

    def _inlaw(self, a: str, b: str, gender: str) -> Relation:
        best: Relation | None = None

        def offer(label: str, distance: int, generation: int) -> None:
            nonlocal best
            if best is None or distance < best.distance:
                best = Relation(label, INLAW, distance, generation)

        # b ist mit einem Blutsverwandten von a zusammen …
        for middle in self.tree.partners(b):
            found = self._blood(a, middle)
            if not found:
                continue
            up, down = found
            if (up, down) == (1, 0):
                label = _pick(gender, "Stiefvater", "Stiefmutter", "Stiefelternteil")
            elif (up, down) == (0, 1):
                label = _pick(gender, "Schwiegersohn", "Schwiegertochter", "Schwiegerkind")
            elif (up, down) == (1, 1):
                label = _pick(gender, "Schwager", "Schwägerin", "Schwager/Schwägerin")
            else:
                label = blood_label(up, down, gender) + " (angeheiratet)"
            offer(label, up + down + 1, up - down)
        # … oder blutsverwandt mit einem Partner von a.
        for middle in self.tree.partners(a):
            found = self._blood(middle, b)
            if not found:
                continue
            up, down = found
            if down == 0:
                word = _pick(gender, "Schwiegervater", "Schwiegermutter", "Schwiegerelternteil")
                label = word if up == 1 else blood_label(up, 0, gender) + " (angeheiratet)"
            elif up == 0:
                label = _pick(gender, "Stiefsohn", "Stieftochter", "Stiefkind") if down == 1 else \
                    blood_label(0, down, gender) + " (angeheiratet)"
            elif (up, down) == (1, 1):
                label = _pick(gender, "Schwager", "Schwägerin", "Schwager/Schwägerin")
            else:
                label = blood_label(up, down, gender) + " (angeheiratet)"
            offer(label, up + down + 1, up - down)
        return best or UNRELATED

    def generations(self, handles: list[str]) -> int:
        """Längste Kette direkter Nachkommen innerhalb der Gruppe.

        Übersprungene Generationen (nur Großmutter und Enkel im Bild) zählen
        nicht mit: Gezählt werden die abgebildeten Personen.
        """
        order = sorted(set(handles), key=lambda h: len(self.ancestors(h)))
        longest: dict[str, int] = {}
        for handle in order:
            above = self.ancestors(handle)
            longest[handle] = 1 + max((n for h, n in longest.items() if h in above), default=0)
        return max(longest.values(), default=0)
