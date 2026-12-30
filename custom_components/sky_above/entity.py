"""Shared base of the entities."""

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SkyAboveCoordinator


class SkyAboveEntity(CoordinatorEntity[SkyAboveCoordinator]):
    """The names and ids match the older package, so dashboards and history keep working."""

    def __init__(self, coordinator: SkyAboveCoordinator, domain: str, key: str, object_id: str, name: str) -> None:
        """Set the fixed ids."""
        super().__init__(coordinator)
        self._attr_unique_id = key
        self._attr_name = name
        self.entity_id = f"{domain}.{object_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, DOMAIN)}, name="Sky Above", entry_type=DeviceEntryType.SERVICE)
