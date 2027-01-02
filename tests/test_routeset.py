"""Tests of the routes asked from adsb.im, with made-up answers. Nothing here uses the network."""

import io
import json
import urllib.error

import pytest

from custom_components.sky_above import radar


def stop(code, lat, lon):
    return {"name": code, "location": code.title(), "iata": code, "icao": "", "lat": lat, "lon": lon}


EMA, VRN = stop("EMA", 52.8311, -1.32806), stop("VRN", 45.3957, 10.8885)
SZG, BHX = stop("SZG", 47.7933, 13.0043), stop("BHX", 52.4539, -1.748)
ACE, MAN = stop("ACE", 28.9455, -13.6052), stop("MAN", 53.3494, -2.2795)
HOME = (52.45, -1.8)
REAL_GET = radar.get


def pair(a, b):
    return dict(zip(("origin", "destination"), radar.route_airports({"_airports": [a, b]})))


def plane(**over):
    return {"hex": "~abc123", "flight": "EXS3WP", "lat": 52.4412, "lon": -1.7333, "track": 325, "alt_baro": 825, **over}


@pytest.fixture
def sky(tmp_path, monkeypatch):
    """Replaces the one in conftest.py, which swaps out refresh(). A clock to set, and a record of what adsb.im was asked."""
    sky = radar.Radar(str(tmp_path))
    sky.clock, sky.asked, sky.planes = 1_800_000_000.0, [], [plane()]
    sky.answer = [{"callsign": "EXS3WP", "plausible": True, "_airports": [SZG, BHX]}]
    known = {"route": [EMA, VRN], "callsign": pair(ACE, MAN)}

    def lookup(job):
        found = known.get(job[0])
        return ":".join(job), radar.route_airports({"_airports": found}) if job[0] == "route" and found else found, True

    def get(url, timeout=0, body=None):
        assert url == radar.ROUTESET
        sky.asked.append(body["planes"])
        if isinstance(sky.answer, Exception):
            raise sky.answer
        return sky.answer

    sky.known = known
    monkeypatch.setattr(radar, "lookup", lookup)
    monkeypatch.setattr(radar, "get", get)
    monkeypatch.setattr(radar, "feed", lambda *a, **k: (sky.planes, None))
    monkeypatch.setattr(radar.time, "time", lambda: sky.clock)

    def after(seconds):
        sky.clock += seconds
        f = sky.refresh(*HOME, 50)["flights"][0]
        return f["origin_code"], f["dest_code"] or f["dest"]
    sky.after = after
    return sky


def test_unknown_route_is_found(sky):
    assert sky.after(0) == ("", "Route not known")
    assert sky.after(20) == ("", "Route not known")
    assert sky.asked == []  # the first 30 seconds only collect
    assert sky.after(20) == ("SZG", "BHX")
    assert sky.asked == [[{"callsign": "EXS3WP", "lat": 52.44, "lng": -1.73}]]  # rounded to about 1 km
    for _ in range(9):
        assert sky.after(600) == ("SZG", "BHX")
    assert len(sky.asked) == 1


def test_all_in_one_request_and_never_sooner_than_30_seconds(sky):
    sky.answer = []
    times = []
    for n in range(30):
        sky.planes = [plane(hex="~{:06x}".format(k), flight="EXS{}".format(k)) for k in range(1, 4 + n)]
        before = len(sky.asked)
        sky.after(10)
        times += [sky.clock] * (len(sky.asked) - before)
    assert len(sky.asked[0]) > 1
    assert all(b - a >= 30 for a, b in zip(times, times[1:])) and len(times) > 2
    calls = [p["callsign"] for request in sky.asked for p in request]
    assert len(calls) == len(set(calls))  # no route found, so not asked again yet


def test_asked_when_the_two_sources_disagree(sky):
    sky.planes = [plane(lat=50.0, lon=6.0, track=300, alt_baro=36000)]  # on the way from Verona
    sky.known["route"] = [VRN, EMA]
    assert sky.refresh(50.0, 6.0, 50)["flights"][0]["dest_code"] == "EMA"
    assert list(sky.ask) == ["EXS3WP"]
    sky.known["callsign"] = pair(VRN, EMA)
    sky.cache.clear()
    sky.refresh(50.0, 6.0, 50)
    assert sky.ask == {}


@pytest.mark.parametrize("call", ["GABCD", "N123AB", "NJU320D", ""])
def test_private_and_charter_are_not_asked(sky, call):
    sky.planes, sky.known["route"], sky.known["callsign"] = [plane(flight=call)], None, None
    sky.after(0)
    assert sky.ask == {}


def test_found_route_makes_it_an_airline(sky):
    sky.known["route"] = sky.known["callsign"] = None
    sky.after(0)
    sky.after(40)
    flight = sky.refresh(*HOME, 50)["flights"][0]
    assert (flight["kind"], flight["dest_code"]) == ("airline", "BHX")


@pytest.mark.parametrize("answer", [
    [None], [], ["x", 3], [{"callsign": "EXS3WP"}], [{"callsign": "OTHER1", "_airports": [SZG, BHX]}],
    [{"callsign": "EXS3WP", "plausible": False, "_airports": [SZG, BHX]}],
    [{"callsign": "EXS3WP", "_airports": [dict(SZG, lat=None), BHX]}],
    [{"callsign": "EXS3WP", "_airports": ["SZG", "BHX"]}],
    [{"callsign": "EXS3WP", "plausible": True, "_airports": [ACE, MAN]}],  # does not fit a plane this low
])
def test_no_usable_answer(sky, answer):
    sky.answer = answer
    sky.after(0)
    assert sky.after(40) == ("", "Route not known")
    sky.after(1800)
    assert len(sky.asked) == 1
    sky.after(1900)  # an hour later: noticed now, asked at the next refresh
    sky.after(20)
    assert len(sky.asked) == 2


@pytest.mark.parametrize("error, wait", [
    (urllib.error.HTTPError("", 403, "", {}, io.BytesIO()), 3600), (OSError(), 300), (ValueError(), 300)])
def test_leaves_adsb_im_alone_after_an_error(sky, error, wait):
    sky.answer = error
    sky.after(0)
    assert sky.after(40) == ("", "Route not known")
    sky.after(wait - 20)
    assert len(sky.asked) == 1
    sky.after(40)
    assert len(sky.asked) == 2


def test_request_is_json_with_a_contact(monkeypatch):
    sent = []

    class Opener:
        def open(self, req, timeout):
            sent.append(req)
            return io.BytesIO(b"[null]")
    monkeypatch.setattr(radar, "get", REAL_GET)
    monkeypatch.setattr(radar, "OPENER", Opener())
    assert radar.routeset({"EXS3WP": (52.44, -1.73)}) == {"EXS3WP": None}
    req = sent[0]
    assert (req.get_method(), req.full_url) == ("POST", "http://adsb.im/api/0/routeset")
    assert json.loads(req.data) == {"planes": [{"callsign": "EXS3WP", "lat": 52.44, "lng": -1.73}]}
    assert "github.com/judevincy/sky-above" in req.get_header("User-agent")
    assert req.get_header("Content-type") == "application/json"
