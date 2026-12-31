"""Ground aircraft, the extra details and the one second feed. Made-up data, no network."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.sky_above import radar
from custom_components.sky_above.const import CONF_RECEIVER, DOMAIN

from .conftest import plane

HOME = (43.12, -77.67)
WWW = Path(__file__).parent.parent / "custom_components" / "sky_above" / "www"


def rec(hex="~abc", **over):
    return {"hex": hex, "lat": HOME[0], "lon": HOME[1], "alt_baro": 5000, **over}


def build(items, heard=None, ground=None):
    with patch.object(radar, "lookup", side_effect=lambda job: (":".join(job), None, False)):
        return radar.build(items, *HOME, 25, {}, 0, heard=heard, ground=ground)


def test_ground_only_from_own_receiver():
    items = [rec("~mine", alt_baro="ground"), rec("~theirs", alt_baro="ground"), rec("~nopos", alt_baro="ground", lat=None, lon=None),
             rec("~air")]
    ground = []
    flights = build(items, {"~mine", "~nopos", "~air"}, ground)
    assert [f["hex"] for f in flights] == ["~air"]
    assert [f["hex"] for f in ground] == ["~mine", "~nopos"]
    assert ground[0]["miles"] == 0 and ground[1]["miles"] is None and ground[1]["alt_ft"] is None
    assert flights[0]["live"] is True


def test_without_a_receiver_nothing_is_tagged_or_on_the_ground():
    ground = []
    flights = build([rec(rssi=-20, seen=1), rec("~g", alt_baro="ground")], None, ground)
    assert [f["live"] for f in flights] == [None] and ground == []
    assert "rssi" not in flights[0] and "seen" not in flights[0]


def test_towers_and_vehicles_are_named():
    ground = []
    build([rec("~t", alt_baro="ground", t="TWR"), rec("~v", alt_baro="ground", category="C2")], {"~t", "~v"}, ground)
    assert sorted(f["who"] for f in ground) == ["Ground vehicle", "Tower"]


def test_extra_details():
    p = rec(baro_rate=1536, nav_altitude_mcp=40000, ias=265, mach=0.792, wd=319, ws=62, oat=-55, tat=-27,
            type="adsb_icao", rssi=-17.62, seen=0.2, squawk="7623")
    f = build([p], {"~abc"})[0]
    assert (f["vrate"], f["selected_ft"], f["ias"], f["mach"]) == (1536, 40000, 265, 0.79)
    assert (f["wind_dir"], f["wind_kt"], f["oat"], f["tat"]) == (319, 62, -55, -27)
    assert (f["source"], f["rssi"], f["seen"], f["squawk"]) == ("ADS-B", -17.6, 0, "7623")
    assert build([rec(type="mlat", ias="fast")])[0]["source"] == "MLAT"


def test_a_parked_plane_keeps_its_last_position():
    data = {"now": 1, "aircraft": [
        {"hex": "a1", "alt_baro": "ground", "lastPosition": {"lat": 1.0, "lon": 2.0, "seen_pos": 203}},
        {"hex": "a2", "alt_baro": "ground", "lastPosition": {"lat": 1.0, "lon": 2.0, "seen_pos": 900}},
        {"hex": "a3", "alt_baro": 3000, "lat": 1.0, "lon": 2.0, "seen_pos": 45}]}
    with patch.object(radar, "get", return_value=data):
        items, _ = radar.read_receiver("http://receiver.test/data/aircraft.json")
    assert [p.get("lat") for p in items] == [1.0, None, None]


def test_live_reading_covers_listed_aircraft_only(tmp_path):
    r = radar.Radar(str(tmp_path))
    r.receiver = "http://receiver.test/data/aircraft.json"
    with patch.object(radar, "get", return_value={"now": 1, "aircraft": [rec("aa", gs=100), rec("bb")]}):
        out = r.live(*HOME, {"aa"})
    assert out["receiver"] is True and list(out["planes"]) == ["aa"] and out["planes"]["aa"]["mph"] == 115
    with patch.object(radar, "get", side_effect=OSError):
        assert r.live(*HOME, {"aa"}) == {"receiver": False, "planes": {}}


async def test_the_card_can_subscribe(hass, config_dir, sky, hass_ws_client):
    sky.flights = [plane()]
    entry = MockConfigEntry(domain=DOMAIN, data={}, options={CONF_RECEIVER: "192.168.1.50:8080"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    answer = {"receiver": True, "planes": {"abc123": {"miles": 4.0}}}
    with patch.object(radar.Radar, "live", return_value=answer) as live:
        client = await hass_ws_client(hass)
        await client.send_json_auto_id({"type": "sky_above/live"})
        assert (await client.receive_json())["success"]
        event = await client.receive_json()
        assert event["event"] == answer
        assert live.call_args.args[-1] == {"abc123"}
        await client.send_json_auto_id({"type": "unsubscribe_events", "subscription": event["id"]})
        while (await client.receive_json())["type"] == "event":
            pass
    assert hass.data[f"{DOMAIN}_live"].task is None


def test_airport_list():
    airports = json.loads((WWW / "airports.json").read_text(encoding="utf-8"))
    assert len(airports) > 9000
    assert all(len(a) == 6 and -90 <= a[3] <= 90 and -180 <= a[4] <= 180 and a[5] in (0, 1, 2) for a in airports)
    assert [a[1] for a in airports if a[0] == "EGBB"] == ["BHX"]
