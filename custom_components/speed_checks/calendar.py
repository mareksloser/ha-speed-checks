"""Kalendář calendar.mereni_rychlosti – plán měření viditelný v HA kalendáři."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import SIGNAL_UPDATED
from .logic import span


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([SpeedChecksCalendar(entry)])


def _event(item: dict) -> CalendarEvent:
    day = date.fromisoformat(item["date"])
    summary = f"🚓 {item['location']}"
    if not item["start"]:  # bez času → celodenní událost
        return CalendarEvent(start=day, end=day + timedelta(days=1), summary=summary, description=span(item))
    tz = dt_util.get_default_time_zone()
    start = datetime.combine(day, time.fromisoformat(item["start"]), tzinfo=tz)
    end = datetime.combine(day, time.fromisoformat(item["end"]), tzinfo=tz) if item["end"] else start + timedelta(minutes=30)
    return CalendarEvent(start=start, end=end, summary=summary, description=span(item))


class SpeedChecksCalendar(CalendarEntity):
    _attr_name = "Měření rychlosti"
    _attr_icon = "mdi:police-badge"

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry
        self._attr_unique_id = entry.entry_id

    def _events(self) -> list[CalendarEvent]:
        return [_event(i) for i in self._entry.runtime_data.items]

    @property
    def event(self) -> CalendarEvent | None:
        now = dt_util.now()
        return next((e for e in self._events() if e.end_datetime_local > now), None)

    async def async_get_events(self, hass: HomeAssistant, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        return [e for e in self._events() if e.start_datetime_local < end_date and e.end_datetime_local > start_date]

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_UPDATED, self.async_write_ha_state))
