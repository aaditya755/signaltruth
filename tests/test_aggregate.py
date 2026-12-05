import aggregate


def test_summarize_median_and_iqr():
    s = aggregate.summarize([10, 20, 30, 40, 50])
    assert s == {"n": 5, "median": 30, "p25": 20, "p75": 40}


def test_summarize_empty_and_single():
    assert aggregate.summarize([])["median"] is None
    assert aggregate.summarize([7])["p25"] == 7


def test_confidence_tiers():
    assert aggregate.confidence(0)["key"] == "none"
    assert aggregate.confidence(3)["key"] == "too_few"
    assert aggregate.confidence(5)["key"] == "low"
    assert aggregate.confidence(15)["key"] == "ok"


def test_colour_bins_respect_direction():
    assert aggregate.colour_bin("download", 2) == 0
    assert aggregate.colour_bin("download", 60) == 3
    assert aggregate.colour_bin("latency", 200) == 0
    assert aggregate.colour_bin("latency", 20) == 3


def test_period_uses_campus_time():
    # 03:00 UTC = 08:30 in UTC+05:30, which is morning on campus.
    assert aggregate.in_period("2026-12-05T03:00:00Z", "morning")
    assert not aggregate.in_period("2026-12-05T03:00:00Z", "evening")
