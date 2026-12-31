"""Sends the receiver's positions to an open radar once a second.

Only while a card is listening, and straight to that card: the sensor still changes every 20 seconds,
so the history database is not filled with a record every second.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import logging
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN

EVERY = 1.0  # seconds
KEY = f"{DOMAIN}_live"
_LOGGER = logging.getLogger(__name__)


class Live:
    """One reading of the receiver a second, shared by every card that is open."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Nobody is listening yet."""
        self.hass = hass
        self.listeners: set[Callable[[dict[str, Any]], None]] = set()
        self.task: asyncio.Task | None = None

    @callback
    def add(self, send: Callable[[dict[str, Any]], None]) -> Callable[[], None]:
        """Start sending to one card. The function returned stops it."""
        self.listeners.add(send)
        if self.task is None or self.task.done():
            self.task = self.hass.async_create_background_task(self.run(), KEY)

        @callback
        def remove() -> None:
            self.listeners.discard(send)
            if not self.listeners and self.task:
                self.task.cancel()
                self.task = None

        return remove

    async def read(self) -> dict[str, Any] | None:
        """None when there is no receiver to read."""
        for entry in self.hass.config_entries.async_loaded_entries(DOMAIN):
            coordinator = entry.runtime_data
            if coordinator is None or not coordinator.radar.receiver:
                continue
            data = coordinator.data or {}
            known = {f["hex"] for f in [*data.get("flights", []), *data.get("ground", [])]}
            return await self.hass.async_add_executor_job(coordinator.radar.live, *coordinator.home(), known)
        return None

    async def run(self) -> None:
        """Until the last card has gone."""
        while self.listeners:
            try:
                update = await self.read()
            except Exception:  # noqa: BLE001 - one odd reading must not stop the next
                _LOGGER.debug("Could not read the receiver", exc_info=True)
                update = None
            if update is not None:
                for send in list(self.listeners):
                    send(update)
            await asyncio.sleep(EVERY)


@callback
def async_setup(hass: HomeAssistant) -> None:
    """Register what the card subscribes to."""
    hass.data[KEY] = Live(hass)
    websocket_api.async_register_command(hass, subscribe)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/live"})
@callback
def subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Positions from the receiver until the card unsubscribes or its connection closes."""

    @callback
    def send(update: dict[str, Any]) -> None:
        connection.send_message(websocket_api.event_message(msg["id"], update))

    connection.send_result(msg["id"])  # first, as the first positions can follow at once
    connection.subscriptions[msg["id"]] = hass.data[KEY].add(send)
