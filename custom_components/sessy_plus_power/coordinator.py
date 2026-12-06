"""Polling coordinator that fetches and logs /api/v2/power/status."""

from __future__ import annotations

from datetime import timedelta
import json
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SessyPlusAuthError, SessyPlusError, SessyPlusPowerApi
from .const import CONF_LOG_INFO, DOMAIN

_LOGGER = logging.getLogger(__name__)


def flatten(data: Any, prefix: str = "") -> dict[str, Any]:
    """Flatten nested dicts/lists to dotted keys: sessy.inverters.0.power."""
    out: dict[str, Any] = {}
    if isinstance(data, dict):
        for key, value in data.items():
            out.update(flatten(value, f"{prefix}{key}."))
    elif isinstance(data, list):
        for index, value in enumerate(data):
            out.update(flatten(value, f"{prefix}{index}."))
    else:
        out[prefix[:-1]] = data
    return out


class SessyPlusPowerCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetches power status; data = {"raw": dict, "flat": dict}."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api: SessyPlusPowerApi,
        scan_interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {api.base_url}",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.api = api
        self._known_keys: set[str] = set()

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            data, raw_text = await self.api.get_power_status()
        except SessyPlusAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except SessyPlusError as err:
            raise UpdateFailed(str(err)) from err

        flat = flatten(data)
        keys = set(flat)

        # Always available at debug level: the exact body the Sessy returned.
        _LOGGER.debug("GET %s -> %s", self.api.url, raw_text)

        if keys != self._known_keys:
            # First response, or the structure changed (firmware update):
            # log the full response once at INFO so it shows up without debug.
            added = sorted(keys - self._known_keys)
            removed = sorted(self._known_keys - keys)
            _LOGGER.info(
                "Sessy Plus power status structure %s (added: %s, removed: %s): %s",
                "received" if not self._known_keys else "changed",
                added,
                removed,
                json.dumps(data, sort_keys=True),
            )
            self._known_keys = keys
        elif self.config_entry.options.get(CONF_LOG_INFO, False):
            _LOGGER.info("Sessy Plus power status: %s", json.dumps(data, sort_keys=True))

        return {"raw": data, "flat": flat}
