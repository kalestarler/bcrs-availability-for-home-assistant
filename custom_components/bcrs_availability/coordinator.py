"""Polls recycle.gov.sg for one machine."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BcrsApiError, async_get_machines_near
from .const import CONF_PLACE, DOMAIN, SCAN_INTERVAL
from .machines import RENAME_WITHIN_M, find_machine, find_successor, normalise

_LOGGER = logging.getLogger(__name__)

type BcrsConfigEntry = ConfigEntry[BcrsCoordinator]


class BcrsCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetches the latest data for the configured machine."""

    config_entry: BcrsConfigEntry

    def __init__(self, hass: HomeAssistant, entry: BcrsConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_PLACE]}",
            update_interval=SCAN_INTERVAL,
        )
        self.place: str = entry.data[CONF_PLACE]
        self._lat: float = entry.data[CONF_LATITUDE]
        self._lng: float = entry.data[CONF_LONGITUDE]

    async def _async_update_data(self) -> dict[str, Any]:
        session = async_get_clientsession(self.hass)
        try:
            points = await async_get_machines_near(session, self._lat, self._lng)
        except BcrsApiError as err:
            raise UpdateFailed(f"Couldn't reach recycle.gov.sg: {err}") from err
        point = find_machine(points, self.place)
        if point is None:
            point = find_successor(points, self.place, self._lat, self._lng, self._other_machines())
            if point is None:
                raise UpdateFailed(
                    f"{self.place} is no longer listed at its saved location on recycle.gov.sg, "
                    f"and no machine within {RENAME_WITHIN_M} m looks like it. It may have been "
                    "removed. Delete it and add another machine."
                )
            self._follow_rename(point)
        return point

    def _other_machines(self) -> set[str]:
        """Names of the other machines set up here, which a rename never takes over."""
        taken: set[str] = set()
        for entry in self.hass.config_entries.async_entries(DOMAIN):
            if entry.entry_id == self.config_entry.entry_id:
                continue
            taken.add(normalise(entry.data.get(CONF_PLACE, "")))
            if entry.unique_id:
                taken.add(entry.unique_id)
        return taken

    def _follow_rename(self, point: dict[str, Any]) -> None:
        """recycle.gov.sg renamed the machine in place: keep tracking it by its new name.

        Entity IDs stay the same, so dashboards and automations keep working. The
        entry's title and the device's name follow unless they were changed by hand.
        """
        old, new = self.place, point["place"]
        _LOGGER.warning(
            "%s is no longer listed on recycle.gov.sg; following it to %s, the machine "
            "it seems to have been renamed to",
            old,
            new,
        )
        self.place, self._lat, self._lng = new, point["lat"], point["long"]
        self.name = f"{DOMAIN} {new}"
        entry = self.config_entry
        self.hass.config_entries.async_update_entry(
            entry,
            title=new if entry.title == old else entry.title,
            data={**entry.data, CONF_PLACE: new, CONF_LATITUDE: self._lat, CONF_LONGITUDE: self._lng},
        )
        registry = dr.async_get(self.hass)
        device = registry.async_get_device(identifiers={(DOMAIN, entry.unique_id)})
        if device is not None and device.name == old:
            registry.async_update_device(device.id, name=new)
