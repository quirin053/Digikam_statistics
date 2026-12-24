"""Zustand der laufenden Anwendung: geladene Daten, Einstellungen, Verknüpfungen."""

from __future__ import annotations

import threading
from datetime import date
from pathlib import Path

from . import digikam, gramps
from .kinship import Kinship
from .links import JsonFile, Links, Matcher, config_dir, is_certain, tokens
from .stats import Filters, Statistics, life


class UserError(Exception):
    """Fehlerhafte Eingabe; die Meldung wird angezeigt."""


def _stamp(path: Path | None) -> tuple:
    """Änderungsstand einer Datei, bei SQLite samt WAL."""
    result = []
    for file in (path, Path(f"{path}-wal")) if path else ():
        try:
            info = file.stat()
            result.append((info.st_mtime_ns, info.st_size))
        except OSError:
            result.append(None)
    return tuple(result)


class App:
    def __init__(self, database: str | None = None, gramps_file: str | None = None,
                 gramps_tree: str | None = None, folder: Path | None = None) -> None:
        self.folder = folder or config_dir()
        self.lock = threading.RLock()
        self.settings = JsonFile(self.folder / "settings.json")
        self.store = JsonFile(self.folder / "links.json")
        self.library: digikam.Library | None = None
        self.links: Links | None = None
        self.tree: gramps.Tree | None = None
        self.kinship: Kinship | None = None
        self.matcher: Matcher | None = None
        self.errors: dict[str, str] = {}
        self._stamps: dict[str, tuple] = {}
        self._cache: dict = {}
        self._suggestions: dict[int, list] = {}
        if gramps_tree:
            try:
                self.export_gramps(gramps_tree)
            except gramps.GrampsError as error:
                self.errors["gramps"] = str(error)
        for key, value, load in (("digikam", database, self.load_digikam), ("gramps", gramps_file, self.load_gramps)):
            if value:
                self.settings.data[key] = str(Path(value).expanduser().resolve())
            if key not in self.errors:
                load()
            if value and key not in self.errors:  # nur funktionierende Pfade merken
                self.settings.save()

    # --- Laden ---

    def load_digikam(self) -> None:
        with self.lock:
            self.errors.pop("digikam", None)
            try:
                setting = self.settings.data.get("digikam")
                path = Path(setting) if setting else digikam.find_database()
                if path is None:
                    raise digikam.LibraryError("Keine digiKam-Datenbank gefunden. Bitte den Ordner oder die Datei "
                                               "digikam4.db angeben.")
                if path.is_dir():
                    path = path / digikam.DB_NAME
                self._stamps["digikam"] = _stamp(path)
                self.library = digikam.load(path)
                self.links = Links(self.store, self.library)
            except digikam.LibraryError as error:
                self.errors["digikam"] = str(error)
                self.library = self.links = None
            self._reset()

    def load_gramps(self) -> None:
        with self.lock:
            self.errors.pop("gramps", None)
            self.tree = self.kinship = self.matcher = None
            setting = self.settings.data.get("gramps")
            if setting:
                try:
                    self._stamps["gramps"] = _stamp(Path(setting))
                    self.tree = gramps.load(setting)
                    self.kinship = Kinship(self.tree)
                    self.matcher = Matcher(self.tree)
                except gramps.GrampsError as error:
                    self.errors["gramps"] = str(error)
            self._reset()

    def refresh(self) -> None:
        """Lädt nur, was sich auf der Platte geändert hat."""
        with self.lock:
            if self.library is None or _stamp(self.library.path) != self._stamps.get("digikam"):
                self.load_digikam()
            setting = self.settings.data.get("gramps")
            if setting and _stamp(Path(setting)) != self._stamps.get("gramps"):
                self.load_gramps()

    def _reset(self) -> None:
        self._cache.clear()
        self._suggestions.clear()

    # --- Einstellungen ---

    def set_paths(self, database: str | None, gramps_file: str | None) -> None:
        with self.lock:
            for key, value, load in (("digikam", database, self.load_digikam), ("gramps", gramps_file, self.load_gramps)):
                if value is None:
                    continue
                before = self.settings.data.get(key)
                self.settings.data[key] = str(Path(value.strip()).expanduser()) if value.strip() else None
                load()
                if key in self.errors and value.strip():  # vorigen Stand behalten
                    message = self.errors[key]
                    self.settings.data[key] = before
                    load()
                    raise UserError(message)
                if key == "gramps":
                    self.settings.data.pop("gramps_tree", None)
                self.settings.save()

    def export_gramps(self, name: str) -> None:
        with self.lock:
            path = gramps.export_tree(name, self.folder / "stammbaum.gramps")
            self.settings.data.update(gramps=str(path), gramps_tree=name)
            self.settings.save()
            self.load_gramps()

    def set_home(self, handle: str | None) -> None:
        with self.lock:
            self._need_tree()
            if handle and handle not in self.tree.persons:
                raise UserError("Diese Person gibt es im Stammbaum nicht.")
            self.settings.data["home"] = handle
            self.settings.save()
            self._cache.clear()

    @property
    def home(self) -> str | None:
        if not self.tree:
            return None
        chosen = self.settings.data.get("home")
        return chosen if chosen in self.tree.persons else self.tree.home

    # --- Auswertungen ---

    def statistics(self, filters: Filters) -> Statistics:
        with self.lock:
            library = self._need_library()
            key = (filters, date.today())
            found = self._cache.get(key)
            if found is None:
                if len(self._cache) >= 8:
                    self._cache.pop(next(iter(self._cache)))
                found = self._cache[key] = Statistics(
                    library, filters, tree=self.tree, handles=self.links.handles(self.tree),
                    kinship=self.kinship, home=self.home)
            return found

    def state(self) -> dict:
        with self.lock:
            result = {
                "errors": self.errors, "digikam": None, "gramps": None,
                "gramps_tree": self.settings.data.get("gramps_tree"),
                "trees": gramps.list_trees() if gramps.gramps_command() else [],
                "settings": {k: self.settings.data.get(k) for k in ("digikam", "gramps")},
            }
            if self.library:
                years = [p.date.year for p in self.library.photos if p.date]
                result["digikam"] = {
                    "path": str(self.library.path), "schema": self.library.schema,
                    "years": [min(years), max(years)] if years else None,
                    "roots": [{"id": i, "label": label} for i, label in self.library.roots.items()],
                    "persons": sorted(({"id": t, "name": n} for t, n in self.library.persons.items()),
                                      key=lambda p: p["name"].casefold()),
                    "grouped": any(p.grouped for p in self.library.photos),
                }
            if self.tree:
                home = self.home
                result["gramps"] = {
                    "path": str(self.tree.path), "persons": len(self.tree.persons),
                    "families": len(self.tree.families),
                    "home": {"handle": home, "name": self.tree.persons[home].name} if home else None,
                }
            return result

    # --- Verknüpfungen ---

    def link_table(self) -> dict:
        with self.lock:
            library = self._need_library()
            if not self.tree:
                return {"connected": False, "rows": []}
            handles = self.links.handles(self.tree)
            taken = set(handles.values())
            shots = Statistics(library).by_person
            rows = []
            for tag, name in library.persons.items():
                status = self.links.status(tag, self.tree)
                row = {"person": tag, "name": name, "photos": len(shots.get(tag, ())), "status": status,
                       "linked": None, "suggestions": [], "certain": False}
                if status == "linked":
                    row["linked"] = self._describe(handles[tag])
                elif status != "none":
                    if tag not in self._suggestions:
                        dates = [p.date.date() for p in shots.get(tag, ()) if p.date]
                        self._suggestions[tag] = self.matcher.suggest(name, dates)
                    found = self._suggestions[tag]
                    row["suggestions"] = [{**self._describe(s.handle), "score": s.score, "similarity": s.similarity, "reason": s.reason,
                                           "taken": s.handle in taken} for s in found]
                    row["certain"] = is_certain(found) and found[0].handle not in taken
                rows.append(row)
            # Zwei digiKam-Personen mit demselben Vorschlag: bitte einzeln entscheiden.
            claims: dict[str, list[dict]] = {}
            for row in rows:
                if row["certain"]:
                    claims.setdefault(row["suggestions"][0]["handle"], []).append(row)
            for group in claims.values():
                if len(group) > 1:
                    for row in group:
                        row["certain"] = False
            rows.sort(key=lambda r: (-r["photos"], r["name"].casefold()))
            return {"connected": True, "rows": rows}

    def _describe(self, handle: str) -> dict:
        person = self.tree.persons[handle]
        parents = " & ".join(self.tree.persons[p].name for p in self.tree.parents(handle))
        partners = ", ".join(self.tree.persons[p].name for p in self.tree.partners(handle))
        return {"handle": handle, "id": person.id, "name": person.name, "life": life(person),
                "parents": parents, "partners": partners}

    def link(self, tag: int, handle: str | None, status: str) -> None:
        with self.lock:
            library = self._need_library()
            self._need_tree()
            if tag not in library.persons:
                raise UserError("Diese Person gibt es in digiKam nicht.")
            if status == "open":
                self.links.clear(tag)
            elif status == "none":
                self.links.set(tag, None, self.tree)
            elif status == "linked" and handle in self.tree.persons:
                self.links.set(tag, handle, self.tree)
            else:
                raise UserError("Diese Person gibt es im Stammbaum nicht.")
            self.links.save()
            self._cache.clear()

    def link_certain(self) -> int:
        with self.lock:
            self._need_tree()
            rows = [r for r in self.link_table()["rows"] if r["certain"]]
            for row in rows:
                self.links.set(row["person"], row["suggestions"][0]["handle"], self.tree)
            if rows:
                self.links.save()
                self._cache.clear()
            return len(rows)

    def search(self, query: str) -> list[dict]:
        with self.lock:
            self._need_tree()
            words = tokens(query)
            if not words:
                return []
            found = []
            for handle, person in self.tree.persons.items():
                names = self.matcher.names[handle]
                pool = [*names["given"], *names["surname"], person.id.casefold()]
                if all(any(t.startswith(w) for t in pool) for w in words):
                    found.append(handle)
            found.sort(key=lambda h: self.tree.persons[h].name)
            return [self._describe(h) for h in found[:30]]

    def _need_library(self) -> digikam.Library:
        if self.library is None:
            raise UserError(self.errors.get("digikam", "Keine digiKam-Datenbank geladen."))
        return self.library

    def _need_tree(self) -> None:
        if self.tree is None:
            raise UserError(self.errors.get("gramps", "Es ist kein Gramps-Stammbaum verbunden."))
