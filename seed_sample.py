"""Insert SAMPLE readings so the map can be tried before real data exists.

These are generated numbers, NOT measurements. They are stored with
source = 'sample', hidden on the map by default, and shown with a banner
when "Include sample data" is ticked.

Usage:  python seed_sample.py          (add sample rows)
        python seed_sample.py --clear  (remove all sample rows)
"""
import random
import sys
from datetime import datetime, timedelta, timezone

import db
from app import DB_FILE, load_zones

# Made-up typical values per zone, chosen only so the colours differ.
SAMPLE_PROFILE = {"library": (35, 25), "academic-block": (18, 60), "lab-block": (55, 20),
                  "canteen": (6, 140), "hostel-common": (12, 90), "sports-ground": (3, 200)}
SAMPLE_COUNTS = {"library": 18, "academic-block": 9, "lab-block": 16,
                 "canteen": 12, "hostel-common": 3, "sports-ground": 0}


def main():
    db.init_db(DB_FILE)
    if "--clear" in sys.argv:
        with db.connect(DB_FILE) as conn:
            n = conn.execute("DELETE FROM readings WHERE source = 'sample'").rowcount
        print(f"Removed {n} SAMPLE readings.")
        return

    rng = random.Random(42)
    now = datetime.now(timezone.utc)
    total = 0
    for zone in load_zones()["zones"]:
        down, lat = SAMPLE_PROFILE.get(zone["id"], (20, 60))
        for _ in range(SAMPLE_COUNTS.get(zone["id"], 5)):
            when = now - timedelta(days=rng.uniform(0, 10), hours=rng.uniform(0, 12))
            db.insert_reading(DB_FILE, {
                "zone_id": zone["id"],
                "download_mbps": round(max(0.1, rng.gauss(down, down * 0.3)), 2),
                "upload_mbps": None,
                "latency_ms": round(max(2, rng.gauss(lat, lat * 0.3)), 1),
                "jitter_ms": None,
                "network_type": rng.choice(["wifi", "wifi", "mobile"]),
                "device_type": None,
                "source": "sample",
                "test_server": "none-sample-data",
                "consent_version": "sample",
                "created_at": when.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            })
            total += 1
    print(f"Added {total} SAMPLE readings (not real measurements).")


if __name__ == "__main__":
    main()
