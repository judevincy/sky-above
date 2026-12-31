"""The Settings button on the radar: the same options as the Configure screen. Admins only."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .config_flow import SKIP, check_options
from .const import (
    CONF_AMBULANCE,
    CONF_CATEGORIES,
    CONF_NOTIFY,
    CONF_POLICE,
    CONF_RECEIVER,
    CONF_URL,
    DEFAULT_CATEGORIES,
    DEFAULT_URL,
    DOMAIN,
)

OPTIONS = vol.Schema({
    vol.Required(CONF_NOTIFY): [vol.Match(r"^notify\.[a-z0-9_]+$")],
    vol.Required(CONF_CATEGORIES): [str],
    vol.Required(CONF_POLICE): str,
    vol.Required(CONF_AMBULANCE): str,
    vol.Required(CONF_URL): str,
    vol.Required(CONF_RECEIVER): str,
})


def running(hass: HomeAssistant) -> Any:
    """The set-up entry, or None."""
    return next((e for e in hass.config_entries.async_loaded_entries(DOMAIN) if e.runtime_data is not None), None)


@callback
def async_setup(hass: HomeAssistant) -> None:
    """Register what the card asks for."""
    websocket_api.async_register_command(hass, get)
    websocket_api.async_register_command(hass, save)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/settings/get"})
@websocket_api.require_admin
@websocket_api.async_response
async def get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The options, and what there is to choose from."""
    if (entry := running(hass)) is None:
        connection.send_error(msg["id"], "not_running", "Sky Above is not running yet.")
        return
    o = entry.options
    chosen = o.get(CONF_NOTIFY, [])
    categories = o.get(CONF_CATEGORIES, DEFAULT_CATEGORIES)
    known = await hass.async_add_executor_job(entry.runtime_data.known_categories)
    found = {f"notify.{s}" for s in hass.services.async_services_for_domain("notify") if s not in SKIP}
    connection.send_result(msg["id"], {
        "options": {
            CONF_NOTIFY: chosen, CONF_CATEGORIES: categories, CONF_POLICE: o.get(CONF_POLICE, ""),
            CONF_AMBULANCE: o.get(CONF_AMBULANCE, ""), CONF_URL: o.get(CONF_URL, DEFAULT_URL),
            CONF_RECEIVER: o.get(CONF_RECEIVER, ""),
        },
        "phones": sorted(found | set(chosen)),
        "categories": sorted(set(known) | set(categories) | set(DEFAULT_CATEGORIES)),
    })


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/settings/set", vol.Required("options"): OPTIONS})
@websocket_api.require_admin
@websocket_api.async_response
async def save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Check and keep them. The integration reloads by itself when something changed."""
    if (entry := running(hass)) is None:
        connection.send_error(msg["id"], "not_running", "Sky Above is not running yet.")
        return
    new = {k: v.strip() if isinstance(v, str) else v for k, v in msg["options"].items()}
    new[CONF_URL] = new[CONF_URL] or DEFAULT_URL
    if errors := await check_options(hass, new, entry.options):
        connection.send_result(msg["id"], {"errors": errors})
        return
    hass.config_entries.async_update_entry(entry, options={**entry.options, **new})
    connection.send_result(msg["id"], {"errors": {}})
