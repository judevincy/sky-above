"""Alerts for aircraft and flights picked on the radar."""
from unittest.mock import patch
import pytest
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import async_mock_service
from custom_components.sky_above import radar
from custom_components.sky_above.const import DOMAIN
from .conftest import plane
from .test_integration import add, tick

JET = dict(hex="4d0123", flight="JFU06WL", reg="LX-FLS", kind="charter", miles=20.0, photo="")


class Clock:
    now = 1000.0
    def monotonic(self): return self.now


@pytest.fixture
def clock():
    c = Clock()
    with patch("custom_components.sky_above.tracking.time", c):
        yield c


async def track(hass, kind="aircraft", id="4d0123", label="LX-FLS", action="track"):
    data = {"kind": kind, "id": id} | ({"label": label} if action == "track" else {})
    await hass.services.async_call(DOMAIN, action, data, blocking=True)


async def test_alert_when_it_comes_back(hass, sky, clock):
    calls = async_mock_service(hass, "notify", "phone")
    sky.flights = [plane(**JET)]
    await add(hass)
    await track(hass)
    s = hass.states.get("sensor.sky_above_tracked")
    assert s.state == "1" and s.attributes["items"] == [{"kind": "aircraft", "id": "4d0123", "label": "LX-FLS"}]
    await tick(hass, sky, [plane(**JET)])
    clock.now += 60; await tick(hass, sky, [], 45)
    clock.now += 60; await tick(hass, sky, [plane(**JET)], 70)         # a short gap is not a new visit
    assert not calls
    for i in range(12):
        clock.now += 60; await tick(hass, sky, [], 100 + 25 * i)
    clock.now += 20; await tick(hass, sky, [plane(**{**JET, "flight": "JFU99X"})], 500)
    clock.now += 20; await tick(hass, sky, [plane(**{**JET, "flight": "JFU99X"})], 525)
    assert [c.data["title"] for c in calls] == ["Tracked: LX-FLS is back"]
    assert "JFU99X" in calls[0].data["message"] and "20.0 miles" in calls[0].data["message"]


async def test_flight_and_aircraft_give_one_alert_and_untrack_stops(hass, sky, clock):
    calls = async_mock_service(hass, "notify", "phone")
    await add(hass)
    await track(hass); await track(hass, "flight", " jfu06wl ", "JFU06WL")
    clock.now += 20; await tick(hass, sky, [plane(**JET)])
    assert len(calls) == 1
    await track(hass, action="untrack"); await track(hass, "flight", "JFU06WL", action="untrack")
    assert hass.states.get("sensor.sky_above_tracked").state == "0"
    for i in range(12):
        clock.now += 60; await tick(hass, sky, [], 100 + 25 * i)
    clock.now += 20; await tick(hass, sky, [plane(**JET)], 500)
    assert len(calls) == 1


async def test_restart_outage_and_wider_range_are_not_arrivals(hass, sky, clock):
    calls = async_mock_service(hass, "notify", "phone")
    entry = await add(hass)
    await track(hass)
    sky.flights = [plane(**JET)]
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("sensor.sky_above_tracked").state == "1"    # remembered
    clock.now += 3000; await tick(hass, sky, [plane(**JET)])           # nothing was heard for a long time
    for i in range(12):
        clock.now += 60; await tick(hass, sky, [], 100 + 25 * i)
    sky.flights = [plane(**JET)]                                       # it was there, just outside the old range
    await hass.services.async_call("number", "set_value", {"entity_id": "number.sky_above_radius", "value": 50}, blocking=True)
    clock.now += 20; await tick(hass, sky, [plane(**JET)], 500)
    assert not calls


async def test_needs_a_phone_and_a_fixed_code(hass, sky):
    async_mock_service(hass, "notify", "phone")
    entry = await add(hass)
    with pytest.raises(ServiceValidationError):
        await track(hass, id="~4d012")
    hass.config_entries.async_update_entry(entry, options={"notify": []})
    await hass.async_block_till_done(wait_background_tasks=True)
    with pytest.raises(ServiceValidationError):
        await track(hass)


def test_tracked_aircraft_survives_the_limit_of_fifty():
    items = [{"hex": f"~{i:05x}", "lat": 52 + i / 1000, "lon": -1.8, "alt_baro": 1000} for i in range(60)]
    assert len(radar.build(items, 52, -1.8, 50, {}, 0)) == 50
    kept = radar.build(items, 52, -1.8, 50, {}, 0, "", {("aircraft", "~0003b")})
    assert len(kept) == 51 and kept[-1]["hex"] == "~0003b"


async def test_alert_as_soon_as_it_is_heard_on_the_ground_and_only_once(hass, sky, clock):
    calls = async_mock_service(hass, "notify", "phone")
    entry = await add(hass)
    await track(hass)
    coordinator = entry.runtime_data

    async def seen(flights, ground):
        coordinator.async_set_updated_data({"radius_nm": 25, "error": None, "flights": flights, "ground": ground,
                                            "counts": {}, "updated": str(clock.now)})
        await hass.async_block_till_done()

    for _ in range(12):
        clock.now += 60; await seen([], [])
    clock.now += 20; await seen([], [plane(**{**JET, "miles": None})])
    clock.now += 20; await seen([], [plane(**{**JET, "miles": 6.0})])
    clock.now += 20; await seen([plane(**JET)], [])                     # taking off is the same visit
    assert [c.data["title"] for c in calls] == ["Tracked: LX-FLS is active, on the ground"]
    assert "No position yet." in calls[0].data["message"]
