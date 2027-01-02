"""Tests of the plane lookups with made-up data. Nothing here uses the network."""

import os
import tempfile
import time
import unittest

from custom_components.sky_above import radar, watchlist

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
        return radar.build(items, HOME_LAT, HOME_LON, RADIUS_NM, {}, time.time())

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
            self.assertEqual(radar.classify("G-XXXX", call, "", 0, ""), "airline", call)

    def test_registration_callsign_stays_private(self):
        for call in ("G-ABCD", "N123AB", ""):
            self.assertEqual(radar.classify("", call, "", 0, ""), "private", call)

    def test_police_military_ambulance_win_over_airline_pattern(self):
        self.assertEqual(radar.classify("", "UKP41", "", 0, ""), "police")
        self.assertEqual(radar.classify("", "RRR1234", "", 1, ""), "military")
        self.assertEqual(radar.classify("", "HLE12", "", 0, ""), "ambulance")

    def test_police_and_ambulance_of_other_countries(self):
        for call, kind in (("BPO221", "police"), ("FGN12", "police"), ("CHX41", "ambulance"), ("RGA15", "ambulance")):
            self.assertEqual(radar.classify("", call, "", 0, ""), kind, call)
        # private planes flying under their registration
        for reg, call in (("PH-HCA", "PHHCA"), ("PH-PHB", "PHPHB")):
            self.assertEqual(radar.classify(reg, call, "", 0, ""), "private", call)
        self.assertFalse(radar.POLICE & radar.AMBULANCE)

    def test_own_callsigns(self):
        own = {"police": ["xyz", "G-ABCD", "N123"], "ambulance": ["LIFE"]}
        kind = lambda reg, call: radar.classify(reg, call, "", 0, "", own=own)
        self.assertEqual(kind("", "XYZ7"), "police")
        self.assertEqual(kind("G-ABCD", "BAW12"), "police")
        self.assertEqual(kind("N123", "N123"), "police")
        self.assertEqual(kind("N1234", "N1234"), "private")
        self.assertEqual(kind("", "LIFE21"), "ambulance")
        self.assertEqual(kind("G-TEST", "BAW12"), "airline")


def airport(code, lat, lon):
    return {"name": code + " Airport", "location": code.title(), "iata": code, "icao": "",
            "lat": lat, "lon": lon}


AMS, MAN = airport("AMS", 52.3086, 4.76389), airport("MAN", 53.3537, -2.27495)
CAG = {"latitude": 39.2515, "longitude": 9.05428, "municipality": "Cagliari", "iata_code": "CAG"}
AMS_DB = {"latitude": 52.3086, "longitude": 4.76389, "municipality": "Amsterdam", "iata_code": "AMS"}


class RouteTests(unittest.TestCase):
    """No network: lookup() is replaced, so only the choice between sources is tested."""

    def build(self, answers, call="KLM89A", lat=53.3, lon=-1.5, track=280, alt=20000):
        original = radar.lookup
        self.asked = []

        def fake(job):
            self.asked.append(job)
            return "{}:{}".format(*job), answers.get(job[0]), True
        radar.lookup = fake
        try:
            item = record(hex="~abc123", flight=call, lat=lat, lon=lon, track=track, alt_baro=alt)
            ground = []
            found = radar.build([item], lat, lon, RADIUS_NM, {}, time.time(), heard={"~abc123"}, ground=ground)
            return (found + ground)[0]
        finally:
            radar.lookup = original

    def test_route_list_beats_out_of_date_adsbdb_route(self):
        f = self.build({"route": radar.route_airports({"_airports": [AMS, MAN]}),
                        "callsign": {"origin": AMS_DB, "destination": CAG,
                                     "airline": {"name": "KLM"}}})
        self.assertEqual((f["origin_code"], f["dest_code"], f["who"]), ("AMS", "MAN", "KLM"))

    def test_adsbdb_is_the_fallback(self):
        f = self.build({"callsign": {"origin": AMS_DB, "destination":
                                     {"latitude": 53.3537, "longitude": -2.27495, "iata_code": "MAN",
                                      "municipality": "Manchester"}}})
        self.assertEqual((f["origin_code"], f["dest_code"]), ("AMS", "MAN"))

    def test_airline_style_callsign_without_any_route_is_charter(self):
        f = self.build({}, call="NJU320D")
        self.assertEqual((f["kind"], f["dest"], f["who"]), ("charter", "No public route", "NetJets UK"))

    def test_charter_company_name_comes_before_the_owner(self):
        self.assertEqual(self.build({}, call="JFU06WL")["who"], "Jetfly Aviation UK")
        item = record(flight="JFU06WL", ownOp="Someone Else")
        cache = {k + "JFU6WL": {"t": time.time(), "d": None} for k in ("route:", "callsign:")}
        cache["callsign:JFU06WL"] = cache["callsign:JFU6WL"]
        f = radar.build([item], HOME_LAT, HOME_LON, RADIUS_NM, cache, time.time())[0]
        self.assertEqual((f["kind"], f["who"], f["owner"]), ("charter", "Jetfly Aviation UK", "Someone Else"))

    def test_private_plane_has_no_public_route(self):
        f = self.build({}, call="N542JB")
        self.assertEqual((f["kind"], f["dest"]), ("private", "No public route"))

    def test_training_flight_back_to_the_same_airport_is_charter(self):
        f = self.build({"callsign": {"origin": AMS_DB, "destination": AMS_DB,
                                     "airline": {"name": "Flying School"}}}, call="LDG48")
        self.assertEqual(f["kind"], "charter")

    def test_known_airline_stays_airline_when_one_flight_has_no_route(self):
        now, cache = time.time(), {}
        cache["route:EXS1"] = {"t": now, "d": radar.route_airports({"_airports": [AMS, MAN]})}
        self.assertFalse(radar.is_charter("EXS1", cache, now))
        cache.update({"route:EXS2": {"t": now, "d": None}, "callsign:EXS2": {"t": now, "d": None}})
        self.assertFalse(radar.is_charter("EXS2", cache, now))

    def test_not_called_charter_while_a_source_is_unreachable(self):
        now = time.time()
        self.assertFalse(radar.is_charter("NJU320D", {"route:NJU320D": {"t": now, "d": None}}, now))

    def test_route_that_does_not_fit_keeps_the_airline(self):
        f = self.build({"callsign": {"origin": AMS_DB, "destination": CAG}})
        self.assertEqual((f["kind"], f["dest"]), ("airline", "Route not known"))

    def test_route_that_does_not_fit_the_position_is_hidden(self):
        f = self.build({"callsign": {"origin": AMS_DB, "destination": CAG}})
        self.assertEqual((f["dest"], f["dest_code"]), ("Route not known", ""))

    def test_out_and_back_route_follows_the_direction_of_flight(self):
        stops = radar.route_airports({"_airports": [MAN, AMS, MAN]})
        self.assertEqual(self.build({"route": stops}, track=280)["dest_code"], "MAN")
        self.assertEqual(self.build({"route": stops}, track=100)["dest_code"], "AMS")

    def test_out_of_date_route_is_hidden_when_the_plane_heads_the_other_way(self):
        # FDX5201 on 30 December 2026: listed Dublin - Stansted - Paris, seen over Gloucester heading north-west
        dub, stn, cdg = (dict(latitude=a, longitude=b) for a, b in ((53.42, -6.27), (51.88, .24), (49.01, 2.55)))
        self.assertEqual(radar.pick_leg(51.96, -2.3, 297, [dub, stn, cdg]), (None, None))
        self.assertEqual(radar.pick_leg(51.96, -2.3, 110, [dub, stn, cdg]), (dub, stn))
        self.assertTrue(radar.wrong_way(51.96, -2.3, 297, dub, stn))
        self.assertFalse(radar.wrong_way(51.96, -2.3, None, dub, stn))
        self.assertFalse(radar.wrong_way(52.0, -.3, 297, dub, stn))       # turning to land, 40 km out

    def test_out_of_date_route_is_hidden_when_the_plane_is_landing_somewhere_else(self):
        # EXS3WP on 2 January 2027: landing at Birmingham, listed as East Midlands - Verona and Lanzarote - Manchester
        ema, vrn = airport("EMA", 52.8311, -1.32806), airport("VRN", 45.3957, 10.8885)
        ace = {"latitude": 28.9455, "longitude": -13.6052, "iata_code": "ACE"}
        man = {"latitude": 53.34938, "longitude": -2.27952, "iata_code": "MAN"}
        answers = {"route": radar.route_airports({"_airports": [ema, vrn]}),
                   "callsign": {"origin": ace, "destination": man, "airline": {"name": "Jet2.com"}}}
        here = dict(call="EXS3WP", lat=52.44, lon=-1.73, track=325)
        self.build(answers, alt="bad", **here)  # a malformed height must not stop the refresh
        for alt in (825, 0, "ground"):
            f = self.build(answers, alt=alt, **here)
            self.assertEqual((f["dest"], f["dest_code"], f["origin_code"], f["who"]),
                             ("Route not known", "", "", "Jet2.com"), alt)
        # the same plane really leaving East Midlands keeps its route
        f = self.build(answers, call="EXS3WP", lat=52.80, lon=-1.25, track=120, alt=1200)
        self.assertEqual((f["origin_code"], f["dest_code"]), ("EMA", "VRN"))

    def test_low_flying_keeps_routes_that_can_be_right(self):
        bhx, pmi = (dict(latitude=a, longitude=b) for a, b in ((52.4539, -1.748), (39.55, 2.74)))
        self.assertFalse(radar.off_route(52.20, -1.60, 3000, bhx, pmi))   # 30 km out on the approach
        self.assertFalse(radar.off_route(51.5, -1.0, 9000, bhx, pmi))     # no longer low
        self.assertFalse(radar.off_route(51.5, -1.0, None, bhx, pmi))     # height not known
        self.assertTrue(radar.off_route(51.5, -1.0, 2000, bhx, pmi))
        kirkwall, fair_isle = (dict(latitude=a, longitude=b) for a, b in ((58.958, -2.905), (59.535, -1.628)))
        self.assertFalse(radar.off_route(59.25, -2.27, 1000, kirkwall, fair_isle))  # island hop

    def test_route_list_is_only_asked_about_airline_callsigns(self):
        self.build({}, call="GABCD")
        self.assertNotIn("route", [kind for kind, _ in self.asked])

    def test_route_key_drops_leading_zeros(self):
        for call, key in (("EZY0012", "EZY12"), ("EZY0000", "EZY0"), ("EZY00AB", "EZY0AB"),
                          ("KLM89A", "KLM89A"), ("GABCD", ""), ("", "")):
            self.assertEqual(radar.route_key(call), key)

    def test_malformed_route_is_rejected(self):
        for bad in ({"_airports": [dict(AMS, lat=None), MAN]}, {}):
            with self.assertRaises((ValueError, KeyError)):
                radar.route_airports(bad)


def list_csv(count, extra=(), columns=None):
    """A Plane-Alert style CSV with `count` made-up aircraft plus the `extra` lines."""
    head = columns or "$ICAO,$Registration,$Operator,$Type,$ICAO Type,#CMPG,$Tag 1,$#Tag 2,$#Tag 3,Category,$#Link"
    rows = ["{:06X},T{},Test,Test,T,Civ,a,b,c,Distinctive,".format(0xF00000 + i, i) for i in range(count)]
    return "\n".join([head, *extra, *rows]).encode("utf-8-sig")


POLICE = "4010AC,G-EMID,National Police Air Service,Eurocopter EC135,EC35,Pol,Eye,Squad,Beat,UK National Police Air Service,https://example.org/npas"
MEDIC = "4070AA,G-NHEM,Northern Ireland Air Ambulance,AW109,A109,Civ,x,y,z,Flying Doctors,"
WARBIRD = "4060BB,G-AAAA,Heritage Flight,Spitfire,SPIT,Civ,Warbird,,,Historic,https://example.org/spit"


class WatchlistTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "watchlist.db")

    def tearDown(self):
        self.dir.cleanup()

    def store(self):
        rows = watchlist.parse(list_csv(1000, (POLICE, MEDIC, WARBIRD)))
        watchlist.write(self.path, rows, '"v1"')

    def fly(self, hexcode):
        original, radar.lookup = radar.lookup, lambda job: ("{}:{}".format(*job), None, True)
        try:
            return radar.build([record(hex=hexcode)], HOME_LAT, HOME_LON, RADIUS_NM, {}, time.time(), self.path)[0]
        finally:
            radar.lookup = original

    def test_radar_works_before_the_first_download(self):
        f = self.fly("4060bb")
        self.assertEqual((f["kind"], f["notable"]), ("private", ""))

    def test_damaged_list_is_ignored(self):
        with open(self.path, "w") as out:
            out.write("not a database")
        self.assertEqual(self.fly("4060bb")["notable"], "")

    def test_listed_aircraft_gets_its_details(self):
        self.store()
        f = self.fly("4060bb")
        self.assertEqual((f["notable"], f["tags"], f["type"], f["owner"], f["reg"], f["link"]),
                         ("Historic", "Warbird", "Spitfire", "Heritage Flight", "G-AAAA", "https://example.org/spit"))
        self.assertEqual(self.fly("~123456")["notable"], "")

    def test_police_and_air_ambulance_come_from_the_list(self):
        self.store()
        self.assertEqual(self.fly("4010ac")["kind"], "police")
        self.assertEqual(self.fly("4070aa")["kind"], "ambulance")

    def test_bad_downloads_are_refused(self):
        for bad in (list_csv(5), list_csv(1000, columns="a,b,c"), b"<html>error</html>"):
            with self.assertRaises(ValueError):
                watchlist.parse(bad)

    def test_change_marker_is_kept(self):
        self.assertEqual(watchlist.saved_etag(self.path), "")
        self.store()
        self.assertEqual(watchlist.saved_etag(self.path), '"v1"')


class PauseTests(unittest.TestCase):
    def test_no_pause_for_first_two_failures(self):
        st = {}
        for _ in range(2):
            st = radar.next_pause(st, False, 1000)
            self.assertEqual(st["until"], 1000)

    def test_pause_grows_and_caps_at_five_minutes(self):
        st = {}
        waits = []
        for _ in range(9):
            st = radar.next_pause(st, False, 1000)
            waits.append(st["until"] - 1000)
        self.assertEqual(waits, [0, 0, 30, 60, 120, 240, 300, 300, 300])

    def test_success_resets(self):
        st = radar.next_pause({"fails": 5, "until": 5000}, True, 1000)
        self.assertEqual(st, {"fails": 0, "until": 0})

