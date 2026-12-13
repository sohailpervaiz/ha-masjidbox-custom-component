from __future__ import annotations

import logging
from typing import Any

from datetime import timedelta

from aiohttp import ClientError, ClientSession
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.helpers.typing import ConfigType

from .const import (
    API_BASE,
    CONF_MASJID_ID,
    COORDINATOR_KEY,
    DEFAULT_DAYS,
    DOMAIN,
    PLATFORMS,
    CONF_SLUG,
    CONF_APIKEY,
    CONF_DAYS,
)

_LOGGER = logging.getLogger(__name__)

type MasjidBoxConfigEntry = ConfigEntry


class MasjidBoxCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator to fetch data from the MasjidBox API."""

    def __init__(
        self,
        hass: HomeAssistant,
        session: ClientSession,
        entry: MasjidBoxConfigEntry,
    ) -> None:
        self.hass = hass
        self._session = session
        self._entry = entry

        data = entry.data
        self._slug: str = data.get(CONF_SLUG, "")
        self._apikey: str = data.get(CONF_APIKEY, data.get(CONF_API_KEY, ""))
        self._days: int = data.get(CONF_DAYS, DEFAULT_DAYS)
        self._masjid_id: str = data.get(CONF_MASJID_ID, "")

        super().__init__(
            hass,
            _LOGGER,
            name=f"MasjidBox {self._slug}",
            update_interval=timedelta(minutes=60),
        )

    async def _get_json(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self._apikey}"}
        url = f"{API_BASE}{path}"
        try:
            async with self._session.get(
                url, headers=headers, params=params, timeout=30
            ) as resp:
                if resp.status != 200:
                    text = await resp.text()
                    raise UpdateFailed(
                        f"Error fetching MasjidBox data: HTTP {resp.status} - {text}"
                    )
                data = await resp.json()
        except (ClientError, TimeoutError) as err:
            raise UpdateFailed(f"Error communicating with MasjidBox API: {err}") from err
        if not isinstance(data, dict):
            raise UpdateFailed("Invalid data from MasjidBox API (expected JSON object)")
        return data

    async def _resolve_masjid_id(self) -> str:
        """Return the msj_ id. Set by the config flow; search by name as a fallback
        for entries created before the masjid picker existed."""
        if self._masjid_id:
            return self._masjid_id
        result = await self._get_json("/v1/masjids/search", {"q": self._slug})
        items = result.get("data") or []
        if not items:
            raise UpdateFailed(
                f"No MasjidBox masjid found for '{self._slug}'; remove and re-add "
                "this integration to pick the masjid by name"
            )
        self._masjid_id = items[0]["id"]
        return self._masjid_id

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch this week's prayer times, masjid profile and donation campaign."""
        masjid_id = await self._resolve_masjid_id()

        weekly = await self._get_json(f"/v1/masjids/{masjid_id}/prayer-times/weekly")
        masjid = await self._get_json(f"/v1/masjids/{masjid_id}")

        donation: dict[str, Any] | None = None
        if masjid.get("hasDonationCampaign"):
            try:
                donation = await self._get_json(
                    f"/v1/masjids/{masjid_id}/donation-campaign"
                )
            except UpdateFailed as err:
                # Don't fail the whole update over a campaign that just got
                # disabled between the masjid read and this call.
                _LOGGER.debug("MasjidBox donation campaign fetch failed: %s", err)

        data = {"weekly": weekly, "masjid": masjid, "donation": donation}
        _LOGGER.debug("MasjidBox API response for %s: %s", masjid_id, data)
        return data


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the MasjidBox component (YAML not supported)."""
    # UI config flow only; nothing to set up from YAML
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up MasjidBox from a config entry."""
    if DOMAIN not in hass.data:
        hass.data[DOMAIN] = {}

    session = async_get_clientsession(hass)

    coordinator = MasjidBoxCoordinator(hass, session, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data[DOMAIN][entry.entry_id] = {
        COORDINATOR_KEY: coordinator,
    }

    await hass.config_entries.async_forward_entry_setups(
        entry,
        [Platform.SENSOR],
    )

    _LOGGER.debug("MasjidBox entry setup completed for slug %s", entry.data.get(CONF_SLUG))

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a MasjidBox config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])

    if unload_ok:
        domain_data = hass.data.get(DOMAIN, {})
        domain_data.pop(entry.entry_id, None)
        if not domain_data:
            hass.data.pop(DOMAIN, None)

    return unload_ok
