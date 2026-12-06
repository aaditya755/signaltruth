"""Build one printable QR poster per zone.

Each poster's QR code points at this server's address with ?zone=<id>, so a
student who scans it lands on the app with the right zone already chosen. That
is how SignalTruth knows where a reading came from: no GPS, no tracking.

Usage:
    python make_posters.py                    # uses this machine's LAN address
    python make_posters.py --base http://192.168.1.14:5000
    python make_posters.py --out posters

Open posters/index.html and print it. Each zone gets its own page.
"""
import argparse
import base64
import html
import io
from pathlib import Path

import qrcode

from app import lan_ip, load_zones

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>SignalTruth posters</title>
<style>
  @page {{ size: A4; margin: 14mm; }}
  body {{ margin: 0; font: 16px/1.5 Archivo, system-ui, "Segoe UI", sans-serif; color: #101a24; }}
  .poster {{ page-break-after: always; height: 263mm; display: flex; flex-direction: column;
             align-items: center; text-align: center; padding-top: 10mm; }}
  .poster:last-child {{ page-break-after: auto; }}
  h1 {{ font-size: 34pt; margin: 0; letter-spacing: -0.02em; }}
  h2 {{ font-size: 20pt; font-weight: 500; margin: 2mm 0 8mm; color: #41566d; }}
  img {{ width: 110mm; height: 110mm; }}
  .url {{ font-family: Consolas, monospace; font-size: 13pt; margin-top: 6mm; color: #41566d; word-break: break-all; }}
  .steps {{ margin-top: 10mm; font-size: 14pt; max-width: 150mm; }}
  .steps b {{ display: block; font-size: 17pt; margin-bottom: 3mm; }}
  .note {{ margin-top: auto; font-size: 10.5pt; color: #5b6878; max-width: 150mm; }}
  .screen-only {{ background: #fff4d6; padding: 10px 14px; font-size: 12pt; }}
  @media print {{ .screen-only {{ display: none; }} }}
</style>
</head>
<body>
<p class="screen-only">Print this page. Each zone is one A4 sheet. Posters point at
<b>{base}</b>, so reprint them if that address changes.</p>
{posters}
</body>
</html>
"""

POSTER = """<section class="poster">
  <h1>How fast is the network here?</h1>
  <h2>{name}</h2>
  <img src="data:image/png;base64,{qr}" alt="QR code for {name}">
  <p class="url">{url}</p>
  <p class="steps"><b>Scan, then press Start test</b>
  It takes about 15 seconds and measures this spot's connection.
  Your reading joins the campus map.</p>
  <p class="note">Voluntary. Your reading is tagged to this zone only, never to your exact
  location. No name, no account, no GPS, no tracking. The test measures the link between your
  device and the campus server, not your provider's full internet speed.</p>
</section>
"""


def qr_png_base64(url):
    img = qrcode.make(url, box_size=12, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def main():
    parser = argparse.ArgumentParser(description="Build printable QR posters, one per zone.")
    parser.add_argument("--base", help="the address phones will open, e.g. http://192.168.1.14:5000")
    parser.add_argument("--out", default="posters", help="folder to write into (default: posters)")
    args = parser.parse_args()

    base = (args.base or f"http://{lan_ip()}:5000").rstrip("/")
    out = Path(args.out)
    (out / "png").mkdir(parents=True, exist_ok=True)

    sections = []
    for zone in load_zones()["zones"]:
        url = f"{base}/?zone={zone['id']}"
        png = qr_png_base64(url)
        (out / "png" / f"{zone['id']}.png").write_bytes(base64.b64decode(png))
        sections.append(POSTER.format(name=html.escape(zone["name"]),
                                      url=html.escape(url), qr=png))

    page = out / "index.html"
    page.write_text(PAGE.format(base=html.escape(base), posters="\n".join(sections)),
                    encoding="utf-8")
    print(f"Wrote {len(sections)} posters to {page}")
    print(f"They point at {base} — reprint them if that address changes.")


if __name__ == "__main__":
    main()
