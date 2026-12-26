"""Read-only client for the hidden web console of a Sessy Plus."""

from __future__ import annotations

import asyncio
import re
from typing import Any

import aiohttp

from .const import (
    COMMAND_TIMEOUT,
    COMMAND_GROUPS,
    CONNECT_TIMEOUT,
    CONSOLE_PATH,
    ERROR_LOG_COMMAND,
    FIRMWARE_PATH,
    FIRST_REPLY_TIMEOUT,
    QUIET_TIME,
)
from .supported_firmware import SUPPORTED_FIRMWARE

# Device log lines are sent in color and can appear in the middle of a reply.
_LOG_LINE = re.compile(r"\x1b\[0;\d+m[EWIDV] \(.*?\x1b\[0m\r?\n?", re.DOTALL)
_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_NUMBER_WITH_UNIT = re.compile(r"^(-?\d+)(?:\s+(\S+))?$")
# "2026/12/26 E (13:43:46.768) network_switch: Failed to ..."; the date can be missing.
_ERROR_LINE = re.compile(
    r"^(?:(\d{4})/(\d\d)/(\d\d) )?[A-Z] \((\d\d:\d\d:\d\d)[.\d]*\) ([^:]+): (.*)$"
)
_MILLI_UNITS = {
    "mV": "V",
    "mA": "A",
    "mHz": "Hz",
    "mC": "°C",
    "m°C": "°C",
}


class ConsoleError(Exception):
    """The console cannot be reached or stopped answering."""


class ConsoleAuthError(ConsoleError):
    """Invalid username or password."""


class UnsupportedFirmwareError(ConsoleError):
    """The device runs a firmware version that has not been checked."""

    def __init__(self, version: str) -> None:
        super().__init__(f"Firmware {version} is not supported")
        self.version = version


def normalize_host(host: str) -> str:
    """Return a base URL like http://10.0.0.43 from user input."""
    host = host.strip().rstrip("/")
    if not host.startswith(("http://", "https://")):
        host = f"http://{host}"
    return host


def clean_output(text: str) -> str:
    """Remove device log lines and color codes from console output."""
    return _ANSI.sub("", _LOG_LINE.sub("", text)).replace("\r", "")


def _parse_value(text: str) -> tuple[int | float | str, str | None]:
    """Split "54838 mC" into (54.838, "°C"); leave other text unchanged."""
    text = text.strip()
    if text.startswith("0x"):
        # Printed with padding, such as "0x               0".
        return "0x" + text[2:].strip(), None
    match = _NUMBER_WITH_UNIT.match(text)
    if match is None:
        return text, None
    number, unit = int(match[1]), match[2]
    if unit in _MILLI_UNITS:
        return number / 1000, _MILLI_UNITS[unit]
    return number, unit


def parse_output(text: str) -> list[dict[str, Any]]:
    """Return the "name: value" lines as rows, in the order of the console.

    Rows below a "Pack: N" line get that pack number. Lines without a name
    (such as the BMS error bits) are joined into the value of the line above.
    """
    rows: list[dict[str, Any]] = []
    pack: int | None = None
    for line in text.splitlines():
        if not line.strip():
            continue
        name, separator, value = line.strip().partition(":")
        name = name.strip()
        if not separator:
            if rows:
                previous = rows[-1]["value"]
                rows[-1]["value"] = f"{previous} {name}".strip()
                rows[-1]["unit"] = None
            continue
        if name == "Pack" and value.strip().isdigit():
            pack = int(value)
            continue
        if "\t" in value.strip():
            parsed: tuple[int | float | str, str | None] = (
                ", ".join(part.strip() for part in value.split("\t") if part.strip()),
                None,
            )
        else:
            parsed = _parse_value(value)
        row: dict[str, Any] = {"name": name, "value": parsed[0], "unit": parsed[1]}
        if pack is not None:
            row["pack"] = pack
        rows.append(row)
    return rows


def parse_error_log(text: str) -> list[dict[str, str | None]]:
    """Return the lines of the error log, oldest first like the console."""
    entries: list[dict[str, str | None]] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        if match := _ERROR_LINE.match(line.strip()):
            year, month, day, time, source, message = match.groups()
            entries.append(
                {
                    "date": f"{year}-{month}-{day}" if year else None,
                    "time": time,
                    "source": source,
                    "message": message,
                }
            )
        else:
            entries.append(
                {"date": None, "time": None, "source": None, "message": line.strip()}
            )
    return entries


class SessyConsole:
    """Runs the fixed list of read commands over the console websocket."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        username: str,
        password: str,
    ) -> None:
        self._session = session
        self._url = f"{normalize_host(host)}{CONSOLE_PATH}"
        self._firmware_url = f"{normalize_host(host)}{FIRMWARE_PATH}"
        self._headers = {
            "Authorization": aiohttp.encode_basic_auth(username, password)
        }
        self._lock = asyncio.Lock()

    async def async_get_firmware(self) -> str:
        """Return the installed firmware version from the official API."""
        try:
            async with self._session.get(
                self._firmware_url,
                headers=self._headers,
                timeout=aiohttp.ClientTimeout(total=CONNECT_TIMEOUT),
            ) as response:
                if response.status in (401, 403):
                    raise ConsoleAuthError(
                        f"HTTP {response.status} from {self._firmware_url}"
                    )
                response.raise_for_status()
                data = await response.json(content_type=None)
            return str(data["self"]["installed_firmware"]["version"])
        except (aiohttp.ClientError, OSError, TimeoutError, ValueError) as err:
            raise ConsoleError(f"Cannot read {self._firmware_url}: {err!r}") from err
        except (KeyError, TypeError) as err:
            raise ConsoleError(f"No firmware version in {self._firmware_url}") from err

    async def async_read(self, group: str) -> tuple[str, dict[str, dict[str, Any]]]:
        """Run one group of commands; return the firmware version and the replies.

        The console is not even opened when the firmware is not supported.
        """
        async with self._lock:
            firmware = await self.async_get_firmware()
            if firmware not in SUPPORTED_FIRMWARE:
                raise UnsupportedFirmwareError(firmware)
            ws = await self._connect()
            try:
                await self._receive_until_quiet(ws, QUIET_TIME)  # greeting
                results: dict[str, dict[str, Any]] = {}
                for command in COMMAND_GROUPS[group]:
                    results[command] = await self._run(ws, command)
                return firmware, results
            except (aiohttp.ClientError, OSError) as err:
                raise ConsoleError(f"Connection to {self._url} lost: {err!r}") from err
            finally:
                await ws.close()

    async def _connect(self) -> aiohttp.ClientWebSocketResponse:
        try:
            async with asyncio.timeout(CONNECT_TIMEOUT):
                return await self._session.ws_connect(
                    self._url, headers=self._headers
                )
        except aiohttp.WSServerHandshakeError as err:
            if err.status in (401, 403):
                raise ConsoleAuthError(f"HTTP {err.status} from {self._url}") from err
            raise ConsoleError(f"HTTP {err.status} from {self._url}") from err
        except (aiohttp.ClientError, OSError, TimeoutError, ValueError) as err:
            raise ConsoleError(f"Cannot reach {self._url}: {err!r}") from err

    async def _run(
        self, ws: aiohttp.ClientWebSocketResponse, command: str
    ) -> dict[str, Any]:
        await ws.send_str(command)
        raw = clean_output(await self._receive_until_quiet(ws, FIRST_REPLY_TIMEOUT))
        if command == ERROR_LOG_COMMAND:
            # An empty log is a valid answer.
            return {"entries": parse_error_log(raw), "raw": raw, "error": None}
        rows = parse_output(raw)
        return {"rows": rows, "raw": raw, "error": None if rows else "no_data"}

    async def _receive_until_quiet(
        self, ws: aiohttp.ClientWebSocketResponse, first_timeout: float
    ) -> str:
        """Collect text until the console has been silent for QUIET_TIME."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + COMMAND_TIMEOUT
        text = ""
        while (remaining := deadline - loop.time()) > 0:
            # A log line alone is not the reply yet, so keep the longer wait.
            wait = QUIET_TIME if clean_output(text).strip() else first_timeout
            try:
                message = await ws.receive(timeout=min(wait, remaining))
            except TimeoutError:
                break
            if message.type is aiohttp.WSMsgType.TEXT:
                text += message.data
            elif message.type is aiohttp.WSMsgType.BINARY:
                text += message.data.decode("utf-8", "replace")
            else:
                raise ConsoleError(f"{self._url} closed the connection")
        return text
