"""Sessy Plus Power Status: shows and logs GET /api/v2/power/status."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL,
    CONF_USERNAME,
    Platform,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SessyPlusPowerApi
from .const import DEFAULT_SCAN_INTERVAL
from .coordinator import SessyPlusPowerCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]

type SessyPlusPowerConfigEntry = ConfigEntry[SessyPlusPowerCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: SessyPlusPowerConfigEntry) -> bool:
    api = SessyPlusPowerApi(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data.get(CONF_USERNAME),
        entry.data.get(CONF_PASSWORD),
    )
    coordinator = SessyPlusPowerCoordinator(
        hass,
        entry,
        api,
        entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: SessyPlusPowerConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: SessyPlusPowerConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
