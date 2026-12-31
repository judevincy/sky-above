"""Radar range and alert distance. Both are remembered over restarts."""

from __future__ import annotations

from homeassistant.components.number import NumberMode, RestoreNumber
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SkyAboveEntry
from .entity import SkyAboveEntity


async def async_setup_entry(hass: HomeAssistant, entry: SkyAboveEntry, add: AddConfigEntryEntitiesCallback) -> None:
    """Add the settings."""
    c = entry.runtime_data
    add([
        Setting(c, "radius", "sky_above_radius", "Sky Above radius", 6, 150, "nmi", "mdi:radar"),
        Setting(c, "alert_miles", "sky_above_alert_miles", "Sky Above alert distance", 1, 50, "mi", "mdi:bell-ring"),
    ])


class Setting(SkyAboveEntity, RestoreNumber):
    """A number the coordinator uses."""

    _attr_mode = NumberMode.BOX
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_step = 1

    def __init__(self, coordinator, field: str, object_id: str, name: str, low: int, high: int,
                 unit: str, icon: str) -> None:
        """Set the ids."""
        super().__init__(coordinator, "number", object_id, object_id, name)
        self._field = field
        self._attr_native_min_value = low
        self._attr_native_max_value = high
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon

    async def async_added_to_hass(self) -> None:
        """Use the value from before the restart."""
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last and last.native_value is not None:
            setattr(self.coordinator, self._field, float(last.native_value))

    @property
    def available(self) -> bool:
        """Settings work without a connection."""
        return True

    @property
    def native_value(self) -> float:
        """Current value."""
        return getattr(self.coordinator, self._field)

    async def async_set_native_value(self, value: float) -> None:
        """Change it and refresh."""
        setattr(self.coordinator, self._field, float(value))
        self.async_write_ha_state()
        if self._field == "radius":
            await self.coordinator.async_request_refresh()
        else:
            self.coordinator.async_update_listeners()
