"""The flight list and the nearest notable aircraft."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .alerts import near, notable_test
from .const import CONF_CATEGORIES, DEFAULT_CATEGORIES
from .coordinator import SkyAboveEntry
from .entity import SkyAboveEntity


async def async_setup_entry(hass: HomeAssistant, entry: SkyAboveEntry, add: AddConfigEntryEntitiesCallback) -> None:
    """Add the sensors."""
    add([Flights(entry.runtime_data), Notable(entry.runtime_data, entry), Tracked(entry.runtime_data)])


class Flights(SkyAboveEntity, SensorEntity):
    """How many aircraft are in range. The card reads the details from the attributes."""

    _attr_icon = "mdi:airplane"
    # far too much data to keep in the history database
    _unrecorded_attributes = frozenset({"flights", "ground", "updated", "counts", "radius_nm", "error"})

    def __init__(self, coordinator) -> None:
        """Set the ids."""
        super().__init__(coordinator, "sensor", "sky_above_flights_overhead", "flights_overhead", "Flights Overhead")

    @property
    def native_value(self) -> int | None:
        """Number of aircraft, or unknown until the first answer."""
        if self.coordinator.data is None:
            return None
        return len(self.coordinator.flights)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Everything the card shows."""
        return self.coordinator.data or {}


class Tracked(SkyAboveEntity, SensorEntity):
    """How many aircraft and flights the user tracks. The card reads which ones."""

    _attr_icon = "mdi:crosshairs-gps"
    _unrecorded_attributes = frozenset({"items"})

    def __init__(self, coordinator) -> None:
        """Set the ids."""
        super().__init__(coordinator, "sensor", "sky_above_tracked", "sky_above_tracked", "Sky Above tracked")

    @property
    def available(self) -> bool:
        """Also while the feed is down."""
        return True

    @property
    def native_value(self) -> int:
        """How many."""
        return len(self.coordinator.tracker.items)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Which ones."""
        return {"items": self.coordinator.tracker.listing()}


class Notable(SkyAboveEntity, SensorEntity):
    """The hex code of the nearest notable aircraft inside the alert distance, or none."""

    _attr_icon = "mdi:star"

    def __init__(self, coordinator, entry: SkyAboveEntry) -> None:
        """Set the ids."""
        super().__init__(coordinator, "sensor", "sky_above_notable_overhead", "notable_aircraft_overhead",
                         "Notable Aircraft Overhead")
        self._test = notable_test(entry.options.get(CONF_CATEGORIES, DEFAULT_CATEGORIES))

    @property
    def native_value(self) -> str:
        """Hex code."""
        found = near(self.coordinator, self._test)
        return found[0]["hex"] if found else "none"
