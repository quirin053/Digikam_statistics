"""Ordnet GPS-Koordinaten ohne Internetzugriff einem Land zu.

Grundlage: Natural Earth, Admin 0 – Countries, 1:50 Mio. (gemeinfrei), vereinfacht.
"""

from __future__ import annotations

import gzip
import json
from functools import lru_cache
from pathlib import Path

COUNTRIES_FILE = Path(__file__).parent / "data" / "countries.json.gz"
COAST_TOLERANCE = 0.6  # Grad: Strände, Fähren und kleine Inseln (Helgoland) fehlen in den Umrissen


@lru_cache(maxsize=1)
def _countries() -> list[tuple[str, list]]:
    raw = json.loads(gzip.decompress(COUNTRIES_FILE.read_bytes()))
    result = []
    for _code, name, polygons in raw:
        boxed = []
        for rings in polygons:
            xs, ys = [p[0] for p in rings[0]], [p[1] for p in rings[0]]
            boxed.append(((min(xs), min(ys), max(xs), max(ys)), rings))
        result.append((name, boxed))
    return result


def _inside(x: float, y: float, ring: list) -> bool:
    inside = False
    x1, y1 = ring[-1]
    for x2, y2 in ring:
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
        x1, y1 = x2, y2
    return inside


def _distance2(x: float, y: float, ring: list) -> float:
    best = float("inf")
    x1, y1 = ring[-1]
    for x2, y2 in ring:
        dx, dy = x2 - x1, y2 - y1
        length = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length)) if length else 0.0
        best = min(best, (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2)
        x1, y1 = x2, y2
    return best


@lru_cache(maxsize=200_000)
def _lookup(lat: float, lon: float) -> str | None:
    for name, polygons in _countries():
        for (left, bottom, right, top), rings in polygons:
            if left <= lon <= right and bottom <= lat <= top and _inside(lon, lat, rings[0]) \
                    and not any(_inside(lon, lat, hole) for hole in rings[1:]):
                return name
    pad = COAST_TOLERANCE
    distance, name = min(((_distance2(lon, lat, rings[0]), name) for name, polygons in _countries()
                          for (left, bottom, right, top), rings in polygons
                          if left - pad <= lon <= right + pad and bottom - pad <= lat <= top + pad),
                         default=(float("inf"), None))
    return name if distance <= pad * pad else None


def country(lat: float, lon: float) -> str | None:
    """Deutscher Ländername; auf hoher See ``None``."""
    return _lookup(round(lat, 2), round(lon, 2))
