"""Sensors for Hikma Adhan.

Entity ids are prefixed with ``hikma_`` so they can live next to the Mawaqit
integration (which uses ``sensor.fajr_adhan`` and friends).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import (
    COLUMNS,
    CONF_JUMUA_TIME,
    CONF_PREPARATION,
    DEFAULT_OPTIONS,
    DOMAIN,
    IQAMA_KEYS,
    NAME,
    PRAYER_LABELS,
    PRAYERS,
    SCHEDULE_URL,
)
from .coordinator import HikmaAdhanCoordinator


def _option(entry: ConfigEntry, key: str) -> Any:
    return entry.options.get(key, DEFAULT_OPTIONS[key])


def _parse_hhmm(value: str) -> tuple[int, int] | None:
    try:
        hours, minutes = (int(x) for x in str(value).strip().split(":")[:2])
    except (ValueError, TypeError):
        return None
    if 0 <= hours < 24 and 0 <= minutes < 60:
        return hours, minutes
    return None


def next_salat(
    coordinator: HikmaAdhanCoordinator, now: datetime
) -> tuple[str, datetime] | None:
    """Return (name, time) of the next of the five prayers after ``now``."""
    today = now.astimezone(coordinator._tz).date()
    for day in (today, today + timedelta(days=1)):
        times = coordinator.times_for(day)
        for prayer in PRAYERS:
            if prayer in times and times[prayer] > now:
                return prayer, times[prayer]
    return None


def jumua_time(
    coordinator: HikmaAdhanCoordinator, entry: ConfigEntry, now: datetime
) -> datetime | None:
    """Return the jumu'a time of today (if Friday) or the next Friday."""
    today = now.astimezone(coordinator._tz).date()
    days_ahead = (4 - today.weekday()) % 7
    friday: date = today + timedelta(days=days_ahead)
    fixed = _parse_hhmm(_option(entry, CONF_JUMUA_TIME))
    if fixed:
        return datetime(
            friday.year, friday.month, friday.day, fixed[0], fixed[1],
            tzinfo=coordinator._tz,
        )
    return coordinator.times_for(friday).get("dhuhr")


@dataclass(frozen=True)
class HikmaSensorDescription:
    key: str
    name: str
    icon: str = "mdi:mosque"
    timestamp: bool = True
    diagnostic: bool = False


def _descriptions() -> list[HikmaSensorDescription]:
    result = [
        HikmaSensorDescription(f"{col}_adhan", f"{PRAYER_LABELS[col]} adhan",
                               "mdi:weather-sunset-up" if col == "shurouq" else "mdi:mosque")
        for col in COLUMNS
    ]
    result.append(HikmaSensorDescription("jumua_adhan", "Jumua adhan"))
    result += [
        HikmaSensorDescription(f"{p}_iqama", f"{PRAYER_LABELS[p]} iqama",
                               "mdi:account-group")
        for p in PRAYERS
    ]
    result += [
        HikmaSensorDescription("next_salat_time", "Next salat time", "mdi:clock-outline"),
        HikmaSensorDescription("next_salat_name", "Next salat name",
                               "mdi:format-list-bulleted", timestamp=False),
        HikmaSensorDescription("next_salat_preparation", "Next salat preparation",
                               "mdi:bell-ring-outline"),
        HikmaSensorDescription("source", "Schedule source", "mdi:web",
                               timestamp=False, diagnostic=True),
    ]
    return result


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: HikmaAdhanCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [HikmaSensor(coordinator, entry, d) for d in _descriptions()]
    async_add_entities(entities)

    @callback
    def _tick(_now: datetime) -> None:
        for entity in entities:
            entity.async_write_ha_state()

    entry.async_on_unload(async_track_time_change(hass, _tick, second=0))


class HikmaSensor(CoordinatorEntity[HikmaAdhanCoordinator], SensorEntity):
    """One Hikma Adhan sensor."""

    _attr_has_entity_name = False

    def __init__(
        self,
        coordinator: HikmaAdhanCoordinator,
        entry: ConfigEntry,
        description: HikmaSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._desc = description
        self._attr_unique_id = f"{DOMAIN}_{description.key}"
        self._attr_name = f"Hikma {description.name}"
        self.entity_id = f"sensor.hikma_{description.key}"
        self._attr_icon = description.icon
        if description.timestamp:
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        if description.diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=NAME,
            manufacturer="PPME Den Haag / Masjid Al Hikmah",
            model="Prayer schedule",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=SCHEDULE_URL,
        )

    @property
    def native_value(self) -> Any:
        if not self.coordinator.data:
            return None
        key = self._desc.key
        now = dt_util.now()
        today = self.coordinator.today()

        if key == "source":
            return self.coordinator.data.get("source")
        if key.endswith("_adhan") and key != "jumua_adhan":
            return self.coordinator.times_for(today).get(key[: -len("_adhan")])
        if key == "jumua_adhan":
            return jumua_time(self.coordinator, self._entry, now)
        if key.endswith("_iqama"):
            prayer = key[: -len("_iqama")]
            adhan = self.coordinator.times_for(today).get(prayer)
            if adhan is None:
                return None
            offset = int(_option(self._entry, IQAMA_KEYS[prayer]))
            return adhan + timedelta(minutes=offset)

        upcoming = next_salat(self.coordinator, now)
        if upcoming is None:
            return None
        name, when = upcoming
        if key == "next_salat_time":
            return when
        if key == "next_salat_name":
            return PRAYER_LABELS[name]
        if key == "next_salat_preparation":
            return when - timedelta(minutes=int(_option(self._entry, CONF_PREPARATION)))
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        data = self.coordinator.data or {}
        if self._desc.key == "source":
            return {
                "schedule_url": SCHEDULE_URL,
                "last_fetched": data.get("fetched"),
                "last_error": data.get("error"),
                "comment": data.get("comment"),
            }
        if self._desc.key == "next_salat_name":
            upcoming = next_salat(self.coordinator, dt_util.now())
            if upcoming:
                return {"key": upcoming[0], "time": upcoming[1].isoformat()}
        return None
