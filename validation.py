"""Check a submitted reading before it is stored. Returns (clean, errors)."""
import config

ALLOWED_FIELDS = {"zone_id", "download_mbps", "upload_mbps", "latency_ms", "jitter_ms",
                  "network_type", "device_type", "source", "consent", "test_token"}
REQUIRED_NUMBERS = ("download_mbps", "latency_ms")
OPTIONAL_NUMBERS = ("upload_mbps", "jitter_ms")


def _number(value):
    # bool is a subclass of int in Python, so reject it explicitly.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def validate_reading(payload, zone_ids):
    if not isinstance(payload, dict):
        return None, {"_": "Send a JSON object."}

    errors = {}
    unknown = set(payload) - ALLOWED_FIELDS
    if unknown:
        errors["_"] = f"Unknown fields: {', '.join(sorted(unknown))}"

    clean = {}
    if payload.get("zone_id") not in zone_ids:
        errors["zone_id"] = "Pick one of the campus zones."
    else:
        clean["zone_id"] = payload["zone_id"]

    for field in REQUIRED_NUMBERS + OPTIONAL_NUMBERS:
        raw = payload.get(field)
        if raw is None or raw == "":
            if field in REQUIRED_NUMBERS:
                errors[field] = "Required."
            else:
                clean[field] = None
            continue
        value = _number(raw)
        low, high = config.RANGES[field]
        if value is None:
            errors[field] = "Must be a number."
        elif not low <= value <= high:
            errors[field] = f"Must be between {low} and {high}."
        else:
            clean[field] = round(value, 2)

    if payload.get("network_type") not in config.NETWORK_TYPES:
        errors["network_type"] = "Choose Wi-Fi, mobile data or not sure."
    else:
        clean["network_type"] = payload["network_type"]

    device = payload.get("device_type")
    if device in (None, ""):
        clean["device_type"] = None
    elif device in config.DEVICE_TYPES:
        clean["device_type"] = device
    else:
        errors["device_type"] = "Choose phone or laptop, or leave it blank."

    if payload.get("source") not in config.CLIENT_SOURCES:
        errors["source"] = "Unknown source."
    else:
        clean["source"] = payload["source"]

    if clean.get("source") == "in_app_test" and not payload.get("test_token"):
        errors["test_token"] = "Run the built-in test before submitting."
    clean["test_token"] = payload.get("test_token")

    if payload.get("consent") is not True:
        errors["consent"] = "Please tick the consent box to submit."

    return (None, errors) if errors else (clean, {})
