#!/usr/bin/env python3
"""Render the last 365 days of public GitHub contributions as a city skyline."""
import datetime as dt
import json
import os
import urllib.request
from pathlib import Path

LOGIN = os.environ.get("GITHUB_LOGIN", "y33tcore")
TOKEN = os.environ["GITHUB_TOKEN"]
TODAY = dt.datetime.now(dt.timezone.utc).date()
START = TODAY - dt.timedelta(days=364)

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionCount }
        }
      }
    }
  }
}
"""

def fetch_activity():
    payload = {
        "query": QUERY,
        "variables": {
            "login": LOGIN,
            "from": f"{START.isoformat()}T00:00:00Z",
            "to": f"{TODAY.isoformat()}T23:59:59Z",
        },
    }
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "tesseract-activity-skyline",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read())
    if result.get("errors"):
        raise RuntimeError(json.dumps(result["errors"]))
    user = result["data"]["user"]
    if user is None:
        raise RuntimeError(f"GitHub user not found: {LOGIN}")
    calendar = user["contributionsCollection"]["contributionCalendar"]
    days = []
    for week in calendar["weeks"]:
        for day in week["contributionDays"]:
            date = dt.date.fromisoformat(day["date"])
            if START <= date <= TODAY:
                days.append((date, int(day["contributionCount"])))
    days.sort(key=lambda item: item[0])
    return days[-365:], int(calendar["totalContributions"])

def render(days, total):
    values = [count for _, count in days]
    if len(values) < 365:
        values = [0] * (365 - len(values)) + values
    peak = max(values or [0])
    scale = max(peak, 1)
    parts = []
    parts.append("""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="470" viewBox="0 0 1200 470" role="img" aria-labelledby="title desc">
<title id="title">Y33TCORE — 365 days of public GitHub activity</title>
<desc id="desc">A cinematic golden-hour city skyline. Each of the 365 towers represents one day; taller towers indicate more public GitHub contributions.</desc>
<defs>
 <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#080d18"/><stop offset=".42" stop-color="#20212a"/><stop offset=".53" stop-color="#d6a16b"/><stop offset=".57" stop-color="#5b4437"/><stop offset="1" stop-color="#090b11"/></linearGradient>
 <linearGradient id="glow" x2="0" y2="1"><stop stop-color="#f5d7a4" stop-opacity="0"/><stop offset=".5" stop-color="#f4c68a" stop-opacity=".85"/><stop offset="1" stop-color="#e5a86b" stop-opacity="0"/></linearGradient>
 <linearGradient id="front" x2="0" y2="1"><stop stop-color="#343039"/><stop offset="1" stop-color="#0a0d13"/></linearGradient>
 <linearGradient id="side" x2="1" y2="0"><stop stop-color="#15171d"/><stop offset="1" stop-color="#07090e"/></linearGradient>
 <pattern id="grain" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0 5.5H6" stroke="#fff" stroke-opacity=".035"/></pattern>
 <filter id="haze"><feGaussianBlur stdDeviation="13"/></filter>
</defs>
<rect width="1200" height="470" fill="url(#sky)"/>
<ellipse cx="600" cy="220" rx="580" ry="54" fill="url(#glow)" filter="url(#haze)"/>
<path d="M0 220H1200" stroke="#f5d5a2" stroke-opacity=".85"/>
<path d="M0 232H1200" stroke="#dca56e" stroke-opacity=".24"/>
<g fill="#eac28f" opacity=".28">
 <path d="M0 248L600 224 1200 248v7L600 232 0 255z"/>
</g>
""")
    # A 25 x 15 perspective grid: chronological order, one tower per day.
    for i, count in enumerate(values):
        col = i % 25
        row = i // 25
        x = 58 + col * 43 + row * 4
        base = 302 + row * 6
        height = 12 + (count / scale) * 64
        width = 28
        top = base - height
        shade = 0.22 + 0.68 * (count / scale)
        front_color = "#%02x%02x%02x" % (int(32 + 20*shade), int(31 + 17*shade), int(34 + 18*shade))
        parts.append(f'<g>')
        parts.append(f'<path d="M{x} {top} l7 -5 h{width} l-7 5 z" fill="#51443c" opacity=".9"/>')
        parts.append(f'<path d="M{x+width} {top} l7 -5 v{height} l-7 5 z" fill="url(#side)"/>')
        parts.append(f'<rect x="{x}" y="{top}" width="{width}" height="{height}" fill="{front_color}" stroke="#6d5745" stroke-opacity=".24" stroke-width=".7"/>')
        # Small lit windows; their density follows the activity of that day.
        window_count = min(5, max(1, count))
        for w in range(window_count):
            wx = x + 5 + ((w * 7 + i) % max(8, width - 8))
            wy = top + 7 + ((w * 11 + i * 3) % max(8, int(max(height - 10, 9))))
            parts.append(f'<rect x="{wx}" y="{wy}" width="2.5" height="2" fill="#e7bd80" opacity="{0.35 + 0.6*shade:.2f}"/>')
        parts.append('</g>')
    parts.append(f"""
<g font-family="monospace" fill="#d4b58c">
 <text x="38" y="31" font-size="10" letter-spacing="2.6">Y33TCORE  /  CONTRIBUTION ARCHIVE</text>
 <text x="1160" y="31" font-size="10" text-anchor="end" letter-spacing="2">PUBLIC ACTIVITY · 365 DAYS</text>
 <text x="40" y="420" font-size="10" letter-spacing="2">ONE TOWER FOR EVERY DAY</text>
 <text x="1160" y="420" font-size="10" text-anchor="end" letter-spacing="2">{total:,} CONTRIBUTIONS · PEAK DAY {peak}</text>
</g>
<rect width="1200" height="470" fill="url(#grain)"/>
<rect x="16" y="16" width="1168" height="438" fill="none" stroke="#c49a6e" stroke-opacity=".35"/>
</svg>""")
    return "\n".join(parts)

def main():
    days, total = fetch_activity()
    Path("assets").mkdir(exist_ok=True)
    Path("assets/activity-skyline.svg").write_text(render(days, total), encoding="utf-8")
    print(f"Rendered {len(days)} days / {total} public contributions.")

if __name__ == "__main__":
    main()
