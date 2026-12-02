"""Měření rychlosti – plán měření a ranní upozornění přes Notify Hub."""
from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .const import (
    CONF_NOTIFY_TIME, CONF_TOPIC, DEFAULT_NOTIFY_TIME, DEFAULT_TOPIC, DOMAIN,
    SERVICE_ADD, SERVICE_CLEAR, SERVICE_SEND_TODAY, SIGNAL_UPDATED,
)
from .logic import day_message, merge, parse_items

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.CALENDAR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


class SpeedChecks:
    def __init__(self, store: Store, items: list[dict]) -> None:
        self.store = store
        self.items = items


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    def _entry() -> ConfigEntry:
        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        if not entries:
            raise ServiceValidationError("Integrace Měření rychlosti není nastavená")
        return entries[0]

    async def _save(sc: SpeedChecks) -> None:
        await sc.store.async_save(sc.items)
        async_dispatcher_send(hass, SIGNAL_UPDATED)

    async def handle_add(call: ServiceCall) -> ServiceResponse:
        sc: SpeedChecks = _entry().runtime_data
        try:
            new = parse_items(call.data["items"])
        except ValueError as err:
            raise ServiceValidationError(f"Neplatný seznam – {err}") from err
        sc.items = merge(sc.items, new, dt_util.now().date())
        await _save(sc)
        return {"added": len(new), "total": len(sc.items)}

    async def handle_clear(call: ServiceCall) -> None:
        sc: SpeedChecks = _entry().runtime_data
        sc.items = []
        await _save(sc)

    async def handle_send_today(call: ServiceCall) -> None:
        await _notify(hass, _entry(), dt_util.now(), force=True)

    hass.services.async_register(
        DOMAIN, SERVICE_ADD, handle_add,
        schema=vol.Schema({vol.Required("items"): list}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(DOMAIN, SERVICE_CLEAR, handle_clear)
    hass.services.async_register(DOMAIN, SERVICE_SEND_TODAY, handle_send_today)
    return True


async def _notify(hass: HomeAssistant, entry: ConfigEntry, now, force: bool = False) -> None:
    msg = day_message(entry.runtime_data.items, now.date())
    if msg is None:
        if force:
            raise ServiceValidationError("Dnes není naplánované žádné měření")
        return
    title, message = msg
    try:
        await hass.services.async_call("notify_hub", "send", {
            "topic": entry.options.get(CONF_TOPIC, DEFAULT_TOPIC),
            "title": title,
            "message": message,
            "tag": DOMAIN,
        }, blocking=True)
    except HomeAssistantError as err:  # např. Notify Hub není nainstalovaný
        if force:
            raise
        _LOGGER.error("Nepodařilo se odeslat upozornění na měření: %s", err)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    store = Store(hass, 1, DOMAIN)
    entry.runtime_data = SpeedChecks(store, await store.async_load() or [])

    hour, minute, *_ = entry.options.get(CONF_NOTIFY_TIME, DEFAULT_NOTIFY_TIME).split(":")

    async def _morning(now) -> None:
        await _notify(hass, entry, now)

    entry.async_on_unload(async_track_time_change(hass, _morning, hour=int(hour), minute=int(minute), second=0))
    entry.async_on_unload(entry.add_update_listener(_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
