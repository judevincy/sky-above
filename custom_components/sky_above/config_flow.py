"""Setup and options screens."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector as sel

from . import legacy
from .const import (
    ALERTS,
    ALERT_EMERGENCY,
    ALERT_POLICE_MILITARY,
    CONF_ALERT_MILES,
    CONF_ALERTS,
    CONF_CATEGORIES,
    CONF_NOTIFY,
    CONF_RADIUS,
    CONF_SWITCH_OLD,
    CONF_URL,
    DEFAULT_ALERT_MILES,
    DEFAULT_CATEGORIES,
    DEFAULT_RADIUS,
    DEFAULT_URL,
    DOMAIN,
)

SKIP = {"notify", "persistent_notification", "send_message"}


def phones(hass: HomeAssistant, chosen: list[str]) -> sel.SelectSelector:
    """Every notify action, including groups. Ones already chosen stay in the list."""
    found = {f"notify.{s}" for s in hass.services.async_services_for_domain("notify") if s not in SKIP}
    return sel.SelectSelector(sel.SelectSelectorConfig(
        options=sorted(found | set(chosen)), multiple=True, mode=sel.SelectSelectorMode.DROPDOWN))


def alerts_selector() -> sel.SelectSelector:
    """The kinds of alert."""
    return sel.SelectSelector(sel.SelectSelectorConfig(
        options=list(ALERTS), multiple=True, mode=sel.SelectSelectorMode.LIST, translation_key="alerts"))


class SkyAboveConfigFlow(ConfigFlow, domain=DOMAIN):
    """Adds Sky Above, and takes over from the older version if it is there."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The one setup screen."""
        old = await legacy.async_find(self.hass)
        errors: dict[str, str] = {}
        if user_input is not None:
            switched = bool(user_input.get(CONF_SWITCH_OLD) and old.file)
            if switched:
                try:
                    await self.hass.async_add_executor_job(legacy.switch_off, old.file)
                except OSError:
                    errors["base"] = "rename_failed"
            if not errors:
                chosen = user_input.get(CONF_ALERTS, [])
                return self.async_create_entry(
                    title="Sky Above",
                    data={
                        CONF_RADIUS: old.radius or DEFAULT_RADIUS,
                        CONF_ALERT_MILES: user_input[CONF_ALERT_MILES],
                        CONF_ALERTS: {a: a in chosen for a in ALERTS},
                        CONF_SWITCH_OLD: switched,
                    },
                    options={CONF_NOTIFY: user_input.get(CONF_NOTIFY, []), CONF_URL: DEFAULT_URL,
                             CONF_CATEGORIES: DEFAULT_CATEGORIES},
                )

        on = [a for a in ALERTS if old.alerts.get(a)] if old.active else [ALERT_POLICE_MILITARY, ALERT_EMERGENCY]
        shown = user_input or {CONF_NOTIFY: old.notify, CONF_ALERTS: on,
                               CONF_ALERT_MILES: old.alert_miles or DEFAULT_ALERT_MILES}
        fields: dict[Any, Any] = {
            vol.Optional(CONF_NOTIFY, default=shown.get(CONF_NOTIFY, [])): phones(self.hass, old.notify),
            vol.Optional(CONF_ALERTS, default=shown.get(CONF_ALERTS, [])): alerts_selector(),
            vol.Required(CONF_ALERT_MILES, default=shown[CONF_ALERT_MILES]): sel.NumberSelector(
                sel.NumberSelectorConfig(min=1, max=50, step=1, unit_of_measurement="mi",
                                         mode=sel.NumberSelectorMode.BOX)),
        }
        step = "user"
        if old.active:
            step = "switch" if old.file else "switch_by_hand"
        if old.active and old.file:
            fields[vol.Required(CONF_SWITCH_OLD, default=True)] = sel.BooleanSelector()
        return self.async_show_form(
            step_id=step, data_schema=vol.Schema(fields), errors=errors,
            description_placeholders={"extras": ", ".join(old.extras) or "-"})

    async def async_step_switch(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Same screen, with the older version found."""
        return await self.async_step_user(user_input)

    async def async_step_switch_by_hand(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Same screen, when the older files hold other things too."""
        return await self.async_step_user(user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Settings behind the Configure button."""
        return SkyAboveOptionsFlow()


class SkyAboveOptionsFlow(OptionsFlow):
    """Phones, categories and the page an alert opens."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The one options screen."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        o = self.config_entry.options
        categories = o.get(CONF_CATEGORIES, DEFAULT_CATEGORIES)
        try:
            known = await self.hass.async_add_executor_job(
                self.config_entry.runtime_data.known_categories)
        except AttributeError:  # not running yet
            known = []
        return self.async_show_form(step_id="init", data_schema=vol.Schema({
            vol.Optional(CONF_NOTIFY, default=o.get(CONF_NOTIFY, [])): phones(self.hass, o.get(CONF_NOTIFY, [])),
            vol.Optional(CONF_CATEGORIES, default=categories): sel.SelectSelector(sel.SelectSelectorConfig(
                options=sorted(set(known) | set(categories) | set(DEFAULT_CATEGORIES)), multiple=True,
                mode=sel.SelectSelectorMode.DROPDOWN)),
            vol.Required(CONF_URL, default=o.get(CONF_URL, DEFAULT_URL)): sel.TextSelector(),
        }))
