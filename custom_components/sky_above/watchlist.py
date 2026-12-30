"""Refresh the Plane-Alert watchlist. Run once a night, not on every radar refresh.

Downloads the list only if it changed, and stores it as a small database that the radar
can search without loading it all. If anything goes wrong, the previous list stays in use.
List: https://github.com/sdr-enthusiasts/plane-alert-db (Open Database License 1.0)
"""
import csv, io, os, sqlite3, time, urllib.error, urllib.request

URL = "https://raw.githubusercontent.com/sdr-enthusiasts/plane-alert-db/main/plane-alert-db.csv"
UA = "sky-above/2 (+https://github.com/judevincy/sky-above)"
MAX_BYTES = 20_000_000
MIN_ROWS = 1000  # fewer than this means a broken download
COLUMNS = ("$ICAO", "$Registration", "$Operator", "$Type", "#CMPG", "$Tag 1", "$#Tag 2", "$#Tag 3",
           "Category", "$#Link")


def parse(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not set(COLUMNS) <= set(reader.fieldnames or ()):
        raise ValueError("the list has changed its columns")
    rows = {}
    for r in reader:
        v = [(r[c] or "").strip() for c in COLUMNS]
        if len(v[0]) == 6 and v[8]:
            tags = ", ".join(t for t in v[5:8] if t)
            rows[v[0].lower()] = (v[0].lower(), v[1], v[2], v[3], v[4], tags, v[8], v[9])
    if len(rows) < MIN_ROWS:
        raise ValueError("only {} aircraft in the list".format(len(rows)))
    return list(rows.values())


def write(path, rows, etag):
    """Build a new file, then swap it in, so the radar never sees a half-written list."""
    tmp = path + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    con = sqlite3.connect(tmp)
    try:
        con.execute("PRAGMA journal_mode=OFF")
        con.execute("CREATE TABLE meta (etag TEXT, updated REAL)")
        con.execute("CREATE TABLE aircraft (hex TEXT PRIMARY KEY, reg TEXT, operator TEXT, type TEXT,"
                    " grp TEXT, tags TEXT, category TEXT, link TEXT) WITHOUT ROWID")
        con.executemany("INSERT INTO aircraft VALUES (?,?,?,?,?,?,?,?)", rows)
        con.execute("INSERT INTO meta VALUES (?,?)", (etag, time.time()))
        con.commit()
    finally:
        con.close()
    os.replace(tmp, path)


def saved_etag(path):
    if not os.path.exists(path):
        return ""
    try:
        con = sqlite3.connect(path)
        try:
            return con.execute("SELECT etag FROM meta").fetchone()[0] or ""
        finally:
            con.close()
    except (sqlite3.Error, TypeError):
        return ""


def categories(path):
    """Every category in the saved list."""
    if not os.path.exists(path):
        return []
    try:
        con = sqlite3.connect(path)
        try:
            return [r[0] for r in con.execute("SELECT DISTINCT category FROM aircraft ORDER BY category")]
        finally:
            con.close()
    except sqlite3.Error:
        return []


def update(path):
    """Refresh the list. Returns the number of aircraft, or None if it has not changed."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    headers = {"User-Agent": UA}
    etag = saved_etag(path)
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
    rows = parse(raw)
    write(path, rows, etag)
    return len(rows)
