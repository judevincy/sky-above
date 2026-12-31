"""Sky Above: a live radar of the planes over your house."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.typing import ConfigType
from homeassistant.helpers import config_validation as cv
from homeassistant.loader import async_get_integration

from . import legacy, live, settings
from .alerts import Alerter
from .const import AIRPORTS_URL, CARD_URL, CONF_SWITCH_OLD, DOMAIN
from .coordinator import SkyAboveCoordinator, SkyAboveEntry
from .tracking import STORE, async_setup_actions

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.NUMBER, Platform.SENSOR, Platform.SWITCH]
ISSUE_OLD = "old_version"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the card, so it does not need its own install."""
    version = (await async_get_integration(hass, DOMAIN)).version
    card = Path(__file__).parent / "www" / "flight-radar-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(card), False)])
    add_extra_js_url(hass, f"{CARD_URL}?v={version}")
    airports = Path(__file__).parent / "www" / "airports.json"
    await hass.http.async_register_static_paths([StaticPathConfig(AIRPORTS_URL, str(airports), True)])
    async_setup_actions(hass)
    live.async_setup(hass)
    settings.async_setup(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: SkyAboveEntry) -> bool:
    """Start the radar, unless the older version is still running."""
    if legacy.may_still_load(hass):
        raise ConfigEntryNotReady("Waiting for Home Assistant to start, to see if the older version is gone")
    if legacy.is_active(hass):
        still_there = not entry.data.get(CONF_SWITCH_OLD)
        ir.async_create_issue(
            hass, DOMAIN, ISSUE_OLD, is_fixable=not still_there, severity=ir.IssueSeverity.WARNING,
            translation_key="remove_old" if still_there else "restart")
        # Two copies would send every alert twice, so this one waits for the restart. The repair says so.
        # Reporting it as "not ready" would show a red "Failed setup", although nothing is wrong.
        entry.runtime_data = None
        return True
    ir.async_delete_issue(hass, DOMAIN, ISSUE_OLD)
    legacy.async_take_over(hass, entry.entry_id)

    @callback
    def clean_up(hass: HomeAssistant) -> None:
        legacy.async_clean_up(hass)

    entry.async_on_unload(async_at_started(hass, clean_up))

    coordinator = entry.runtime_data = SkyAboveCoordinator(hass, entry)
    await coordinator.tracker.load()
    coordinator.alerter = Alerter(hass, entry)
    # number and switch restore the user's settings before the first refresh uses them
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(coordinator.async_add_listener(coordinator.alerter.check))
    coordinator.async_schedule_watchlist()
    entry.async_create_background_task(hass, coordinator.async_refresh(), "sky_above_first_refresh")
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: SkyAboveEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: SkyAboveEntry) -> bool:
    """Stop the radar and keep what it has looked up."""
    if entry.runtime_data is None:  # it was still waiting for the older version
        return True
    if ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await hass.async_add_executor_job(entry.runtime_data.radar.store)
    return ok


async def async_remove_entry(hass: HomeAssistant, entry: SkyAboveEntry) -> None:
    """Forget the tracked aircraft when Sky Above is deleted."""
    await Store(hass, 1, STORE).async_remove()
