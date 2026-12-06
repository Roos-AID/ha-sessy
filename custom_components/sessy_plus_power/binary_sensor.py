"""Binary sensors for every boolean in the response (e.g. sessy.operating_state.*)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SessyPlusPowerConfigEntry
from .entity import SessyPlusPowerEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SessyPlusPowerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def _add_new() -> None:
        flat: dict[str, Any] = (coordinator.data or {}).get("flat", {})
        new = [
            SessyPlusBinarySensor(coordinator, key)
            for key, value in flat.items()
            if key not in known and isinstance(value, bool)
        ]
        known.update(e.key for e in new)
        if new:
            async_add_entities(new)

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))


class SessyPlusBinarySensor(SessyPlusPowerEntity, BinarySensorEntity):
    @property
    def is_on(self) -> bool | None:
        value = self.raw_value
        return value if isinstance(value, bool) else None
