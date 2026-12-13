<div align="center" style="background-color: rgb(35, 35, 37);">
  <img src="images/banner.png" alt="MasjidBox Prayer Times Banner" width="100%">
</div>

# MasjidBox Prayer Times for Home Assistant
Accurate mosque-specific Adhan & Iqamah times, pulled from MasjidBox's official Hub API – ready for your dashboards and automations.

> Prayer times provided by [Masjidbox](https://masjidbox.com). This project is not affiliated with or endorsed by MasjidBox.

## Requirements

Before using this integration, you need:

1. Home Assistant – Any recent version of Home Assistant Core or OS
2. A free MasjidBox Hub developer key – get one at [hub.masjidbox.com](https://hub.masjidbox.com) (see below)
3. Your mosque's name – to search for it, e.g. `Bathgate Mosque`
4. Internet access – the integration polls the MasjidBox cloud API

This is a custom component, not an official Home Assistant integration. It installs into `custom_components/masjidbox`.

### Getting a MasjidBox Hub API key

MasjidBox's prayer-time pages (and the old, undocumented API this integration used to call) are not open to scripts. The only supported way to pull times into Home Assistant is their **Hub developer API**, which is free but requires sign-up and review:

1. Go to [hub.masjidbox.com](https://hub.masjidbox.com) and click **"Get a free API key"**.
2. Sign in with your email (one-time code, no password).
3. Request a project — briefly describe it, e.g. *"Personal Home Assistant integration showing my mosque's prayer times."* MasjidBox's team reviews this before approving; it's not instant.
4. Once approved, create a **secret key** (`mbx_sk_live_...`) in the console — it's shown once, so copy it immediately.

There are no test keys: every key reads live data, and it's free within MasjidBox's [published limits](https://hub.masjidbox.com/limits).

## Why Use This?

Perfect for you if:

- You want authentic prayer times from your mosque's MasjidBox listing
- You prefer your mosque's actual timetable instead of generic calculated times
- You want clean Home Assistant entities (Fajr, Dhuhr, Asr, Maghrib, Isha, etc.) to:
  - Drive automations (lights, notifications, reminders)
  - Build dashboards and wall tablets
  - Integrate with other systems (voice, scenes, etc.)

Consider alternatives if:

- Your mosque isn't listed on MasjidBox → use a calculation-based prayer time integration
- You need offline calculations with no internet access
- You don't want to request a developer key and wait for approval

Important: This integration only reads from MasjidBox. It does not create or modify anything on MasjidBox; it mirrors the mosque's published timetable into Home Assistant.

## Key Features

- Mosque-sourced prayer times  
  Uses the same weekly timetable your mosque publishes on MasjidBox.

- Search-and-pick setup  
  Search your mosque by name during setup and pick it from a list — no need to know any internal slug or ID.

- Adhan & Iqamah entities  
  Timestamp sensors for:
  - Fajr, Sunrise, Dhuhr, Asr, Maghrib, Isha (Adhan)
  - Fajr, Dhuhr, Asr, Maghrib, Isha (Iqamah) – where the mosque supplies them

- Hijri date support  
  Text sensor with today's Hijri date (`day/month/year`).

- Jumu'ah times  
  Timestamp sensors for the next Friday's athan and iqamah, where the mosque supplies them. Extra services (for mosques with more than one Friday congregation) are listed as an attribute.

- Donation campaign  
  If the mosque runs a donation campaign on MasjidBox, sensors for the amount collected and the target, with the campaign title/URL/end date as attributes. No sensors are added when there's no active campaign.

- Config flow (UI setup)  
  Add and configure via the Home Assistant UI – no YAML needed.

- DataUpdateCoordinator-based polling  
  One API call per interval (default hourly), via Home Assistant's standard coordinator.

- Multiple mosques  
  Add more than one instance for different mosques.

## What This Integration Provides

For each configured mosque, you get entities like:

- Adhan (call to prayer) times
  - `sensor.*_adhan_fajr`
  - `sensor.*_adhan_sunrise`
  - `sensor.*_adhan_dhuhr`
  - `sensor.*_adhan_asr`
  - `sensor.*_adhan_maghrib`
  - `sensor.*_adhan_isha`

- Iqamah (congregational) times (where the mosque supplies them)
  - `sensor.*_iqamah_fajr`
  - `sensor.*_iqamah_dhuhr`
  - `sensor.*_iqamah_asr`
  - `sensor.*_iqamah_maghrib`
  - `sensor.*_iqamah_isha`

- Hijri calendar
  - `sensor.*_hijri_date` – e.g. `3/7/1448`

- Jumu'ah (Friday prayer), where the mosque supplies them
  - `sensor.*_jumuah_athan`
  - `sensor.*_jumuah_iqamah`

- Donation campaign, only when the mosque runs one on MasjidBox
  - `sensor.*_donation_collected`
  - `sensor.*_donation_target`

(`*` stands for the actual device slug Home Assistant generates from your mosque's name, e.g. `masjidbox_bathgate_mosque` — see Developer Tools → States for the exact id.)

All Adhan/Iqamah/Jumu'ah sensors:

- Use `device_class: timestamp`
- Are real, timezone-aware datetime values (in the mosque's own timezone)
- Are safe to use as triggers or conditions in automations

## Quick Start

### 1. Install This Integration

Via HACS (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sohailpervaiz&repository=ha-masjidbox-custom-component&category=integration)

Or manually:

1. HACS → Integrations → ⋮ (menu) → Custom repositories  
2. Add: `https://github.com/sohailpervaiz/ha-masjidbox-custom-component`  
3. Category: Integration  
4. Install "MasjidBox Prayer Times"  
5. Restart Home Assistant

Manual installation (for local dev or without HACS):

1. Download or clone this repository.
2. Copy `custom_components/masjidbox` into your Home Assistant `custom_components` folder, typically:  
   `/config/custom_components/masjidbox`
3. Restart Home Assistant.

### 2. Add the Integration via UI

1. Go to Settings → Devices & services → + Add Integration
2. Search for "MasjidBox Prayer Times"
3. Enter:
   - Your MasjidBox Hub API key
   - The mosque's name to search for (e.g. `Bathgate Mosque`)
   - Days to fetch (optional, default `7`)
4. Pick your mosque from the search results on the next screen.
5. Click Submit and wait for success.

### 3. Use the Entities

After setup completes:

1. Go to Developer Tools → States
2. Look for entities such as:
   - `sensor.*_adhan_fajr`
   - `sensor.*_adhan_dhuhr`
   - `sensor.*_adhan_asr`
   - `sensor.*_adhan_maghrib`
   - `sensor.*_adhan_isha`
   - `sensor.*_iqamah_fajr`
   - `sensor.*_hijri_date`
   - `sensor.*_jumuah_athan` / `sensor.*_jumuah_iqamah`
   - `sensor.*_donation_collected` / `sensor.*_donation_target` (if the mosque runs a campaign)
3. Use them in:
   - Lovelace dashboards (entity cards, table cards)
   - Automations (for example, notify 10 minutes before Isha)
   - Scripts and templates (for example, showing the next prayer time)

## Example Automations

The entity id each sensor actually gets depends on your mosque's name, so it's
not a fixed string like `sensor.adhan_maghrib` — Home Assistant derives it
from the device name (`MasjidBox (<your mosque>)`). Look yours up first in
Developer Tools → States (filter for `adhan`, `iqamah`, `jumuah` or
`hijri_date`), then swap it into the examples below. For Bathgate Mosque, for
example, the Maghrib adhan sensor would be something like
`sensor.masjidbox_bathgate_mosque_adhan_maghrib`.

### 1. Notify 10 Minutes Before Maghrib

```yaml
automation:
  - alias: "Notify 10 minutes before Maghrib"
    trigger:
      - platform: template
        value_template: >
          {% set t = states('sensor.REPLACE_WITH_YOUR_ADHAN_MAGHRIB_ENTITY') | as_datetime %}
          {{ t is not none and
             now() >= (t - timedelta(minutes=10)) and
             now() < (t - timedelta(minutes=9)) }}
    action:
      - service: notify.mobile_app_your_phone
        data:
          message: "Maghrib is in 10 minutes."
```

### 2. Turn On Porch Light at Maghrib

```yaml
automation:
  - alias: "Turn on porch light at Maghrib"
    trigger:
      - platform: template
        value_template: >
          {% set t = states('sensor.REPLACE_WITH_YOUR_ADHAN_MAGHRIB_ENTITY') | as_datetime %}
          {{ t is not none and
             now().replace(second=0, microsecond=0) ==
             t.replace(second=0, microsecond=0) }}
    action:
      - service: light.turn_on
        target:
          entity_id: light.porch
```

### 3. Remind to Prepare for Jumu'ah

```yaml
automation:
  - alias: "Notify 30 minutes before Jumu'ah"
    trigger:
      - platform: template
        value_template: >
          {% set t = states("sensor.REPLACE_WITH_YOUR_JUMUAH_IQAMAH_ENTITY") | as_datetime %}
          {{ t is not none and
             now() >= (t - timedelta(minutes=30)) and
             now() < (t - timedelta(minutes=29)) }}
    action:
      - service: notify.mobile_app_your_phone
        data:
          message: "Jumu'ah is in 30 minutes."
```

This only fires if your mosque supplies jumu'ah times on MasjidBox; the
sensor stays `unavailable` on a Friday with no services, and the entity may
not point at *this* Friday once Thursday ends (the integration follows
whichever upcoming day in its weekly window has services).

## How It Works

### The Data Flow

1. **Config Flow (UI)**  
   You provide your MasjidBox Hub API key and a mosque name to search for, then pick the right mosque from the results. Home Assistant stores the resolved masjid ID (`msj_...`) in the config entry, so it never needs to search again.

2. **Coordinator Fetch**  
   Each update, the integration's `DataUpdateCoordinator` makes up to three calls, all with `Authorization: Bearer <your_api_key>`:

   ```
   GET https://hub.masjidbox.com/v1/masjids/{id}/prayer-times/weekly
   GET https://hub.masjidbox.com/v1/masjids/{id}
   GET https://hub.masjidbox.com/v1/masjids/{id}/donation-campaign   (only if the masjid has one)
   ```

   The weekly call returns a week of prayer times (including any jumu'ah services) in the mosque's own timezone, never converted to UTC. The masjid call returns its profile (name, links, whether it runs a donation campaign). The donation call, made only when `hasDonationCampaign` is true, returns that campaign's title, target and collected amounts.

3. **Entity Update**  
   Each sensor reads from whichever part of that combined data it needs:
   - Adhan/Iqamah sensors combine today's date with the relevant `HH:mm` wall-clock time and the mosque's timezone to produce a timezone-aware `datetime`.
   - Jumu'ah sensors do the same, but for the next upcoming day in the weekly window that has a jumu'ah service.
   - The Hijri sensor reads today's `hijri` block.
   - Donation sensors read the campaign's `collected`/`target` amounts (converted from minor units, e.g. pence, to major units) and are only added when a campaign exists.

### Example API-to-Entity Mapping

Given a day's entry like:

```json
{
  "date": "2026-12-12",
  "sunrise": "08:37",
  "prayers": {
    "fajr": { "athan": "06:16", "iqamah": "07:30" },
    "dhuhr": { "athan": "12:12", "iqamah": "13:15" },
    "asr": { "athan": "13:51", "iqamah": "14:00" },
    "maghrib": { "athan": "15:44", "iqamah": "15:44" },
    "isha": { "athan": "17:37", "iqamah": "18:45" }
  },
  "jumuahServices": [{ "athan": "12:45", "iqamah": "13:15" }],
  "hijri": { "day": 3, "month": 7, "year": 1448 }
}
```
with `timezone: "Europe/London"`, this becomes:

- `sensor.*_adhan_fajr` → `2026-12-12T06:16:00+00:00`
- `sensor.*_iqamah_fajr` → `2026-12-12T07:30:00+00:00`
- `sensor.*_adhan_maghrib` → `2026-12-12T15:44:00+00:00`
- `sensor.*_hijri_date` → `3/7/1448`
- `sensor.*_jumuah_athan` → `2026-12-12T12:45:00+00:00` (on the next day with a service)
- `sensor.*_jumuah_iqamah` → `2026-12-12T13:15:00+00:00`

And given a `GET /v1/masjids/{id}/donation-campaign` response like:

```json
{
  "title": "Prayer hall extension",
  "target": { "amount": 5000000, "currency": "gbp" },
  "collected": { "amount": 3120000, "currency": "gbp" },
  "url": "https://masjidbox.com/donations/..."
}
```

- `sensor.*_donation_collected` → `31200.0 GBP`
- `sensor.*_donation_target` → `50000.0 GBP`

## Debug Logging

Enable detailed logs in `configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.masjidbox: debug
```

This will show:
- When the coordinator fetches data
- API URLs called (never the API key itself)
- Response status codes
- Any parsing or datetime conversion errors

## Troubleshooting

### Integration not showing in "Add Integration"

- Ensure files are in: `/config/custom_components/masjidbox/`
- Restart Home Assistant completely (not just reload YAML).
- Check logs for Python import errors.

### "That API key was refused by MasjidBox" / 401 errors

- Double-check the key was copied in full, including the `mbx_sk_live_` prefix.
- Confirm your developer project has been approved in the Hub console.

### "No mosque matched that name"

- Try a shorter or simpler search term (e.g. just the town name).
- Confirm the mosque is actually listed on MasjidBox by searching [masjidbox.com](https://masjidbox.com).

### Sensors are `unknown` or `unavailable`

- Check the logs for errors from `custom_components.masjidbox`.
- Confirm the mosque supplies iqamah times for that prayer — iqamah sensors stay unavailable if the mosque only publishes adhan times.

### Time appears off by an hour

- Sensors use the mosque's own IANA timezone (e.g. `Europe/London`) as returned by the API, so they already account for DST. Home Assistant then displays them in your configured local timezone.

## Development & Contribution

If you are developing or extending this integration:

- Use a local dev environment (Docker or venv)
- Mount your `custom_components/masjidbox` folder directly into the HA container
- Restart Home Assistant after code changes

Pull requests and improvements are welcome:

- An options flow for adjusting update intervals
- Exposing jumu'ah times as a dedicated entity
- Exposing tomorrow's times as separate entities

## License

Add a license file (for example MIT). Example:

- MIT License – see `LICENSE` file for details.

## Acknowledgments

- Prayer times provided by [MasjidBox](https://masjidbox.com), via their official Hub developer API.
- Built on the Home Assistant custom integration framework.
- Inspired by the need for mosque-accurate prayer times in smart home automations.
