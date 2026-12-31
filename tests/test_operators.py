import gzip, json, os, tempfile, unittest

from custom_components.sky_above import operators, radar


def raw(extra=()):
    data = {"{:03X}".format(i): {"n": "Op {}".format(i)} for i in range(1100)}
    data.update(extra)
    return gzip.compress(json.dumps(data).encode())


class Operators(unittest.TestCase):
    def test_reads_the_gzipped_list(self):
        self.assertEqual(operators.parse(raw({"LXJ": {"n": "Flexjet"}}))["LXJ"], "Flexjet")

    def test_broken_download_is_refused(self):
        with self.assertRaises(ValueError):
            operators.parse(b'{"LXJ": {"n": "Flexjet"}}')

    def test_no_saved_list(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(operators.load(os.path.join(d, "none.json"))["names"], {})

    def test_name_order(self):
        names = {"LXJ": "Flexjet", "EZY": "Easyjet Uk", "ABC": "Right Name"}
        for call, airline, want in (("LXJ654", "", "Flexjet"), ("ABC12", "Old Name", "Right Name"),
                                    ("EZY12AB", "easyJet", "easyJet"), ("ZZZ1", "Only Here", "Only Here"),
                                    ("GABCD", "", "")):
            self.assertEqual(radar.operator_name(call, names, airline), want, call)

    def test_company_jet_shows_operator_and_charter_and_keeps_owner(self):
        plane = {"hex": "a89c29", "flight": "LXJ654", "r": "N654FX", "ownOp": "MIRASOL CAPITAL LLC",
                 "lat": 52.5, "lon": -1.7, "alt_baro": 25000}
        cache = {"aircraft:a89c29": {"t": 0, "d": None}, "route:LXJ654": {"t": 0, "d": None},
                 "callsign:LXJ654": {"t": 0, "d": None}, "code:LXJ": {"t": 0, "d": True}}
        flight = radar.build([plane], 52.48, -1.78, 50, cache, 0, names={"LXJ": "Flexjet"})[0]
        self.assertEqual((flight["who"], flight["kind"], flight["owner"]),
                         ("Flexjet", "charter", "Mirasol Capital Llc"))


if __name__ == "__main__":
    unittest.main()
