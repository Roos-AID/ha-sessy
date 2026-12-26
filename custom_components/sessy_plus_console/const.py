"""Constants for the Sessy Plus Console integration."""

DOMAIN = "sessy_plus_console"
VERSION = "0.4.1"

CONSOLE_PATH = "/ws_console"
FIRMWARE_PATH = "/api/v1/ota/status"

ERROR_LOG_COMMAND = "errors"

# The only commands this integration can ever send. The console can also change
# settings and brick the device, so never build a command from user input.
# Each group is one button on the panel; the caller only names the group.
COMMAND_GROUPS: dict[str, tuple[str, ...]] = {
    "inverters": (
        "ns_device_info 1",  # network switch: grid, solar and fans
        "ns_device_info 2",
        "ns_device_info 3",
        "ns_device_info 4",
    ),
    "bms": ("bms_stats", "bms_pack_data"),
    "errors": (ERROR_LOG_COMMAND,),
}

CONNECT_TIMEOUT = 10  # seconds
FIRST_REPLY_TIMEOUT = 5  # seconds to wait for the first text after a command
# The console sends no end marker: a reply is complete after this much silence.
QUIET_TIME = 0.8  # seconds
COMMAND_TIMEOUT = 15  # seconds, upper limit for one command

PANEL_URL = "sessy-plus-console"
PANEL_ELEMENT = "sessy-plus-console-panel"
STATIC_URL = "/sessy_plus_console_static"
