"""Diagnostics download: the last raw response."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from . import SessyPlusPowerConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SessyPlusPowerConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    return {
        "config": async_redact_data(dict(entry.data), {CONF_USERNAME, CONF_PASSWORD}),
        "options": dict(entry.options),
        "url": coordinator.api.url,
        "power_status": (coordinator.data or {}).get("raw"),
        "energy_status": (coordinator.data or {}).get("energy_raw"),
    }
