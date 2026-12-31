"""The airline or operator behind each three letter callsign code. Refreshed once a night.

List: https://www.mictronics.de/aircraft-database/ (Open Data Commons Attribution License),
as packaged for tar1090. Downloaded only if it changed. If anything goes wrong, the previous
list stays in use.
"""
import gzip, json, os, urllib.error, urllib.request

URL = "https://raw.githubusercontent.com/wiedehopf/tar1090-db/master/db/operators.js"
UA = "sky-above/2 (+https://github.com/judevincy/sky-above)"
MAX_BYTES = 5_000_000
MIN_ROWS = 1000  # fewer than this means a broken download


def parse(raw):
    """{code: name} from the downloaded file, which is gzipped JSON."""
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    data = json.loads(raw)
    names = {}
    for code, entry in data.items() if isinstance(data, dict) else ():
        name = entry.get("n") if isinstance(entry, dict) else None
        if len(code) == 3 and isinstance(name, str) and name.strip():
            names[code] = name.strip()
    if len(names) < MIN_ROWS:
        raise ValueError("only {} operators in the list".format(len(names)))
    return names


def load(path):
    """The saved list, or {"etag": "", "names": {}} if there is none."""
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        if isinstance(saved["names"], dict):
            return saved
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {"etag": "", "names": {}}


def update(path):
    """Refresh the list. Returns the number of operators, or None if it has not changed."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    headers = {"User-Agent": UA}
    etag = load(path)["etag"]
    if etag:
        headers["If-None-Match"] = etag
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, headers=headers), timeout=30) as r:
            raw, etag = r.read(MAX_BYTES + 1), r.headers.get("ETag") or ""
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return None
        raise
    if len(raw) > MAX_BYTES:
        raise ValueError("the list is too large")
    names = parse(raw)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"etag": etag, "names": names}, f)
    os.replace(path + ".tmp", path)
    return len(names)
