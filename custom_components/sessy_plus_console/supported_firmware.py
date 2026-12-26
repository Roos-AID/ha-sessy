"""Firmware versions on which the console output has been checked.

The console is not an official API, so an update can change its commands or
output. No console command is sent on a version that is not listed here.
To add a version: check the commands from const.py in the console of a device
that runs it, then add a line with the version exactly as the device reports it.
"""

SUPPORTED_FIRMWARE: dict[str, str] = {
    # version: when and how it was checked
    "998.1120.4": "2026-12-26, Sessy Plus",
}
