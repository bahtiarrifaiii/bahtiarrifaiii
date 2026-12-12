import re, sys, urllib.request, datetime as dt

USER = sys.argv[1] if len(sys.argv) > 1 else "bahtiarrifaiii"
OUT = sys.argv[2] if len(sys.argv) > 2 else "heatmap.svg"
YEAR = int(sys.argv[3]) if len(sys.argv) > 3 else dt.datetime.now(dt.timezone.utc).year

url = f"https://github.com/users/{USER}/contributions?from={YEAR}-01-01&to={YEAR}-12-31"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8")

# Parse each day cell (id, data-date, data-level) regardless of attribute order
id_to_date = {}
days = []
for m in re.finditer(r"<td\b([^>]*)>", html):
    attrs = m.group(1)
    d = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', attrs)
    lv = re.search(r'data-level="(\d)"', attrs)
    if not (d and lv):
        continue
    date = dt.date.fromisoformat(d.group(1))
    days.append((date, int(lv.group(1))))
    cid = re.search(r'id="([^"]+)"', attrs)
    if cid:
        id_to_date[cid.group(1)] = date

days.sort()

# Map exact contribution counts by tool-tip `for` attribute (avoids month/day collisions)
counts = {}
for m in re.finditer(r'<tool-tip\b([^>]*)>([^<]*)</tool-tip>', html):
    attrs, text = m.group(1), m.group(2).strip()
    cid = re.search(r'for="([^"]+)"', attrs)
    n = re.match(r"(\d+) contribution", text)
    if cid and n and cid.group(1) in id_to_date:
        counts[id_to_date[cid.group(1)]] = int(n.group(1))

total = sum(counts.get(d, 0) for d, _ in days)
active = sum(1 for _, lv in days if lv > 0)

# longest streak
best = cur = 0
for _, lv in days:
    cur = cur + 1 if lv > 0 else 0
    best = max(best, cur)

CELL, GAP = 13, 4
STEP = CELL + GAP
left, top = 46, 92
first = days[0][0]
offset = (first.weekday() + 1) % 7  # Sunday = 0
weeks = (len(days) + offset + 6) // 7
W = left + weeks * STEP + 34
H = top + 7 * STEP + 62

colors = ["#1b1b1b", "#4a4a4a", "#7d7d7d", "#b4b4b4", "#ffffff"]

rects = []
for i, (date, lv) in enumerate(days):
    idx = i + offset
    wk, dow = divmod(idx, 7)
    x = left + wk * STEP
    y = top + dow * STEP
    delay = round(wk * 0.018, 3)
    cls = f"c l{lv}"
    rects.append(f'<rect class="{cls}" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="4" style="animation-delay:{delay}s"/>')

# month labels
months = []
last = None
for i, (date, _) in enumerate(days):
    wk = (i + offset) // 7
    if date.month != last and date.day <= 7:
        months.append(f'<text x="{left + wk*STEP}" y="{top-12}" class="m">{date.strftime("%b")}</text>')
        last = date.month

dows = "".join(
    f'<text x="{left-12}" y="{top + i*STEP + 11}" class="m" text-anchor="end">{n}</text>'
    for i, n in [(1, "Mon"), (3, "Wed"), (5, "Fri")]
)

legend_x = W - 34 - 5 * STEP - 70
legend = f'<text x="{legend_x}" y="{H-22}" class="m" text-anchor="end">Less</text>' + "".join(
    f'<rect x="{legend_x + 8 + i*STEP}" y="{H-33}" width="{CELL}" height="{CELL}" rx="4" fill="{c}"/>' for i, c in enumerate(colors)
) + f'<text x="{legend_x + 8 + 5*STEP + 6}" y="{H-22}" class="m">More</text>'

css = """
.t{font:700 22px 'Segoe UI',Helvetica,Arial,sans-serif;fill:#fff;letter-spacing:.5px}
.s{font:400 12px 'Segoe UI',Helvetica,Arial,sans-serif;fill:#8c8c8c}
.m{font:400 10px 'Segoe UI',Helvetica,Arial,sans-serif;fill:#8c8c8c}
.k{font:700 15px 'Segoe UI',Helvetica,Arial,sans-serif;fill:#fff}
.c{opacity:0;animation:in .5s ease-out forwards}
.l0{fill:#1b1b1b}.l1{fill:#4a4a4a}.l2{fill:#7d7d7d}.l3{fill:#b4b4b4}.l4{fill:#fff}
.l4{animation:in .5s ease-out forwards,glow 2.6s ease-in-out 1.5s infinite}
@keyframes in{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
@keyframes glow{0%,100%{opacity:1}50%{opacity:.55}}
"""

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#000"/><stop offset=".55" stop-color="#161616"/><stop offset="1" stop-color="#2b2b2b"/>
</linearGradient>
<linearGradient id="bd" x1="0" y1="0" x2="1" y2="0">
<stop offset="0" stop-color="#3a3a3a"/><stop offset="1" stop-color="#8c8c8c"/>
</linearGradient>
<style>{css}</style>
</defs>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="18" fill="url(#bg)" stroke="url(#bd)"/>
<text x="{left}" y="40" class="t">CONTRIBUTION ACTIVITY</text>
<text x="{left}" y="60" class="s">@{USER} · {YEAR}</text>
<text x="{W-34}" y="40" class="k" text-anchor="end">{total} contributions</text>
<text x="{W-34}" y="60" class="s" text-anchor="end">{active} active days · best streak {best} days</text>
{"".join(months)}
{dows}
{"".join(rects)}
{legend}
</svg>'''

with open(OUT, "w", encoding="utf-8") as f:
    f.write(svg)

print(USER, YEAR, "total", total, "active", active, "streak", best, "size", W, H, len(svg))
