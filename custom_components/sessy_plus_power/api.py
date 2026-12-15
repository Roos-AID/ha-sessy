"""Minimal client for GET /api/v2/power/status on a Sessy Plus."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import API_PATH, ENERGY_API_PATH, REQUEST_TIMEOUT


class SessyPlusError(Exception):
    """Generic communication error."""


class SessyPlusAuthError(SessyPlusError):
    """Invalid username/password."""


class SessyPlusNotFound(SessyPlusError):
    """Endpoint does not exist on this firmware (HTTP 404)."""


def normalize_host(host: str) -> str:
    """Return a base URL like http://10.0.0.239 from user input."""
    host = host.strip().rstrip("/")
    if not host.startswith(("http://", "https://")):
        host = f"http://{host}"
    return host


class SessyPlusPowerApi:
    """Tiny wrapper around one endpoint."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        username: str | None,
        password: str | None,
    ) -> None:
        self._session = session
        self.base_url = normalize_host(host)
        self._auth = (
            aiohttp.BasicAuth(username, password or "") if username else None
        )

    @property
    def url(self) -> str:
        return f"{self.base_url}{API_PATH}"

    @property
    def energy_url(self) -> str:
        return f"{self.base_url}{ENERGY_API_PATH}"

    async def get_power_status(self) -> tuple[dict[str, Any], str]:
        """Return (parsed JSON, raw body text) of /api/v2/power/status."""
        return await self._get(self.url)

    async def get_energy_status(self) -> tuple[dict[str, Any], str]:
        """Return (parsed JSON, raw body text) of /api/v2/energy/status."""
        return await self._get(self.energy_url)

    async def _get(self, url: str) -> tuple[dict[str, Any], str]:
        try:
            async with self._session.get(
                url,
                auth=self._auth,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as resp:
                text = await resp.text()
                if resp.status in (401, 403):
                    raise SessyPlusAuthError(f"HTTP {resp.status} from {url}")
                if resp.status == 404:
                    raise SessyPlusNotFound(f"HTTP 404 from {url}")
                if resp.status != 200:
                    raise SessyPlusError(
                        f"HTTP {resp.status} from {url}: {text[:200]}"
                    )
                try:
                    data = await resp.json(content_type=None)
                except ValueError as err:
                    raise SessyPlusError(f"Invalid JSON from {url}: {text[:200]}") from err
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise SessyPlusError(f"Cannot reach {url}: {err!r}") from err
        if not isinstance(data, dict):
            raise SessyPlusError(f"Unexpected response from {url}: {text[:200]}")
        return data, text
