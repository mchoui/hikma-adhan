"""Data coordinator for Hikma Adhan.

The PPME Den Haag website (Masjid Al Hikmah) publishes its prayer schedule as a
winter-time (CET) base table with one row per calendar day. Summer time is
added on top. This coordinator downloads that base table from the website,
caches it, and falls back to a bundled copy when the website is unreachable.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    BASE_URL,
    COLUMNS,
    SCHEDULE_URL,
    DOMAIN,
    SOURCE_BUILTIN,
    SOURCE_CACHED,
    SOURCE_WEBSITE,
    STORAGE_KEY,
    STORAGE_VERSION,
    TIMEZONE,
)

_LOGGER = logging.getLogger(__name__)

MONTH_LENGTHS = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
TIME_RE = re.compile(r"^\d{2}:\d{2}$")
COMPONENT_RE = re.compile(r'component-url="([^"]*PrayerTimes[^"]*\.js)"')
TABLE_RE = re.compile(r"months:\s*(\[\[\[.*?\]\]\])", re.S)
COMMENT_RE = re.compile(r"_comment:\s*`([^`]*)`")
BUILTIN_FILE = Path(__file__).parent / "data" / "base_table.json"
UPDATE_INTERVAL = timedelta(hours=6)


def validate_table(months: Any) -> bool:
    """Return True when the table has 12 months of 6 HH:MM values per day."""
    if not isinstance(months, list) or len(months) != 12:
        return False
    for index, month in enumerate(months):
        if not isinstance(month, list) or len(month) != MONTH_LENGTHS[index]:
            return False
        for row in month:
            if not isinstance(row, list) or len(row) != len(COLUMNS):
                return False
            if not all(isinstance(v, str) and TIME_RE.match(v) for v in row):
                return False
    return True


def parse_bundle(js_text: str) -> tuple[list, str]:
    """Extract the base table from the website's PrayerTimes JavaScript bundle."""
    match = TABLE_RE.search(js_text)
    if not match:
        raise ValueError("base table not found in bundle")
    raw = match.group(1).replace("`", '"')
    months = json.loads(raw)
    if not validate_table(months):
        raise ValueError("base table has an unexpected shape")
    comment = COMMENT_RE.search(js_text)
    return months, comment.group(1) if comment else ""


class HikmaAdhanCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Keep the base table up to date."""

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(
            hass, _LOGGER, name=DOMAIN, update_interval=UPDATE_INTERVAL
        )
        self._store: Store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._tz = ZoneInfo(TIMEZONE)

    async def _fetch_website(self) -> tuple[list, str]:
        session = async_get_clientsession(self.hass)
        headers = {"User-Agent": "HomeAssistant-HikmaAdhan/1.0"}
        match = None
        for page in (f"{BASE_URL}/", SCHEDULE_URL):
            async with session.get(page, headers=headers, timeout=30) as resp:
                resp.raise_for_status()
                html = await resp.text()
            match = COMPONENT_RE.search(html)
            if match:
                break
        if not match:
            raise ValueError("prayer times component not found on the website")
        url = match.group(1)
        if url.startswith("/"):
            url = BASE_URL + url
        async with session.get(url, headers=headers, timeout=30) as resp:
            resp.raise_for_status()
            js_text = await resp.text()
        return parse_bundle(js_text)

    def _load_builtin(self) -> dict[str, Any]:
        data = json.loads(BUILTIN_FILE.read_text(encoding="utf-8"))
        return {"months": data["months"], "comment": data.get("comment", "")}

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            months, comment = await self._fetch_website()
            payload = {
                "months": months,
                "comment": comment,
                "fetched": dt_util.utcnow().isoformat(),
            }
            await self._store.async_save(payload)
            return {**payload, "source": SOURCE_WEBSITE, "error": None}
        except Exception as err:  # noqa: BLE001 - any failure falls back
            _LOGGER.warning("Could not fetch the schedule from the website: %s", err)
            error = str(err)

        cached = await self._store.async_load()
        if cached and validate_table(cached.get("months")):
            return {**cached, "source": SOURCE_CACHED, "error": error}

        builtin = await self.hass.async_add_executor_job(self._load_builtin)
        return {**builtin, "fetched": None, "source": SOURCE_BUILTIN, "error": error}

    # ---- time helpers -------------------------------------------------

    def is_summer_time(self, day: date) -> bool:
        noon = datetime(day.year, day.month, day.day, 12, tzinfo=self._tz)
        offset = noon.utcoffset()
        return bool(offset and offset > timedelta(hours=1))

    def times_for(self, day: date) -> dict[str, datetime]:
        """Return aware datetimes for the six columns on the given day."""
        if not self.data:
            return {}
        row = self.data["months"][day.month - 1][day.day - 1]
        shift = 60 if self.is_summer_time(day) else 0
        result: dict[str, datetime] = {}
        for key, value in zip(COLUMNS, row):
            hours, minutes = (int(x) for x in value.split(":"))
            local = datetime(day.year, day.month, day.day, tzinfo=self._tz)
            local = local + timedelta(minutes=hours * 60 + minutes + shift)
            # Re-normalise so the offset is correct for the resulting time.
            result[key] = local.astimezone(self._tz)
        return result

    def today(self) -> date:
        return dt_util.now(self._tz).date()
