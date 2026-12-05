def test_garbage_streams_the_asked_for_size(client):
    res = client.get("/speedtest/garbage?ckSize=2")
    assert res.status_code == 200
    assert len(res.data) == 2 * 1024 * 1024
    assert "no-store" in res.headers["Cache-Control"]


def test_garbage_size_is_capped(client):
    assert len(client.get("/speedtest/garbage?ckSize=9999").data) == 25 * 1024 * 1024


def test_garbage_survives_a_junk_size(client):
    assert client.get("/speedtest/garbage?ckSize=abc").status_code == 200


def test_empty_answers_both_methods(client):
    assert client.get("/speedtest/empty").data == b""
    assert client.post("/speedtest/empty", data=b"x" * 1000).status_code == 200


def test_worker_is_served_from_the_root(client):
    res = client.get("/speedtest_worker.js")
    assert res.status_code == 200 and b"LibreSpeed" in res.data
