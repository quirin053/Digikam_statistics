"""Berechnet alle Kennzahlen aus der eingelesenen Sammlung und dem Stammbaum."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, time, timedelta
from functools import cached_property
from itertools import combinations
from statistics import median

from . import geo
from .digikam import CONFIRMED, IGNORED, UNCONFIRMED, UNKNOWN, Library, Photo
from .gramps import Person, Tree
from .kinship import CATEGORY_LABELS, PARTNER, SELF, Kinship
from .links import alive
from .occasions import BIRTHDAY, Calendar, Occasion, in_year

NOWHERE = "Auf See / nicht zugeordnet"
WEEKDAYS = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


@dataclass(frozen=True)
class Filters:
    year_from: int | None = None
    year_to: int | None = None
    root: int | None = None
    kind: str | None = None
    person: int | None = None
    skip_grouped: bool = False

    def accept(self, photo: Photo, library: Library) -> bool:
        if self.year_from is not None and (photo.date is None or photo.date.year < self.year_from):
            return False
        if self.year_to is not None and (photo.date is None or photo.date.year > self.year_to):
            return False
        if self.kind and photo.kind != self.kind:
            return False
        if self.person is not None and self.person not in photo.persons:
            return False
        if self.skip_grouped and photo.grouped:
            return False
        if self.root is not None:
            album = library.albums.get(photo.album)
            return album is not None and album.root == self.root
        return True


def top(counter: Counter, limit: int | None = None) -> list[dict]:
    """Absteigend, bei Gleichstand alphabetisch und damit stabil."""
    items = sorted(counter.items(), key=lambda kv: (-kv[1], str(kv[0])))
    return [{"label": str(k), "value": v} for k, v in items[:limit]]


def share(part: float, whole: float) -> float:
    return part / whole if whole else 0.0


def buckets(values, edges: list[tuple[float, str]], last: str) -> list[dict]:
    """Zählt Werte in Klassen; ``edges`` enthält (exklusive Obergrenze, Beschriftung)."""
    counts = Counter()
    for value in values:
        counts[next((label for limit, label in edges if value < limit), last)] += 1
    return [{"label": label, "value": counts[label]} for label in [*(e[1] for e in edges), last]]


def span(years) -> list[int]:
    years = list(years)
    return list(range(min(years), max(years) + 1)) if years else []


class Statistics:
    """Alle Auswertungen für eine Filtereinstellung."""

    SECTIONS = ("overview", "time", "faces", "people", "family", "special", "places", "camera", "organize")

    def __init__(self, library: Library, filters: Filters = Filters(), *, tree: Tree | None = None,
                 handles: dict[int, str] | None = None, kinship: Kinship | None = None,
                 home: str | None = None, today: date | None = None) -> None:
        self.library = library
        self.filters = filters
        self.photos = [p for p in library.photos if filters.accept(p, library)]
        self.tree = tree
        self.handles = handles or {}
        self.kinship = kinship or (Kinship(tree) if tree else None)
        self.home = home if tree and home in tree.persons else None
        self.today = today or date.today()

    def section(self, name: str) -> dict:
        if name not in self.SECTIONS:
            raise KeyError(name)
        return getattr(self, name)()

    # --- gemeinsame Vorarbeiten ---

    @cached_property
    def dated(self) -> list[Photo]:
        return [p for p in self.photos if p.date]

    @cached_property
    def by_person(self) -> dict[int, list[Photo]]:
        found: dict[int, list[Photo]] = defaultdict(list)
        for photo in self.photos:
            for tag in photo.persons:
                found[tag].append(photo)
        return found

    @cached_property
    def pairs(self) -> Counter:
        counts: Counter = Counter()
        for photo in self.photos:
            if len(photo.persons) > 1:
                counts.update(combinations(sorted(photo.persons), 2))
        return counts

    def name(self, tag: int) -> str:
        return self.library.persons[tag]

    def ref(self, photo: Photo) -> dict:
        return {"id": photo.id, "path": self.library.photo_path(photo),
                "date": photo.date.date().isoformat() if photo.date else None}

    # --- Überblick ---

    def overview(self) -> dict:
        photos, dated = self.photos, self.dated
        kinds = Counter(p.kind for p in photos)
        days = {p.date.date() for p in dated}
        first, last = (min(days), max(days)) if days else (None, None)
        years = Counter((p.date.year, p.kind) for p in dated)
        total = len(photos)
        complete = {
            "Aufnahmedatum": len(dated),
            "GPS-Position": sum(p.lat is not None for p in photos),
            "Stichwörter": sum(bool(p.tags) for p in photos),
            "Bewertung": sum(p.rating > 0 for p in photos),
            "Titel oder Beschreibung": sum(p.captioned for p in photos),
            "Benannte Person": sum(bool(p.persons) for p in photos),
        }
        return {
            "total": total, "photos": kinds["photo"], "videos": kinds["video"], "audio": kinds["audio"],
            "bytes": sum(p.size for p in photos), "video_seconds": sum(p.duration for p in photos),
            "albums": len({p.album for p in photos}), "persons": len(self.by_person),
            "faces": sum(f.kind != IGNORED for p in photos for f in p.faces),
            "first": first.isoformat() if first else None, "last": last.isoformat() if last else None,
            "active_days": len(days),
            "per_active_day": share(len(dated), len(days)),
            "years": [{"label": str(y), "photo": years[y, "photo"], "video": years[y, "video"] + years[y, "audio"]}
                      for y in span(y for y, _ in years)],
            "top_persons": [{"label": self.name(t), "value": len(ps), "person": t}
                            for t, ps in self._ranked()[:8]],
            "completeness": [{"label": k, "value": v, "share": share(v, total)} for k, v in complete.items()],
        }

    # --- Zeit ---

    def time(self) -> dict:
        dated = self.dated
        months = Counter((p.date.year, p.date.month) for p in dated)
        slots = Counter((p.date.weekday(), p.date.hour) for p in dated)
        days = Counter(p.date.date() for p in dated)
        years = span(y for y, _ in months)
        cumulative, total = [], 0
        for year in years:
            total += sum(months[year, m] for m in range(1, 13))
            cumulative.append({"label": str(year), "value": total})
        return {
            "undated": len(self.photos) - len(dated),
            "months": {"rows": [str(m) for m in range(1, 13)], "columns": [str(y) for y in years],
                       "values": [[months[y, m] for y in years] for m in range(1, 13)]},
            "season": [{"label": str(m), "value": sum(months[y, m] for y in years)} for m in range(1, 13)],
            "clock": {"rows": WEEKDAYS, "columns": [str(h) for h in range(24)],
                      "values": [[slots[d, h] for h in range(24)] for d in range(7)]},
            "cumulative": cumulative,
            "top_days": [{"label": d.isoformat(), "value": n, "persons": self._names_on(d)}
                         for d, n in sorted(days.items(), key=lambda kv: (-kv[1], kv[0]))[:15]],
            "streak": self._streak(sorted(days)), "gap": self._gap(sorted(days)),
            "median_day": median(days.values()) if days else 0,
        }

    def _names_on(self, day: date) -> list[str]:
        counts = Counter(t for p in self.dated if p.date.date() == day for t in p.persons)
        return [self.name(t) for t, _ in counts.most_common(4)]

    @staticmethod
    def _streak(days: list[date]) -> dict | None:
        best, start = None, None
        for i, day in enumerate(days):
            if i == 0 or day - days[i - 1] != timedelta(1):
                start = day
            length = (day - start).days + 1
            if best is None or length > best["days"]:
                best = {"days": length, "from": start.isoformat(), "to": day.isoformat()}
        return best

    @staticmethod
    def _gap(days: list[date]) -> dict | None:
        gaps = [((b - a).days - 1, a, b) for a, b in zip(days, days[1:]) if (b - a).days > 1]
        if not gaps:
            return None
        length, a, b = max(gaps, key=lambda g: g[0])
        return {"days": length, "from": a.isoformat(), "to": b.isoformat()}

    # --- Gesichter ---

    def _ranked(self) -> list[tuple[int, list[Photo]]]:
        return sorted(self.by_person.items(), key=lambda kv: (-len(kv[1]), self.name(kv[0])))

    def faces(self) -> dict:
        photos = self.photos
        kinds = Counter(f.kind for p in photos for f in p.faces)
        pictures = [p for p in photos if p.kind == "photo"]
        # Beides zählen: Gesichter ohne Namen und Personen, die ohne Region vergeben wurden.
        crowd = {p.id: self._crowd(p) for p in photos}
        ranked = self._ranked()
        per_year = Counter((p.date.year, f.kind) for p in self.dated for f in p.faces if f.kind != IGNORED)
        first_seen = Counter()
        for _tag, shots in ranked:
            dates = [p.date for p in shots if p.date]
            if dates:
                first_seen[min(dates).year] += 1
        suggested = Counter(f.person for p in photos for f in p.faces
                            if f.kind == UNCONFIRMED and f.person is not None)
        sizes = [s for p in photos for f in p.faces if f.kind != IGNORED and (s := self._face_share(p, f)) is not None]
        leaders = [t for t, _ in ranked[:15]]
        presence = Counter((t, p.date.year) for t in leaders for p in self.by_person[t] if p.date)
        years = span(y for _, y in presence)
        circle = [t for t, _ in ranked[:12]]
        return {
            "kinds": {k: kinds[k] for k in (CONFIRMED, UNCONFIRMED, UNKNOWN, IGNORED)},
            "pictures": len(pictures), "scanned": sum(p.scanned for p in pictures),
            "with_faces": sum(bool(crowd[p.id]) for p in photos), "total": len(photos),
            "persons": len(ranked),
            "tagged_only": sum(len(p.persons - {f.person for f in p.faces if f.kind == CONFIRMED}) for p in photos),
            "top": [{"label": self.name(t), "value": len(ps), "person": t} for t, ps in ranked[:25]],
            "crowd": buckets([n for n in crowd.values() if n], [(2, "1"), (3, "2"), (4, "3"), (5, "4"), (6, "5"),
                                                                (8, "6–7"), (11, "8–10"), (21, "11–20")], "über 20"),
            "per_year": [{"label": str(y), **{k: per_year[y, k] for k in (CONFIRMED, UNCONFIRMED, UNKNOWN)}}
                         for y in span(y for y, _ in per_year)],
            "first_seen": [{"label": str(y), "value": first_seen[y]} for y in span(first_seen)],
            "presence": {"rows": [self.name(t) for t in leaders], "persons": leaders,
                         "columns": [str(y) for y in years],
                         "values": [[presence[t, y] for y in years] for t in leaders]},
            "pairs": [{"label": f"{self.name(a)} & {self.name(b)}", "value": n}
                      for (a, b), n in sorted(self.pairs.items(),
                                              key=lambda kv: (-kv[1], self.name(kv[0][0]), self.name(kv[0][1])))[:15]],
            "matrix": {"rows": [self.name(t) for t in circle], "columns": [self.name(t) for t in circle],
                       "persons": circle,
                       "values": [[None if a == b else self.pairs[min(a, b), max(a, b)] for b in circle]
                                  for a in circle]},
            "sizes": buckets(sizes, [(.002, "unter 0,2 %"), (.01, "0,2–1 %"), (.03, "1–3 %"), (.1, "3–10 %"),
                                     (.25, "10–25 %")], "über 25 %"),
            "groups": [{**self.ref(p), "value": crowd[p.id], "persons": sorted(self.name(t) for t in p.persons)}
                       for p in sorted(photos, key=lambda p: (-crowd[p.id], p.id))[:10] if crowd[p.id] > 2],
            "suggested": [{"label": self.name(t), "value": n} for t, n in suggested.most_common(15)],
        }

    @staticmethod
    def _crowd(photo: Photo) -> int:
        """Anzahl Menschen im Bild, soweit bekannt."""
        regions = {f.person for f in photo.faces if f.kind == CONFIRMED}
        unnamed = sum(f.kind in (UNCONFIRMED, UNKNOWN) for f in photo.faces)
        return len(photo.persons | regions) + unnamed

    @staticmethod
    def _face_share(photo: Photo, face) -> float | None:
        if not face.rect or not photo.width or not photo.height:
            return None
        return min(face.rect[2] * face.rect[3] / (photo.width * photo.height), 1.0)

    # --- Personen ---

    def people(self) -> dict:
        rows = []
        for tag, shots in self._ranked():
            dates = sorted(p.date.date() for p in shots if p.date)
            sizes = [s for p in shots for f in p.faces
                     if f.kind == CONFIRMED and f.person == tag and (s := self._face_share(p, f)) is not None]
            rated = [p.rating for p in shots if p.rating > 0]
            alone = sum(self._crowd(p) == 1 for p in shots)
            row = {
                "person": tag, "name": self.name(tag), "photos": len(shots),
                "first": dates[0].isoformat() if dates else None, "last": dates[-1].isoformat() if dates else None,
                "days": len(set(dates)), "alone": share(alone, len(shots)),
                "face_share": median(sizes) if sizes else None,
                "rating": sum(rated) / len(rated) if rated else None,
                "relation": None, "gramps": None,
            }
            handle = self.handles.get(tag)
            if handle and self.tree:
                row["gramps"] = self.tree.persons[handle].name
                if self.home:
                    row["relation"] = self.kinship.relation(self.home, handle).label
            rows.append(row)
        return {"rows": rows}

    def person(self, tag: int) -> dict:
        shots = self.by_person.get(tag, [])
        dated = sorted((p for p in shots if p.date), key=lambda p: p.date)
        years = Counter(p.date.year for p in dated)
        companions = Counter(t for p in shots for t in p.persons if t != tag)
        ranking = [t for t, _ in self._ranked()]
        handle = self.handles.get(tag)
        days = Counter(p.date.date() for p in dated)
        gap = self._gap(sorted(days))
        result = {
            "person": tag, "name": self.name(tag), "photos": len(shots),
            "rank": ranking.index(tag) + 1 if tag in self.by_person else None, "of": len(ranking),
            "share": share(len(shots), len(self.photos)),
            "first": self.ref(dated[0]) if dated else None, "last": self.ref(dated[-1]) if dated else None,
            "days": len(days), "gap": gap,
            "alone": sum(self._crowd(p) == 1 for p in shots),
            "years": [{"label": str(y), "value": years[y]} for y in span(years)],
            "season": [{"label": str(m), "value": sum(p.date.month == m for p in dated)} for m in range(1, 13)],
            "companions": [{"label": self.name(t), "value": n, "person": t, "note": self._between(tag, t)}
                           for t, n in sorted(companions.items(), key=lambda kv: (-kv[1], self.name(kv[0])))[:15]],
            "countries": top(self._countries(shots), 10),
            "albums": top(Counter(self._album(p) for p in shots), 10),
            "top_days": [{"label": d.isoformat(), "value": n}
                         for d, n in sorted(days.items(), key=lambda kv: (-kv[1], kv[0]))[:5]],
            "gramps": self._gramps_card(tag, handle, dated) if handle and self.tree else None,
        }
        return result

    def _between(self, a: int, b: int) -> str | None:
        """Was Person ``b`` für Person ``a`` ist."""
        if self.kinship and a in self.handles and b in self.handles:
            return self.kinship.relation(self.handles[a], self.handles[b]).label
        return None

    def _gramps_card(self, tag: int, handle: str, dated: list[Photo]) -> dict:
        tree, person = self.tree, self.tree.persons[handle]
        ages = Counter(a for p in dated if alive(tree, handle, p.date.date())
                       and (a := age(person, p.date.date())) is not None and a >= 0)
        born = person.birth.year if person.birth else None
        end = person.death.year if person.death else (None if person.dead else self.today.year)
        covered = None
        if born and end and end >= born:
            covered = {"years": len({p.date.year for p in dated if born <= p.date.year <= end}), "of": end - born + 1}
        tags_of = self._tags_of

        def relatives(handles: list[str]) -> list[dict]:
            rows = []
            for other in handles:
                tags = tags_of.get(other, [])
                together = sum(1 for p in self.by_person.get(tag, []) if p.persons & set(tags))
                rows.append({"name": tree.persons[other].name, "person": tags[0] if tags else None,
                             "photos": len(self._photos_of(other)), "together": together,
                             "life": life(tree.persons[other])})
            return rows

        return {
            "name": person.name, "id": person.id, "life": life(person),
            "relation": self.kinship.relation(self.home, handle).label if self.home else None,
            "ages": [{"label": str(a), "value": ages[a]} for a in span([0, *ages])] if ages else [],
            "covered": covered, "events": self._events(handle),
            "parents": relatives(tree.parents(handle)), "partners": relatives(tree.partners(handle)),
            "siblings": relatives(tree.siblings(handle)), "children": relatives(tree.children(handle)),
        }

    # --- Familie (Gramps) ---

    @cached_property
    def _tags_of(self) -> dict[str, list[int]]:
        """Eine Gramps-Person kann mehrere digiKam-Personen haben."""
        found: dict[str, list[int]] = defaultdict(list)
        for tag, handle in self.handles.items():
            found[handle].append(tag)
        return found

    def _photos_of(self, handle: str) -> list[Photo]:
        shots = {p.id: p for t in self._tags_of.get(handle, ()) for p in self.by_person.get(t, ())}
        return list(shots.values())

    def family(self) -> dict:
        if not self.tree:
            return {"connected": False}
        tree, kin = self.tree, self.kinship
        shots = {h: s for h in self._tags_of if (s := self._photos_of(h))}
        members = {p.id: sorted({self.handles[t] for t in p.persons if t in self.handles}) for p in self.photos}
        members = {i: m for i, m in members.items() if m}
        by_id = {p.id: p for p in self.photos}

        ages: Counter = Counter()
        extremes = []
        conflicts = []
        for handle, pictures in shots.items():
            person = tree.persons[handle]
            seen = []
            for photo in pictures:
                if not photo.date:
                    continue
                day = photo.date.date()
                if not alive(tree, handle, day):
                    conflicts.append({**self.ref(photo), "name": person.name, "life": life(person)})
                    continue
                years = age(person, day)
                if years is not None and years >= 0:
                    seen.append(years)
                    ages[min(years // 10, 10)] += 1
            if seen:
                extremes.append({"name": person.name, "person": self._tags_of[handle][0],
                                 "youngest": min(seen), "oldest": max(seen), "photos": len(pictures)})

        pair_photos: Counter = Counter()
        kin_photos: dict[str, set[int]] = defaultdict(set)
        chains = []
        for image, handles in members.items():
            for a, b in combinations(handles, 2):
                pair_photos[a, b] += 1
                kin_photos[kin.relation(a, b).category].add(image)
            if len(handles) > 1 and (depth := kin.generations(handles)) > 1:
                chains.append((depth, len(handles), image))
        chains.sort(key=lambda c: (-c[0], -c[1], c[2]))

        couples = []
        for family in tree.families.values():
            if len(family.parents) == 2 and all(p in shots for p in family.parents):
                a, b = family.parents
                both = [by_id[i] for i, m in members.items() if a in m and b in m]
                dates = sorted(p.date.date() for p in both if p.date)
                couples.append({"label": f"{tree.persons[a].name} & {tree.persons[b].name}", "value": len(both),
                                "wedding": family.wedding.label if family.wedding else None,
                                "first": dates[0].isoformat() if dates else None})
        couples.sort(key=lambda c: (-c["value"], c["label"]))

        decades: dict[int, list[int]] = defaultdict(lambda: [0, 0])
        for handle, person in tree.persons.items():
            if person.birth and person.birth.year:
                decades[person.birth.year // 10 * 10][handle not in shots] += 1
        decade_rows = [{"label": f"{d}er", "with": decades[d][0], "without": decades[d][1]}
                       for d in (range(min(decades), max(decades) + 1, 10) if decades else ())]

        surnames = Counter()
        for handle, pictures in shots.items():
            surnames[tree.persons[handle].surname or "(ohne)"] += len(pictures)

        result = {
            "connected": True, "tree": {"persons": len(tree.persons), "families": len(tree.families)},
            "linked": len(self.handles), "digikam_persons": len(self.library.persons),
            "with_photos": len(shots), "family_photos": len(members), "total": len(self.photos),
            "home": {"handle": self.home, "name": tree.persons[self.home].name} if self.home else None,
            "ages": [{"label": f"{d * 10}–{d * 10 + 9}" if d < 10 else "100+", "value": ages[d]}
                     for d in span([0, *ages])] if ages else [],
            "extremes": sorted(extremes, key=lambda e: (-e["photos"], e["name"])),
            "together": [{"label": CATEGORY_LABELS[c], "value": len(kin_photos[c])}
                         for c in CATEGORY_LABELS if kin_photos[c]],
            "couples": couples[:20],
            "chains": [{**self.ref(by_id[i]), "value": depth,
                        "persons": [tree.persons[h].name for h in sorted(
                            members[i], key=lambda h: len(kin.ancestors(h)))]}
                       for depth, _n, i in chains[:10]],
            "max_generations": chains[0][0] if chains else (1 if members else 0),
            "decades": decade_rows, "surnames": top(surnames, 12),
            "conflicts": sorted(conflicts, key=lambda c: (c["name"], c["date"]))[:200],
            "conflict_count": len(conflicts), "special_photos": len(self.special_photos),
            "birthdays": self._upcoming(shots), "relations": [], "generations": [], "missing": [],
        }
        if self.home:
            result.update(self._from_home(shots, members))
        return result

    def _from_home(self, shots: dict[str, list[Photo]], members: dict[int, list[str]]) -> dict:
        tree, kin = self.tree, self.kinship
        rows, generations = [], defaultdict(set)
        for handle, pictures in shots.items():
            relation = kin.relation(self.home, handle)
            if relation.category != SELF:
                rows.append({"label": tree.persons[handle].name, "value": len(pictures), "note": relation.label,
                             "person": self._tags_of[handle][0],
                             "with_home": sum(self.home in members[p.id] for p in pictures)})
            if relation.generation is not None:
                generations[relation.generation].update(p.id for p in pictures)
        missing = []
        for handle, person in tree.persons.items():
            if handle in shots:
                continue
            relation = kin.relation(self.home, handle)
            if relation.distance <= 4:
                missing.append({"name": person.name, "relation": relation.label, "life": life(person),
                                "distance": relation.distance, "linked": handle in self._tags_of})
        missing.sort(key=lambda m: (m["distance"], m["name"]))
        return {
            "relations": sorted(rows, key=lambda r: (-r["value"], r["label"]))[:25],
            "generations": [{"label": generation_label(g), "value": len(generations[g])}
                            for g in sorted(generations, reverse=True)],
            "missing": missing[:60],
        }

    def _upcoming(self, shots: dict[str, list[Photo]]) -> list[dict]:
        """Geburtstage lebender Personen mit Fotos in den nächsten 60 Tagen."""
        rows = []
        for handle, pictures in shots.items():
            person = self.tree.persons[handle]
            born = person.birth.exact if person.birth else None
            if not born or person.dead or not alive(self.tree, handle, self.today):
                continue
            for year in (self.today.year, self.today.year + 1):
                day = in_year(born, year)
                if 0 <= (day - self.today).days <= 60:
                    rows.append({"date": day.isoformat(), "name": person.name, "age": year - born.year,
                                 "photos": len(pictures), "person": self._tags_of[handle][0]})
        return sorted(rows, key=lambda r: (r["date"], r["name"]))

    # --- Besondere Tage ---

    @cached_property
    def calendar(self) -> Calendar:
        return Calendar(self.tree)

    @cached_property
    def special_photos(self) -> list[tuple[Photo, list[Occasion]]]:
        """Fotos vom Ehrentag einer Person, auf denen sie selbst zu sehen ist."""
        if not self.tree:
            return []
        found = []
        for photo in self.dated:
            # Der 1. Januar, 0 Uhr, steht bei Scans meist für „nur das Jahr ist bekannt“.
            if (photo.date.month, photo.date.day, photo.date.time()) == (1, 1, time()):
                continue
            present = {self.handles[t] for t in photo.persons if t in self.handles}
            if present and (occasions := self.calendar.on(photo.date.date(), present)):
                found.append((photo, occasions))
        return found

    def _events(self, handle: str | None = None) -> list[dict]:
        """Die Fotos je Tag und Anlass gebündelt, neueste zuerst."""
        groups: dict[tuple[date, Occasion], list[Photo]] = defaultdict(list)
        for photo, occasions in self.special_photos:
            for occasion in occasions:
                if handle is None or handle in occasion.handles:
                    groups[photo.date.date(), occasion].append(photo)
        rows = []
        for (day, occasion), shots in groups.items():
            shots.sort(key=lambda p: (-p.rating, p.date, p.id))  # die besten als Vorschau
            rows.append({
                "date": day.isoformat(), "kind": occasion.kind, "title": occasion.title,
                "persons": [{"name": self.tree.persons[h].name, "person": self._tags_of.get(h, [None])[0]}
                            for h in occasion.handles],
                "photos": [{"id": p.id, "path": self.library.photo_path(p), "kind": p.kind} for p in shots]})
        rows.sort(key=lambda r: (r["title"], [p["name"] for p in r["persons"]]))
        rows.sort(key=lambda r: r["date"], reverse=True)
        return rows

    def special(self) -> dict:
        if not self.tree or not self.handles:
            return {"connected": bool(self.tree), "linked": 0}
        found = self.special_photos
        kinds: Counter = Counter()
        years: Counter = Counter()
        celebrated: dict[str, dict[date, int]] = defaultdict(Counter)
        for photo, occasions in found:
            years[photo.date.year] += 1
            kinds.update({o.kind for o in occasions})
            for occasion in occasions:
                if occasion.kind == BIRTHDAY:
                    celebrated[occasion.handles[0]][photo.date.date()] += 1
        rows = []
        last = self.today
        if self.filters.year_to is not None and self.filters.year_to < last.year:
            last = date(self.filters.year_to, 12, 31)
        for handle in self._tags_of:
            days, possible = celebrated.get(handle, {}), self.calendar.birthdays(handle, self.filters.year_from, last)
            if days or (possible and self._photos_of(handle)):
                rows.append({"name": self.tree.persons[handle].name, "person": self._tags_of[handle][0],
                             "with": len(days), "of": len(possible) if possible is not None else None,
                             "share": share(len(days), len(possible)) if possible else None,
                             "photos": sum(days.values()), "last": max(days).isoformat() if days else None})
        rows.sort(key=lambda r: (-r["with"], -r["photos"], r["name"]))
        events = self._events()
        return {
            "connected": True, "linked": len(self.handles), "total": len(found), "of": len(self.photos),
            "days": len({e["date"] for e in events}), "kinds": top(kinds),
            "years": [{"label": str(y), "value": years[y]} for y in span(years)],
            "birthdays": rows, "events": events,
            "exact": sum(h in self.calendar.births for h in self._tags_of), "relatives": len(self._tags_of),
        }

    # --- Orte ---

    @staticmethod
    def _countries(photos: list[Photo]) -> Counter:
        return Counter(geo.country(p.lat, p.lon) or NOWHERE for p in photos if p.lat is not None)

    def places(self) -> dict:
        located = [p for p in self.photos if p.lat is not None]
        cells: Counter = Counter((round(p.lat, 1), round(p.lon, 1)) for p in located)
        countries = self._countries(located)
        firsts: dict[str, date] = {}
        per_year: dict[int, set[str]] = defaultdict(set)
        for photo in located:
            if photo.date:
                name = geo.country(photo.lat, photo.lon)
                if name:
                    day = photo.date.date()
                    firsts[name] = min(firsts.get(name, day), day)
                    per_year[day.year].add(name)
        extremes = {}
        if located:
            for label, photo in [("Nördlichstes", max(located, key=lambda p: p.lat)),
                                 ("Südlichstes", min(located, key=lambda p: p.lat)),
                                 ("Östlichstes", max(located, key=lambda p: p.lon)),
                                 ("Westlichstes", min(located, key=lambda p: p.lon))]:
                extremes[label] = {**self.ref(photo), "lat": photo.lat, "lon": photo.lon,
                                   "country": geo.country(photo.lat, photo.lon)}
        return {
            "located": len(located), "total": len(self.photos), "places": len(cells),
            "cells": [{"lat": lat, "lon": lon, "value": n} for (lat, lon), n in cells.most_common(3000)],
            "countries": [{**row, "first": firsts[row["label"]].isoformat() if row["label"] in firsts else None}
                          for row in top(countries)],
            "country_count": len(countries) - (NOWHERE in countries),
            "per_year": [{"label": str(y), "value": len(per_year[y])} for y in span(per_year)],
            "extremes": extremes,
        }

    # --- Technik ---

    def camera(self) -> dict:
        photos = self.photos
        models = Counter(camera_name(p) for p in photos if p.model)
        leaders = [m for m, _ in sorted(models.items(), key=lambda kv: (-kv[1], kv[0]))[:12]]
        usage = Counter((camera_name(p), p.date.year) for p in self.dated if p.model)
        years = span(y for (m, y) in usage if m in leaders)
        formats, volume = Counter(), Counter()
        for photo in photos:
            formats[photo.format or "Unbekannt"] += 1
            volume[photo.format or "Unbekannt"] += photo.size
        megapixels = [p.width * p.height / 1e6 for p in photos if p.kind == "photo" and p.width and p.height]
        shapes = Counter("Quer" if p.width > p.height else "Hoch" if p.width < p.height else "Quadratisch"
                         for p in photos if p.width and p.height)
        return {
            "models": top(models, 20), "model_count": len(models), "without": sum(not p.model for p in photos),
            "lenses": top(Counter(p.lens for p in photos if p.lens), 15),
            "usage": {"rows": leaders, "columns": [str(y) for y in years],
                      "values": [[usage[m, y] for y in years] for m in leaders]},
            "focal": buckets([p.focal35 for p in photos if p.focal35],
                             [(20, "unter 20"), (28, "20–27"), (35, "28–34"), (50, "35–49"), (70, "50–69"),
                              (105, "70–104"), (200, "105–199"), (400, "200–399")], "ab 400"),
            "aperture": buckets([p.aperture for p in photos if p.aperture],
                                [(1.8, "unter 1,8"), (2.8, "1,8–2,7"), (4, "2,8–3,9"), (5.6, "4–5,5"), (8, "5,6–7,9"),
                                 (11, "8–10")], "ab 11"),
            "iso": buckets([p.iso for p in photos if p.iso],
                           [(101, "bis 100"), (201, "101–200"), (401, "201–400"), (801, "401–800"),
                            (1601, "801–1600"), (3201, "1601–3200"), (6401, "3201–6400")], "über 6400"),
            "exposure": buckets([p.exposure for p in photos if p.exposure],
                                [(1 / 999, "bis 1/1000"), (1 / 249, "1/1000–1/250"), (1 / 59, "1/250–1/60"),
                                 (1 / 14, "1/60–1/15"), (1, "1/15–1 s")], "ab 1 s"),
            "formats": [{**row, "bytes": volume[row["label"]]} for row in top(formats)],
            "megapixels": buckets(megapixels, [(2, "unter 2"), (6, "2–5"), (12, "6–11"), (16, "12–15"), (24, "16–23"),
                                               (36, "24–35")], "ab 36"),
            "megapixels_median": median(megapixels) if megapixels else None,
            "shapes": top(shapes),
        }

    # --- Ordnung ---

    def organize(self) -> dict:
        photos = self.photos
        tags = Counter(t for p in photos for t in p.tags)
        ratings = Counter(max(p.rating, 0) for p in photos)
        used = {t for p in self.library.photos for t in p.tags}
        parents = {pid for _, pid in self.library.tags.values()}
        albums = Counter(self._album(p) for p in photos)
        volume = Counter()
        for photo in photos:
            volume[self._album(photo)] += photo.size
        return {
            "tags": top(Counter({self.library.tag_path(t): n for t, n in tags.items()}), 25),
            "tag_count": len(tags),
            "unused_tags": sum(1 for t in self.library.tags if t not in used and t not in parents
                               and t not in self.library.persons and t not in self._person_parents),
            "tags_per_photo": share(sum(tags.values()), len(photos)),
            "albums": top(albums, 20), "album_count": len(albums),
            "volume": [{"label": k, "value": v} for k, v in volume.most_common(15)],
            "ratings": [{"label": f"{r} ★" if r else "ohne", "value": ratings[r]} for r in range(6)],
            "colors": [{"label": c, "value": n} for c, n in
                       Counter(p.color for p in photos if p.color not in ("", "None")).most_common()],
            "picks": [{"label": c, "value": n} for c, n in
                      Counter(p.pick for p in photos if p.pick not in ("", "None")).most_common()],
            "grouped": sum(p.grouped for p in photos),
        }

    @cached_property
    def _person_parents(self) -> set[int]:
        return {self.library.tags[t][1] for t in self.library.persons if t in self.library.tags}

    def _album(self, photo: Photo) -> str:
        album = self.library.albums.get(photo.album)
        if album is None:
            return "?"
        if album.path == "/":
            return self.library.roots.get(album.root, "/")
        prefix = f"{self.library.roots.get(album.root, '')}: " if len(self.library.roots) > 1 else ""
        return prefix + album.path.lstrip("/")


# --- Hilfen ----------------------------------------------------------------


def camera_name(photo: Photo) -> str:
    """„Canon“ + „Canon EOS R6“ -> „Canon EOS R6“."""
    brand = photo.make.split()[0] if photo.make else ""
    if not brand or photo.model.casefold().startswith(brand.casefold()):
        return photo.model
    return f"{brand.capitalize() if brand.isupper() and len(brand) > 3 else brand} {photo.model}"


def age(person: Person, day: date) -> int | None:
    """Alter in vollen Jahren, bei ungenauem Geburtsdatum geschätzt."""
    birth = person.birth
    if birth is None or birth.low is None or birth.high is None:
        return None
    born = birth.low + (birth.high - birth.low) / 2
    return day.year - born.year - ((day.month, day.day) < (born.month, born.day))


def life(person: Person) -> str:
    birth = f"* {person.birth.label}" if person.birth else ""
    death = f"† {person.death.label}" if person.death else "†" if person.dead else ""
    return " ".join(p for p in (birth, death) if p)


def generation_label(generation: int) -> str:
    names = {0: "Eigene Generation", 1: "Elterngeneration", 2: "Großelterngeneration",
             -1: "Kindergeneration", -2: "Enkelgeneration"}
    if generation in names:
        return names[generation]
    steps = abs(generation) - 2
    prefix = "Ur" + "ur" * (steps - 1)
    return prefix + ("großelterngeneration" if generation > 0 else "enkelgeneration")
