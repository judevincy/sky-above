"""Shared fixtures. Nothing in the tests touches the network."""
import copy, shutil
from pathlib import Path
from unittest.mock import patch
import pytest

PLANE = {"hex": "abc123", "flight": "BAW1", "iata": "BA1", "reg": "G-TEST", "kind": "airline", "who": "British Airways",
         "owner": "British Airways", "type": "A320", "notable": "", "tags": "", "link": "", "heli": False, "dest": "London",
         "dest_code": "LHR", "origin": "Edinburgh", "origin_code": "EDI", "alt_ft": 1400, "climb": 0, "mph": 121,
         "track": 90, "miles": 5.0, "bearing": 10, "squawk": "1234", "emergency": False, "photo": "https://x/y.jpg", "photo_big": ""}

def plane(**kw):
    return {**PLANE, **kw}

class Sky:
    def __init__(self): self.flights, self.error, self.calls = [], None, []
    def refresh(self, radar, lat, lon, nm):
        self.calls.append((lat, lon, nm))
        return {"updated": str(len(self.calls)), "radius_nm": nm, "counts": {}, "error": self.error, "flights": copy.deepcopy(self.flights)}

@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations): yield

@pytest.fixture(autouse=True)
def sky():
    s = Sky()
    with patch("custom_components.sky_above.radar.Radar.refresh", autospec=True, side_effect=s.refresh), \
         patch("custom_components.sky_above.watchlist.update", return_value=None) as upd:
        s.update = upd
        yield s

@pytest.fixture
def config_dir(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)
    return tmp_path
