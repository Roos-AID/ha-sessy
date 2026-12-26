"""Fake Sessy Plus with the responses of firmware 998.1120.4."""

from aiohttp import web

# Inverter index -> grid phase, as reported by a real Sessy Plus
INVERTER_PHASES = {0: 3, 1: 2, 2: 1}


def _meter(import_wh, export_wh):
    return {"import_wh": import_wh, "export_wh": export_wh}


class FakePlus:
    """State and request log of the fake device"""

    def __init__(self, energy=True, setpoint_key="total_setpoint_power"):
        self.setpoints = {0: 0, 1: 0, 2: 0}
        self.setpoint_key = setpoint_key
        self.report_total = True
        self.phases = dict(INVERTER_PHASES)
        self.posts = []
        self.gets = {
            "api/v1/system/info": {"self_serial": "STESTPLUS", "status": "ok"},
            "api/v1/system/settings": {
                "max_power": 2500,
                "min_power": 50,
                "min_soc": 4,
                "eco_charge_hours": 4,
                "eco_charge_power": 4000,
                "enabled_time": "00:00-23:59",
            },
            "api/v1/network/status": {
                "wifi_sta": {"mac": "00:11:22:33:44:55", "rssi": -50}
            },
            "api/v1/ota/status": {"self": {"installed_firmware": {"version": "1"}}},
            "api/v1/ota/check": {"status": "ok"},
            "api/v1/power/active_strategy": {"strategy": "POWER_STRATEGY_API"},
            "api/v2/dynamic/schedule": {},
        }
        if energy:
            self.gets["api/v2/energy/status"] = {
                "sessy_energy": {
                    "inverter1": _meter(44779, 32680),
                    "inverter2": _meter(25712, 28757),
                    "inverter3": _meter(28159, 19472),
                },
                "solar_energy": {
                    "phase1": _meter(1498, 11643),
                    "phase2": _meter(2, 1),
                    "phase3": _meter(9, 5),
                },
            }

    def power_status(self):
        total = sum(self.setpoints.values())
        return {
            "sessy": {
                "state_of_charge": 17,
                "pack_voltage": 154693,
                "operating_state": {"error": False, "full": False},
                "total_power": total,
                "external_power": 0,
                "total_power_range_start": -6000,
                "total_power_range_end": 6000,
                self.setpoint_key: total if self.report_total else None,
                "override_setpoint": None,
                "inverters": [
                    {
                        "index": index,
                        "power": self.setpoints[index],
                        "current": -94,
                        "phase": self.phases[index],
                        "actual_setpoint_power": self.setpoints[index],
                        "strategy_setpoint_power": None,
                    }
                    for index in range(3)
                ],
            },
            "grid": {"phase_voltage": [228333, 234157, 232527], "frequency": 49991},
            "solar": {"pv_power": [-2, 0, 0], "pv_current": [-538, -24, -24]},
        }

    async def handle(self, request):
        path = request.path.lstrip("/")
        if request.method == "POST":
            body = await request.json()
            self.posts.append((path, body))
            for item in body.get("distributed", []):
                self.setpoints[item["inverter_index"]] = item["setpoint"]
            return web.json_response({"status": "ok"})
        if path == "api/v2/power/status":
            return web.json_response(self.power_status())
        if path in self.gets:
            return web.json_response(self.gets[path])
        return web.Response(status=404, text="Nothing matches the given URI")

    def app(self):
        app = web.Application()
        app.router.add_route("*", "/{path:.*}", self.handle)
        return app
