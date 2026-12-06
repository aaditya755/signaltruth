"""SignalTruth Flask app.

Run:  python app.py      then open http://127.0.0.1:5000
"""
import json
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

import aggregate
import config
import db
import speedtest
from ratelimit import RateLimiter
from validation import validate_reading

BASE_DIR = Path(__file__).resolve().parent
ZONES_FILE = BASE_DIR / "data" / "zones.json"
DB_FILE = BASE_DIR / "data" / "signaltruth.db"
REQUIRED_ZONE_FIELDS = ("id", "name", "description", "shape", "label")
TEST_SERVERS = {"manual": "manual-entry", "in_app_test": "local-demo-server"}


def load_zones(path=ZONES_FILE):
    """Read zones.json and fail loudly if a zone is malformed or duplicated."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    seen = set()
    for zone in data["zones"]:
        missing = [k for k in REQUIRED_ZONE_FIELDS if k not in zone]
        if missing:
            raise ValueError(f"Zone {zone.get('id', '?')} is missing {missing}")
        if zone["id"] in seen:
            raise ValueError(f"Duplicate zone id: {zone['id']}")
        seen.add(zone["id"])
    return data


def _filters():
    """Read the shared filter query parameters, with safe defaults."""
    metric = request.args.get("metric", "download")
    if metric not in config.BINS:
        metric = "download"
    try:
        window = int(request.args.get("window", config.DEFAULT_WINDOW_DAYS))
    except ValueError:
        window = config.DEFAULT_WINDOW_DAYS
    network = request.args.get("network", "all")
    period = request.args.get("period", "all")
    if period not in config.PERIODS:
        period = "all"
    include_sample = request.args.get("include_sample") == "true"
    return metric, max(window, 0), network, period, include_sample


def create_app(zones_path=ZONES_FILE, db_path=DB_FILE, limiter=None, tokens=None):
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    zone_data = load_zones(zones_path)
    zone_ids = {z["id"] for z in zone_data["zones"]}
    limiter = limiter or RateLimiter()
    tokens = tokens or speedtest.TestTokens()
    db.init_db(db_path)
    speedtest.register(app, tokens)

    def filtered_readings(zone_id=None):
        metric, window, network, period, include_sample = _filters()
        rows = db.fetch_readings(db_path, zone_id=zone_id, since_iso=aggregate.since_iso(window),
                                 network=network, include_sample=include_sample)
        rows = [r for r in rows if aggregate.in_period(r["created_at"], period)]
        return rows, {"metric": metric, "window_days": window, "network": network,
                      "period": period, "include_sample": include_sample}

    @app.get("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/methodology")
    def methodology_page():
        return send_from_directory(app.static_folder, "methodology.html")

    @app.get("/api/zones")
    def api_zones():
        return jsonify(placeholder=zone_data.get("placeholder", False),
                       viewBox=zone_data["viewBox"], zones=zone_data["zones"])

    @app.post("/api/readings")
    def api_add_reading():
        clean, errors = validate_reading(request.get_json(silent=True), zone_ids)
        if errors:
            return jsonify(errors=errors), 400

        token = clean.pop("test_token", None)
        if clean["source"] == "in_app_test":
            bad = tokens.spend(token)
            if bad:
                return jsonify(errors={"test_token": bad}), 400

        blocked = limiter.check(request.remote_addr, clean["zone_id"])
        if blocked:
            return jsonify(errors={"_": blocked}), 429

        existing = db.fetch_readings(db_path, zone_id=clean["zone_id"])
        reason = aggregate.outlier_reason([r for r in existing if not r["flagged"]], clean)
        reading = {**clean,
                   "test_server": TEST_SERVERS[clean["source"]],
                   "consent_version": config.CONSENT_VERSION,
                   "flagged": 1 if reason else 0,
                   "flag_reason": reason,
                   "created_at": None}  # the server sets the time, never the client
        return jsonify(reading=db.insert_reading(db_path, reading)), 201

    @app.get("/api/summary")
    def api_summary():
        rows, filters = filtered_readings()
        by_zone = {zid: [] for zid in zone_ids}
        for r in rows:
            by_zone.setdefault(r["zone_id"], []).append(r)
        zones = [{"zone_id": zid, **aggregate.zone_summary(by_zone[zid], filters["metric"])}
                 for zid in sorted(zone_ids)]
        return jsonify(filters=filters, zones=zones)

    @app.get("/api/zones/<zone_id>")
    def api_zone_detail(zone_id):
        if zone_id not in zone_ids:
            return jsonify(error="Unknown zone"), 404
        rows, filters = filtered_readings(zone_id)
        recent = [{k: r[k] for k in ("download_mbps", "latency_ms", "network_type",
                                      "source", "flagged", "created_at")}
                  for r in rows[-50:]]  # numbers and times only, no identifiers exist
        return jsonify(zone_id=zone_id, filters=filters,
                       download=aggregate.zone_summary(rows, "download"),
                       latency=aggregate.zone_summary(rows, "latency"),
                       wifi_n=sum(1 for r in rows if r["network_type"] == "wifi"),
                       mobile_n=sum(1 for r in rows if r["network_type"] == "mobile"),
                       recent=recent)

    @app.get("/api/methodology")
    def api_methodology():
        return jsonify(
            consent={"version": config.CONSENT_VERSION, "text": config.CONSENT_TEXT},
            ranges=config.RANGES, confidence_tiers=config.CONFIDENCE_TIERS,
            outlier={"min_n": config.OUTLIER_MIN_N, "iqr_factor": config.OUTLIER_IQR_FACTOR},
            consistent_max_relative_spread=config.CONSISTENT_MAX_REL_SPREAD,
            bins=config.BINS, periods=config.PERIODS,
            campus_utc_offset_minutes=config.CAMPUS_UTC_OFFSET_MINUTES,
            rate_limits={"per_zone_seconds": config.RATE_PER_ZONE_SECONDS,
                         "per_hour": config.RATE_PER_HOUR},
            test_server={"in_app_test": TEST_SERVERS["in_app_test"],
                         "measures": "the network path from your device to this campus server, "
                                     "not your provider's full internet speed"},
        )

    return app


def lan_ip():
    """Best guess at this machine's address on the local network."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packets are sent; this just picks the interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the SignalTruth server.")
    parser.add_argument("--lan", action="store_true",
                        help="let phones on the same network reach it (uses Waitress)")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()

    if args.lan:
        from waitress import serve
        print(f"On this computer:  http://127.0.0.1:{args.port}")
        print(f"On phones:         http://{lan_ip()}:{args.port}")
        print("Windows will ask to allow Python through the firewall. Allow it on private networks only.")
        print("Stop with Ctrl+C.")
        serve(create_app(), host="0.0.0.0", port=args.port, threads=8)
    else:
        # 127.0.0.1 means only this computer can open it.
        create_app().run(host="127.0.0.1", port=args.port, debug=True)
