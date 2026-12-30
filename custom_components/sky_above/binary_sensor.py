"""On while a matching aircraft is inside the alert distance."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .alerts import is_emergency, near
from .coordinator import SkyAboveEntry
from .entity import SkyAboveEntity

SENSORS = (
    ("military", "Military", lambda f: f["kind"] == "military"),
    ("police", "Police", lambda f: f["kind"] == "police"),
    ("emergency", "Emergency", is_emergency),
    ("radio_failure", "Radio Failure", lambda f: f["squawk"] == "7600"),
)


async def async_setup_entry(hass: HomeAssistant, entry: SkyAboveEntry, add: AddConfigEntryEntitiesCallback) -> None:
    """Add the sensors."""
    add(Overhead(entry.runtime_data, *s) for s in SENSORS)


class Overhead(SkyAboveEntity, BinarySensorEntity):
    """One kind of aircraft."""

    def __init__(self, coordinator, key: str, name: str, test) -> None:
        """Set the ids."""
        super().__init__(coordinator, "binary_sensor", f"sky_above_{key}_overhead", f"{key}_aircraft_overhead",
                         f"{name} Aircraft Overhead")
        self._test = test

    @property
    def is_on(self) -> bool:
        """True while one is near."""
        return bool(near(self.coordinator, self._test))
