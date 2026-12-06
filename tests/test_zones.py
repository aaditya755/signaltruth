import json

import pytest

from app import load_zones


def test_zones_endpoint_returns_all_zones(client):
    res = client.get("/api/zones")
    assert res.status_code == 200
    body = res.get_json()
    assert body["viewBox"]
    assert len(body["zones"]) >= 3
    for zone in body["zones"]:
        assert zone["id"] and zone["name"] and zone["shape"]


def test_placeholder_flag_is_exposed(client):
    # Honesty rule: the UI must be able to say the layout is a placeholder.
    assert "placeholder" in client.get("/api/zones").get_json()


def test_index_page_loads(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"SignalTruth" in res.data


def test_duplicate_zone_ids_are_rejected(tmp_path):
    bad = {"viewBox": "0 0 10 10", "zones": [
        {"id": "a", "name": "A", "description": "", "shape": "M0 0", "label": [0, 0]},
        {"id": "a", "name": "A2", "description": "", "shape": "M0 0", "label": [0, 0]},
    ]}
    path = tmp_path / "zones.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        load_zones(path)


def test_methodology_page_loads(client):
    res = client.get("/methodology")
    assert res.status_code == 200 and b"How SignalTruth works" in res.data


def test_methodology_api_publishes_the_real_constants(client):
    import config
    m = client.get("/api/methodology").get_json()
    assert m["ranges"] == {k: list(v) for k, v in config.RANGES.items()}
    assert m["outlier"]["min_n"] == config.OUTLIER_MIN_N
    assert m["bins"]["download"]["edges"] == config.BINS["download"]["edges"]
