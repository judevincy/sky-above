"""Aircraft and flights the user picked on the radar. An alert is sent when one shows up again."""

from __future__ import annotations

import time
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.storage import Store

from .const import CONF_NOTIFY, DOMAIN

AIRCRAFT, FLIGHT = "aircraft", "flight"
GONE = 600  # out of range this long before it counts as coming back
MOST = 50
STORE = f"{DOMAIN}.tracked"

FIELDS = {
    vol.Required("kind"): vol.In([AIRCRAFT, FLIGHT]),
    vol.Required("id"): vol.All(str, vol.Strip, vol.Length(min=2, max=12)),
}
TRACK = vol.Schema({**FIELDS, vol.Optional("label", default=""): vol.All(str, vol.Strip, vol.Length(max=60))})
UNTRACK = vol.Schema(FIELDS)


def key_of(kind: str, value: str) -> tuple[str, str]:
    """The same aircraft or flight always gives the same key."""
    value = value.strip()
    return kind, value.lower() if kind == AIRCRAFT else value.upper()


class Tracker:
    """Remembers the picks and notices when one of them comes into range."""

    def __init__(self, hass: HomeAssistant, coordinator: Any) -> None:
        """Nothing is picked until load() has run."""
        self.hass, self.coordinator = hass, coordinator
        self.store: Store[list[dict[str, str]]] = Store(hass, 1, STORE)
        self.items: dict[tuple[str, str], str] = {}
        self.seen: dict[tuple[str, str], float] = {}
        self.checked: float | None = None
        self.radius: float | None = None

    async def load(self) -> None:
        """Read the picks from disk."""
        for i in await self.store.async_load() or []:
            self.items[key_of(i["kind"], i["id"])] = i["label"]
        self.changed()

    @callback
    def changed(self) -> None:
        """These aircraft stay in the list even when many others are nearer."""
        self.coordinator.radar.keep = {(kind, value) for kind, value in self.items}

    def listing(self) -> list[dict[str, str]]:
        """For the card and for the file."""
        return [{"kind": k, "id": v, "label": label} for (k, v), label in self.items.items()]

    async def _save(self) -> None:
        self.changed()
        await self.store.async_save(self.listing())
        self.coordinator.async_update_listeners()

    async def add(self, kind: str, value: str, label: str) -> None:
        """Pick one."""
        key = key_of(kind, value)
        if key not in self.items and len(self.items) >= MOST:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="too_many",
                                         translation_placeholders={"most": str(MOST)})
        self.items[key] = label or key[1].upper()
        if any(key in keys(f) for f in self._here()):
            self.seen[key] = time.monotonic()  # already here, so wait until it has left
        await self._save()

    async def remove(self, kind: str, value: str) -> None:
        """Drop one. No complaint if it is not there."""
        key = key_of(kind, value)
        self.items.pop(key, None)
        self.seen.pop(key, None)
        await self._save()

    def _here(self) -> list[dict[str, Any]]:
        """In the air, then what the user's own receiver hears on the ground."""
        data = self.coordinator.data or {}
        return [*self.coordinator.flights, *({**f, "ground": True} for f in data.get("ground", []))]

    @callback
    def arrivals(self, radius: float) -> list[tuple[str, dict[str, Any]]]:
        """Picks that have come back since the last good refresh, one entry for each aircraft."""
        now = time.monotonic()
        # after a start, a long outage or a wider range, what shows up may have been there all along
        blind = self.checked is None or now - self.checked > GONE or radius > (self.radius or 0)
        self.checked, self.radius = now, radius
        found = []
        for f in self._here():
            hits = [k for k in keys(f) if k in self.items]
            fresh = [k for k in hits if now - self.seen.get(k, -GONE) >= GONE]
            for k in hits:
                self.seen[k] = now
            # both the aircraft and its flight can be picked: that is still one alert
            if hits and len(fresh) == len(hits) and not blind:
                found.append((self.items[fresh[0]], f))
        return found


def keys(f: dict[str, Any]) -> list[tuple[str, str]]:
    """What a radar entry can be picked by."""
    return [key_of(AIRCRAFT, f["hex"]), key_of(FLIGHT, f["flight"])]


@callback
def async_setup_actions(hass: HomeAssistant) -> None:
    """The card uses these two actions. Automations can too."""

    def tracker() -> Tracker:
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            if entry.runtime_data is not None:
                return entry.runtime_data.tracker
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_running")

    async def track(call: ServiceCall) -> None:
        t = tracker()
        if not t.coordinator.config_entry.options.get(CONF_NOTIFY):
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_phones")
        if call.data["kind"] == AIRCRAFT and call.data["id"].startswith("~"):
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_fixed_id")
        await t.add(call.data["kind"], call.data["id"], call.data["label"])

    async def untrack(call: ServiceCall) -> None:
        await tracker().remove(call.data["kind"], call.data["id"])

    hass.services.async_register(DOMAIN, "track", track, TRACK)
    hass.services.async_register(DOMAIN, "untrack", untrack, UNTRACK)
