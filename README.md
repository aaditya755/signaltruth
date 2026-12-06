# SignalTruth (MVP in progress)

Campus connectivity map built from voluntary readings tagged to broad zones.
**Status: the build is complete.** Zones and the campus layout are still PLACEHOLDERS, and no real
readings have been collected yet. Those two are the remaining work and neither is code.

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

## Print the QR posters

```powershell
python app.py --lan            # note the address it prints, e.g. http://192.168.1.14:5000
python make_posters.py --base http://192.168.1.14:5000
```

Open `posters\index.html` and print it: one A4 sheet per zone, each with a QR code that opens the app
with that zone already chosen. Reprint them if the laptop's address changes. Single PNGs are in
`posters\png\` if you want to put them in a slide.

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
- `make_posters.py`: printable QR posters, one per zone.
- `static/methodology.html` and `.js`: the "How SignalTruth works" page at `/methodology`, filled
  from `/api/methodology` so it always matches the code.

## What the speed test measures

The download runs between the device and this server, so it reflects the quality of the local network link,
not the campus internet provider's full speed. Latency and jitter are measured the same way. The app says so
on screen. A reading made this way is stored with `source = in_app_test` and must carry a one-use token that
the server issued and actually served data for, which stops results being posted without a real test.
- `data/zones.json`: zone ids, names, SVG shapes and label positions (placeholder).
- `static/`: page, styles and the script that draws the SVG map.
- `tests/`: pytest tests.

## What is left

1. Replace the placeholder zones in `data/zones.json` with real campus zones: ids, names and SVG
   path shapes drawn over your own layout.
2. Collect real readings. Walk each zone at a few times of day, aiming for 15 or more per zone, so
   the map is coloured rather than hatched. Until then the confidence tiers will correctly hold back.

Plan: see the "SignalTruth: MVP ideation and build plan" doc.
