"""Send a test alert, or refresh the Plane-Alert list now."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SkyAboveEntry
from .entity import SkyAboveEntity


async def async_setup_entry(hass: HomeAssistant, entry: SkyAboveEntry, add: AddConfigEntryEntitiesCallback) -> None:
    """Add the buttons."""
    add([TestAlert(entry), UpdateList(entry)])


class _Button(SkyAboveEntity, ButtonEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self) -> bool:
        """Always usable."""
        return True


class TestAlert(_Button):
    """Checks that alerts reach the chosen phones."""

    _attr_icon = "mdi:bell-check"

    def __init__(self, entry: SkyAboveEntry) -> None:
        """Set the ids."""
        super().__init__(entry.runtime_data, "button", "sky_above_test_alert", "sky_above_test_alert",
                         "Sky Above test alert")

    async def async_press(self) -> None:
        """Send it."""
        await self.coordinator.alerter.send("Sky Above test", "Alerts can reach this phone.")


class UpdateList(_Button):
    """The list also refreshes itself every night."""

    _attr_icon = "mdi:playlist-star"

    def __init__(self, entry: SkyAboveEntry) -> None:
        """Set the ids."""
        super().__init__(entry.runtime_data, "button", "sky_above_update_watchlist", "sky_above_update_watchlist",
                         "Sky Above update Plane-Alert list")

    async def async_press(self) -> None:
        """Refresh it."""
        await self.coordinator.async_update_watchlist()
