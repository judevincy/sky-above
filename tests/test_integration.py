from datetime import timedelta
from unittest.mock import patch
import pytest
from homeassistant import config_entries
from homeassistant.core import CoreState, State
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (MockConfigEntry, async_fire_time_changed, async_mock_service,
                                                          mock_restore_cache, mock_restore_cache_with_extra_data)
from custom_components.sky_above import alerts, legacy
from custom_components.sky_above.const import DOMAIN
from .conftest import plane

HERE = __file__.rsplit("/", 1)[0]
POLICE = dict(hex="400a64", flight="UKP41", kind="police", who="National Police Air Service", type="EC-135", heli=True)
MEDIC = dict(hex="4070aa", flight="HLE59", kind="ambulance", who="Air Ambulance", notable="Flying Doctors")

async def add(hass, data=None, options=None):
    entry = MockConfigEntry(domain=DOMAIN, title="Sky Above", data={"radius": 25, "alert_miles": 14,
        "alerts": {"police_military": True, "emergency": True, "notable": True}, **(data or {})},
        options={"notify": ["notify.phone"], **(options or {})})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry

async def tick(hass, sky, flights, seconds=21):
    sky.flights = flights
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done(wait_background_tasks=True)

async def test_entities_keep_the_old_names(hass, sky):
    sky.flights = [plane(**POLICE), plane()]
    await add(hass)
    s = hass.states.get("sensor.flights_overhead")
    assert s.state == "2" and s.attributes["flights"][0]["flight"] == "UKP41"
    assert hass.states.get("binary_sensor.police_aircraft_overhead").state == "on"
    assert hass.states.get("binary_sensor.military_aircraft_overhead").state == "off"
    assert hass.states.get("sensor.notable_aircraft_overhead").state == "none"
    assert hass.states.get("number.sky_above_radius").state == "25.0"
    assert hass.states.get("number.sky_above_alert_miles").state == "14.0"
    assert hass.states.get("switch.sky_above_notable_alerts").state == "on"
    assert hass.states.get("button.sky_above_test_alert") and sky.update.called

async def test_alert_once_per_arrival_and_not_at_startup(hass, sky):
    calls = async_mock_service(hass, "notify", "phone")
    sky.flights = [plane(**POLICE)]
    await add(hass)
    assert not calls                                                   # already there when it started
    await tick(hass, sky, [])
    await tick(hass, sky, [plane(**MEDIC), plane(**POLICE)], 45)
    assert sorted(c.data["title"] for c in calls) == ["Air ambulance overhead", "Police helicopter overhead"]
    m = next(c for c in calls if "Police" in c.data["title"])
    assert m.data["message"] == "UKP41, National Police Air Service. EC-135. 5.0 miles away, 1,400 ft, 121 mph."
    assert m.data["data"] == {"url": "/sky-above/radar", "clickAction": "/sky-above/radar", "ttl": 0, "priority": "high", "image": "https://x/y.jpg"}
    await tick(hass, sky, [], 70)
    await tick(hass, sky, [plane(**POLICE)], 95)                       # back within 10 minutes
    assert len(calls) == 2

async def test_alerts_follow_distance_switch_and_squawk(hass, sky):
    calls = async_mock_service(hass, "notify", "phone")
    await add(hass)
    await tick(hass, sky, [plane(**{**POLICE, "miles": 14.1}), plane(hex="1", emergency=True, squawk="7600")])
    assert not calls
    assert hass.states.get("binary_sensor.radio_failure_aircraft_overhead").state == "on"
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.sky_above_police_military_alerts"}, blocking=True)
    await tick(hass, sky, [plane(**POLICE), plane(hex="2", emergency=True, squawk="7700")], 45)
    assert [c.data["title"] for c in calls] == ["Emergency aircraft overhead"]
    assert "Squawk 7700 (general emergency)" in calls[0].data["message"]

async def test_no_alert_storm_after_an_outage(hass, sky):
    calls = async_mock_service(hass, "notify", "phone")
    sky.flights = [plane(**POLICE)]
    await add(hass)
    sky.error = "No live data"
    await tick(hass, sky, [])
    sky.error = None
    await tick(hass, sky, [plane(**POLICE)], 45)
    assert not calls

async def test_one_broken_phone_does_not_stop_the_other(hass, sky):
    calls = async_mock_service(hass, "notify", "phone")
    async_mock_service(hass, "notify", "broken", raise_exception=ValueError("x"))
    await add(hass, options={"notify": ["notify.broken", "notify.gone", "notify.phone"]})
    await hass.services.async_call("button", "press", {"entity_id": "button.sky_above_test_alert"}, blocking=True)
    assert len(calls) == 1 and calls[0].data["title"] == "Sky Above test"

async def test_settings_are_remembered(hass, sky):
    mock_restore_cache_with_extra_data(hass, [
        (State("number.sky_above_alert_miles", "7"), {"native_max_value": 50, "native_min_value": 1, "native_step": 1, "native_unit_of_measurement": "mi", "native_value": 7}),
        (State("number.sky_above_radius", "50"), {"native_max_value": 50, "native_min_value": 6, "native_step": 1, "native_unit_of_measurement": "nmi", "native_value": 50}),
        (State("switch.sky_above_notable_alerts", "off"), {})])
    entry = await add(hass)
    assert hass.states.get("number.sky_above_alert_miles").state == "7.0"
    assert hass.states.get("switch.sky_above_notable_alerts").state == "off"
    assert sky.calls[0][2] == 50                                       # the first refresh already uses it
    await hass.services.async_call("number", "set_value", {"entity_id": "number.sky_above_radius", "value": 12}, blocking=True)
    await tick(hass, sky, [], 15)
    assert sky.calls[-1][2] == 12
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert hass.states.get("number.sky_above_radius").state == "12.0"

async def test_home_zone_is_used(hass, sky):
    hass.states.async_set("zone.home", "0", {"latitude": 52.5, "longitude": -1.8})
    await add(hass)
    assert sky.calls[0][:2] == (52.5, -1.8)

async def test_nightly_list_update(hass, sky, freezer):
    freezer.move_to(dt_util.start_of_local_day() + timedelta(hours=23))
    await add(hass)
    n = sky.update.call_count
    freezer.move_to(dt_util.start_of_local_day() + timedelta(days=1, minutes=15, seconds=1))
    async_fire_time_changed(hass); await hass.async_block_till_done(wait_background_tasks=True)
    freezer.tick(901); async_fire_time_changed(hass); await hass.async_block_till_done(wait_background_tasks=True)
    assert sky.update.call_count == n + 1

async def test_unload_and_options(hass, sky):
    async_mock_service(hass, "notify", "phone"); async_mock_service(hass, "notify", "other")
    entry = await add(hass)
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"notify": ["notify.other"], "categories": ["Historic"], "url": "/x"})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.options["notify"] == ["notify.other"] and entry.state is config_entries.ConfigEntryState.LOADED
    assert await hass.config_entries.async_unload(entry.entry_id)

async def test_receiver_in_the_options(hass, sky):
    entry = await add(hass)
    base = {"notify": ["notify.phone"], "categories": ["Historic"], "url": "/x"}

    async def save(address):
        r = await hass.config_entries.options.async_init(entry.entry_id)
        r = await hass.config_entries.options.async_configure(r["flow_id"], {**base, "receiver": address})
        await hass.async_block_till_done(wait_background_tasks=True)
        return r

    with patch("custom_components.sky_above.radar.read_receiver", side_effect=OSError):
        assert (await save("192.168.1.50:8080"))["errors"] == {"receiver": "no_receiver"}
    assert (await save("ftp://x"))["errors"] == {"receiver": "bad_address"}
    with patch("custom_components.sky_above.radar.read_receiver", return_value=([], 1)):
        assert (await save("192.168.1.50:8080"))["type"] == "create_entry"
        assert entry.runtime_data.radar.receiver == "http://192.168.1.50:8080/data/aircraft.json"


async def test_own_callsigns_in_the_options(hass, sky):
    entry = await add(hass)
    assert entry.runtime_data.radar.own == {"police": [], "ambulance": []}     # nothing changes for people upgrading
    base = {"notify": [], "categories": ["Historic"], "url": "/x"}
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(r["flow_id"], {**base, "police": "UK<P"})
    assert r["errors"] == {"police": "bad_callsign"}
    r = await hass.config_entries.options.async_configure(r["flow_id"], {**base, "police": "ABC, G-ABCD", "ambulance": "LIFE"})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.runtime_data.radar.own == {"police": ["ABC", "G-ABCD"], "ambulance": ["LIFE"]}
    r = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(r["flow_id"], base)       # both boxes emptied again
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.runtime_data.radar.own == {"police": [], "ambulance": []}

async def test_card_is_served(hass, hass_client, sky):
    assert await async_setup_component(hass, "http", {}) and await async_setup_component(hass, "frontend", {})
    await add(hass)
    client = await hass_client()
    resp = await client.get("/sky_above_static/flight-radar-card.js")
    assert resp.status == 200 and "FlightRadarCard" in await resp.text()

async def test_new_user(hass, sky):
    async_mock_service(hass, "notify", "mobile_app_phone")
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert r["step_id"] == "user" and "switch_old" not in r["data_schema"].schema
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"notify": ["notify.mobile_app_phone"], "alerts": ["emergency"], "alert_miles": 5})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert r["type"] == "create_entry"
    assert hass.states.get("number.sky_above_alert_miles").state == "5.0"
    assert hass.states.get("switch.sky_above_police_military_alerts").state == "off"
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert r["reason"] == "single_instance_allowed"
