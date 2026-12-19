"""Turn a recycle.gov.sg return point into a status label.

A fresh reading is read the way recycle.gov.sg's badges read it; an old one
cautiously. Kept free of Home Assistant imports so it can be tested on its own.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

# Opening hours from the API are Singapore local time.
SG_TZ = ZoneInfo("Asia/Singapore")

# recycle.gov.sg copies the machines' readings in batches, hours apart (every 4.8
# hours on average in November and December 2026, 11 at the longest), so a
# reading can be much older than the request. One up to two hours old is taken
# as it is.
FRESH_FOR = timedelta(hours=2)
# Past this, the machine has stopped reporting: some readings stay the same for
# days (628 Ang Mo Kio Food Centre said 90% from 7 to 18 December 2026).
STALE_AFTER = timedelta(hours=24)

# Never "unavailable" or "unknown": those are reserved Home Assistant states.
STATUSES = [
    "available",
    "filling_fast",
    "maybe_full",
    "closed",
    "maintenance",
    "full",
    "out_of_service",
    "removed",
    "not_launched",
    "stale",
    "unrecognised",
]

_MINUTES_PER_WEEK = 7 * 24 * 60

_AVAILABLE = {"RUNNING"}
_OUT_OF_SERVICE = {"OUT_OF_SERVICE", "UNAVAILABLE", "SUSPENDED", "OFFLINE", "ERROR"}
_REMOVED = {"REMOVED", "DECOMMISSIONED"}
_MAINTENANCE = {"MAINTENANCE", "UNDER_MAINTENANCE", "CLEANING", "SERVICE", "IN_SERVICE"}
_NOT_LAUNCHED = {"COMING_SOON", "PRE_LAUNCH"}

_LEADING_ZERO = re.compile(r"\b0(\d)")


def _week_minute(day: int, hhmm: str) -> int:
    hours = int(hhmm[:2]) if hhmm[:2].isdigit() else 0
    minutes = int(hhmm[2:4]) if hhmm[2:4].isdigit() else 0
    return day * 1440 + hours * 60 + minutes


def _day_time(value: Any) -> tuple[int, str] | None:
    """A period's {"day": 2, "time": "0830"}, or None if it has no day."""
    if not isinstance(value, dict) or not isinstance(value.get("day"), int):
        return None
    return value["day"], str(value.get("time") or "0000")


def is_open(opening_hours: dict[str, Any] | None, now: datetime) -> bool:
    """Whether the venue is open. Day 0 is Sunday, as in Google Places data."""
    if not opening_hours or opening_hours.get("alwaysOpen"):
        return True
    periods = opening_hours.get("periods")
    if not periods:
        return True
    now = now.astimezone(SG_TZ)
    current = _week_minute(now.isoweekday() % 7, now.strftime("%H%M"))
    for period in periods:
        start_at, end_at = _day_time(period.get("open")), _day_time(period.get("close"))
        if start_at is None:
            continue
        if end_at is None:
            return True
        start = _week_minute(*start_at)
        end = _week_minute(*end_at)
        if end <= start:
            end += _MINUTES_PER_WEEK
        if start <= current < end or start <= current + _MINUTES_PER_WEEK < end:
            return True
    return False


def reading_time(point: dict[str, Any]) -> datetime | None:
    """When recycle.gov.sg copied the machine's reading, or None if it doesn't say."""
    raw = point.get("openStatusUpdatedAt")
    if not isinstance(raw, str) or not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        at = datetime.fromisoformat(raw)
    except ValueError:
        return None
    return at if at.tzinfo else at.replace(tzinfo=timezone.utc)


def machine_status(point: dict[str, Any], now: datetime) -> str:
    """Status key for a return point, one of STATUSES."""
    value = point.get("machineStatus")
    raw = "" if value is None else str(value).strip()
    open_now = is_open(point.get("openingHours"), now)
    updated = reading_time(point)
    # No time counts as old, but not as stopped: there's no sign it stopped.
    fresh = updated is not None and now - updated <= FRESH_FOR
    stale = updated is not None and now - updated > STALE_AFTER

    try:
        fill: float | None = float(raw)
    except ValueError:
        fill = None
    if fill is not None:
        if fresh:
            if fill >= 100:
                return "full"
            if not open_now:
                return "closed"
            return "filling_fast" if fill > 75 else "available"
        # An old reading. Compared with the machines' live readings four hours
        # on, about one in four that read 80 or more was full (as were only one
        # in four that read full: most had been emptied), one in twelve at 50 to
        # 70, and almost none under 50.
        if not open_now:
            return "closed"
        if stale:
            return "stale"
        if fill >= 80:
            return "maybe_full"
        return "filling_fast" if fill >= 50 else "available"

    key = "_".join(raw.upper().replace("-", " ").split())
    if key == "FULL":
        if fresh:
            return "full"
        if not open_now:
            return "closed"
        return "stale" if stale else "maybe_full"
    if key in _OUT_OF_SERVICE:
        return "out_of_service"
    if key in _REMOVED:
        return "removed"
    if key in _MAINTENANCE:
        return "maintenance"
    if key in _NOT_LAUNCHED:
        return "not_launched"
    if not open_now:
        return "closed"
    if not key or key in _AVAILABLE:
        return "stale" if stale else "available"
    # A word not seen before. Guessing it means working could send people to a
    # broken machine, so say so. The raw word is in the machine_status attribute.
    return "unrecognised"


def tidy_hours(text: str) -> str:
    """"08:00 AM - 11:00 PM" becomes "8 am – 11 pm"."""
    text = text.replace(":00", "").replace(" AM", " am").replace(" PM", " pm").replace(" - ", " – ")
    return _LEADING_ZERO.sub(r"\1", text)


def hours_today(point: dict[str, Any], now: datetime) -> str | None:
    """Today's opening hours, tidied, e.g. "10 am – 10 pm"."""
    opening_hours = point.get("openingHours")
    if not opening_hours:
        return None
    if opening_hours.get("alwaysOpen"):
        return "Open 24 hours"
    day = now.astimezone(SG_TZ).strftime("%A")
    for line in opening_hours.get("weekdayText") or []:
        name, _, hours = str(line).partition(": ")
        if name == day:
            return tidy_hours(hours) if hours else None
    return None
