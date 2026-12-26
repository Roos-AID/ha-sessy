"""Sessy Plus Console: reads diagnostic console data, only on request."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .console import (
    ConsoleAuthError,
    ConsoleError,
    SessyConsole,
    UnsupportedFirmwareError,
)
from .const import (
    COMMAND_GROUPS,
    DOMAIN,
    PANEL_ELEMENT,
    PANEL_URL,
    STATIC_URL,
    VERSION,
)
from .supported_firmware import SUPPORTED_FIRMWARE

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type SessyConsoleConfigEntry = ConfigEntry[SessyConsole]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the panel files and the websocket commands once."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), False)]
    )
    websocket_api.async_register_command(hass, ws_devices)
    websocket_api.async_register_command(hass, ws_read)
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: SessyConsoleConfigEntry
) -> bool:
    """Prepare the client. Nothing is read until someone presses the button."""
    entry.runtime_data = SessyConsole(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data[CONF_USERNAME],
        entry.data[CONF_PASSWORD],
    )
    if PANEL_URL not in hass.data.get(frontend.DATA_PANELS, {}):
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_URL,
            webcomponent_name=PANEL_ELEMENT,
            sidebar_title="Sessy Console",
            sidebar_icon="mdi:console",
            module_url=f"{STATIC_URL}/panel.js?v={VERSION}",
            require_admin=True,
        )
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: SessyConsoleConfigEntry
) -> bool:
    """Remove the panel together with the last device."""
    others = [
        other
        for other in hass.config_entries.async_loaded_entries(DOMAIN)
        if other.entry_id != entry.entry_id
    ]
    if not others:
        frontend.async_remove_panel(hass, PANEL_URL)
    return True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/devices"})
@websocket_api.require_admin
@callback
def ws_devices(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """List the configured devices for the panel."""
    connection.send_result(
        msg["id"],
        [
            {"entry_id": entry.entry_id, "title": entry.title}
            for entry in hass.config_entries.async_loaded_entries(DOMAIN)
        ],
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/read",
        vol.Required("entry_id"): str,
        vol.Required("group"): vol.In(COMMAND_GROUPS),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_read(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Read one group once. The commands are fixed; the caller cannot pass any."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if (
        entry is None
        or entry.domain != DOMAIN
        or entry.state is not ConfigEntryState.LOADED
    ):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown device")
        return
    console: SessyConsole = entry.runtime_data
    try:
        firmware, commands = await console.async_read(msg["group"])
    except UnsupportedFirmwareError as err:
        connection.send_result(
            msg["id"],
            {
                "supported": False,
                "firmware": err.version,
                "supported_firmware": list(SUPPORTED_FIRMWARE),
            },
        )
        return
    except ConsoleAuthError as err:
        connection.send_error(msg["id"], "invalid_auth", str(err))
        return
    except ConsoleError as err:
        connection.send_error(msg["id"], "cannot_connect", str(err))
        return
    connection.send_result(
        msg["id"],
        {
            "supported": True,
            "firmware": firmware,
            "read_at": dt_util.utcnow().isoformat(),
            "commands": commands,
        },
    )
