"""Requests to the Masjidbox API (https://hub.masjidbox.com/docs)."""
from __future__ import annotations

from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout

from .const import API_BASE


class MasjidboxError(Exception):
    """The request failed."""


class MasjidboxAuthError(MasjidboxError):
    """The API key is missing, wrong, revoked or not allowed."""


async def _get(
    session: ClientSession, api_key: str, path: str, params: dict[str, str] | None = None
) -> Any:
    try:
        async with session.get(
            f"{API_BASE}{path}",
            params=params,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=ClientTimeout(total=30),
        ) as resp:
            if resp.status in (401, 403):
                raise MasjidboxAuthError(f"HTTP {resp.status}")
            if resp.status != 200:
                raise MasjidboxError(f"HTTP {resp.status}")
            return await resp.json()
    except (ClientError, TimeoutError, ValueError) as err:
        raise MasjidboxError(str(err) or type(err).__name__) from err


async def search(session: ClientSession, api_key: str, query: str) -> list[dict[str, Any]]:
    """Masjids matching a name, best first."""
    return (await _get(session, api_key, "/masjids/search", {"q": query}))["data"]


async def weekly_schedule(
    session: ClientSession, api_key: str, masjid_id: str
) -> dict[str, Any]:
    """Today and the six following days."""
    return await _get(session, api_key, f"/masjids/{masjid_id}/prayer-times/weekly")
