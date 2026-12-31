"""Phone alerts for police, military, emergency and notable aircraft."""

from __future__ import annotations

from collections.abc import Callable
import logging
import time
from typing import Any

from homeassistant.core import HomeAssistant, callback

from .const import (
    ALERT_EMERGENCY,
    ALERT_NOTABLE,
    ALERT_POLICE_MILITARY,
    CONF_CATEGORIES,
    CONF_NOTIFY,
    CONF_URL,
    DEFAULT_CATEGORIES,
    DEFAULT_URL,
)
from .coordinator import SkyAboveCoordinator, SkyAboveEntry

_LOGGER = logging.getLogger(__name__)
WAIT = 600  # at most one alert of a kind every 10 minutes


def near(coordinator: SkyAboveCoordinator, test: Callable[[dict[str, Any]], bool]) -> list[dict[str, Any]]:
    """Aircraft inside the alert distance that pass the test, nearest first."""
    return [f for f in coordinator.flights if f["miles"] <= coordinator.alert_miles and test(f)]


def is_emergency(f: dict[str, Any]) -> bool:
    """7600 (radio failure) is common, so it has its own sensor and no alert."""
    return bool(f["emergency"]) and f["squawk"] != "7600"


def notable_test(categories: list[str]) -> Callable[[dict[str, Any]], bool]:
    """Police and military are left out because they have their own alert."""
    return lambda f: f["notable"] in categories and f["kind"] not in ("police", "military")


def title(rule: str, f: dict[str, Any]) -> str:
    """First line of the notification."""
    craft = "helicopter" if f["heli"] else "aircraft"
    if rule == ALERT_NOTABLE:
        return f"{'Air ambulance' if f['notable'] == 'Flying Doctors' else f['notable']} overhead"
    if rule == ALERT_EMERGENCY:
        return f"Emergency {craft} overhead"
    return f"{f['kind'].title()} {craft} overhead"


def tracked(label: str, f: dict[str, Any]) -> tuple[str, str]:
    """Title and text for a tracked aircraft that has shown up again."""
    if not f.get("ground"):
        return f"Tracked: {label} is back", message("tracked", f)
    where = "No position yet." if f["miles"] is None else f"{f['miles']} miles away."
    return (f"Tracked: {label} is active, on the ground",
            f"{f['flight']}, {f['who']}. {f['type'] or 'Type unknown'}. Your receiver hears it on the ground. {where}")


def message(rule: str, f: dict[str, Any]) -> str:
    """Second line of the notification."""
    parts = [f"{f['flight']}, {f['who']}. {f['type'] or 'Type unknown'}."]
    if rule == ALERT_EMERGENCY:
        meaning = {"7500": "hijack", "7700": "general emergency"}.get(f["squawk"], "emergency")
        parts.append(f"Squawk {f['squawk'] or 'none'} ({meaning}).")
    height = f"{f['alt_ft']:,} ft" if isinstance(f["alt_ft"], (int, float)) else "height unknown"
    speed = f"{f['mph']} mph" if isinstance(f["mph"], (int, float)) else "speed unknown"
    parts.append(f"{f['miles']} miles away, {height}, {speed}.")
    return " ".join(parts)


class Alerter:
    """Sends an alert when a new matching aircraft comes inside the alert distance."""

    def __init__(self, hass: HomeAssistant, entry: SkyAboveEntry) -> None:
        """Read the options."""
        self.hass, self.entry, self.coordinator = hass, entry, entry.runtime_data
        categories = entry.options.get(CONF_CATEGORIES, DEFAULT_CATEGORIES)
        self.rules: dict[str, tuple[str, Callable[[dict[str, Any]], bool]]] = {
            "police": (ALERT_POLICE_MILITARY, lambda f: f["kind"] == "police"),
            "military": (ALERT_POLICE_MILITARY, lambda f: f["kind"] == "military"),
            "emergency": (ALERT_EMERGENCY, is_emergency),
            "notable": (ALERT_NOTABLE, notable_test(categories)),
        }
        self.inside: dict[str, set[str]] | None = None
        self.sent: dict[str, float] = {}

    @callback
    def check(self) -> None:
        """Runs after every refresh."""
        data = self.coordinator.data
        if not data or data.get("error") or not self.coordinator.last_update_success:
            return
        for label, f in self.coordinator.tracker.arrivals(data["radius_nm"]):
            self.entry.async_create_task(self.hass, self.send(*tracked(label, f), f["photo"]))
        matches = {name: near(self.coordinator, test) for name, (_, test) in self.rules.items()}
        before, self.inside = self.inside, {n: {f["hex"] for f in fl} for n, fl in matches.items()}
        if before is None:
            return  # just started: what is already overhead is not news
        now = time.monotonic()
        for name, flights in matches.items():
            alert = self.rules[name][0]
            new = [f for f in flights if f["hex"] not in before[name]]
            if not new or not self.coordinator.alerts_on[alert]:
                continue
            if now - self.sent.get(name, -WAIT) < WAIT:
                continue
            self.sent[name] = now
            f = new[0]
            self.entry.async_create_task(self.hass, self.send(title(alert, f), message(alert, f), f["photo"]))

    async def send(self, heading: str, text: str, photo: str = "") -> None:
        """Send to every chosen phone. One that fails does not stop the others."""
        url = self.entry.options.get(CONF_URL, DEFAULT_URL)
        data: dict[str, Any] = {"url": url, "clickAction": url, "ttl": 0, "priority": "high"}
        if photo:
            data["image"] = photo
        for target in self.entry.options.get(CONF_NOTIFY, []):
            service = target.removeprefix("notify.")
            try:
                await self.hass.services.async_call(
                    "notify", service, {"title": heading, "message": text, "data": data}, blocking=True)
            except Exception as err:  # noqa: BLE001 - any notify platform can raise anything
                _LOGGER.warning("Could not send the alert to notify.%s: %s", service, err)
