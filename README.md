# SignalTruth (MVP in progress)

Campus connectivity map built from voluntary readings tagged to broad zones.
**Status: steps 1 to 5 of 7 done.** Zones are PLACEHOLDERS. The built-in speed test works; QR posters and the pre-demo data collection are still to come.

## Run it (Windows PowerShell, Python 3.14)

```powershell
cd signaltruth
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1      # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Try http://127.0.0.1:5000/?zone=canteen (this is the link a zone's QR poster will use).

### Let phones test against this laptop

```powershell
python app.py --lan
```

It prints the address to open on a phone, for example http://192.168.1.14:5000. Windows will ask to allow
Python through the firewall: allow it on private networks only. Both devices must be on the same network.
Many campus and public networks stop devices from reaching each other; if the phone cannot load the page,
share a hotspot from the laptop or the phone and connect both to that.

Testing in a browser on the same computer as the server measures the loopback interface, not a network,
so the app refuses the result and tells you to test from a phone.

## Try it with sample data (optional)

```powershell
python seed_sample.py          # adds SAMPLE rows (generated, not real measurements)
python seed_sample.py --clear  # removes them again
```

Sample rows are hidden on the map unless you tick "Include sample data", which also shows a red banner.

## Test it

```powershell
python -m pytest
Invoke-RestMethod http://127.0.0.1:5000/api/zones
```

## Files

- `app.py`: Flask app and API: `/api/zones`, `POST /api/readings`, `/api/summary`, `/api/zones/<id>`, `/api/methodology`.
- `config.py`: every threshold (ranges, confidence tiers, colour bins, rate limits) in one place.
- `validation.py`, `aggregate.py`, `ratelimit.py`, `db.py`: checks, statistics, in-memory rate limit, SQLite.
- `speedtest.py`: the endpoints the speed test measures against, and the one-shot test token.
- `static/vendor/librespeed/`: the LibreSpeed engine (LGPL-3.0), unchanged. See its README.txt.
- `seed_sample.py`: labelled sample data for trying the map.

## What the speed test measures

The download runs between the device and this server, so it reflects the quality of the local network link,
not the campus internet provider's full speed. Latency and jitter are measured the same way. The app says so
on screen. A reading made this way is stored with `source = in_app_test` and must carry a one-use token that
the server issued and actually served data for, which stops results being posted without a real test.
- `data/zones.json`: zone ids, names, SVG shapes and label positions (placeholder).
- `static/`: page, styles and the script that draws the SVG map.
- `tests/`: pytest tests.

Plan: see the "SignalTruth: MVP ideation and build plan" doc.
