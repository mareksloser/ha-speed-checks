"""Integrační test proti Home Assistantu: pip install pytest-homeassistant-custom-component"""
from datetime import datetime

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")

from homeassistant.core import ServiceCall, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.speed_checks.const import DOMAIN


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


async def test_add_calendar_and_morning_notification(hass, freezer):
    freezer.move_to(dt_util.as_utc(datetime(2026, 12, 2, 5, 0, tzinfo=dt_util.get_default_time_zone())))
    sent: list[ServiceCall] = []

    async def fake_send(call):
        sent.append(call)

    hass.services.async_register("notify_hub", "send", fake_send, supports_response=SupportsResponse.OPTIONAL)

    entry = MockConfigEntry(domain=DOMAIN, options={"notify_time": "06:30:00", "topic": "mereni"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    resp = await hass.services.async_call(DOMAIN, "add", {"items": [
        {"date": "2026-12-02", "start": "13:00", "end": "13:30", "location": "Doberská"},
        {"date": "2026-12-02", "location": "Italská"},
        {"date": "2026-12-03", "start": "20:00", "end": "20:45", "location": "Arménská"},
    ]}, blocking=True, return_response=True)
    assert resp == {"added": 3, "total": 3}

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "add", {"items": [{"date": "x", "location": "y"}]}, blocking=True)

    state = hass.states.get("calendar.mereni_rychlosti")
    assert state.attributes["message"] == "🚓 Italská"  # celodenní dnešní událost je „aktuální“

    events = await hass.services.async_call("calendar", "get_events", {
        "entity_id": "calendar.mereni_rychlosti", "duration": {"days": 3},
    }, blocking=True, return_response=True)
    assert len(events["calendar.mereni_rychlosti"]["events"]) == 3

    freezer.move_to(dt_util.as_utc(datetime(2026, 12, 2, 6, 30, tzinfo=dt_util.get_default_time_zone())))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(sent) == 1
    assert sent[0].data["topic"] == "mereni"
    assert "Doberská" in sent[0].data["message"] and "Arménská" not in sent[0].data["message"]

    await hass.services.async_call(DOMAIN, "clear", blocking=True)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "send_today", blocking=True)


async def test_config_flow(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"notify_time": "06:15:00", "topic": "mereni"}
    )
    assert result["type"] == "create_entry"
    assert result["options"] == {"notify_time": "06:15:00", "topic": "mereni"}
