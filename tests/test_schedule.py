"""Run with: python -m unittest discover tests (no Home Assistant needed)."""
import importlib.util
import pathlib
import unittest

_path = pathlib.Path(__file__).parents[1] / "custom_components/masjidbox/schedule.py"
_spec = importlib.util.spec_from_file_location("schedule", _path)
schedule = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(schedule)

PRAYERS = {
    name: {"athan": athan, "iqamah": iqamah}
    for name, athan, iqamah in (
        ("fajr", "06:09", "07:30"),
        ("dhuhr", "12:09", "13:15"),
        ("asr", "13:53", None),
        ("maghrib", "15:47", "15:47"),
        ("isha", "17:38", "19:00"),
    )
}


def answer(timezone="Europe/London", date="2026-12-11", **day):
    return {
        "timezone": timezone,
        "data": [{"date": date, "sunrise": "08:28", "prayers": PRAYERS,
                  "hijri": {"day": 2, "month": 7, "year": 1448}, **day}],
        "links": {"report": "https://example.test/report"},
    }


class ScheduleTest(unittest.TestCase):
    def test_keeps_the_timetable_shape_the_sensors_read(self):
        data = schedule.to_timetable(answer())
        today = data["timetable"][0]
        self.assertEqual(today["fajr"], "2026-12-11T06:09:00+00:00")
        self.assertEqual(today["sunrise"], "2026-12-11T08:28:00+00:00")
        self.assertEqual(today["iqamah"]["fajr"], "2026-12-11T07:30:00+00:00")
        self.assertIsNone(today["iqamah"]["asr"])
        self.assertEqual(data["report_url"], "https://example.test/report")

    def test_times_are_in_the_masjid_timezone(self):
        today = schedule.to_timetable(answer("America/Toronto"))["timetable"][0]
        self.assertEqual(today["fajr"], "2026-12-11T06:09:00-05:00")

    def test_formats_the_hijri_date_as_before(self):
        today = schedule.to_timetable(answer())["timetable"][0]
        self.assertEqual(today["hijri"]["formatted"], "الجمعة 2 رجب 1448")

    def test_a_missing_hijri_date_stays_empty(self):
        today = schedule.to_timetable(answer(hijri=None))["timetable"][0]
        self.assertIsNone(today["hijri"]["formatted"])

    def test_isha_after_midnight_belongs_to_the_next_day(self):
        prayers = {**PRAYERS, "maghrib": {"athan": "22:10", "iqamah": None},
                   "isha": {"athan": "00:15", "iqamah": None}}
        today = schedule.to_timetable(answer(date="2026-06-20", prayers=prayers))["timetable"][0]
        self.assertEqual(today["isha"], "2026-06-21T00:15:00+01:00")


if __name__ == "__main__":
    unittest.main()
