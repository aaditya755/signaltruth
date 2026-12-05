"""Pure functions for zone statistics. No database or Flask here, so they are easy to test."""
import statistics
from datetime import datetime, timedelta, timezone

import config


def summarize(values):
    """Count, median and interquartile range (25th to 75th percentile)."""
    vals = sorted(v for v in values if v is not None)
    n = len(vals)
    if n == 0:
        return {"n": 0, "median": None, "p25": None, "p75": None}
    if n == 1:
        return {"n": 1, "median": vals[0], "p25": vals[0], "p75": vals[0]}
    q1, _, q3 = statistics.quantiles(vals, n=4, method="inclusive")
    return {"n": n, "median": round(statistics.median(vals), 2),
            "p25": round(q1, 2), "p75": round(q3, 2)}


def confidence(n):
    for minimum, key, label in config.CONFIDENCE_TIERS:
        if n >= minimum:
            return {"key": key, "label": label}


def consistency(stats):
    """Relative spread = IQR / median. Only judged once confidence is at least 'low'."""
    if stats["n"] < 5 or not stats["median"]:
        return None
    rel = (stats["p75"] - stats["p25"]) / stats["median"]
    return {"relative_spread": round(rel, 2),
            "label": "Consistent" if rel <= config.CONSISTENT_MAX_REL_SPREAD else "Varies a lot"}


def colour_bin(metric, median):
    """0 = weakest bin, len(edges) = strongest. None when there is no median."""
    if median is None:
        return None
    spec = config.BINS[metric]
    if spec["higher_is_better"]:
        return sum(median >= e for e in spec["edges"])
    return sum(median <= e for e in spec["edges"])


def outlier_reason(existing, new):
    """Flag a new reading far outside its zone's usual range (median +/- 3 x IQR)."""
    reasons = []
    for field in ("download_mbps", "latency_ms"):
        stats = summarize(r[field] for r in existing)
        if stats["n"] < config.OUTLIER_MIN_N:
            continue
        iqr = stats["p75"] - stats["p25"]
        low = stats["median"] - config.OUTLIER_IQR_FACTOR * iqr
        high = stats["median"] + config.OUTLIER_IQR_FACTOR * iqr
        if not low <= new[field] <= high:
            reasons.append(f"{field} far outside this zone's usual range")
    return "; ".join(reasons) or None


def local_hour(created_at_iso):
    utc = datetime.fromisoformat(created_at_iso.replace("Z", "+00:00"))
    return (utc + timedelta(minutes=config.CAMPUS_UTC_OFFSET_MINUTES)).hour


def in_period(created_at_iso, period):
    if period in (None, "", "all"):
        return True
    start, end = config.PERIODS[period]
    return start <= local_hour(created_at_iso) < end


def since_iso(window_days, now=None):
    if not window_days:
        return None
    now = now or datetime.now(timezone.utc)
    return (now - timedelta(days=window_days)).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def zone_summary(readings, metric):
    """Everything the map and the panel need for one zone and one metric."""
    field = "download_mbps" if metric == "download" else "latency_ms"
    usable = [r for r in readings if not r["flagged"]]
    stats = summarize(r[field] for r in usable)
    return {
        **stats,
        "unit": config.BINS[metric]["unit"],
        "n_flagged": sum(1 for r in readings if r["flagged"]),
        "n_manual": sum(1 for r in usable if r["source"] == "manual"),
        "n_sample": sum(1 for r in usable if r["source"] == "sample"),
        "confidence": confidence(stats["n"]),
        "consistency": consistency(stats),
        "bin": colour_bin(metric, stats["median"]),
        "last_updated": max((r["created_at"] for r in readings), default=None),
    }
