"""In-memory rate limiter. The client key is a salted hash of the IP address.
It lives only in memory, the salt changes every day, and nothing is written to
the database. Many students can share one campus IP (NAT), so keep limits generous."""
import hashlib
import secrets
import time
from collections import defaultdict, deque

import config


class RateLimiter:
    def __init__(self, per_zone_seconds=config.RATE_PER_ZONE_SECONDS, per_hour=config.RATE_PER_HOUR):
        self.per_zone_seconds = per_zone_seconds
        self.per_hour = per_hour
        self._salt_day = None
        self._salt = b""
        self._last_by_zone = {}
        self._recent = defaultdict(deque)

    def _key(self, ip):
        today = time.strftime("%Y-%m-%d", time.gmtime())
        if today != self._salt_day:  # new day: new salt, forget everything
            self._salt_day, self._salt = today, secrets.token_bytes(16)
            self._last_by_zone.clear()
            self._recent.clear()
        return hashlib.sha256(self._salt + (ip or "").encode()).hexdigest()

    def check(self, ip, zone_id, now=None):
        """Return None if allowed (and record it), else a message for the user."""
        now = now or time.time()
        key = self._key(ip)
        last = self._last_by_zone.get((key, zone_id))
        if last and now - last < self.per_zone_seconds:
            wait = int(self.per_zone_seconds - (now - last)) + 1
            return f"You just submitted for this zone. Try again in {wait} s."
        recent = self._recent[key]
        while recent and now - recent[0] > 3600:
            recent.popleft()
        if len(recent) >= self.per_hour:
            return "Hourly limit reached. Thanks for contributing; try again later."
        self._last_by_zone[(key, zone_id)] = now
        recent.append(now)
        return None
