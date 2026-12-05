from app import create_app
from ratelimit import RateLimiter


def test_valid_reading_is_stored(client, good_reading):
    res = client.post("/api/readings", json=good_reading)
    assert res.status_code == 201
    stored = res.get_json()["reading"]
    assert stored["source"] == "manual"
    assert stored["test_server"] == "manual-entry"
    assert stored["created_at"].endswith("Z")


def test_missing_consent_is_rejected(client, good_reading):
    good_reading["consent"] = False
    res = client.post("/api/readings", json=good_reading)
    assert res.status_code == 400
    assert "consent" in res.get_json()["errors"]


def test_out_of_range_and_wrong_types_are_rejected(client, good_reading):
    good_reading.update(download_mbps=99999, latency_ms="fast")
    errors = client.post("/api/readings", json=good_reading).get_json()["errors"]
    assert "download_mbps" in errors and "latency_ms" in errors


def test_client_cannot_send_sample_source_or_time(client, good_reading):
    good_reading["source"] = "sample"
    assert client.post("/api/readings", json=good_reading).status_code == 400
    good_reading.update(source="manual", created_at="2020-01-01T00:00:00Z")
    assert client.post("/api/readings", json=good_reading).status_code == 400  # unknown field


def test_unknown_zone_is_rejected(client, good_reading):
    good_reading["zone_id"] = "moon"
    assert client.post("/api/readings", json=good_reading).status_code == 400


def test_rate_limit_per_zone(client, good_reading):
    assert client.post("/api/readings", json=good_reading).status_code == 201
    assert client.post("/api/readings", json=good_reading).status_code == 429
    good_reading["zone_id"] = "canteen"  # a different zone is still allowed
    assert client.post("/api/readings", json=good_reading).status_code == 201


def test_outlier_is_flagged_and_left_out_of_median(tmp_path, good_reading):
    client = create_app(db_path=tmp_path / "t.db",
                        limiter=RateLimiter(per_zone_seconds=0, per_hour=1000)).test_client()
    for speed in [20, 21, 22, 23, 24, 25, 26, 27]:
        good_reading["download_mbps"] = speed
        client.post("/api/readings", json=good_reading)
    good_reading["download_mbps"] = 1500
    stored = client.post("/api/readings", json=good_reading).get_json()["reading"]
    assert stored["flagged"] == 1
    lib = next(z for z in client.get("/api/summary").get_json()["zones"] if z["zone_id"] == "library")
    assert lib["n"] == 8 and lib["n_flagged"] == 1 and lib["median"] == 23.5


def test_sample_rows_hidden_by_default(client, db_path):
    import db
    db.insert_reading(db_path, {"zone_id": "canteen", "download_mbps": 5, "latency_ms": 100,
                                "network_type": "wifi", "source": "sample",
                                "test_server": "none-sample-data", "consent_version": "sample"})
    def canteen(qs):
        zones = client.get("/api/summary" + qs).get_json()["zones"]
        return next(z for z in zones if z["zone_id"] == "canteen")
    assert canteen("")["n"] == 0
    assert canteen("?include_sample=true")["n_sample"] == 1


def test_in_app_reading_needs_a_token(client, good_reading):
    good_reading["source"] = "in_app_test"
    errors = client.post("/api/readings", json=good_reading).get_json()["errors"]
    assert "test_token" in errors


def test_in_app_reading_needs_a_token_that_really_tested(client, good_reading):
    token = client.get("/api/test-token").get_json()["token"]
    good_reading.update(source="in_app_test", test_token=token)
    # The token was issued but no data was ever served for it.
    assert client.post("/api/readings", json=good_reading).status_code == 400

    client.get("/speedtest/garbage?ckSize=1&token=" + token)
    assert client.post("/api/readings", json=good_reading).status_code == 201


def test_a_token_cannot_be_reused(client, good_reading):
    token = client.get("/api/test-token").get_json()["token"]
    client.get("/speedtest/garbage?ckSize=1&token=" + token)
    good_reading.update(source="in_app_test", test_token=token, zone_id="canteen")
    assert client.post("/api/readings", json=good_reading).status_code == 201
    good_reading["zone_id"] = "lab-block"
    errors = client.post("/api/readings", json=good_reading).get_json()["errors"]
    assert "already submitted" in errors["test_token"]
