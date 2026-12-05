"""SQLite storage for readings. Uses only the standard library."""
import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
  id              INTEGER PRIMARY KEY,
  zone_id         TEXT NOT NULL,
  download_mbps   REAL NOT NULL,
  upload_mbps     REAL,
  latency_ms      REAL NOT NULL,
  jitter_ms       REAL,
  network_type    TEXT NOT NULL CHECK (network_type IN ('wifi','mobile','unknown')),
  device_type     TEXT CHECK (device_type IN ('phone','laptop') OR device_type IS NULL),
  source          TEXT NOT NULL CHECK (source IN ('in_app_test','manual','sample')),
  test_server     TEXT NOT NULL,
  consent_version TEXT NOT NULL,
  flagged         INTEGER NOT NULL DEFAULT 0,
  flag_reason     TEXT,
  created_at      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_readings_zone_time ON readings(zone_id, created_at);
"""

COLUMNS = ("zone_id", "download_mbps", "upload_mbps", "latency_ms", "jitter_ms",
           "network_type", "device_type", "source", "test_server",
           "consent_version", "flagged", "flag_reason", "created_at")


def utc_now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(path):
    with connect(path) as conn:
        conn.executescript(SCHEMA)


def insert_reading(path, reading):
    row = {c: reading.get(c) for c in COLUMNS}
    row["flagged"] = row["flagged"] or 0
    row["created_at"] = row["created_at"] or utc_now_iso()
    with connect(path) as conn:
        cur = conn.execute(
            f"INSERT INTO readings ({', '.join(COLUMNS)}) "
            f"VALUES ({', '.join(':' + c for c in COLUMNS)})", row)
        row["id"] = cur.lastrowid
    return row


def fetch_readings(path, zone_id=None, since_iso=None, network=None, include_sample=False):
    sql = "SELECT * FROM readings WHERE 1=1"
    args = []
    if zone_id:
        sql += " AND zone_id = ?"
        args.append(zone_id)
    if since_iso:
        sql += " AND created_at >= ?"
        args.append(since_iso)
    if network in ("wifi", "mobile"):
        sql += " AND network_type = ?"
        args.append(network)
    if not include_sample:
        sql += " AND source != 'sample'"
    sql += " ORDER BY created_at"
    with connect(path) as conn:
        return [dict(r) for r in conn.execute(sql, args)]
