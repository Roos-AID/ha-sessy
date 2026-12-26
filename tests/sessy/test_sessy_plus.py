"""Tests for the Sessy Plus support in the Sessy integration."""

import pytest
import voluptuous as vol
from aiohttp.test_utils import TestServer
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.sessy.const import DOMAIN
from custom_components.sessy.sessyplus import total_energy, total_setpoint

from .fake_plus import FakePlus

PREFIX = "sensor.sessy_stes_"


@pytest.fixture(autouse=True)
def _setup(enable_custom_integrations, socket_enabled):
    yield


@pytest.fixture
async def setup_plus(hass):
    """Return a function that sets up the integration for a fake device"""
    running = []

    async def setup(plus):
        server = TestServer(plus.app())
        await server.start_server()
        entry = MockConfigEntry(
            domain=DOMAIN,
            unique_id="STESTPLUS",
            data={
                "host": f"{server.host}:{server.port}",
                "username": "STESTPLUS",
                "password": "secret",
            },
        )
        entry.add_to_hass(hass)
        running.append((entry, server))
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        (device,) = dr.async_entries_for_config_entry(
            dr.async_get(hass), entry.entry_id
        )
        return entry, device.id

    yield setup
    for entry, server in running:
        await hass.config_entries.async_unload(entry.entry_id)
        await server.close()


def _state(hass, name):
    state = hass.states.get(PREFIX + name)
    assert state is not None, name
    return float(state.state)


async def test_energy_counters(hass, setup_plus):
    await setup_plus(FakePlus())
    assert _state(hass, "charged_energy") == pytest.approx(98.650)
    assert _state(hass, "discharged_energy") == pytest.approx(80.909)
    assert _state(hass, "inverter_1_charged_energy") == pytest.approx(44.779)
    assert _state(hass, "inverter_3_discharged_energy") == pytest.approx(19.472)
    assert _state(hass, "solar_energy") == pytest.approx(11.649)
    assert _state(hass, "solar_1_energy") == pytest.approx(11.643)
    attributes = hass.states.get(PREFIX + "charged_energy").attributes
    assert attributes["device_class"] == "energy"
    assert attributes["state_class"] == "total_increasing"
    assert attributes["unit_of_measurement"] == "kWh"


async def test_older_firmware_without_energy_counters(hass, setup_plus):
    plus = FakePlus(energy=False, setpoint_key="total_setpoint")
    plus.setpoints = {0: -500, 1: -500, 2: -500}
    await setup_plus(plus)
    assert hass.states.get(PREFIX + "charged_energy") is None
    assert _state(hass, "power_setpoint") == -1500


@pytest.mark.parametrize("report_total", [True, False])
async def test_power_setpoint(hass, setup_plus, report_total):
    plus = FakePlus()
    plus.report_total = report_total
    plus.setpoints = {0: -1000, 1: -900, 2: -800}
    await setup_plus(plus)
    assert _state(hass, "power_setpoint") == -2700
    assert float(hass.states.get("number.sessy_stes_power_setpoint").state) == -2700


async def test_pv_current_and_phase_enabled(hass, setup_plus):
    await setup_plus(FakePlus())
    assert _state(hass, "solar_1_current") == pytest.approx(-0.538)
    assert _state(hass, "inverter_1_phase") == 3
    assert _state(hass, "inverter_3_phase") == 1


async def test_set_phase_setpoints(hass, setup_plus):
    plus = FakePlus()
    _, device_id = await setup_plus(plus)
    data = {"device_id": device_id, "phase_1": -100, "phase_2": 200, "phase_3": 0}
    await hass.services.async_call(DOMAIN, "set_phase_setpoints", data, blocking=True)
    # One request, with every phase sent to the inverter that is on it
    assert len(plus.posts) == 1
    path, body = plus.posts[0]
    assert path == "api/v1/power/setpoint"
    assert {i["inverter_index"]: i["setpoint"] for i in body["distributed"]} == {
        0: 0,
        1: 200,
        2: -100,
    }
    assert _state(hass, "power_setpoint") == 100


async def test_set_phase_setpoints_rejected(hass, setup_plus):
    plus = FakePlus()
    entry, device_id = await setup_plus(plus)
    data = {"device_id": device_id, "phase_1": 0, "phase_2": 0, "phase_3": 0}

    async def call(**changes):
        await hass.services.async_call(
            DOMAIN, "set_phase_setpoints", data | changes, blocking=True
        )

    with pytest.raises(vol.Invalid):
        await call(phase_1=2501)
    with pytest.raises(ServiceValidationError):
        await call(device_id="unknown")
    plus.phases[0] = 1
    for coordinator in entry.runtime_data.coordinators.values():
        await coordinator.async_refresh()
    with pytest.raises(HomeAssistantError):
        await call()
    assert plus.posts == []


def test_totals_with_missing_values():
    assert total_setpoint(None) is None
    assert total_setpoint({"total_setpoint_power": 0, "inverters": []}) == 0
    meters = {"inverter1": {"import_wh": 1}, "inverter2": {"import_wh": None}}
    assert total_energy(meters, "import_wh") is None
    assert total_energy({}, "import_wh") is None
