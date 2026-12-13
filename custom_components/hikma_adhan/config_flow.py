"""Config and options flow for Hikma Adhan."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback

from .const import (
    CONF_IQAMA_ASR,
    CONF_IQAMA_DHUHR,
    CONF_IQAMA_FAJR,
    CONF_IQAMA_ISHA,
    CONF_IQAMA_MAGHRIB,
    CONF_JUMUA_TIME,
    CONF_PREPARATION,
    DEFAULT_OPTIONS,
    DOMAIN,
    NAME,
)

MINUTES = vol.All(vol.Coerce(int), vol.Range(min=0, max=120))


class HikmaAdhanConfigFlow(ConfigFlow, domain=DOMAIN):
    """Single-instance setup."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title=NAME, data={}, options=dict(DEFAULT_OPTIONS))
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return HikmaAdhanOptionsFlow()


class HikmaAdhanOptionsFlow(OptionsFlow):
    """Iqama offsets, jumu'a time and preparation time."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            jumua = str(user_input.get(CONF_JUMUA_TIME, "")).strip()
            if jumua and not _valid_hhmm(jumua):
                errors[CONF_JUMUA_TIME] = "invalid_time"
            else:
                user_input[CONF_JUMUA_TIME] = jumua
                return self.async_create_entry(data=user_input)

        current = {**DEFAULT_OPTIONS, **self.config_entry.options}
        schema = vol.Schema(
            {
                vol.Required(CONF_IQAMA_FAJR, default=current[CONF_IQAMA_FAJR]): MINUTES,
                vol.Required(CONF_IQAMA_DHUHR, default=current[CONF_IQAMA_DHUHR]): MINUTES,
                vol.Required(CONF_IQAMA_ASR, default=current[CONF_IQAMA_ASR]): MINUTES,
                vol.Required(CONF_IQAMA_MAGHRIB, default=current[CONF_IQAMA_MAGHRIB]): MINUTES,
                vol.Required(CONF_IQAMA_ISHA, default=current[CONF_IQAMA_ISHA]): MINUTES,
                vol.Optional(CONF_JUMUA_TIME, default=current[CONF_JUMUA_TIME]): str,
                vol.Required(CONF_PREPARATION, default=current[CONF_PREPARATION]): MINUTES,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)


def _valid_hhmm(value: str) -> bool:
    try:
        hours, minutes = (int(x) for x in value.split(":"))
    except ValueError:
        return False
    return 0 <= hours < 24 and 0 <= minutes < 60
