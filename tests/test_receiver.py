"""The user's own receiver, alone and merged with the online feeds. Made-up data, no network."""

from unittest.mock import patch

import pytest

from custom_components.sky_above import radar

HOME = (43.12, -77.67)
URL = "http://receiver.test/data/aircraft.json"


@pytest.fixture(autouse=True)
def sky():
    """These tests run the real refresh, which conftest.py replaces for the others."""


def rec(hex="abc123", **over):
    return {"hex": hex, "lat": HOME[0], "lon": HOME[1], "alt_baro": 5000, **over}


@pytest.mark.parametrize("typed,used", [
    ("", ""),
    ("192.168.1.50:8080", "http://192.168.1.50:8080/data/aircraft.json"),
    (" http://pi.local/skyaware/ ", "http://pi.local/skyaware/data/aircraft.json"),
    ("https://host/x/aircraft.json", "https://host/x/aircraft.json"),
])
def test_address(typed, used):
    assert radar.receiver_url(typed) == used


@pytest.mark.parametrize("typed", ["file:///etc/passwd", "ftp://host", "http://"])
def test_bad_address(typed):
    with pytest.raises(ValueError):
        radar.receiver_url(typed)


def test_receiver_wins_and_online_fills_the_gaps():
    online = [rec(r="G-TEST", ownOp="Test Air", alt_baro=1000, dbFlags=1), rec("def456")]
    own = [{"hex": "ABC123", "alt_baro": 2000}]
    out = {p["hex"].lower(): p for p in radar.merge(online, own)}
    assert len(out) == 2
    assert out["abc123"]["alt_baro"] == 2000 and out["abc123"]["r"] == "G-TEST"
    assert out["abc123"]["lat"] == HOME[0] and out["abc123"]["dbFlags"] == 1


def test_old_messages_and_positions_are_left_out():
    data = {"now": 1, "aircraft": [rec("a1", seen=90), rec("a2", seen_pos=45), rec("a3", seen_pos=2), "junk"]}
    with patch.object(radar, "get", return_value=data):
        items, _ = radar.read_receiver(URL)
    assert [p["hex"] for p in items] == ["a2", "a3"]
    assert "lat" not in items[0] and "lat" in items[1]


def test_everything_heard_is_listed_beyond_the_nearest_50():
    near = [rec("~%d" % i) for i in range(50)]
    far = [rec("~far", lat=HOME[0] + 1), rec("~online", lat=HOME[0] + 1)]
    with patch.object(radar, "lookup", side_effect=lambda job: (":".join(job), None, False)):
        out = radar.build(near + far, *HOME, 150, {}, 0, heard={"~far"})
    assert len(out) == 51 and out[-1]["hex"] == "~far"


def test_airline_code_names_a_flight_with_no_listed_route():
    asked = []

    def lookup(job):
        asked.append(job)
        data = {"name": "Test Air"} if job[0] == "airline" else None
        return ":".join(job), data, True

    cache, items = {}, [rec("~1", flight="TST7W"), rec("~2", flight="GABCD")]
    with patch.object(radar, "lookup", side_effect=lookup):
        radar.build(items, *HOME, 25, cache, 1000)
        out = radar.build(items, *HOME, 25, cache, 1001)
    assert [f["who"] for f in out] == ["Test Air", "Owner not shared"]
    assert [j for j in asked if j[0] == "airline"] == [("airline", "TST")]


def run(tmp_path, own, online, times=(1000,), receiver=URL):
    """Refresh at each time. own is what the receiver's address answers, online is what the feeds answer."""
    sky = radar.Radar(str(tmp_path))
    sky.receiver = receiver
    reply = lambda url, timeout=None: own() if url == URL else {}
    out = None
    with patch.object(radar, "get", side_effect=reply), patch.object(radar, "feed", return_value=online), \
            patch.object(radar, "lookup", side_effect=lambda job: (":".join(job), None, False)):
        for t in times:
            with patch.object(radar.time, "time", return_value=t):
                out = sky.refresh(*HOME, 25)
    return out


def down():
    raise OSError


@pytest.mark.parametrize("quick,waits", [(False, [6, 6, 6]), (True, [3, 3])])
def test_feeds_give_up_sooner_when_the_receiver_is_answering(quick, waits):
    seen = []

    def slow(url, timeout):
        seen.append(timeout)
        raise TimeoutError

    with patch.object(radar, "get", slow), patch.object(radar.time, "sleep"):
        assert radar.feed(*HOME, 25, quick=quick)[0] is None
    assert seen == waits


def test_without_a_receiver_nothing_changes(tmp_path):
    out = run(tmp_path, down, ([rec("~1")], None), receiver="")
    assert len(out["flights"]) == 1 and "receiver" not in out


def test_both_together(tmp_path):
    out = run(tmp_path, lambda: {"now": 1, "aircraft": [rec("~2")]}, ([rec("~1")], None))
    assert len(out["flights"]) == 2 and out["receiver"] is True


def test_receiver_off_leaves_online_data(tmp_path):
    out = run(tmp_path, down, ([rec("~1")], None))
    assert len(out["flights"]) == 1 and out["receiver"] is False and out["error"] is None


def test_internet_off_leaves_the_receiver(tmp_path):
    out = run(tmp_path, lambda: {"now": 1, "aircraft": [rec("~2")]}, (None, "No live data"))
    assert len(out["flights"]) == 1 and out["error"] is None


def test_a_file_that_stops_changing_is_not_used(tmp_path):
    frozen = lambda: {"now": 1, "aircraft": [rec("~2")]}
    out = run(tmp_path, frozen, ([], None), times=(1000, 1020))
    assert out["flights"] == [] and out["receiver"] is False
