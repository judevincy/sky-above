"""Turns each kind of phone alert on or off. Remembered over restarts."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_ON, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import ALERT_EMERGENCY, ALERT_NOTABLE, ALERT_POLICE_MILITARY
from .coordinator import SkyAboveEntry
from .entity import SkyAboveEntity

SWITCHES = (
    (ALERT_POLICE_MILITARY, "Sky Above police and military alerts", "mdi:police-badge"),
    (ALERT_EMERGENCY, "Sky Above emergency alerts", "mdi:alert"),
    (ALERT_NOTABLE, "Sky Above notable aircraft alerts", "mdi:star"),
)


async def async_setup_entry(hass: HomeAssistant, entry: SkyAboveEntry, add: AddConfigEntryEntitiesCallback) -> None:
    """Add the switches."""
    add(AlertSwitch(entry.runtime_data, *s) for s in SWITCHES)


class AlertSwitch(SkyAboveEntity, RestoreEntity, SwitchEntity):
    """One kind of alert."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, alert: str, name: str, icon: str) -> None:
        """Set the ids."""
        super().__init__(coordinator, "switch", f"sky_above_{alert}_alerts", f"sky_above_{alert}_alerts", name)
        self._alert = alert
        self._attr_icon = icon

    async def async_added_to_hass(self) -> None:
        """Use the setting from before the restart."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last and last.state in ("on", "off"):
            self.coordinator.alerts_on[self._alert] = last.state == STATE_ON

    @property
    def available(self) -> bool:
        """Settings work without a connection."""
        return True

    @property
    def is_on(self) -> bool:
        """Current setting."""
        return self.coordinator.alerts_on[self._alert]

    async def _set(self, on: bool) -> None:
        self.coordinator.alerts_on[self._alert] = on
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the alert on."""
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the alert off."""
        await self._set(False)
