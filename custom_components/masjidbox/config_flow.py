from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import MasjidboxAuthError, MasjidboxError, search
from .const import (
    DOMAIN,
    CONF_SLUG,
    CONF_APIKEY,
    CONF_MASJID_ID,
    CONF_NAME,
    CONF_QUERY,
)


class MasjidBoxConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Ask for an API key and a masjid name, then let the user pick the masjid."""

    VERSION = 1

    def __init__(self) -> None:
        self._apikey = ""
        self._found: dict[str, str] = {}
        self._labels: dict[str, str] = {}
        # Set when an existing entry is being reconfigured.
        self._entry: config_entries.ConfigEntry | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """API key and masjid name."""
        errors: dict[str, str] = {}

        if user_input is not None:
            self._apikey = user_input[CONF_APIKEY].strip()
            query = user_input[CONF_QUERY].strip()
            try:
                masjids = await search(
                    async_get_clientsession(self.hass), self._apikey, query
                )
            except MasjidboxAuthError:
                errors["base"] = "invalid_auth"
            except MasjidboxError:
                errors["base"] = "cannot_connect"
            else:
                if masjids:
                    self._found = {m["id"]: m["name"] for m in masjids}
                    self._labels = {
                        m["id"]: ", ".join(
                            part for part in (m["name"], m.get("address")) if part
                        )
                        for m in masjids
                    }
                    return await self.async_step_masjid()
                errors["base"] = "no_results"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_APIKEY): str, vol.Required(CONF_QUERY): str}
            ),
            errors=errors,
        )

    async def async_step_masjid(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Pick one of the search results."""
        if user_input is None:
            return self.async_show_form(
                step_id="masjid",
                data_schema=vol.Schema(
                    {vol.Required(CONF_MASJID_ID): vol.In(self._labels)}
                ),
            )

        masjid_id = user_input[CONF_MASJID_ID]
        data = {
            CONF_APIKEY: self._apikey,
            CONF_API_KEY: self._apikey,
            CONF_MASJID_ID: masjid_id,
        }

        if self._entry is not None:
            # Keep the slug and title, so entity ids stay the same.
            return self.async_update_reload_and_abort(
                self._entry, data={**self._entry.data, **data}
            )

        await self.async_set_unique_id(f"{DOMAIN}_{masjid_id}")
        self._abort_if_unique_id_configured()
        name = self._found[masjid_id]
        return self.async_create_entry(
            title=f"MasjidBox - {name}",
            data={**data, CONF_SLUG: masjid_id, CONF_NAME: name},
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> FlowResult:
        """An entry has no usable key: run the same two steps again."""
        self._entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        return await self.async_step_user()
