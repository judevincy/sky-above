"""Fetches the aircraft and shares them with the entities."""

from __future__ import annotations

from datetime import timedelta
import logging
import random
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_time_change
from homeassistant.helpers.storage import STORAGE_DIR
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from . import operators, watchlist
from .const import (
    ALERTS,
    CONF_ALERT_MILES,
    CONF_ALERTS,
    CONF_AMBULANCE,
    CONF_POLICE,
    CONF_RADIUS,
    CONF_RECEIVER,
    DEFAULT_ALERT_MILES,
    DEFAULT_RADIUS,
    DOMAIN,
)
from .radar import Radar, receiver_url
from .tracking import Tracker

_LOGGER = logging.getLogger(__name__)
type SkyAboveEntry = ConfigEntry[SkyAboveCoordinator]


class SkyAboveCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """One refresh of the radar every 20 seconds."""

    config_entry: SkyAboveEntry

    def __init__(self, hass: HomeAssistant, entry: SkyAboveEntry) -> None:
        """Set up with the settings chosen when it was added. The entities restore later changes."""
        super().__init__(hass, _LOGGER, config_entry=entry, name="Sky Above",
                         update_interval=timedelta(seconds=20))
        self.radar = Radar(hass.config.path(STORAGE_DIR, DOMAIN))
        # the user's own callsigns and registrations, on top of the built-in ones
        self.radar.own = {k: entry.options.get(k, "").replace(",", " ").split() for k in (CONF_POLICE, CONF_AMBULANCE)}
        self.radar.receiver = receiver_url(entry.options.get(CONF_RECEIVER, ""))
        self.tracker = Tracker(hass, self)
        self.radius = float(entry.data.get(CONF_RADIUS, DEFAULT_RADIUS))
        self.alert_miles = float(entry.data.get(CONF_ALERT_MILES, DEFAULT_ALERT_MILES))
        chosen = entry.data.get(CONF_ALERTS, {})
        self.alerts_on = {a: bool(chosen.get(a, False)) for a in ALERTS}

    @property
    def flights(self) -> list[dict[str, Any]]:
        """The aircraft of the last refresh, nearest first."""
        return (self.data or {}).get("flights", [])

    def known_categories(self) -> list[str]:
        """Every category in the Plane-Alert list. Blocking."""
        return watchlist.categories(self.radar.watch_path)

    def home(self) -> tuple[float, float]:
        """The centre of the radar."""
        zone = self.hass.states.get("zone.home")
        attributes = zone.attributes if zone else {}
        return (attributes.get("latitude", self.hass.config.latitude),
                attributes.get("longitude", self.hass.config.longitude))

    async def _async_update_data(self) -> dict[str, Any]:
        lat, lon = self.home()
        radius = int(self.radius) if self.radius == int(self.radius) else self.radius
        try:
            return await self.hass.async_add_executor_job(self.radar.refresh, lat, lon, radius)
        except Exception as err:  # one odd reply must not stop the radar
            raise UpdateFailed(f"Could not read the aircraft: {err}") from err

    async def async_update_watchlist(self, *_: Any) -> None:
        """Refresh the Plane-Alert and operator lists. The old list stays in use if one fails."""
        try:
            if await self.hass.async_add_executor_job(operators.update, self.radar.operators_path):
                self.radar.names = None  # read the new one at the next refresh
        except Exception as err:  # noqa: BLE001 - network, disk or a changed list
            _LOGGER.warning("The operator list was not updated: %s", err)
        try:
            count = await self.hass.async_add_executor_job(watchlist.update, self.radar.watch_path)
        except Exception as err:  # noqa: BLE001 - network, disk or a changed list
            _LOGGER.warning("The Plane-Alert list was not updated: %s", err)
            return
        _LOGGER.debug("Plane-Alert list: %s", "unchanged" if count is None else f"{count} aircraft")

    @callback
    def async_schedule_watchlist(self) -> None:
        """Once now, in the background, then nightly between 00:15 and 00:30."""
        entry = self.config_entry
        entry.async_create_background_task(self.hass, self.async_update_watchlist(), "sky_above_watchlist")

        @callback
        def nightly(_now: Any) -> None:
            # the random wait stops every Sky Above user asking GitHub at the same moment
            self._cancel_wait = async_call_later(self.hass, random.uniform(0, 900), self.async_update_watchlist)

        self._cancel_wait = None
        entry.async_on_unload(async_track_time_change(self.hass, nightly, hour=0, minute=15, second=0))
        entry.async_on_unload(lambda: self._cancel_wait and self._cancel_wait())
