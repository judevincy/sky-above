"""Find the older file-based Sky Above, copy its settings and switch it off without deleting anything."""

from __future__ import annotations

from dataclasses import dataclass, field
import os
import re
from typing import Any

from homeassistant.core import CoreState, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.util.yaml import load_yaml

from .const import (
    ALERT_EMERGENCY,
    ALERT_NOTABLE,
    ALERT_POLICE_MILITARY,
    DOMAIN,
    OLD_PACKAGE,
)

# unique_id in the old package: (domain, old platform)
OLD_ENTITIES = {
    "sky_above_flights_overhead": ("sensor", "command_line"),
    "sky_above_notable_overhead": ("sensor", "template"),
    "sky_above_military_overhead": ("binary_sensor", "template"),
    "sky_above_police_overhead": ("binary_sensor", "template"),
    "sky_above_emergency_overhead": ("binary_sensor", "template"),
    "sky_above_radio_failure_overhead": ("binary_sensor", "template"),
}
OLD_AUTOMATIONS = {
    "sky_above_police_military_alert": ALERT_POLICE_MILITARY,
    "sky_above_emergency_alert": ALERT_EMERGENCY,
    "sky_above_notable_alert": ALERT_NOTABLE,
    "sky_above_nightly_watchlist": None,
}
LEFTOVERS = ("input_number.sky_above_alert_miles", "input_boolean.sky_above_notable_alerts")


@dataclass
class Legacy:
    """What was found of the older version."""

    active: bool = False
    file: str | None = None  # the package file, if it holds Sky Above and nothing else
    extras: list[str] = field(default_factory=list)  # anything else in that file
    notify: list[str] = field(default_factory=list)
    radius: float | None = None
    alert_miles: float | None = None
    alerts: dict[str, bool] = field(default_factory=dict)


def _extras(content: Any) -> list[str]:
    """Names of things in the package file that are not from Sky Above."""
    if not isinstance(content, dict):
        return ["file"]
    found = []
    for section, body in content.items():
        if section in ("input_number", "input_boolean", "shell_command") and isinstance(body, dict):
            found += [f"{section}: {k}" for k in body if not str(k).startswith("sky_above")]
        elif section == "automation" and isinstance(body, list):
            found += [f"automation: {a.get('alias') or a.get('id')}" for a in body
                      if a.get("id") not in OLD_AUTOMATIONS]
        elif section in ("command_line", "template") and isinstance(body, list):
            for block in body:
                for platform, items in block.items():
                    for item in items if isinstance(items, list) else [items]:
                        uid = item.get("unique_id") if isinstance(item, dict) else None
                        if uid not in OLD_ENTITIES:
                            name = item.get("name") if isinstance(item, dict) else None
                            found.append(f"{platform}: {name or uid or section}")
        else:
            found.append(str(section))
    return found


def _read_file(path: str) -> tuple[bool, list[str], list[str]]:
    """Returns (is the Sky Above package, other content, notify actions). Blocking."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return False, [], []
    if "sky_above_flights_overhead" not in text:
        return False, [], []
    try:
        extras = _extras(load_yaml(path))
    except Exception:  # noqa: BLE001 - an unreadable file is simply not switched off for the user
        extras = ["file"]
    actions = re.findall(r"^\s*-?\s*(?:action|service):\s*[\"']?(notify\.\w+)", text, re.M)
    notify = [n for n in dict.fromkeys(actions) if n != "notify.mobile_app_YOUR_PHONE"]
    return True, extras, notify


@callback
def is_active(hass: HomeAssistant) -> bool:
    """True while any part of the older version is loaded and running."""
    reg = er.async_get(hass)
    for uid, (domain, platform) in OLD_ENTITIES.items():
        entity_id = reg.async_get_entity_id(domain, platform, uid)
        state = hass.states.get(entity_id) if entity_id else None
        # entries left behind by a removed package come back as "restored"
        if state is not None and not state.attributes.get("restored"):
            return True
    return False


@callback
def may_still_load(hass: HomeAssistant) -> bool:
    """True during startup if the older version was there before: it may simply not have loaded yet."""
    if hass.state is CoreState.running:
        return False
    reg = er.async_get(hass)
    return any(reg.async_get_entity_id(d, p, uid) for uid, (d, p) in OLD_ENTITIES.items())


async def async_find(hass: HomeAssistant) -> Legacy:
    """Look for the older version and read its settings."""
    old = Legacy(active=is_active(hass))
    path = hass.config.path(OLD_PACKAGE)
    found, extras, notify = await hass.async_add_executor_job(_read_file, path)
    if found:
        old.extras, old.notify = extras, notify
        old.file = None if extras else path
    if not old.active:
        return old

    def number(entity_id: str) -> float | None:
        state = hass.states.get(entity_id)
        try:
            return float(state.state) if state else None
        except ValueError:
            return None

    old.radius = number("input_number.sky_above_radius")
    old.alert_miles = number("input_number.sky_above_alert_miles")
    reg = er.async_get(hass)
    for uid, alert in OLD_AUTOMATIONS.items():
        if alert is None:
            continue
        entity_id = reg.async_get_entity_id("automation", "automation", uid)
        state = hass.states.get(entity_id) if entity_id else None
        old.alerts[alert] = bool(state and state.state == "on")
    state = hass.states.get("input_boolean.sky_above_notable_alerts")
    old.alerts[ALERT_NOTABLE] = old.alerts[ALERT_NOTABLE] and bool(state and state.state == "on")
    return old


def switch_off(path: str) -> str:
    """Rename the package so Home Assistant no longer loads it. Blocking. Returns the new name."""
    target = path + ".disabled"
    n = 1
    while os.path.exists(target):
        n += 1
        target = f"{path}.disabled{n}"
    os.rename(path, target)
    return target


@callback
def async_take_over(hass: HomeAssistant, entry_id: str) -> None:
    """Keep the entity names, history and customisations of the older version."""
    reg = er.async_get(hass)
    for uid, (domain, platform) in OLD_ENTITIES.items():
        entity_id = reg.async_get_entity_id(domain, platform, uid)
        if entity_id is None or reg.async_get_entity_id(domain, DOMAIN, uid):
            continue
        reg.async_update_entity_platform(entity_id, DOMAIN, new_config_entry_id=entry_id)


@callback
def async_clean_up(hass: HomeAssistant) -> None:
    """Remove list entries that have no counterpart and that nothing loads any more. Run after startup."""
    reg = er.async_get(hass)
    gone = [reg.async_get_entity_id("automation", "automation", uid) for uid in OLD_AUTOMATIONS]
    for entity_id in (*gone, *LEFTOVERS):
        if entity_id is None or reg.async_get(entity_id) is None:
            continue
        state = hass.states.get(entity_id)
        if state is None or state.attributes.get("restored"):
            reg.async_remove(entity_id)
