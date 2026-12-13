from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo
from typing import Any
import logging

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
)
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import MasjidBoxCoordinator
from .const import (
    COORDINATOR_KEY,
    DOMAIN,
    CONF_SLUG,
)


_LOGGER = logging.getLogger(__name__)

PRAYERS_ADHAN = [
    "fajr",
    "sunrise",
    "dhuhr",
    "asr",
    "maghrib",
    "isha",
]

PRAYERS_IQAMAH = [
    "fajr",
    "dhuhr",
    "asr",
    "maghrib",
    "isha",
]


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up MasjidBox sensors from a config entry."""
    entry_data: dict[str, Any] = entry.data
    slug: str = entry_data.get(CONF_SLUG, "")

    domain_data = hass.data[DOMAIN][entry.entry_id]
    coordinator: MasjidBoxCoordinator = domain_data[COORDINATOR_KEY]

    entities: list[SensorEntity] = []

    # Adhan sensors
    for prayer in PRAYERS_ADHAN:
        entities.append(
            MasjidBoxPrayerSensor(
                coordinator=coordinator,
                entry=entry,
                slug=slug,
                prayer=prayer,
                is_iqamah=False,
            )
        )

    # Iqamah sensors
    for prayer in PRAYERS_IQAMAH:
        entities.append(
            MasjidBoxPrayerSensor(
                coordinator=coordinator,
                entry=entry,
                slug=slug,
                prayer=prayer,
                is_iqamah=True,
            )
        )

    # Hijri date sensor
    entities.append(
        MasjidBoxHijriDateSensor(
            coordinator=coordinator,
            entry=entry,
            slug=slug,
        )
    )

    # Jumu'ah sensors
    entities.append(
        MasjidBoxJumuahSensor(
            coordinator=coordinator, entry=entry, slug=slug, is_iqamah=False
        )
    )
    entities.append(
        MasjidBoxJumuahSensor(
            coordinator=coordinator, entry=entry, slug=slug, is_iqamah=True
        )
    )

    # Donation campaign sensors, only for a masjid that runs one
    if (coordinator.data or {}).get("donation"):
        entities.append(
            MasjidBoxDonationSensor(
                coordinator=coordinator, entry=entry, slug=slug, field="collected"
            )
        )
        entities.append(
            MasjidBoxDonationSensor(
                coordinator=coordinator, entry=entry, slug=slug, field="target"
            )
        )

    async_add_entities(entities)


def _parse_time(day: str | None, value: str | None, tz: str | None) -> datetime | None:
    """Combine YYYY-MM-DD and wall-clock HH:mm in the masjid timezone."""
    if not day or not value:
        return None
    try:
        return datetime.fromisoformat(f"{day}T{value}").replace(
            tzinfo=ZoneInfo(tz or "UTC")
        )
    except (ValueError, TypeError, KeyError):
        return None


def _get_today_data(data: dict[str, Any]) -> dict[str, Any] | None:
    """Return today's entry from the weekly schedule."""
    weekly = (data or {}).get("weekly") or {}
    days = weekly.get("data")
    if not isinstance(days, list) or not days or not isinstance(days[0], dict):
        _LOGGER.debug("MasjidBox sensor: no weekly.data[0] in coordinator data: %s", data)
        return None
    return days[0]


def _get_next_jumuah(data: dict[str, Any]) -> dict[str, Any] | None:
    """Return the first upcoming day (today or later) with jumu'ah services."""
    weekly = (data or {}).get("weekly") or {}
    days = weekly.get("data")
    if not isinstance(days, list):
        return None
    for day in days:
        if isinstance(day, dict) and day.get("jumuahServices"):
            return day
    return None


class MasjidBoxBaseEntity(CoordinatorEntity[MasjidBoxCoordinator], SensorEntity):
    """Base class for MasjidBox entities."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: MasjidBoxCoordinator,
        entry: ConfigEntry,
        slug: str,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._slug = slug

        masjid = ((coordinator.data or {}).get("masjid")) or {}
        links = masjid.get("links") or {}
        report_url = links.get("report")

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, slug)},
            name=f"MasjidBox ({masjid.get('name', slug)})",
            manufacturer="Prayer times provided by Masjidbox",
            configuration_url=report_url or links.get("website") or "https://masjidbox.com",
        )

    @property
    def _today(self) -> dict[str, Any] | None:
        """Convenience accessor for today's data."""
        data = self.coordinator.data or {}
        return _get_today_data(data)

    @property
    def _timezone(self) -> str | None:
        return ((self.coordinator.data or {}).get("weekly") or {}).get("timezone")


class MasjidBoxPrayerSensor(MasjidBoxBaseEntity):
    """Sensor for Adhan and Iqamah times."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(
        self,
        coordinator: MasjidBoxCoordinator,
        entry: ConfigEntry,
        slug: str,
        prayer: str,
        is_iqamah: bool,
    ) -> None:
        super().__init__(coordinator, entry, slug)
        self._prayer = prayer
        self._is_iqamah = is_iqamah

        kind = "Iqamah" if is_iqamah else "Adhan"
        self._attr_name = f"{kind} {prayer.capitalize()}"

        kind_key = "iqamah" if is_iqamah else "adhan"
        self._attr_unique_id = f"masjidbox_{slug}_{kind_key}_{prayer}"

    @property
    def native_value(self) -> datetime | None:
        """Return the adhan/iqamah time as a datetime."""
        today = self._today
        if not today:
            _LOGGER.debug("MasjidBox %s sensor has no 'today' data", self._attr_unique_id)
            return None

        if self._prayer == "sunrise":
            value = today.get("sunrise")
        else:
            prayer = (today.get("prayers") or {}).get(self._prayer) or {}
            value = prayer.get("iqamah" if self._is_iqamah else "athan")

        return _parse_time(today.get("date"), value, self._timezone)


class MasjidBoxHijriDateSensor(MasjidBoxBaseEntity):
    """Sensor for Hijri date (formatted)."""

    _attr_icon = "mdi:calendar-star"

    def __init__(
        self,
        coordinator: MasjidBoxCoordinator,
        entry: ConfigEntry,
        slug: str,
    ) -> None:
        super().__init__(coordinator, entry, slug)
        self._attr_name = "Hijri Date"
        self._attr_unique_id = f"masjidbox_{slug}_hijri_date"

    @property
    def native_value(self) -> str | None:
        """Return the formatted Hijri date."""
        today = self._today
        if not today:
            _LOGGER.debug("MasjidBox Hijri Date sensor has no 'today' data")
            return None

        hijri = today.get("hijri") or {}
        if not all(k in hijri for k in ("day", "month", "year")):
            return None
        return f"{hijri['day']}/{hijri['month']}/{hijri['year']}"


class MasjidBoxJumuahSensor(MasjidBoxBaseEntity):
    """Sensor for the next Jumu'ah (Friday) athan/iqamah time.

    Uses the first jumu'ah service of the next day in the weekly schedule
    that has one. Where a masjid holds more than one Friday service, the
    other services are listed in the ``other_services`` attribute.
    """

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:mosque"

    def __init__(
        self,
        coordinator: MasjidBoxCoordinator,
        entry: ConfigEntry,
        slug: str,
        is_iqamah: bool,
    ) -> None:
        super().__init__(coordinator, entry, slug)
        self._is_iqamah = is_iqamah

        kind = "Iqamah" if is_iqamah else "Athan"
        self._attr_name = f"Jumu'ah {kind}"

        kind_key = "iqamah" if is_iqamah else "athan"
        self._attr_unique_id = f"masjidbox_{slug}_jumuah_{kind_key}"

    @property
    def _jumuah_day(self) -> dict[str, Any] | None:
        return _get_next_jumuah(self.coordinator.data or {})

    @property
    def native_value(self) -> datetime | None:
        """Return the next jumu'ah's athan/iqamah time."""
        day = self._jumuah_day
        if not day:
            return None

        services = day.get("jumuahServices") or []
        if not services or not isinstance(services[0], dict):
            return None

        value = services[0].get("iqamah" if self._is_iqamah else "athan")
        return _parse_time(day.get("date"), value, self._timezone)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """List every jumu'ah service, for masjids with more than one."""
        day = self._jumuah_day
        if not day:
            return None
        services = day.get("jumuahServices") or []
        if len(services) <= 1:
            return None
        return {"services": services}


class MasjidBoxDonationSensor(MasjidBoxBaseEntity):
    """Sensor for the masjid's default donation campaign (collected/target).

    Amounts come from the API in minor units (e.g. pence), converted here to
    major units (e.g. pounds) to match Home Assistant's monetary convention.
    """

    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_icon = "mdi:hand-coin"

    def __init__(
        self,
        coordinator: MasjidBoxCoordinator,
        entry: ConfigEntry,
        slug: str,
        field: str,
    ) -> None:
        super().__init__(coordinator, entry, slug)
        self._field = field  # "collected" or "target"

        self._attr_name = f"Donation Campaign {field.capitalize()}"
        self._attr_unique_id = f"masjidbox_{slug}_donation_{field}"

    @property
    def _campaign(self) -> dict[str, Any] | None:
        return (self.coordinator.data or {}).get("donation")

    @property
    def native_value(self) -> float | None:
        """Return the amount, in major currency units."""
        campaign = self._campaign
        if not campaign:
            return None
        amount_obj = campaign.get(self._field)
        if not isinstance(amount_obj, dict):
            return None
        amount = amount_obj.get("amount")
        if not isinstance(amount, (int, float)):
            return None
        return round(amount / 100, 2)

    @property
    def native_unit_of_measurement(self) -> str | None:
        campaign = self._campaign
        if not campaign:
            return None
        amount_obj = campaign.get(self._field)
        if not isinstance(amount_obj, dict):
            return None
        currency = amount_obj.get("currency")
        return currency.upper() if isinstance(currency, str) else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        campaign = self._campaign
        if not campaign:
            return None
        attrs: dict[str, Any] = {"title": campaign.get("title"), "url": campaign.get("url")}
        if campaign.get("endsAt"):
            attrs["ends_at"] = campaign["endsAt"]
        return attrs
