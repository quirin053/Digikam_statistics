"""Erzeugt digikam_statistics/data/countries.json.gz aus Natural Earth.

Aufruf: python tools/build_countries.py ne_50m_admin_0_countries.geojson
Quelle: https://github.com/nvkelso/natural-earth-vector (gemeinfrei)
"""

import gzip
import json
import sys
from pathlib import Path

TOLERANCE = 0.02  # Grad
TARGET = Path(__file__).parent.parent / "digikam_statistics/data/countries.json.gz"


def simplify(points: list) -> list:
    """Douglas-Peucker."""
    if len(points) < 3:
        return points
    keep = {0, len(points) - 1}
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = points[a], points[b]
        dx, dy = x2 - x1, y2 - y1
        length = (dx * dx + dy * dy) ** 0.5
        far, index = 0.0, None
        for i in range(a + 1, b):
            x, y = points[i]
            d = abs(dy * (x - x1) - dx * (y - y1)) / length if length else ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
            if d > far:
                far, index = d, i
        if far > TOLERANCE:
            keep.add(index)
            stack += [(a, index), (index, b)]
    return [points[i] for i in sorted(keep)]


def ring(points: list) -> list:
    points = [[round(x, 2), round(y, 2)] for x, y, *_ in points]
    half = len(points) // 2
    result = simplify(points[:half + 1])[:-1] + simplify(points[half:])
    # Kleine Inseln nicht verlieren.
    return result if len(result) >= 4 else [list(p) for p in dict.fromkeys(map(tuple, points))]


def main(source: str) -> None:
    result = []
    for feature in json.loads(Path(source).read_text("utf-8"))["features"]:
        geometry, properties = feature["geometry"], feature["properties"]
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        rings = [[r for r in map(ring, polygon) if len(r) >= 3] for polygon in polygons]
        result.append([properties["ISO_A2_EH"], properties["NAME_DE"], [r for r in rings if r]])
    text = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
    TARGET.write_bytes(gzip.compress(text.encode(), 9, mtime=0))
    print(f"{TARGET}: {len(result)} Länder, {TARGET.stat().st_size // 1024} KiB")


if __name__ == "__main__":
    main(sys.argv[1])
