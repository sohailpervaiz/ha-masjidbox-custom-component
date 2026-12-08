from __future__ import annotations

import logging
from typing import Any

from datetime import timedelta

from aiohttp import ClientSession
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.helpers.typing import ConfigType

from .api import MasjidboxAuthError, MasjidboxError, weekly_schedule
from .const import (
    COORDINATOR_KEY,
    DOMAIN,
    CONF_SLUG,
    CONF_APIKEY,
    CONF_MASJID_ID,
)
from .schedule import to_timetable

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
        self._masjid_id: str | None = data.get(CONF_MASJID_ID)

        super().__init__(
            hass,
            _LOGGER,
            name=f"MasjidBox {self._slug}",
            update_interval=timedelta(minutes=60),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch this week's times from the Masjidbox API."""
        if not self._masjid_id:
            # Set up before the official API: ask for a key and the masjid again.
            raise ConfigEntryAuthFailed("Reconfigure MasjidBox with an API key")
        try:
            return to_timetable(
                await weekly_schedule(self._session, self._apikey, self._masjid_id)
            )
        except MasjidboxAuthError as err:
            raise ConfigEntryAuthFailed(f"API key refused: {err}") from err
        except MasjidboxError as err:
            raise UpdateFailed(f"Error communicating with MasjidBox API: {err}") from err
        except (KeyError, TypeError, ValueError) as err:
            raise UpdateFailed(f"Unexpected answer from MasjidBox API: {err!r}") from err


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
