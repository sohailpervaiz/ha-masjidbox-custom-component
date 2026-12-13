from __future__ import annotations

from typing import Any

import voluptuous as vol
from aiohttp import ClientError

from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    API_BASE,
    DEFAULT_DAYS,
    DOMAIN,
    CONF_SLUG,
    CONF_APIKEY,
    CONF_DAYS,
    CONF_MASJID_ID,
)


async def _search_masjids(
    hass: HomeAssistant, apikey: str, query: str
) -> list[dict[str, Any]]:
    """Search masjids by name via the MasjidBox Hub API."""
    session = async_get_clientsession(hass)
    headers = {"Authorization": f"Bearer {apikey}"}
    async with session.get(
        f"{API_BASE}/v1/masjids/search",
        headers=headers,
        params={"q": query},
        timeout=30,
    ) as resp:
        if resp.status == 401:
            raise InvalidAuth
        if resp.status != 200:
            raise CannotConnect
        data = await resp.json()
    items = data.get("data") or []
    return [item for item in items if isinstance(item, dict) and item.get("id")]


class CannotConnect(Exception):
    """Error reaching the MasjidBox API."""


class InvalidAuth(Exception):
    """The API key was refused."""


class MasjidBoxConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for MasjidBox."""

    VERSION = 1

    def __init__(self) -> None:
        self._apikey: str = ""
        self._query: str = ""
        self._days: int = DEFAULT_DAYS
        self._candidates: dict[str, dict[str, Any]] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Ask for the API key and a masjid name to search for."""
        errors: dict[str, str] = {}

        if user_input is not None:
            apikey = user_input[CONF_APIKEY].strip()
            query = user_input[CONF_SLUG].strip()
            days = user_input.get(CONF_DAYS, DEFAULT_DAYS)

            if not apikey:
                errors["base"] = "apikey_required"
            elif not query:
                errors["base"] = "slug_required"
            else:
                try:
                    results = await _search_masjids(self.hass, apikey, query)
                except InvalidAuth:
                    errors["base"] = "invalid_auth"
                except (CannotConnect, ClientError, TimeoutError):
                    errors["base"] = "cannot_connect"
                else:
                    if not results:
                        errors["base"] = "no_results"
                    else:
                        self._apikey = apikey
                        self._query = query
                        self._days = days
                        self._candidates = {item["id"]: item for item in results}
                        return await self.async_step_pick()

        data_schema = vol.Schema(
            {
                vol.Required(CONF_APIKEY): str,
                vol.Required(CONF_SLUG): str,
                vol.Optional(CONF_DAYS, default=DEFAULT_DAYS): int,
            }
        )

        return self.async_show_form(
            step_id="user", data_schema=data_schema, errors=errors
        )

    async def async_step_pick(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Let the user pick the right masjid from the search results."""
        if user_input is not None:
            masjid_id = user_input[CONF_MASJID_ID]
            masjid = self._candidates[masjid_id]

            unique_id = f"{DOMAIN}_{masjid_id}"
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()

            data = {
                CONF_SLUG: masjid.get("name", self._query),
                CONF_APIKEY: self._apikey,
                CONF_API_KEY: self._apikey,  # for compatibility with __init__.py import
                CONF_DAYS: self._days,
                CONF_MASJID_ID: masjid_id,
            }

            return self.async_create_entry(
                title=f"MasjidBox - {masjid.get('name', self._query)}",
                data=data,
            )

        options = {
            item["id"]: item.get("name", item["id"])
            for item in self._candidates.values()
        }

        return self.async_show_form(
            step_id="pick",
            data_schema=vol.Schema(
                {vol.Required(CONF_MASJID_ID): vol.In(options)}
            ),
        )
