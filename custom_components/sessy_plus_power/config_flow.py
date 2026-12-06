"""Config flow: host + optional username/password, options for polling/logging."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_SCAN_INTERVAL, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SessyPlusAuthError, SessyPlusError, SessyPlusPowerApi, normalize_host
from .const import CONF_LOG_INFO, DEFAULT_SCAN_INTERVAL, DOMAIN, MIN_SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


class SessyPlusPowerConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = normalize_host(user_input[CONF_HOST])
            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()
            api = SessyPlusPowerApi(
                async_get_clientsession(self.hass),
                host,
                user_input.get(CONF_USERNAME),
                user_input.get(CONF_PASSWORD),
            )
            try:
                data, raw = await api.get_power_status()
            except SessyPlusAuthError:
                errors["base"] = "invalid_auth"
            except SessyPlusError as err:
                _LOGGER.warning("Sessy Plus test request failed: %s", err)
                errors["base"] = "cannot_connect"
            else:
                if "sessy" not in data:
                    _LOGGER.warning("Unexpected power status response: %s", raw)
                    errors["base"] = "unexpected_response"
                else:
                    _LOGGER.info("Sessy Plus power status test OK: %s", raw)
                    return self.async_create_entry(
                        title=f"Sessy Plus {host.split('://', 1)[1]}",
                        data={**user_input, CONF_HOST: host},
                    )

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=(user_input or {}).get(CONF_HOST, "")): str,
                vol.Optional(CONF_USERNAME, default=(user_input or {}).get(CONF_USERNAME, "")): str,
                vol.Optional(CONF_PASSWORD, default=""): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return SessyPlusPowerOptionsFlow()


class SessyPlusPowerOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=3600)),
                vol.Required(CONF_LOG_INFO, default=options.get(CONF_LOG_INFO, False)): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
