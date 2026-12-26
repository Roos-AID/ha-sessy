"""Fake Sessy console: answers in small pieces, with a log line in between."""

import asyncio

from aiohttp import encode_basic_auth, web

USERNAME = "user"
PASSWORD = "secret"

_SWITCH = """Unit type: 0x10
Hardware serial: 00-00-000-001
Status flags: 0x00787F10
Uptime since boot: 81589 s
Errors: 0x               0
Warnings: 0x               0
Frequency: 50031 mHz
MCU temp: 54435 mC
Phase 1: 238041 mV
Phase 2: 231121 mV
Phase 3: 237234 mV
Line 1-2: 406882 mV
Line 2-3: 406152 mV
Line 3-1: 410687 mV
Solar current L1: 974 mA
Solar current L2: 24 mA
Solar current L3: 30 mA
Solar active power L1: -120 W
Solar active power L2: 0 W
Solar active power L3: 0 W
Fan 0 rpm: 2006, min: 0%, max: 100%
Fan 1 rpm: 2022, min: 0%, max: 100%
Fan 2 rpm: 2135, min: 0%, max: 100%
Fan 3 rpm: 0, min: 0%, max: 100%
Grid directives status: 0x00000000
"""

_INVERTER = """Unit type: 0x20
Hardware serial: 00-00-000-00{index}
Uptime total: 1834254 s
Errors: 0x               0
Warnings: 0x       {warnings}
Frequency: 49950 mHz
MCU temp: 4{index}603 mC
Phase current: 95 mA
Active power: -600 W
Imported energy: 44779 Wh
Battery voltage: 154577 mV
Phase offset setpoint: 0 %
"""

_BMS = """Driver state: BMS_STATE_RUNNING
Error: 0
Lowest cell: 3218 mV
Highest cell: 3225 mV
Total voltage: 154644 mV
Total current: -61 mA
Lowest temp: 20660 m°C
Precharge: 0
"""

_PACK = (
    "Pack: 0\n\tBMS type: BON\n\tPack voltage: 154644 mV\n\tError bits:\n"
    + "\t\t0\n" * 6
    + "\tPack serial numbers:\tWx000001\tWx000002\n"
    + "".join(f"\tPack temp {i:<2}: {20660 + i * 100} m°C\n" for i in range(18))
    + "".join(f"\tBMS temp {i} :     0 m°C\n" for i in range(6))
    + "".join(f"\tCell voltage {i:<2}: {3213 + i % 19} mV\n" for i in range(48))
)

_ERRORS = """2026/12/26 E (05:45:04.941) power_state_api: /api/v2/power/status failed, with code: 500 Internal Server Error, and message: 'Failed to request power state, with error: ESP_FAIL'
E (05:50:11.335) network_time: Failed to request TTP sync, with comms error: ESP_ERR_NOT_FINISHED
2026/12/26 E (13:43:46.768) network_switch: Failed to get network switch data, from reg: 0x4117, with error: AB_TIMEOUT
E (13:43:50.277) bon_driver: Failed to communicate with BMS, register 0X2103, abort code: AB_TIMEOUT

"""

REPLIES = {
    "ns_device_info 1": _SWITCH,
    "ns_device_info 2": _INVERTER.format(index=2, warnings="400000000"),
    "ns_device_info 3": _INVERTER.format(index=3, warnings="400000000"),
    "ns_device_info 4": _INVERTER.format(index=4, warnings="        0"),
    "bms_stats": _BMS,
    "bms_pack_data": _PACK,
    "errors": _ERRORS,
}
LOG_LINE = (
    "\x1b[0;32mI (12:24:41.715) ws_console: New websocket client accepted\x1b[0m\n"
)


def create_app(
    replies: dict[str, str] | None = None, firmware: str = "998.1120.4"
) -> web.Application:
    """Return the fake device; app["received"] lists every command it got.

    app["opened"] counts how often the console was opened.
    """
    replies = REPLIES if replies is None else replies

    def authorized(request: web.Request) -> bool:
        return request.headers.get("Authorization") == encode_basic_auth(
            USERNAME, PASSWORD
        )

    async def ota_status(request: web.Request) -> web.Response:
        if not authorized(request):
            return web.Response(status=401)
        return web.json_response(
            {
                "status": "ok",
                "self": {"installed_firmware": {"version": firmware}},
                "serial": {"installed_firmware": {"version": ""}},
            }
        )

    async def console(request: web.Request) -> web.StreamResponse:
        if not authorized(request):
            return web.Response(status=401, headers={"WWW-Authenticate": "Basic"})
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        request.app["opened"].append(True)
        await ws.send_str(LOG_LINE)
        async for message in ws:
            request.app["received"].append(message.data)
            reply = replies.get(message.data, "")
            for start in range(0, len(reply), 7):
                await ws.send_str(reply[start : start + 7])
                if start == 35:
                    await ws.send_str(LOG_LINE)
                    await asyncio.sleep(0.02)
        return ws

    app = web.Application()
    app["received"] = []
    app["opened"] = []
    app.router.add_get("/api/v1/ota/status", ota_status)
    app.router.add_get("/ws_console", console)
    return app
