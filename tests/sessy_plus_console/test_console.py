"""Tests for the Sessy Plus Console integration."""

from unittest.mock import patch

import pytest
from aiohttp.test_utils import TestServer
from homeassistant.components.frontend import DATA_PANELS
from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.sessy_plus_console.console import (
    clean_output,
    parse_error_log,
    parse_output,
)
from custom_components.sessy_plus_console.const import COMMAND_GROUPS, DOMAIN, PANEL_URL

from .fake_console import LOG_LINE, PASSWORD, REPLIES, USERNAME, create_app


@pytest.fixture(autouse=True)
def _setup(enable_custom_integrations, socket_enabled):
    with (
        patch("custom_components.sessy_plus_console.console.QUIET_TIME", 0.1),
        patch("custom_components.sessy_plus_console.console.FIRST_REPLY_TIMEOUT", 0.3),
    ):
        yield


@pytest.fixture
async def device():
    server = TestServer(create_app())
    await server.start_server()
    yield server
    await server.close()


async def _add_entry(hass, server, password=PASSWORD):
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Sessy",
        data={
            "host": f"http://127.0.0.1:{server.port}",
            "username": USERNAME,
            "password": password,
        },
    )
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, "http", {})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _read(client, entry_id, group="bms", **extra):
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/read", "entry_id": entry_id, "group": group, **extra}
    )
    return await client.receive_json()


def test_parse_values():
    rows = {
        row["name"]: row
        for row in parse_output(
            clean_output("MCU " + LOG_LINE + REPLIES["ns_device_info 1"])
        )
    }
    assert rows["Errors"]["value"] == "0x0"
    assert rows["Hardware serial"]["value"] == "00-00-000-001"
    assert (rows["Phase 1"]["value"], rows["Phase 1"]["unit"]) == (238.041, "V")
    assert (rows["MCU temp"]["value"], rows["MCU temp"]["unit"]) == (54.435, "°C")
    assert rows["Fan 0 rpm"]["value"] == "2006, min: 0%, max: 100%"


def test_parse_pack():
    rows = parse_output(REPLIES["bms_pack_data"])
    by_name = {row["name"]: row for row in rows}
    assert {row["pack"] for row in rows} == {0}
    assert by_name["Error bits"]["value"] == "0 0 0 0 0 0"
    assert by_name["Pack serial numbers"]["value"] == "Wx000001, Wx000002"
    assert by_name["Cell voltage 47"]["unit"] == "V"
    assert by_name["Pack temp 0"]["value"] == 20.66


def test_parse_error_log():
    entries = parse_error_log(REPLIES["errors"] + "something else\n")
    assert len(entries) == 5
    assert entries[2] == {
        "date": "2026-12-26",
        "time": "13:43:46",
        "source": "network_switch",
        "message": "Failed to get network switch data, from reg: 0x4117, "
        "with error: AB_TIMEOUT",
    }
    assert (entries[1]["date"], entries[1]["source"]) == (None, "network_time")
    assert entries[4]["message"] == "something else"
    assert parse_error_log("\n") == []


@pytest.mark.parametrize("group", COMMAND_GROUPS)
async def test_only_the_asked_group_is_read(hass, device, hass_ws_client, group):
    entry = await _add_entry(hass, device)
    assert PANEL_URL in hass.data[DATA_PANELS]
    assert device.app["received"] == []

    message = await _read(await hass_ws_client(hass), entry.entry_id, group)
    assert message["success"]
    assert message["result"]["firmware"] == "998.1120.4"
    commands = message["result"]["commands"]
    assert device.app["received"] == list(COMMAND_GROUPS[group])
    assert {name: data["raw"] for name, data in commands.items()} == {
        name: REPLIES[name] for name in COMMAND_GROUPS[group]
    }
    assert all(data["error"] is None for data in commands.values())


@pytest.mark.parametrize("firmware", ["998.1120.5", "998.1120.40", ""])
async def test_unsupported_firmware_does_not_open_console(
    hass, hass_ws_client, firmware
):
    server = TestServer(create_app(firmware=firmware))
    await server.start_server()
    entry = await _add_entry(hass, server)
    message = await _read(await hass_ws_client(hass), entry.entry_id)
    assert message["result"] == {
        "supported": False,
        "firmware": firmware,
        "supported_firmware": ["998.1120.4"],
    }
    assert server.app["opened"] == []
    await server.close()


async def test_caller_cannot_pass_a_command(hass, device, hass_ws_client):
    entry = await _add_entry(hass, device)
    client = await hass_ws_client(hass)
    assert not (await _read(client, entry.entry_id, command="nvs_set"))["success"]
    assert not (await _read(client, entry.entry_id, group="nvs_set"))["success"]
    assert device.app["received"] == []


async def test_admin_only(hass, device, hass_ws_client, hass_read_only_access_token):
    entry = await _add_entry(hass, device)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    message = await _read(client, entry.entry_id)
    assert message["error"]["code"] == "unauthorized"
    assert device.app["received"] == []


async def test_wrong_password_and_offline(hass, device, hass_ws_client):
    entry = await _add_entry(hass, device, password="wrong")
    client = await hass_ws_client(hass)
    assert (await _read(client, entry.entry_id))["error"]["code"] == "invalid_auth"
    await device.close()
    assert (await _read(client, entry.entry_id))["error"]["code"] == "cannot_connect"


async def test_missing_reply_keeps_the_rest(hass, hass_ws_client):
    replies = {"bms_pack_data": REPLIES["bms_pack_data"]}
    server = TestServer(create_app(replies))
    await server.start_server()
    entry = await _add_entry(hass, server)
    client = await hass_ws_client(hass)
    commands = (await _read(client, entry.entry_id))["result"]["commands"]
    assert commands["bms_stats"]["error"] == "no_data"
    assert commands["bms_pack_data"]["raw"] == REPLIES["bms_pack_data"]
    commands = (await _read(client, entry.entry_id, "errors"))["result"]["commands"]
    assert commands["errors"] == {"entries": [], "raw": "", "error": None}
    await server.close()


async def test_config_flow_and_unload(hass, device):
    assert await async_setup_component(hass, "http", {})
    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    data = {
        "host": f"127.0.0.1:{device.port}",
        "username": USERNAME,
        "password": "wrong",
    }
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], data)
    assert result["errors"] == {"base": "invalid_auth"}
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {**data, "password": PASSWORD}
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    entry = result["result"]

    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_RECONFIGURE, "entry_id": entry.entry_id}
    )
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"host": data["host"], "username": USERNAME}
    )
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.data["password"] == PASSWORD

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert PANEL_URL not in hass.data[DATA_PANELS]
    assert device.app["received"] == []
