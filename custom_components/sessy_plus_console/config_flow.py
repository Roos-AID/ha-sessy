"""Config flow: host, username and password of the Sessy Plus."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .console import ConsoleAuthError, ConsoleError, SessyConsole, normalize_host
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

_PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


class SessyConsoleConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a Sessy Plus, or change its address or login."""

    VERSION = 1

    async def _async_test(self, data: dict[str, Any]) -> dict[str, str]:
        console = SessyConsole(
            async_get_clientsession(self.hass),
            data[CONF_HOST],
            data[CONF_USERNAME],
            data[CONF_PASSWORD],
        )
        try:
            await console.async_get_firmware()
        except ConsoleAuthError:
            return {"base": "invalid_auth"}
        except ConsoleError as err:
            _LOGGER.warning("Sessy console test failed: %s", err)
            return {"base": "cannot_connect"}
        return {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {**user_input, CONF_HOST: normalize_host(user_input[CONF_HOST])}
            self._async_abort_entries_match({CONF_HOST: data[CONF_HOST]})
            errors = await self._async_test(data)
            if not errors:
                return self.async_create_entry(
                    title=f"Sessy Plus {data[CONF_HOST].split('://', 1)[1]}", data=data
                )
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_USERNAME): str,
                vol.Required(CONF_PASSWORD): _PASSWORD,
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {
                CONF_HOST: normalize_host(user_input[CONF_HOST]),
                CONF_USERNAME: user_input[CONF_USERNAME],
                # An empty password field keeps the stored password.
                CONF_PASSWORD: user_input.get(CONF_PASSWORD)
                or entry.data[CONF_PASSWORD],
            }
            errors = await self._async_test(data)
            if not errors:
                return self.async_update_reload_and_abort(entry, data=data)
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_USERNAME): str,
                vol.Optional(CONF_PASSWORD): _PASSWORD,
            }
        )
        suggested = user_input or {
            CONF_HOST: entry.data[CONF_HOST],
            CONF_USERNAME: entry.data[CONF_USERNAME],
        }
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(schema, suggested),
            errors=errors,
        )
