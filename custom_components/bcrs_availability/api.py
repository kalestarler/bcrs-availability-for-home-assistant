"""Client for the recycle.gov.sg map API.

recycle.gov.sg has no documented API. This uses the same requests as the
"Find a return point" map on https://www.recycle.gov.sg/materials/beverage,
including its location search for postal codes.
"""

from __future__ import annotations

import json
from typing import Any

import aiohttp

from .const import SEARCH_RADIUS_M
from .machines import tidy_points

API_BASE = "https://www.recycle.gov.sg/api/trpc"
USER_AGENT = "bcrs-availability-for-home-assistant (+https://github.com/kalestarler/bcrs-availability-for-home-assistant)"
TIMEOUT = aiohttp.ClientTimeout(total=30)

_MATERIALS = {
    m: m == "BEVERAGE"
    for m in ("PAPER", "PLASTIC", "METAL", "GLASS", "EWASTE", "TEXTILE", "BEVERAGE", "OTHER")
}
_EWASTE = {m: False for m in ("BATTERIES", "LAMPS", "ICT_EQUIPMENT", "INK", "TONER_CARTRIDGES")}
_SINGAPORE_BOUNDS = {"neLat": 1.48, "neLng": 104.1, "swLat": 1.15, "swLng": 103.59}


class BcrsApiError(Exception):
    """recycle.gov.sg could not be reached or replied unexpectedly."""


async def _get_json(session: aiohttp.ClientSession, url: str, params: dict[str, str]) -> Any:
    try:
        async with session.get(
            url, params=params, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT
        ) as resp:
            resp.raise_for_status()
            return await resp.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise BcrsApiError(f"Request to {url} failed: {err}") from err


async def _trpc(session: aiohttp.ClientSession, procedure: str, query: dict[str, Any]) -> list[Any]:
    data = await _get_json(
        session,
        f"{API_BASE}/{procedure}",
        {"input": json.dumps({"json": query}, separators=(",", ":"))},
    )
    try:
        result = data["result"]["data"]["json"]
    except (KeyError, TypeError) as err:
        raise BcrsApiError(f"Unexpected reply from {procedure}") from err
    if not isinstance(result, list):
        raise BcrsApiError(f"Unexpected reply from {procedure}")
    return result


async def async_get_all_machines(session: aiohttp.ClientSession) -> list[dict[str, Any]]:
    """Every BCRS machine in Singapore: name and coordinates, no live status."""
    return tidy_points(
        await _trpc(
            session,
            "recyclingPoints.filteredByMaterialInBounds",
            {"filter": _MATERIALS, "eWasteFilter": _EWASTE, "bounds": _SINGAPORE_BOUNDS, "openOnly": False},
        )
    )


async def async_get_machines_near(
    session: aiohttp.ClientSession, lat: float, lng: float, radius: int = SEARCH_RADIUS_M
) -> list[dict[str, Any]]:
    """BCRS machines within `radius` metres, with live status and opening hours."""
    return tidy_points(
        await _trpc(
            session,
            "recyclingPoints.filteredWithinRadius",
            {
                "center": {"lat": lat, "long": lng},
                "radius": radius,
                "openOnly": False,
                "filter": _MATERIALS,
                "eWasteFilter": _EWASTE,
            },
        )
    )


async def async_geocode_postal_code(
    session: aiohttp.ClientSession, postal_code: str
) -> tuple[float, float, str] | None:
    """Latitude, longitude and a label for a Singapore postal code, or None.

    Uses recycle.gov.sg's own location search (backed by OneMap). OneMap's
    public search has needed a signed-in token since December 2026.
    """
    results = await _trpc(session, "search.locationsAutocomplete", {"query": postal_code, "limit": 4})
    hits = [
        r
        for r in results
        if isinstance(r, dict)
        and all(isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool) for k in ("lat", "long"))
    ]
    exact = [r for r in hits if r.get("postalCode") == postal_code]
    if exact:
        hit = exact[0]
    elif hits and not any(r.get("postalCode") for r in hits):
        hit = hits[0]
    else:
        # Nothing, or only places with other postal codes.
        return None
    return float(hit["lat"]), float(hit["long"]), hit.get("description") or hit.get("title") or postal_code
