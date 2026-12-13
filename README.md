# Hikma Adhan

Home Assistant integration with the prayer times of **Masjid Al Hikmah / PPME Den Haag**
(Heeswijkplein, The Hague), taken from the mosque's own website:
<https://www.ppmedenhaag.nl/ibadah/gebedstijden/>.

It provides the same kind of sensors as the Mawaqit integration, with a `hikma_` prefix so
both can be installed side by side.

## Installation (Marketplace / HACS)

1. In Home Assistant open **Settings → Marketplace** (HACS on older versions).
2. Choose **Add from link** (HACS: ⋮ → *Custom repositories*) and enter
   `https://github.com/mchoui/hikma-adhan`, category **Integration**.
3. Install **Hikma Adhan**.
4. **Settings → Devices & services → Add integration → Hikma Adhan.**

## Sensors

| Entity | Description |
| --- | --- |
| `sensor.hikma_fajr_adhan` … `sensor.hikma_isha_adhan` | Today's adhan times (timestamp) |
| `sensor.hikma_shurouq_adhan` | Sunrise (shurouq) |
| `sensor.hikma_jumua_adhan` | Jumu'a of today or the next Friday (dhuhr, or a fixed time from the options) |
| `sensor.hikma_<prayer>_iqama` | Adhan + configurable offset |
| `sensor.hikma_next_salat_time` | Time of the next prayer (after isha: tomorrow's fajr) |
| `sensor.hikma_next_salat_name` | Name of the next prayer |
| `sensor.hikma_next_salat_preparation` | Next prayer minus the preparation time (default 15 min) |
| `sensor.hikma_source` | Diagnostic: where the schedule came from (`website`, `cached`, `built-in`) |

## How the schedule is obtained

The website's prayer-time widget contains a winter-time (CET) base table with one row per
calendar day; summer time adds one hour. The integration downloads that table every six
hours, stores a copy, and falls back to the stored copy or to a bundled copy
(`data/base_table.json`) when the website is unreachable. Summer time is calculated with the
real `Europe/Amsterdam` rules, so the times stay correct in future years.

The website does not publish iqama or jumu'a times; these are set in the integration
options (defaults: iqama 15/10/10/10/15 minutes, jumu'a = dhuhr).

## Disclaimer

Not affiliated with PPME Den Haag. Prayer times are provided as published by the mosque.
