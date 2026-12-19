"""Find a saved machine among recycle.gov.sg's return points.

Kept free of Home Assistant and aiohttp imports so it can be tested on its own.
Machine IDs on recycle.gov.sg get reissued, so machines are found by name near
their saved location.
"""

from __future__ import annotations

import math
import re
from typing import Any, Iterable

# recycle.gov.sg renamed about 60 machines in place on 2026-12-01 (Cold Storage X
# became CS Fresh X, many FairPrice X became FairPrice Finest or Xtra X). They
# kept their spot, give or take 25 m.
RENAME_WITHIN_M = 30

_WORD = re.compile(r"[^\W_]+")


def normalise(name: str) -> str:
    """A machine's name, lower-cased with its spacing tidied, for comparing."""
    return " ".join(name.lower().split())


def distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Approximate distance in metres (fine at Singapore's scale)."""
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1) * math.cos(math.radians(lat1))
    return 6371000 * math.hypot(dlat, dlng)


def tidy_points(points: Iterable[Any]) -> list[dict[str, Any]]:
    """Points with a name and position, each machine once.

    The site sometimes lists the same machine twice (same name, same spot).
    """
    seen: set[str] = set()
    tidy = []
    for point in points:
        if not isinstance(point, dict):
            continue
        place, lat, lng = point.get("place"), point.get("lat"), point.get("long")
        if not isinstance(place, str) or not place.strip():
            continue
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (lat, lng)):
            continue
        key = normalise(place)
        if key in seen:
            continue
        seen.add(key)
        tidy.append(point)
    return tidy


def find_machine(points: list[dict[str, Any]], place: str) -> dict[str, Any] | None:
    """The point named `place`, ignoring case and spacing."""
    wanted = normalise(place)
    return next((p for p in points if normalise(p.get("place", "")) == wanted), None)


def _words(name: str) -> set[str]:
    """Runs of letters and digits, lower-cased."""
    return set(_WORD.findall(name.lower()))


def find_successor(
    points: list[dict[str, Any]],
    place: str,
    lat: float,
    lng: float,
    taken: set[str],
) -> dict[str, Any] | None:
    """The listed machine a saved one was renamed to, or None.

    None if it's still listed by its name, or nothing nearby fits. Only machines
    within RENAME_WITHIN_M of the saved spot count, and never one in `taken`
    (normalised names of the other saved machines). The name sharing the most
    words wins, then the nearest.
    """
    if find_machine(points, place) is not None:
        return None
    mine = _words(place)
    nearby = [
        (distance_m(lat, lng, p["lat"], p["long"]), p)
        for p in points
        if normalise(p["place"]) not in taken
    ]
    nearby = [(dist, p) for dist, p in nearby if dist <= RENAME_WITHIN_M]
    if not nearby:
        return None
    nearby.sort(key=lambda pair: (-len(mine & _words(pair[1]["place"])), pair[0]))
    return nearby[0][1]
