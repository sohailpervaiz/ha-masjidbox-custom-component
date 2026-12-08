"""Turn a Masjidbox API schedule into the `timetable` rows the sensors read."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

PRAYERS = ("fajr", "dhuhr", "asr", "maghrib", "isha")

WEEKDAYS = (
    "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد",
)
HIJRI_MONTHS = (
    "محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة",
    "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة",
)


def _iso(day: date, clock: str | None, zone: ZoneInfo) -> str | None:
    """A masjid's wall-clock `HH:MM` on `day`, as an aware ISO datetime."""
    if not clock:
        return None
    hour, minute = (int(part) for part in clock.split(":"))
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=zone).isoformat()


def _row(item: dict[str, Any], zone: ZoneInfo) -> dict[str, Any]:
    day = date.fromisoformat(item["date"])
    prayers = item["prayers"]
    maghrib = prayers["maghrib"]["athan"]

    def at(prayer: str, kind: str) -> str | None:
        clock = prayers[prayer][kind]
        # At high latitudes isha can fall after midnight.
        late = prayer == "isha" and bool(clock) and clock < maghrib
        return _iso(day + timedelta(days=1) if late else day, clock, zone)

    hijri = item.get("hijri")
    row: dict[str, Any] = {
        "sunrise": _iso(day, item.get("sunrise"), zone),
        "iqamah": {prayer: at(prayer, "iqamah") for prayer in PRAYERS},
        "hijri": {
            "formatted": f"{WEEKDAYS[day.weekday()]} {hijri['day']} "
            f"{HIJRI_MONTHS[hijri['month'] - 1]} {hijri['year']}"
            if hijri
            else None
        },
    }
    for prayer in PRAYERS:
        row[prayer] = at(prayer, "athan")
    return row


def to_timetable(schedule: dict[str, Any]) -> dict[str, Any]:
    """The weekly answer, today first, in the masjid's timezone."""
    zone = ZoneInfo(schedule["timezone"])
    return {
        "timetable": [_row(item, zone) for item in schedule["data"]],
        "report_url": schedule["links"]["report"],
    }
