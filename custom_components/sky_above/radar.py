"""Fetch, look up and sort the aircraft near home. Plain blocking code, run in an executor."""
import json, math, os, re, sqlite3, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

from . import operators

UA = "sky-above/2 (+https://github.com/judevincy/sky-above)"
TIMEOUT = 6
SHORT_TIMEOUT = 3  # for the receiver, and for the online feeds while it is answering
GROUND_AGE = 600  # a parked aircraft sends its position rarely, so keep the last one this long
FI = "https://opendata.adsb.fi/api/v2/lat/{}/lon/{}/dist/{}"
LOL = "https://api.adsb.lol/v2/lat/{}/lon/{}/dist/{}"
DB = "https://api.adsbdb.com/v0/{}/{}"
ROUTES = "https://vrs-standing-data.adsb.lol/routes/{}/{}.json"
# adsb.im takes programs it has not approved only over plain http, with a contact in the User-Agent,
# many callsigns in one request and at most one request every 30 seconds. https gets a refusal.
ROUTESET = "http://adsb.im/api/0/routeset"
ROUTESET_EVERY = 30
ROUTESET_MAX = 100  # callsigns in one request, as tar1090 does
HELI_TYPES = {"EC20","EC30","EC35","EC45","EC55","EC75","H135","H145","H160","H175","A109","A119",
    "A139","A169","A189","S61","S70","S76","S92","B06","B105","B212","B412","B429","B505","R22",
    "R44","R66","EXPL","H47","CH47","H64","H60","NH90","PUMA","AS32","AS50","AS55","AS65","GAZL",
    "LYNX","WILD","MRLN","EH10","G2CA","EN28","EN48"}


# Charter companies by callsign, each checked by hand. adsbdb.com cannot be used for this: it still
# gives JFU to Jet4you of Morocco, for example. These are always shown as charter.
CHARTER = {"JFU": "Jetfly Aviation UK", "JFA": "Jetfly Aviation", "NJU": "NetJets UK", "LXJ": "Flexjet"}

# Police and air ambulance operators by callsign, each one found in the FAA's list of operator codes (JO 7340.2).
# Only used when a number follows: a Dutch private plane, PH-HCA, flies as PHHCA and is not the police of Hessen (PHH).
POLICE = {
    "BPO", "EDL", "HBT", "LIB", "NRW", "PBB", "PBW", "PHH", "PHS", "PIK", "PMV", "PPH", "SRP",  # Germany
    "FGN", "POF", "LUX", "DGC", "DGP",  # France, Luxembourg, Spain
    "ROP", "UAP", "FPL", "GRY",  # Oman, UAE, Australia, New York State
}
AMBULANCE = {
    "CHX", "AMB", "RGA", "SAZ", "TYW",  # Germany, Switzerland, Austria
    "DOC", "BNO", "DOK", "SWE", "DFL",  # Norway, Denmark, Sweden
    "HTT", "SLG", "NVT", "ABZ", "MCY", "LYA",  # Canada, USA, Bahamas, South Africa, Libya
}

MAX_BYTES = 5_000_000
NUMBERS = ("lat", "lon", "gs", "track", "true_heading", "baro_rate", "geom_rate",
           "alt_geom", "dbFlags", "ias", "tas", "mach", "wd", "ws", "oat", "tat", "nav_altitude_mcp",
           "rssi", "seen", "seen_pos")
STRINGS = ("hex", "flight", "r", "t", "desc", "ownOp", "squawk", "category", "emergency", "type")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # urllib then raises HTTPError


OPENER = urllib.request.build_opener(NoRedirect)


def get(url, timeout=TIMEOUT, body=None):
    """The JSON at this address. With a body, that is sent as JSON in a POST."""
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"], body = "application/json", json.dumps(body).encode()
    req = urllib.request.Request(url, data=body, headers=headers)
    with OPENER.open(req, timeout=timeout) as r:
        raw = r.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("response too large")
    return json.loads(raw)


def clean(p):
    """Drop fields with the wrong type, so one bad record cannot stop the script."""
    if not isinstance(p, dict):
        return {}
    p = dict(p)
    for keys, kind in ((NUMBERS, (int, float)), (STRINGS, str)):
        for k in keys:
            if k in p and (not isinstance(p[k], kind) or isinstance(p[k], bool)):
                del p[k]
    if not isinstance(p.get("dbFlags", 0), int):
        del p["dbFlags"]  # used as a bit mask by classify(), so it must be a whole number
    return p


def load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, data):
    tmp = "{}.{}.tmp".format(path, os.getpid())
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, path)


def feed(lat, lon, nm, quick=False):
    """quick: the receiver already has aircraft to show, so give up on the online feeds sooner."""
    errors = []
    for url in (FI, LOL) if quick else (FI, LOL, FI):
        try:
            if errors:
                time.sleep(1)  # adsb.fi allows 1 request a second
            data = get(url.format(lat, lon, nm), SHORT_TIMEOUT if quick else TIMEOUT)
            items = data.get("aircraft", data.get("ac"))
            if not isinstance(items, list):
                raise ValueError("no aircraft list")
            return items, None
        except Exception as e:
            errors.append(type(e).__name__)
    return None, "No live data ({})".format(", ".join(errors))


def receiver_url(text):
    """The aircraft.json address of the user's own receiver, from whatever they typed. "" when empty."""
    text = (text or "").strip()
    if not text:
        return ""
    parts = urllib.parse.urlsplit(text if "://" in text else "http://" + text)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("not a web address")
    path = parts.path
    if not path.endswith(".json"):
        path = path.rstrip("/") + "/data/aircraft.json"
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, parts.query, ""))


def read_receiver(url):
    """What a readsb, tar1090 or dump1090-fa receiver hears now, and the time it wrote that."""
    data = get(url, SHORT_TIMEOUT)
    if not isinstance(data, dict) or not isinstance(data.get("aircraft"), list):
        raise ValueError("no aircraft list")
    items = []
    for p in map(clean, data["aircraft"]):
        if not p.get("hex") or _age(p, "seen") > 60:
            continue
        if p.get("alt_baro") == "ground":
            # readsb moves a position older than a minute to lastPosition
            last = clean(p.get("lastPosition"))
            if p.get("lat") is None and "lat" in last and "lon" in last:
                p.update({k: last[k] for k in ("lat", "lon", "seen_pos") if k in last})
            limit = GROUND_AGE
        else:
            limit = 30  # an old position must not replace a newer online one
        if _age(p, "seen_pos") > limit:
            p.pop("lat", None)
            p.pop("lon", None)
        items.append(p)
    return items, data.get("now")


def _age(p, key):
    value = p.get(key, 0)
    return value if isinstance(value, (int, float)) else 0


def merge(online, own):
    """Both lists, one record for each aircraft. The receiver's values are newer, so they win;
    the online record fills what it does not send, such as registration, type and owner."""
    out = {}
    for p in map(clean, online):
        if p.get("hex"):
            out[p["hex"].strip().lower()] = p
    for p in own:
        key = p["hex"].strip().lower()
        other = out.get(key, {})
        flags = other.get("dbFlags", 0) | p.get("dbFlags", 0)
        out[key] = {**other, **p, "dbFlags": flags}
    return list(out.values())


def next_pause(state, ok, now):
    """Fetch pause after repeated feed failures: none for 2 failures in a row, then 30 s, doubling to 5 min."""
    if ok:
        return {"fails": 0, "until": 0}
    fails = int(state.get("fails", 0)) + 1
    wait = 0 if fails < 3 else min(300, 30 * 2 ** (fails - 3))
    return {"fails": fails, "until": now + wait}


def dist_nm(a, b, c, d):
    p1, p2 = math.radians(a), math.radians(c)
    h = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(d - b) / 2) ** 2)
    return 3440.065 * 2 * math.asin(min(1, math.sqrt(h)))


def bearing(a, b, c, d):
    p1, p2, dl = math.radians(a), math.radians(c), math.radians(d - b)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return round((math.degrees(math.atan2(y, x)) + 360) % 360)


def route_airports(res):
    """Airports of one adsb.lol route, in flying order and in the adsbdb.com airport format."""
    stops = []
    for a in res["_airports"]:
        if not all(isinstance(a[k], (int, float)) for k in ("lat", "lon")):
            raise ValueError("bad airport")
        stops.append({"latitude": a["lat"], "longitude": a["lon"], "name": a.get("name") or "",
                      "municipality": a.get("location") or "", "iata_code": a.get("iata") or "",
                      "icao_code": a.get("icao") or ""})
    return stops


def routeset(asked):
    """What adsb.im knows about these callsigns: {callsign: airports, or None when it has no route that fits}.
    It is told where each plane is, {callsign: (lat, lon)}, and says whether the route can be right."""
    answer = get(ROUTESET, body={"planes": [{"callsign": c, "lat": lat, "lng": lon}
                                            for c, (lat, lon) in asked.items()]})
    if not isinstance(answer, list):
        raise ValueError("no list of routes")
    found = dict.fromkeys(asked)
    for r in answer:  # null for a callsign it does not know
        if isinstance(r, dict) and r.get("callsign") in found and r.get("plausible") is not False:
            try:
                found[r["callsign"]] = route_airports(r) or None
            except (KeyError, TypeError, ValueError, AttributeError):
                pass
    return found


def lookup(job):
    """Returns (key, data or None, cacheable)."""
    kind, ident = job
    try:
        if kind == "route":
            return kind + ":" + ident, route_airports(get(ROUTES.format(ident[:2], ident))), True
        res = get(DB.format(kind, urllib.parse.quote(ident)))["response"]
        if kind == "airline":
            return kind + ":" + ident, res[0], True
        return kind + ":" + ident, res["aircraft" if kind == "aircraft" else "flightroute"], True
    except urllib.error.HTTPError as e:
        return kind + ":" + ident, None, e.code == 404
    except Exception:
        return kind + ":" + ident, None, False


def fresh(cache, key, now):
    e = cache.get(key)
    if not e:
        return False
    if key.startswith(("callsign:", "route:")):
        return now - e["t"] < 6 * 3600
    return e["d"] is not None or now - e["t"] < 86400


def tidy(name):
    name = (name or "").strip()
    return name.title() if name and name == name.upper() else name


def is_heli(p, info):
    t = (p.get("t") or info.get("icao_type") or "").upper()
    return (p.get("category") == "A7" or t in HELI_TYPES or t.startswith("AW")
            or "copter" in (p.get("desc") or "").lower())


AIRLINE_CALL = re.compile(r"^[A-Z]{3}[0-9]{1,4}[A-Z]{0,2}$")


def route_key(call):
    """Callsign as the route list spells it (EZY0012 is EZY12), or "" if it cannot be in the list."""
    if not AIRLINE_CALL.match(call):
        return ""
    number = call[3:].lstrip("0")
    return call[:3] + (number if number[:1].isdigit() else "0" + number)


def watchlist(path, hexes):
    """Plane-Alert entries for these aircraft, by hex. Empty if the list was never downloaded."""
    if not hexes or not os.path.exists(path):
        return {}
    try:
        con = sqlite3.connect("file:{}?mode=ro".format(urllib.parse.quote(path)), uri=True)
        try:
            rows = con.execute("SELECT hex, reg, operator, type, grp, tags, category, link FROM aircraft"
                               " WHERE hex IN ({})".format(",".join("?" * len(hexes))), hexes).fetchall()
        finally:
            con.close()
    except sqlite3.Error:
        return {}
    keys = ("reg", "operator", "type", "group", "tags", "category", "link")
    return {r[0]: dict(zip(keys, r[1:])) for r in rows}


def goes_somewhere(stops):
    """True for a route between two different airports. Training flights are listed as A to A."""
    places = {(s["latitude"], s["longitude"]) for s in stops if s and "latitude" in s and "longitude" in s}
    return len(places) > 1


def is_charter(call, cache, now):
    """Company jets, charters and flying schools use airline-style callsigns too, but have no
    regular route. Says True only when both route sources answered and neither knows one, and
    no other flight with the same three-letter code has had a route."""
    rk = route_key(call)
    if not rk:
        return False
    listed, db = cache.get("route:" + rk), cache.get("callsign:" + call)
    route = (db or {}).get("d") or {}
    asked = (cache.get("routeset:" + call) or {}).get("d") or []
    if goes_somewhere((listed or {}).get("d") or []) or goes_somewhere(asked) or goes_somewhere(
            [route.get("origin"), route.get("destination")]):
        cache["code:" + rk[:3]] = {"t": now, "d": True}
        return False
    return bool(listed and db) and "code:" + rk[:3] not in cache


def plain(text):
    return re.sub(r"[^A-Z0-9]", "", str(text).upper())


def mine(entries, reg, call):
    """True if one of the user's own entries is this aircraft: a registration, or the start of its callsign."""
    for entry in entries or ():
        e = plain(entry)
        if e and e in (plain(reg), plain(call)):
            return True
        # G-ABCD and N123 are registrations, so they must match in full
        if len(e) >= 2 and "-" not in entry and not re.match(r"N\d", e) and plain(call).startswith(e):
            return True
    return False


def operator_name(call, listed, airline):
    """Who flies under this callsign's code: checked by hand, then the operator list, then adsbdb.com."""
    if not AIRLINE_CALL.match(call):
        return airline
    name = CHARTER.get(call[:3]) or listed.get(call[:3], "")
    # the same company, written better by adsbdb.com: "easyJet", not "Easyjet Uk"
    if airline and plain(name).startswith(plain(airline)):
        return airline
    return name or airline


def classify(reg, call, owner, flags, airline, listed=None, charter=False, own=None):
    reg, call, low, listed, own = reg.upper(), call.upper(), owner.lower(), listed or {}, own or {}
    for kind in ("police", "ambulance"):  # what the user typed comes first
        if mine(own.get(kind), reg, call):
            return kind
    code = call[:3] if call[3:4].isdigit() else ""
    if listed.get("group") == "Pol":
        return "police"
    if reg.startswith("G-POL") or call.startswith(("UKP", "NPAS")) or code in POLICE or "police" in low:
        return "police"
    if call.startswith(("HLE", "HEMS")) or code in AMBULANCE or "ambulance" in low:
        return "ambulance"
    if listed.get("category") == "Flying Doctors":
        return "ambulance"
    if flags & 1:
        return "military"
    if charter:
        return "charter"
    # Airline callsigns look like BAW123 or EZY31XA. Use that when the route lookup has no airline.
    return "airline" if airline or AIRLINE_CALL.match(call) else "private"


def detour(lat, lon, o, d):
    """Extra km flown by going from o to d through this position."""
    return 1.852 * (dist_nm(o["latitude"], o["longitude"], lat, lon)
                    + dist_nm(lat, lon, d["latitude"], d["longitude"])
                    - dist_nm(o["latitude"], o["longitude"], d["latitude"], d["longitude"]))


def wrong_way(lat, lon, track, o, d):
    """True if the plane is well clear of both airports and heading away from the destination.
    The listed route is then out of date. Near an airport planes turn every way, so nothing is said there."""
    if track is None:
        return False
    far = min(dist_nm(lat, lon, x["latitude"], x["longitude"]) for x in (o, d)) * 1.852 > 100
    return far and abs((bearing(lat, lon, d["latitude"], d["longitude"]) - track + 180) % 360 - 180) > 100


def pick_leg(lat, lon, track, stops, alt_ft=None):
    """The leg of a route that fits this position, or (None, None).
    Out-and-back legs fit equally well, so the direction of flight settles those."""
    legs = [(o, d) for o, d in zip(stops, stops[1:])
            if plausible(lat, lon, o, d) and not wrong_way(lat, lon, track, o, d)
            and not off_route(lat, lon, alt_ft, o, d)]

    def fit(leg):
        turn = 0
        if track is not None:
            turn = abs((bearing(lat, lon, leg[1]["latitude"], leg[1]["longitude"]) - track + 180) % 360 - 180)
        return round(detour(lat, lon, *leg)), turn
    return min(legs, key=fit) if legs else (None, None)


def plausible(lat, lon, o, d):
    try:
        a, b, c, e = o["latitude"], o["longitude"], d["latitude"], d["longitude"]
        km = lambda *x: dist_nm(*x) * 1.852
        return km(a, b, lat, lon) + km(lat, lon, c, e) <= 1.25 * km(a, b, c, e) + 150
    except (KeyError, TypeError):
        return False


def off_route(lat, lon, alt_ft, o, d):
    """True if the plane is too low to be between these two airports, so it is using another one.
    Low means near the runway: 15 km away when on the ground, and 10 km more for each 1,000 ft.
    Short hops are left alone, because island planes stay low all the way. Height is above sea
    level, so at a high airport this says nothing rather than something wrong."""
    if not isinstance(alt_ft, (int, float)) or alt_ft > 5000:
        return False
    km = lambda x, y: dist_nm(lat, lon, x, y) * 1.852
    trip = dist_nm(o["latitude"], o["longitude"], d["latitude"], d["longitude"]) * 1.852
    near = min(km(x["latitude"], x["longitude"]) for x in (o, d))
    return trip > 200 and near > 15 + max(alt_ft, 0) / 100


def choose_leg(lat, lon, track, height, stops, on_ground):
    """The leg of these stops that the plane is on, or (None, None)."""
    if not on_ground:
        return pick_leg(lat, lon, track, stops, height)
    # parked at an airport, the leg in and the leg out fit equally well: then say neither
    legs = [leg for leg in zip(stops, stops[1:]) if plausible(lat, lon, *leg)
            and not off_route(lat, lon, height, *leg)]
    return legs[0] if len(legs) == 1 else ({}, {}) if legs else (None, None)


def sources_differ(stops, route):
    """True if adsbdb.com gives an airport that is not on the listed route, so one of the two is wrong."""
    ends = [a for a in (route.get("origin"), route.get("destination"))
            if a and "latitude" in a and "longitude" in a]
    return bool(stops) and any(
        all(dist_nm(a["latitude"], a["longitude"], s["latitude"], s["longitude"]) > 5 for s in stops) for a in ends)


def source(kind):
    """How the position was found, from the type readsb gives each aircraft."""
    for start, name in (("adsb", "ADS-B"), ("adsr", "ADS-B"), ("adsc", "ADS-C"), ("mlat", "MLAT"),
                        ("mode_s", "Mode S"), ("tisb", "TIS-B")):
        if (kind or "").startswith(start):
            return name
    return ""


def vehicle(p):
    """Things on the airfield that are not aircraft."""
    if p.get("t") == "TWR" or p.get("category") == "C3":
        return "Tower"
    return "Ground vehicle" if p.get("category") in ("C1", "C2") else ""


def moving(p, home_lat, home_lon):
    """What changes from second to second. Only what this record says is returned."""
    out = {}
    lat, lon = p.get("lat"), p.get("lon")
    if lat is not None and lon is not None:
        out["miles"] = round(dist_nm(home_lat, home_lon, lat, lon) * 1.15078, 1)
        out["bearing"] = bearing(home_lat, home_lon, lat, lon)
    alt = p.get("alt_baro", p.get("alt_geom"))
    if isinstance(alt, (int, float)):
        out["alt_ft"] = round(alt)
    rate = p.get("baro_rate", p.get("geom_rate"))
    if rate is not None:
        out["vrate"] = round(rate)
        out["climb"] = 1 if rate > 300 else -1 if rate < -300 else 0
    if p.get("gs") is not None:
        out["mph"] = round(p["gs"] * 1.15078)
    track = p.get("track", p.get("true_heading"))
    if track is not None:
        out["track"] = round(track)
    if p.get("squawk"):
        out["squawk"] = p["squawk"]
    for name, key, digits in (("selected_ft", "nav_altitude_mcp", 0), ("ias", "ias", 0), ("tas", "tas", 0),
                              ("mach", "mach", 2), ("wind_dir", "wd", 0), ("wind_kt", "ws", 0),
                              ("oat", "oat", 0), ("tat", "tat", 0), ("rssi", "rssi", 1), ("seen", "seen", 0)):
        if p.get(key) is not None:
            out[name] = round(p[key], digits) if digits else round(p[key])
    if source(p.get("type")):
        out["source"] = source(p["type"])
    return out


def build(items, home_lat, home_lon, nm, cache, now, watch_path="", keep=(), own=None, heard=None,
          ground=None, names=None, ask=None):
    """The aircraft in the air, nearest first. heard: what the user's own receiver hears, or None
    without a receiver. ground: a list that is filled with what that receiver hears on the ground.
    ask: a dict that is filled with the callsigns worth asking adsb.im about, and where each plane is."""
    receiver, heard, names = heard is not None, heard or set(), names or {}
    planes, landed = [], []
    for p in map(clean, items):
        lat, lon, alt = p.get("lat"), p.get("lon"), p.get("alt_baro", p.get("alt_geom"))
        if not p.get("hex"):
            continue
        d = None if lat is None or lon is None else dist_nm(home_lat, home_lon, lat, lon)
        if d is not None and d > nm * 1.05:
            continue
        if alt == "ground":
            # only from the user's own receiver, and listed even before it has sent a position
            if ground is not None and p["hex"].strip().lower() in heard:
                landed.append((d, p))
        elif d is not None:
            planes.append((d, p))
    landed.sort(key=lambda x: (x[0] is None, x[0] or 0))
    planes.sort(key=lambda x: x[0])
    # the nearest 50, plus any that the user tracks and all that their own receiver hears
    planes = planes[:50] + [
        x for x in planes[50:]
        if x[1]["hex"].strip().lower() in heard
        or ("aircraft", x[1]["hex"].strip().lower()) in keep
        or ("flight", (x[1].get("flight") or x[1].get("r") or "").strip().upper()) in keep]

    jobs = []
    for _, p in planes + landed:
        h, call = p["hex"].strip().lower(), (p.get("flight") or "").strip().upper()
        if not h.startswith("~") and not fresh(cache, "aircraft:" + h, now):
            jobs.append(("aircraft", h))
        rk = route_key(call)
        if rk and not fresh(cache, "route:" + rk, now):
            jobs.append(("route", rk))
        if call and not fresh(cache, "callsign:" + call, now):
            jobs.append(("callsign", call))
        # a callsign with no listed route still starts with its airline's code
        elif (AIRLINE_CALL.match(call) and not (cache["callsign:" + call].get("d") or {}).get("airline")
                and call[:3] not in names and call[:3] not in CHARTER
                and not fresh(cache, "airline:" + call[:3], now)):
            jobs.append(("airline", call[:3]))
    jobs = list(dict.fromkeys(jobs))[:18]
    if jobs:
        with ThreadPoolExecutor(max_workers=6) as pool:
            for key, data, keep in pool.map(lookup, jobs):
                if keep:
                    cache[key] = {"t": now, "d": data}

    watch = watchlist(watch_path, [p["hex"].strip().lower() for _, p in planes + landed])
    flights = []
    for d, p in planes + landed:
        h, call = p["hex"].strip().lower(), (p.get("flight") or "").strip().upper()
        info = (cache.get("aircraft:" + h) or {}).get("d") or {}
        route = (cache.get("callsign:" + call) or {}).get("d") or {}
        airline = (route.get("airline") or {}).get("name") or ""
        listed = watch.get(h) or {}
        reg = p.get("r") or info.get("registration") or listed.get("reg") or ""
        owner = tidy(p.get("ownOp") or info.get("registered_owner")) or listed.get("operator") or ""
        charter = is_charter(call, cache, now) or bool(AIRLINE_CALL.match(call)) and call[:3] in CHARTER
        kind = classify(reg, call, owner, p.get("dbFlags", 0), airline, listed, charter, own)
        company = operator_name(call, names, airline)
        if not company and not owner and AIRLINE_CALL.match(call):  # last resort: adsbdb.com's name for the code
            company = ((cache.get("airline:" + call[:3]) or {}).get("d") or {}).get("name") or ""
        # adsb.lol's route list first, because adsbdb.com often has an out-of-date route
        stops = (cache.get("route:" + route_key(call)) or {}).get("d") or []
        on_ground = p.get("alt_baro", p.get("alt_geom")) == "ground"
        # without a position, an aircraft the receiver hears on the ground is near home
        lat, lon = (home_lat, home_lon) if d is None else (p["lat"], p["lon"])
        track = None if on_ground else p.get("track")  # taxiing points anywhere
        height = p.get("alt_baro", p.get("alt_geom"))
        if on_ground:  # without a position the airport can be some way from home, so allow 40 km
            height = 2500 if d is None else 0
        # adsb.im judged its route against the position of this plane, so that one comes first
        asked = cache.get("routeset:" + call)
        o, t = choose_leg(lat, lon, track, height, (asked or {}).get("d") or [], on_ground)
        fits = o is not None
        if not fits:
            o, t = choose_leg(lat, lon, track, height, stops, on_ground)
        if o is None:
            o, t = route.get("origin") or {}, route.get("destination") or {}
        ok = (bool(o and t) and plausible(lat, lon, o, t)
              and not wrong_way(lat, lon, track, o, t) and not off_route(lat, lon, height, o, t))
        if (ask is not None and d is not None and len(ask) < ROUTESET_MAX
                and AIRLINE_CALL.match(call) and call[:3] not in CHARTER
                and not fits and (not ok or sources_differ(stops, route))
                # asked before without a route that fits: again after an hour, as planes reuse a callsign
                and not (asked and now - asked["t"] < 3600)):
            ask.setdefault(call, (round(lat, 2), round(lon, 2)))  # within about 1 km, like home
        squawk = p.get("squawk") or ""
        now_values = moving(p, home_lat, home_lon)
        if not (receiver and h in heard):  # signal and age are about the user's own antenna
            now_values.pop("rssi", None)
            now_values.pop("seen", None)
        entry = {
            "hex": h, "flight": call or reg or h.upper(),
            "iata": (route.get("callsign_iata") or "") if airline else "",
            "reg": reg, "kind": kind, "who": company or owner or "Owner not shared",
            "owner": owner, "type": p.get("desc") or info.get("type") or listed.get("type") or p.get("t") or "",
            "notable": listed.get("category") or "", "tags": listed.get("tags") or "",
            "link": listed.get("link") or "",
            "heli": is_heli(p, info),
            "dest": (t.get("municipality") or t.get("name")) if ok
                    else "No public route" if kind in ("charter", "private") else "Route not known",
            "dest_code": (t.get("iata_code") or t.get("icao_code") or "") if ok else "",
            "origin": (o.get("municipality") or o.get("name") or "") if ok else "",
            "origin_code": (o.get("iata_code") or o.get("icao_code") or "") if ok else "",
            "alt_ft": None, "climb": 0, "mph": None, "track": 0, "miles": None, "bearing": None,
            "squawk": squawk,
            "emergency": squawk in ("7500", "7600", "7700")
                         or p.get("emergency") not in (None, "", "none"),
            "photo": info.get("url_photo_thumbnail") or "", "photo_big": info.get("url_photo") or "",
            "live": h in heard if receiver else None,
        }
        entry.update(now_values)
        if on_ground:
            entry["vehicle"] = vehicle(p)
            if entry["vehicle"]:
                entry["who"] = entry["vehicle"]
            if d is not None and p.get("seen_pos") is not None:
                entry["position_age"] = round(p["seen_pos"])
            ground.append(entry)
        else:
            flights.append(entry)
    return flights


def result(flights, nm, error, updated):
    counts = {k: sum(f["kind"] == k for f in flights)
              for k in ("airline", "charter", "private", "military", "police", "ambulance")}
    return {"updated": updated, "radius_nm": nm, "counts": counts, "error": error,
            "flights": flights}


def prune(cache, now):
    """Drop old lookups so the cache stays small."""
    for k in [k for k, v in cache.items()
              if (k.startswith(("callsign:", "route:", "routeset:")) and now - v["t"] >= 6 * 3600)
              or (k.startswith("aircraft:") and now - v["t"] >= 90 * 86400)]:
        del cache[k]


class Radar:
    """Keeps the lookup cache in memory and writes it to disk now and then, not on every refresh."""

    def __init__(self, folder):
        self.folder = folder
        self.watch_path = os.path.join(folder, "watchlist.db")
        self.cache_path = os.path.join(folder, "cache.json")
        self.operators_path = os.path.join(folder, "operators.json")
        self.names = None  # read from disk when first needed, and again after a download
        self.cache, self.pause, self.keep, self.own = None, {}, set(), {}
        self.last, self.last_time, self.saved = None, 0, 0
        self.receiver = ""  # address of the user's own receiver, if there is one
        self.written, self.written_seen = None, 0
        self.ask, self.ask_after = {}, None  # callsigns for adsb.im, and when it may be asked

    def listen(self, now):
        """Aircraft from the user's receiver, or None when it is not answering."""
        try:
            items, written = read_receiver(self.receiver)
        except Exception:  # noqa: BLE001 - the online feeds carry on
            return None
        if written != self.written:
            self.written, self.written_seen = written, now
        elif written is not None and now - self.written_seen > 10:
            return None  # the web page is up, but the file is no longer being written
        return items

    def live(self, lat, lon, known):
        """What the receiver says now about the aircraft already listed. Nothing else is asked."""
        items = self.listen(time.time())
        if items is None:
            return {"receiver": False, "planes": {}}
        planes = {}
        for p in items:
            h = p["hex"].strip().lower()
            if h in known:
                planes[h] = moving(p, lat, lon)
        return {"receiver": True, "planes": planes}

    def ask_routes(self, now):
        """Ask adsb.im about every flight without a route in one request, when it is time for the next."""
        if self.ask_after is None:  # just started: collect callsigns first, as a restart must not ask sooner
            self.ask_after = now + ROUTESET_EVERY
        if not self.ask or now < self.ask_after:
            return
        try:
            for call, stops in routeset(self.ask).items():
                self.cache["routeset:" + call] = {"t": now, "d": stops}
            wait = ROUTESET_EVERY
        except urllib.error.HTTPError as e:
            wait = 3600 if e.code in (401, 403, 429) else 300  # refused, so leave it alone for a while
        except Exception:  # noqa: BLE001 - the other sources carry on
            wait = 300
        self.ask, self.ask_after = {}, time.time() + wait

    def refresh(self, lat, lon, nm):
        now = time.time()
        if self.cache is None:
            os.makedirs(self.folder, exist_ok=True)
            self.cache, self.saved = load(self.cache_path, {}), now
        if self.names is None:
            self.names = operators.load(self.operators_path)["names"]
        own = self.listen(now) if self.receiver else None
        if self.pause.get("until", 0) > now:
            items, error = None, "Feed unreachable, paused for {} s".format(int(self.pause["until"] - now) + 1)
        else:
            # only a rounded position (within about 1 km) leaves the house
            items, error = feed(round(lat, 2), round(lon, 2), nm, quick=own is not None)
            self.pause = next_pause(self.pause, items is not None, now)
        if own is not None:
            items, error = merge(items or [], own), None
        status = {"receiver": own is not None} if self.receiver else {}
        if items is None:
            if self.last and now - self.last_time <= 150:
                return dict(self.last, error=error + ", showing last good result", **status)
            return dict(result([], nm, error, time.strftime("%H:%M:%S")), **status)
        heard = {p["hex"].strip().lower() for p in own or ()} if self.receiver else None
        self.ask_routes(now)
        ground, ask = [], {}
        out = result(build(items, lat, lon, nm, self.cache, now, self.watch_path, self.keep, self.own,
                           heard, ground, self.names, ask), nm, None, time.strftime("%H:%M:%S"))
        self.ask = ask
        out.update(status)
        if self.receiver:
            out["ground"] = ground
        self.last, self.last_time = out, now
        if now - self.saved > 900:
            self.store()
        return out

    def store(self):
        """Write the cache. Losing it only means looking things up again."""
        if self.cache is None:
            return
        now = time.time()
        prune(self.cache, now)
        try:
            save(self.cache_path, self.cache)
            self.saved = now
        except OSError:
            pass
