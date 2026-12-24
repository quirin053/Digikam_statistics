"""Findet zu einem Foto der Datenbank die Bilddatei auf der Platte.

digiKam merkt sich Sammlungen nicht als Pfad, sondern über eine Kennung des Datenträgers
(core/libs/database/collection/collectionmanager_p.cpp):

* ``volumeid:?path=/bilder`` – fester Ordner
* ``volumeid:?uuid=…`` oder ``?label=…`` – Datenträger, dazu ``specificPath`` ab dessen Wurzel
* ``volumeid:?mountpath=/mnt/x`` – Einhängepunkt, dazu ``specificPath``
* ``networkshareid:?mountpath=/a&mountpath=/b`` – Netzlaufwerk, je nach Rechner anders eingehängt
"""

from __future__ import annotations

import os
import re
import string
import sys
from pathlib import Path
from urllib.parse import unquote

from .digikam import Library, Photo


def _query(identifier: str) -> dict[str, list[str]]:
    values: dict[str, list[str]] = {}
    for item in identifier.partition("?")[2].split("&"):
        key, _, value = item.partition("=")
        # nicht parse_qs: „+“ steht hier für sich selbst
        values.setdefault(key, []).append(unquote(value))
    return values


def _mounts() -> list[tuple[str, str]]:
    """(Gerät, Einhängepunkt) aller eingehängten Datenträger."""
    if sys.platform == "win32":
        return [("", f"{letter}:/") for letter in string.ascii_uppercase if os.path.isdir(f"{letter}:/")]
    if sys.platform == "darwin":
        return [("", "/"), *(("", str(p)) for p in Path("/Volumes").glob("*"))]
    try:
        lines = Path("/proc/self/mounts").read_text("utf-8", "surrogateescape").splitlines()
    except OSError:
        return [("", "/")]
    found = []
    for line in lines:
        device, _, rest = line.partition(" ")
        if device.startswith("/"):
            point = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), rest.split(" ")[0])
            found.append((device, point))
    return found or [("", "/")]


def _device(uuid: str) -> str | None:
    try:
        for link in Path("/dev/disk/by-uuid").iterdir():
            if link.name.casefold() == uuid.casefold():
                return str(link.resolve())
    except OSError:
        pass
    return None


def folders(identifier: str, specific: str) -> list[tuple[Path, bool]]:
    """Mögliche Orte einer Sammlung; True, wenn der Ort feststeht und nicht nur geraten ist."""
    query = _query(identifier)
    if query.get("path"):
        return [(Path(query["path"][0]), True)]
    below = specific.strip("/")
    if query.get("mountpath"):
        return [(Path(p) / below, True) for p in query["mountpath"]]
    mounts = _mounts()
    device = _device(query["uuid"][0]) if query.get("uuid") else None
    sure = [(Path(point) / below, True) for name, point in mounts
            if device and os.path.realpath(name) == device]
    return sure or [(Path(point) / below, False) for _, point in mounts]


def locate(library: Library, photo: Photo) -> Path | None:
    album = library.albums.get(photo.album)
    root = library.locations.get(album.root) if album else None
    if root is None:
        return None
    relative = Path(album.path.strip("/")) / photo.name
    if relative.is_absolute() or ".." in relative.parts:
        return None
    for folder, sure in folders(*root):
        file = folder / relative
        try:
            # Bei geratenem Datenträger muss die Dateigröße stimmen.
            if file.is_file() and (sure or file.stat().st_size == photo.size):
                return file
        except OSError:
            continue
    return None


def image_type(file: Path) -> str | None:
    """MIME-Typ nach dem Dateiinhalt, sofern Browser das Format darstellen können."""
    with file.open("rb") as stream:
        start = stream.read(16)
    if start.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if start.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if start.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if start[:4] == b"RIFF" and start[8:12] == b"WEBP":
        return "image/webp"
    if start[4:8] == b"ftyp":
        if start[8:12] == b"avif":
            return "image/avif"
        if start[8:12] in (b"heic", b"heix", b"mif1"):  # nur Safari
            return "image/heic"
    # Viele RAW-Formate beginnen wie TIFF, deshalb zählt hier auch die Endung. Auch nur Safari.
    if start[:4] in (b"II*\0", b"MM\0*") and file.suffix.lower() in (".tif", ".tiff"):
        return "image/tiff"
    return None
