"""Shared entity base."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SessyPlusPowerCoordinator


class SessyPlusPowerEntity(CoordinatorEntity[SessyPlusPowerCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: SessyPlusPowerCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self.key = key
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{key}"
        self._attr_name = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name=entry.title,
            manufacturer="Charged",
            model="Sessy Plus",
            configuration_url=coordinator.api.base_url,
        )

    @property
    def raw_value(self):
        return (self.coordinator.data or {}).get("flat", {}).get(self.key)

    @property
    def available(self) -> bool:
        return super().available and self.key in (self.coordinator.data or {}).get("flat", {})
