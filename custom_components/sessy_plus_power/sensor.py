"""Sensors created dynamically from every non-boolean value in the response."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfEnergy,
    EntityCategory,
    MATCH_ALL,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import SessyPlusPowerConfigEntry
from .coordinator import SessyPlusPowerCoordinator
from .entity import SessyPlusPowerEntity

# (device_class, native unit, suggested unit, divisor) per last key segment.
# Units as observed on Sessy Plus firmware 5.3.5: mV, mA, mHz, W, %.
_UNIT_RULES: dict[str, tuple] = {
    "state_of_charge": (SensorDeviceClass.BATTERY, PERCENTAGE, None, 1),
    "pack_voltage": (SensorDeviceClass.VOLTAGE, UnitOfElectricPotential.MILLIVOLT, UnitOfElectricPotential.VOLT, 1),
    "phase_voltage": (SensorDeviceClass.VOLTAGE, UnitOfElectricPotential.MILLIVOLT, UnitOfElectricPotential.VOLT, 1),
    "current": (SensorDeviceClass.CURRENT, UnitOfElectricCurrent.MILLIAMPERE, UnitOfElectricCurrent.AMPERE, 1),
    "pv_current": (SensorDeviceClass.CURRENT, UnitOfElectricCurrent.MILLIAMPERE, UnitOfElectricCurrent.AMPERE, 1),
    "frequency": (SensorDeviceClass.FREQUENCY, UnitOfFrequency.HERTZ, None, 1000),
}


def _rule_for(key: str) -> tuple | None:
    if key.endswith("_wh"):
        return (SensorDeviceClass.ENERGY, UnitOfEnergy.WATT_HOUR, UnitOfEnergy.KILO_WATT_HOUR, 1)
    parts = [p for p in key.split(".") if not p.isdigit()]
    last = parts[-1] if parts else key
    if last in _UNIT_RULES:
        return _UNIT_RULES[last]
    if "power" in last or "setpoint" in last:
        return (SensorDeviceClass.POWER, UnitOfPower.WATT, None, 1)
    return None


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
            SessyPlusValueSensor(coordinator, key)
            for key, value in flat.items()
            if key not in known and not isinstance(value, bool)
        ]
        known.update(e.key for e in new)
        if new:
            async_add_entities(new)

    async_add_entities([SessyPlusRawSensor(coordinator)])
    _add_new()
    # Fields that appear later (e.g. a nullable setpoint, new firmware) get added too.
    entry.async_on_unload(coordinator.async_add_listener(_add_new))


class SessyPlusValueSensor(SessyPlusPowerEntity, SensorEntity):
    """One JSON value."""

    def __init__(self, coordinator: SessyPlusPowerCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._divisor = 1
        rule = _rule_for(key)
        value = self.raw_value
        if rule and (value is None or isinstance(value, (int, float))):
            device_class, unit, suggested, self._divisor = rule
            self._attr_device_class = device_class
            self._attr_native_unit_of_measurement = unit
            self._attr_suggested_unit_of_measurement = suggested
            self._attr_state_class = (
                SensorStateClass.TOTAL_INCREASING
                if device_class == SensorDeviceClass.ENERGY
                else SensorStateClass.MEASUREMENT
            )
        elif isinstance(value, (int, float)):
            self._attr_state_class = SensorStateClass.MEASUREMENT
        if key.endswith((".index", ".phase")):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_state_class = None

    @property
    def native_value(self):
        value = self.raw_value
        if isinstance(value, (int, float)) and self._divisor != 1:
            return value / self._divisor
        if isinstance(value, str) and len(value) > 255:
            return value[:255]
        return value


class SessyPlusRawSensor(SessyPlusPowerEntity, SensorEntity):
    """Timestamp of last successful poll; the full JSON is in the attributes."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _unrecorded_attributes = frozenset({MATCH_ALL})
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: SessyPlusPowerCoordinator) -> None:
        super().__init__(coordinator, "_raw")
        self._attr_name = "Status (raw)"
        self._last: datetime | None = dt_util.utcnow()

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success

    @callback
    def _handle_coordinator_update(self) -> None:
        self._last = dt_util.utcnow()
        super()._handle_coordinator_update()

    @property
    def native_value(self) -> datetime | None:
        return self._last

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        return {"power_status": data.get("raw"), "energy_status": data.get("energy_raw")}
