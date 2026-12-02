"""Draws the last year of GitHub contributions as an isometric city (assets/city.svg).

Usage: python3 scripts/city.py <github-user> <out.svg>

The data comes from the public contribution calendar on the profile page, which also
counts private contributions when "Private contributions" is enabled in the profile
settings. If that page cannot be parsed and GITHUB_TOKEN is set, the GraphQL API is used.
"""
import datetime as dt
import json
import math
import os
import re
import sys
import urllib.request

USER, OUT = sys.argv[1], sys.argv[2]

W = 1000
BG, BORDER, TEXT, MUTED, DIM = "#0a0e14", "#1c2430", "#e6edf3", "#7d8590", "#4d5866"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
# same colour ramp as the ribbons in the header
RAMP = [(0.0, (0x22, 0xd3, 0xee)), (0.55, (0xa7, 0x8b, 0xfa)), (1.0, (0xf4, 0x72, 0xb6))]


# ---------------------------------------------------------------- data
def fetch_graphql(token):
    q = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
           weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def fetch_public():
    html = urllib.request.urlopen(f"https://github.com/users/{USER}/contributions", timeout=30).read().decode()
    ids = dict(re.findall(r'data-date="([\d-]+)" id="([^"]+)"', html))
    tips = dict(re.findall(r'for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html))
    days = {}
    for date, cid in ids.items():
        m = re.match(r"(\d+) contribution", tips.get(cid, ""))
        days[date] = int(m.group(1)) if m else 0
    return days


days = fetch_public()
if not days and os.environ.get("GITHUB_TOKEN"):
    days = fetch_graphql(os.environ["GITHUB_TOKEN"])
if not days:
    sys.exit("no contribution data found")
dates = sorted(days)
first = dt.date.fromisoformat(dates[0])
start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # calendar weeks start on Sunday


def cell(date):
    d = dt.date.fromisoformat(date)
    return (d - start).days // 7, (d.weekday() + 1) % 7


# ---------------------------------------------------------------- stats
counts = [days[d] for d in dates]
total = sum(counts)
active = sum(1 for c in counts if c)
longest = run = 0
for c in counts:
    run = run + 1 if c else 0
    longest = max(longest, run)
busiest = max(dates, key=lambda d: days[d]) if total else None


# ---------------------------------------------------------------- drawing
def ramp(t):
    for (t0, c0), (t1, c1) in zip(RAMP, RAMP[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            return tuple(a + (b - a) * f for a, b in zip(c0, c1))
    return RAMP[-1][1]


def shade(rgb, k, toward=(0x0a, 0x0e, 0x14)):
    """k=1 keeps the colour, k=0 is the background."""
    return "#%02x%02x%02x" % tuple(round(b + (a - b) * k) for a, b in zip(rgb, toward))


U, V = (12.0, 4.2), (-10.0, 6.6)  # screen step per week / per weekday
OX, OY = 330, 120
HMAX, S = 118, 0.8  # tallest tower, footprint share of a cell


def P(w, d, h=0):
    return OX + w * U[0] + d * V[0], OY + w * U[1] + d * V[1] - h


def poly(pts, fill, extra=""):
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{fill}" {extra}/>'


nweeks = max(cell(d)[0] for d in dates) + 1
peak = max(counts) or 1
ground = poly([P(-0.4, -0.4), P(nweeks + 0.2, -0.4), P(nweeks + 0.2, 7.2), P(-0.4, 7.2)],
              "#0d121a", f'stroke="{BORDER}"')

blocks = []
for date in sorted(dates, key=lambda d: sum(cell(d))):  # back to front
    w, d = cell(date)
    c = days[date]
    x0, y0, x1, y1 = w + (1 - S) / 2, d + (1 - S) / 2, w + (1 + S) / 2, d + (1 + S) / 2
    rgb = ramp(w / max(nweeks - 1, 1))
    if c:
        h = 8 + HMAX * math.sqrt(c / peak)
        glow = 0.6 + 0.4 * math.sqrt(c / peak)  # busy days glow brighter
    else:
        h, glow = 3, 0.3  # empty days: low, faintly lit plinths
    top = [P(x0, y0, h), P(x1, y0, h), P(x1, y1, h), P(x0, y1, h)]
    right = [P(x1, y0, h), P(x1, y1, h), P(x1, y1), P(x1, y0)]
    front = [P(x0, y1, h), P(x1, y1, h), P(x1, y1), P(x0, y1)]
    faces = poly(right, shade(rgb, 0.55 * glow)) + poly(front, shade(rgb, 0.34 * glow))
    if not c:  # plinths stay still, only real towers rise
        blocks.append(f'<g>{faces}{poly(top, shade(rgb, glow))}</g>')
        continue
    delay = w * 0.022 + d * 0.012
    edge = shade(rgb, min(1, glow + 0.2), (255, 255, 255))
    lit = f"stroke='{edge}' stroke-opacity='.35' stroke-width='.6'"
    blocks.append(f'<g class="b" style="animation-delay:{delay:.2f}s">{faces}{poly(top, shade(rgb, glow), lit)}</g>')


def mono(x, y, s, size, fill):
    return (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" fill="{fill}" '
            f'textLength="{len(s) * size * 0.6:.1f}" lengthAdjust="spacingAndGlyphs">{s}</text>')


def stat(y, label, value):
    return mono(60, y, label, 13, MUTED) + mono(200, y, value, 13, TEXT)


busy = (f"{dt.date.fromisoformat(busiest).strftime('%b %d')} · {days[busiest]}" if busiest else "–")
H = 452
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
  <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#161d27"/></pattern>
  <clipPath id="panel"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18"/></clipPath>
  <radialGradient id="o1"><stop offset="0" stop-color="#7c3aed" stop-opacity=".30"/><stop offset="1" stop-color="#7c3aed" stop-opacity="0"/></radialGradient>
  <radialGradient id="o2"><stop offset="0" stop-color="#0ea5e9" stop-opacity=".22"/><stop offset="1" stop-color="#0ea5e9" stop-opacity="0"/></radialGradient>
  <linearGradient id="num" x1="0" x2="1"><stop offset="0" stop-color="#f0f6fc"/><stop offset="1" stop-color="#c4b5fd"/></linearGradient>
</defs>
<style>
  .b{{transform-box:fill-box;transform-origin:50% 100%;animation:rise 1s cubic-bezier(.2,.8,.2,1) both}}
  @keyframes rise{{from{{transform:scaleY(0);opacity:0}}}}
</style>
<g clip-path="url(#panel)">
  <rect width="{W}" height="{H}" fill="{BG}"/>
  <rect width="{W}" height="{H}" fill="url(#dots)"/>
  <circle cx="560" cy="200" r="300" fill="url(#o1)"/>
  <circle cx="900" cy="420" r="260" fill="url(#o2)"/>
  {ground}
  {''.join(blocks)}
  {mono(60, 62, "// contribution city", 15, MUTED)}
  <text x="58" y="318" font-family="{SANS}" font-size="46" font-weight="700" fill="url(#num)" letter-spacing="-1">{total:,}</text>
  <text x="60" y="344" font-family="{SANS}" font-size="15" fill="{MUTED}">contributions in the last year</text>
  {stat(378, "active days", str(active))}
  {stat(400, "longest streak", f"{longest} days")}
  {stat(422, "busiest day", busy)}
</g>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18" fill="none" stroke="{BORDER}" stroke-width="2"/>
</svg>
'''
with open(OUT, "w") as f:
    f.write(svg)
print(f"{OUT}: {total} contributions, {active} active days, {nweeks} weeks")
