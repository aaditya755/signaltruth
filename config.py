"""All tunable numbers in one place. /api/methodology publishes these, so the
methodology page can never drift from what the code really does."""

CONSENT_VERSION = "v1"
CONSENT_TEXT = (
    "I agree to share this reading (speeds, latency, network type, zone and time). "
    "No name, account, GPS location or device ID is collected."
)

# Server-side range checks (anything outside is rejected).
RANGES = {
    "download_mbps": (0.05, 2000),
    "upload_mbps": (0, 2000),
    "latency_ms": (1, 5000),
    "jitter_ms": (0, 2000),
}
NETWORK_TYPES = ("wifi", "mobile", "unknown")
DEVICE_TYPES = ("phone", "laptop")
CLIENT_SOURCES = ("in_app_test", "manual")  # 'sample' can only come from seed_sample.py

# Confidence tiers by number of usable readings in the current filter.
CONFIDENCE_TIERS = [  # (minimum n, key, label)
    (15, "ok", "Enough readings to compare"),
    (5, "low", "Low confidence"),
    (1, "too_few", "Too few readings to compare"),
    (0, "none", "No readings yet"),
]

# Outlier flag: outside median +/- 3 x IQR, once a zone has this many readings.
OUTLIER_MIN_N = 8
OUTLIER_IQR_FACTOR = 3

# Consistency label: IQR / median below this = "consistent".
CONSISTENT_MAX_REL_SPREAD = 0.5

# Colour bins (starting values, tune once real data exists). Index 0 = weakest.
BINS = {
    "download": {"unit": "Mbps", "edges": [5, 20, 50], "higher_is_better": True},
    "latency": {"unit": "ms", "edges": [150, 80, 30], "higher_is_better": False},
}

DEFAULT_WINDOW_DAYS = 14

# Time-of-day buckets use campus local time. A fixed offset avoids needing the
# tzdata package on Windows. 330 minutes = UTC+05:30 (India).
CAMPUS_UTC_OFFSET_MINUTES = 330
PERIODS = {"morning": (6, 12), "afternoon": (12, 17), "evening": (17, 23)}

# Rate limits (per client, kept in memory only, never stored with readings).
RATE_PER_ZONE_SECONDS = 120
RATE_PER_HOUR = 20
