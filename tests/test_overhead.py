"""Sample-data tests for the emergency flag that overhead.build() sets.

Run from the repository root:

    python3 -m unittest discover -s tests

The records use a `~`-prefixed hex and no callsign, so build() makes no
network lookups.
"""

import os
import sys
import time
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), "..", "flight_tracker")
)

import overhead  # noqa: E402

# Near KROC (Rochester, NY); the home position matches each record, so every
# aircraft sits within range.
HOME_LAT, HOME_LON, RADIUS_NM = 43.12, -77.67, 25


def record(**over):
    base = {
        "hex": "~abc123",
        "lat": HOME_LAT,
        "lon": HOME_LON,
        "alt_baro": 5000,
        "gs": 200,
        "squawk": "1200",
    }
    base.update(over)
    return base


class EmergencyFlagTests(unittest.TestCase):
    def build(self, items):
        return overhead.build(items, HOME_LAT, HOME_LON, RADIUS_NM, {}, time.time())

    def test_normal_flight_is_not_an_emergency(self):
        flights = self.build([record(squawk="1200")])
        self.assertEqual(len(flights), 1)
        self.assertFalse(flights[0]["emergency"])

    def test_squawk_7700_is_an_emergency(self):
        flights = self.build([record(hex="~def456", squawk="7700")])
        self.assertEqual(len(flights), 1)
        self.assertTrue(flights[0]["emergency"])
        self.assertEqual(flights[0]["squawk"], "7700")

    def test_malformed_record_is_skipped_without_crashing(self):
        # A non-numeric lat is dropped by clean(), so the record has no
        # position and build() skips it; a non-dict is ignored too.
        items = [
            record(hex="~def456", squawk="7700"),
            record(lat="not-a-number", squawk="7500"),
            "garbage",
        ]
        flights = self.build(items)
        self.assertEqual(len(flights), 1)
        self.assertEqual(flights[0]["squawk"], "7700")


class ClassifyTests(unittest.TestCase):
    def test_airline_callsign_without_route_is_airline(self):
        for call in ("SHT6U", "EZY31XA", "KLM89A", "BAW123"):
            self.assertEqual(overhead.classify("G-XXXX", call, "", 0, ""), "airline", call)

    def test_registration_callsign_stays_private(self):
        for call in ("G-ABCD", "N123AB", ""):
            self.assertEqual(overhead.classify("", call, "", 0, ""), "private", call)

    def test_police_military_ambulance_win_over_airline_pattern(self):
        self.assertEqual(overhead.classify("", "UKP41", "", 0, ""), "police")
        self.assertEqual(overhead.classify("", "RRR1234", "", 1, ""), "military")
        self.assertEqual(overhead.classify("", "HLE12", "", 0, ""), "ambulance")


class PauseTests(unittest.TestCase):
    def test_no_pause_for_first_two_failures(self):
        st = {}
        for _ in range(2):
            st = overhead.next_pause(st, False, 1000)
            self.assertEqual(st["until"], 1000)

    def test_pause_grows_and_caps_at_five_minutes(self):
        st = {}
        waits = []
        for _ in range(9):
            st = overhead.next_pause(st, False, 1000)
            waits.append(st["until"] - 1000)
        self.assertEqual(waits, [0, 0, 30, 60, 120, 240, 300, 300, 300])

    def test_success_resets(self):
        st = overhead.next_pause({"fails": 5, "until": 5000}, True, 1000)
        self.assertEqual(st, {"fails": 0, "until": 0})


if __name__ == "__main__":
    unittest.main()
