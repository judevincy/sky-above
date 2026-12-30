#!/usr/bin/env python3
"""Sky Above: refresh the Plane-Alert watchlist. Run once a night, not on every radar refresh.

Downloads the list only if it changed, and stores it as a small database that overhead.py
can search without loading it all. If anything goes wrong, the previous list stays in use.
List: https://github.com/sdr-enthusiasts/plane-alert-db (Open Database License 1.0)
"""
import csv, io, os, sqlite3, sys, time, urllib.error, urllib.request

URL = "https://raw.githubusercontent.com/sdr-enthusiasts/plane-alert-db/main/plane-alert-db.csv"
UA = "sky-above/1.2 (+https://github.com/judevincy/sky-above)"
HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "watchlist.db")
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


def main():
    try:
        os.nice(19)  # let everything else on the machine go first
    except OSError:
        pass
    headers = {"User-Agent": UA}
    etag = saved_etag(DB)
    if etag:
        headers["If-None-Match"] = etag
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, headers=headers), timeout=30) as r:
            raw, etag = r.read(MAX_BYTES + 1), r.headers.get("ETag") or ""
        if len(raw) > MAX_BYTES:
            raise ValueError("the list is too large")
        rows = parse(raw)
        write(DB, rows, etag)
        print("Watchlist updated: {} aircraft".format(len(rows)))
    except urllib.error.HTTPError as e:
        if e.code == 304:
            print("Watchlist unchanged")
            return 0
        print("Watchlist not updated: HTTP {}".format(e.code), file=sys.stderr)
        return 1
    except Exception as e:
        print("Watchlist not updated: {}: {}".format(type(e).__name__, e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
