"""Draw a GitHub user's last year of contributions as a night sky.

Usage: python scripts/constellation.py <github-user> <output.svg>
Stdlib only. Reads the public contribution calendar, no token needed.
"""
import datetime as dt
import random
import re
import sys
import urllib.request

user, out = sys.argv[1], sys.argv[2]
html = urllib.request.urlopen(
    urllib.request.Request(f"https://github.com/users/{user}/contributions",
                           headers={"User-Agent": "constellation-readme"})
).read().decode()

counts = {m[0]: int(m[1]) for m in re.findall(r'for="([^"]+)"[^>]*>(\d+) contributions? on', html)}
days = []
for td in re.findall(r"<td[^>]*data-date[^>]*>", html):
    get = lambda a: re.search(a + r'="([^"]+)"', td).group(1)
    cid = get("id")
    wd, wk = map(int, cid.rsplit("-", 2)[1:])
    days.append(dict(date=dt.date.fromisoformat(get("data-date")), wd=wd, wk=wk,
                     level=int(get("data-level")), n=counts.get(cid, 0)))
days.sort(key=lambda d: d["date"])
if not days:
    sys.exit("no contribution data found")

W, H, X0, X1, Y0 = 900, 230, 44, 856, 34
weeks = max(d["wk"] for d in days) or 1
for d in days:
    rnd = random.Random(d["date"].toordinal())
    d["x"] = X0 + d["wk"] * (X1 - X0) / weeks + rnd.uniform(-7, 7)
    d["y"] = Y0 + d["wd"] * 21 + rnd.uniform(-7, 7)

active = [d for d in days if d["level"]]
total = sum(d["n"] for d in days)

# constellations: minimum spanning forest of nearby stars (Kruskal, short edges only)
dist = lambda a, b: ((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2) ** 0.5
parent = list(range(len(active)))
def root(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i
pairs = sorted((dist(a, b), i, j) for i, a in enumerate(active)
               for j, b in enumerate(active[i + 1:], i + 1) if dist(a, b) < 36)
links = []
for _, i, j in pairs:
    ri, rj = root(i), root(j)
    if ri != rj:
        parent[ri] = rj
        links.append((active[i], active[j]))
links.sort(key=lambda l: min(l[0]["x"], l[1]["x"]))  # draw left to right

streak, best, best_start, cur_start = 1, 0, None, None
for i, d in enumerate(active):  # longest run of consecutive days
    if i and (d["date"] - active[i - 1]["date"]).days == 1:
        streak += 1
    else:
        streak, cur_start = 1, d
    if streak > best:
        best, best_start = streak, cur_start
brightest = max(days, key=lambda d: d["n"])

f = lambda v: f"{v:.1f}"
dust = "".join(f'<circle cx="{f(d["x"])}" cy="{f(d["y"])}" r=".6" fill="#fff" opacity=".16"/>'
               for d in days if not d["level"])
lines = "".join(
    f'<line class="ln" pathLength="1" style="animation-delay:{i * 0.04:.2f}s" x1="{f(a["x"])}" y1="{f(a["y"])}" x2="{f(b["x"])}" y2="{f(b["y"])}"/>'
    for i, (a, b) in enumerate(links))
stars = ""
for d in active:
    r = 0.9 + d["level"] * 0.65
    warm = "#ffd59a" if d["level"] >= 4 else "#fff"
    tw = f' class="tw" style="animation-delay:{(d["date"].toordinal() % 50) / 10:.1f}s"' if d["level"] >= 3 else ""
    if d["level"] >= 3:
        stars += f'<circle cx="{f(d["x"])}" cy="{f(d["y"])}" r="{f(r * 3)}" fill="{warm}" opacity=".12"/>'
    stars += f'<circle cx="{f(d["x"])}" cy="{f(d["y"])}" r="{f(r)}" fill="{warm}"{tw}><title>{d["n"]} on {d["date"]:%b %d}</title></circle>'

months, seen = "", set()
for d in days:
    key = (d["date"].year, d["date"].month)
    if d["date"].day <= 7 and d["wd"] == 0 and key not in seen:
        seen.add(key)
        months += f'<text x="{f(X0 + d["wk"] * (X1 - X0) / weeks)}" y="196" class="m">{d["date"]:%b}</text>'

label = ""
groups = {}
for i, d in enumerate(active):
    groups.setdefault(root(i), []).append(d)
big = max(groups.values(), key=len) if groups else []
if len(big) >= 4:  # name the biggest constellation, just above its highest star
    top = min(big, key=lambda d: d["y"])
    lx = min(max(top["x"], X0 + 50), X1 - 50)
    label = f'<text x="{f(lx)}" y="{f(max(top["y"] - 12, 14))}" class="nm" text-anchor="middle">the 2 AM sprint</text>'

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{total} contributions in the last year, drawn as a night sky">
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a0f24"/><stop offset="1" stop-color="#1a1740"/></linearGradient>
<clipPath id="c"><rect width="{W}" height="{H}" rx="18"/></clipPath></defs>
<style>
.tw{{animation:tw 4s ease-in-out infinite}}@keyframes tw{{0%,100%{{opacity:.55}}50%{{opacity:1}}}}
.ln{{stroke:#ffb86b;stroke-opacity:.45;stroke-width:.9;stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.2s ease-out forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.m{{font:11px ui-monospace,'SFMono-Regular','Cascadia Code',Consolas,Menlo,monospace;fill:#5d6a94}}
.nm{{font:italic 11px Georgia,serif;fill:#ffb86b;opacity:.85}}
.ft{{font:12px ui-monospace,'SFMono-Regular','Cascadia Code',Consolas,Menlo,monospace;fill:#8e9bc4}}
.hi{{fill:#ffb86b}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.ln{{stroke-dashoffset:0}}}}
</style>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="url(#sky)"/>
{dust}{lines}{stars}{label}{months}
<text x="{X0}" y="216" class="ft"><tspan class="hi">&gt;</tspan> {total} contributions in the last year</text>
<text x="{X1}" y="216" class="ft" text-anchor="end">longest streak <tspan class="hi">{best}d</tspan> · brightest night <tspan class="hi">{brightest["date"]:%b %d}</tspan></text>
</g>
</svg>'''
open(out, "w", encoding="utf-8").write(svg)
print(f"{len(days)} days, {len(active)} active, {total} contributions, {len(links)} links, streak {best}")
