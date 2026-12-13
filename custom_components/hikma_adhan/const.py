"""Constants for Hikma Adhan."""

from __future__ import annotations

DOMAIN = "hikma_adhan"
NAME = "Hikma Adhan"

BASE_URL = "https://www.ppmedenhaag.nl"
SCHEDULE_URL = f"{BASE_URL}/ibadah/gebedstijden/"
TIMEZONE = "Europe/Amsterdam"

# Order of the six columns in the source table.
COLUMNS = ["fajr", "shurouq", "dhuhr", "asr", "maghrib", "isha"]
PRAYERS = ["fajr", "dhuhr", "asr", "maghrib", "isha"]
PRAYER_LABELS = {
    "fajr": "Fajr",
    "shurouq": "Shurouq",
    "dhuhr": "Dhuhr",
    "asr": "Asr",
    "maghrib": "Maghrib",
    "isha": "Isha",
}

CONF_IQAMA_FAJR = "iqama_fajr"
CONF_IQAMA_DHUHR = "iqama_dhuhr"
CONF_IQAMA_ASR = "iqama_asr"
CONF_IQAMA_MAGHRIB = "iqama_maghrib"
CONF_IQAMA_ISHA = "iqama_isha"
CONF_JUMUA_TIME = "jumua_time"
CONF_PREPARATION = "preparation_minutes"

IQAMA_KEYS = {
    "fajr": CONF_IQAMA_FAJR,
    "dhuhr": CONF_IQAMA_DHUHR,
    "asr": CONF_IQAMA_ASR,
    "maghrib": CONF_IQAMA_MAGHRIB,
    "isha": CONF_IQAMA_ISHA,
}

DEFAULT_OPTIONS = {
    CONF_IQAMA_FAJR: 15,
    CONF_IQAMA_DHUHR: 10,
    CONF_IQAMA_ASR: 10,
    CONF_IQAMA_MAGHRIB: 10,
    CONF_IQAMA_ISHA: 15,
    CONF_JUMUA_TIME: "",
    CONF_PREPARATION: 15,
}

STORAGE_VERSION = 1
STORAGE_KEY = f"{DOMAIN}.table"

SOURCE_WEBSITE = "website"
SOURCE_CACHED = "cached"
SOURCE_BUILTIN = "built-in"
