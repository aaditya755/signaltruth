"""Endpoints the LibreSpeed engine measures against, plus the one-shot test token.

The token is how we tell a reading that came from a real test in this browser
from one typed straight at the API. It lives in memory only, is not tied to any
person, and is forgotten when the server restarts.
"""
import os
import secrets
import time

from flask import Response, jsonify, request

TOKEN_TTL_SECONDS = 15 * 60
MAX_CHUNK_MB = 25
# No "Connection" header here: it is hop-by-hop, and a WSGI app must not set it.
NO_STORE = {
    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    "Pragma": "no-cache",
}


class TestTokens:
    """token -> {issued, served, used}. Pruned as it goes; nothing is persisted."""

    def __init__(self, ttl=TOKEN_TTL_SECONDS):
        self.ttl = ttl
        self._tokens = {}

    def _prune(self, now):
        for t in [t for t, v in self._tokens.items() if now - v["issued"] > self.ttl]:
            del self._tokens[t]

    def issue(self):
        now = time.time()
        self._prune(now)
        token = secrets.token_urlsafe(16)
        self._tokens[token] = {"issued": now, "served": False, "used": False}
        return token

    def mark_served(self, token):
        entry = self._tokens.get(token or "")
        if entry:
            entry["served"] = True

    def spend(self, token):
        """Return None if the token is good (and spend it), else why it is not."""
        entry = self._tokens.get(token or "")
        if not entry:
            return "This test result has expired. Run the test again."
        if entry["used"]:
            return "This test result was already submitted."
        if not entry["served"]:
            return "No measurement was recorded for this test."
        if time.time() - entry["issued"] > self.ttl:
            return "This test result has expired. Run the test again."
        entry["used"] = True
        return None


def register(app, tokens):
    @app.get("/api/test-token")
    def test_token():
        return jsonify(token=tokens.issue(), ttl_seconds=tokens.ttl)

    @app.get("/speedtest/garbage")
    def garbage():
        """Stream incompressible bytes for the download test."""
        try:
            size_mb = min(max(int(request.args.get("ckSize", 4)), 1), MAX_CHUNK_MB)
        except ValueError:
            size_mb = 4
        tokens.mark_served(request.args.get("token"))

        block = os.urandom(64 * 1024)  # one random block, repeated: cheap and uncompressible

        def stream():
            for _ in range(size_mb * 16):
                yield block

        return Response(stream(), mimetype="application/octet-stream",
                        headers={**NO_STORE, "Content-Encoding": "identity",
                                 "Content-Description": "File Transfer"})

    @app.route("/speedtest/empty", methods=["GET", "POST"])
    def empty():
        """Ping and jitter (GET), and the upload test (POST) if it is ever enabled."""
        if request.method == "POST":
            request.get_data()  # read and discard the body
        return Response("", status=200, mimetype="text/plain", headers=NO_STORE)

    # LibreSpeed's engine starts its worker from the page root, so serve it there.
    @app.get("/speedtest_worker.js")
    def worker():
        return app.send_static_file("vendor/librespeed/speedtest_worker.js")
