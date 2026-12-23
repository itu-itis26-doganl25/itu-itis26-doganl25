#!/usr/bin/env python3
"""Render Lara's original Contribution Cat SVGs from the public contribution calendar."""
import argparse
import datetime as dt
import html
import json
import os
from pathlib import Path
import urllib.request

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount } }
      }
    }
  }
}
"""
ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 900, 190
START_X, STEP, TOP_Y = 54, 15, 78
DURATION = 12
# The user asked for a white background in both GitHub themes.
THEMES = {name: dict(bg="#ffffff", grid=("#f0efeb", "#f7eccd", "#efda9f", "#e2bd66", "#c7973e"),
                     star="#e6b94d") for name in ("light", "dark")}
CATS = [
    dict(name="black", outline="#292733", fur="#454151", shade="#34313f", highlight="#777284", muzzle="#5f5869", eyes="#f6d883", ear="#cf929c"),
    dict(name="ginger", outline="#87543d", fur="#e8a264", shade="#be7546", highlight="#f5c284", muzzle="#fff0d9", eyes="#533e34", ear="#e6a5a1"),
    dict(name="calico", outline="#655149", fur="#f5e9d8", shade="#ddcbb6", highlight="#fff8ec", muzzle="#fff7ed", eyes="#4b3b36", ear="#e5a7a8"),
    dict(name="gray", outline="#505569", fur="#a1aaba", shade="#788399", highlight="#c8ced6", muzzle="#f0f1ed", eyes="#3e4855", ear="#d7a3ac"),
]
SIZE = 2.35

def fetch(login):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN must be set. Use --preview for a local preview.")
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json",
                 "User-Agent": "lara-contribution-cat"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.load(response)
    if data.get("errors") or not (data.get("data") or {}).get("user"):
        raise RuntimeError("GitHub did not return a contribution calendar: " +
                           json.dumps(data.get("errors", [])))
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]

def star(x, y, color):
    return (f'<g transform="translate({x} {y})" fill="{color}" shape-rendering="crispEdges">'
            '<path d="M-1 -5H1V-1H5V1H1V5H-1V1H-5V-1H-1Z"/>'
            '<rect x="-1" y="-1" width="2" height="2" fill="#fff5c7"/></g>')

def cat(p, index):
    # Hand-drawn, original pixel sprites: cozy farm-cat proportions, no borrowed game assets.
    o, f, s, h, m, e, ear = (p[k] for k in ("outline", "fur", "shade", "highlight", "muzzle", "eyes", "ear"))
    if p["name"] == "ginger":
        markings = f'<path d="M8 9H10V13H8ZM13 8H15V12H13ZM20 4H22V7H20ZM25 4H26V7H25Z" fill="{s}"/>'
    elif p["name"] == "calico":
        markings = '<path d="M7 9H12V8H15V13H12V16H8V14H6V11H7ZM16 4H20V3H22V7H20V9H17V7H16Z" fill="#df9c60"/><path d="M24 3H27V5H28V9H26V10H24V8H23V5H24ZM14 13H17V16H15V17H12V15H14Z" fill="#554b56"/>'
    elif p["name"] == "gray":
        markings = f'<path d="M9 9H11V12H9ZM14 8H16V11H14ZM20 4H22V7H20ZM25 4H27V7H25Z" fill="{s}"/>'
    else:
        markings = f'<path d="M8 10H13V9H16V11H13V12H8Z" fill="{h}"/>'
    # Paws extend below the body. Two offset frames produce a walking cycle.
    return f'''
<g class="cat-sprite cat-{index}" transform="scale({SIZE})" shape-rendering="crispEdges">
  <path d="M4 20H28V21H4Z" fill="#eeeae3"/>
  <g class="tail">
    <path d="M6 15H3V13H1V10H0V6H2V5H4V7H3V10H4V12H7Z" fill="{o}"/>
    <path d="M6 14H4V12H2V8H3V11H4V13H6Z" fill="{s}"/>
  </g>
  <path d="M5 9H9V7H14V6H15V3H16V1H19V2H21V4H24V2H26V1H28V3H29V7H30V12H29V14H27V16H24V18H7V17H4V15H3V12H4V10H5Z" fill="{o}"/>
  <path d="M6 10H10V8H15V7H16V3H18V4H20V5H25V4H27V3H28V8H29V12H28V14H26V15H23V17H7V16H5V14H4V12H5V11H6Z" fill="{f}"/>
  <path d="M6 15H12V16H22V17H7V16H6ZM5 12H6V14H5Z" fill="{s}"/>
  <path d="M7 10H12V9H14V10H11V11H7ZM17 6H19V5H21V6H19V7H17Z" fill="{h}"/>
  {markings}
  <path d="M17 3H18V5H19V6H17ZM26 3H27V6H25V5H26Z" fill="{ear}"/>
  <path d="M19 12H21V11H25V12H28V14H26V15H21V14H19Z" fill="{m}"/>
  <g class="open-eyes">
    <rect x="19" y="8" width="2" height="3" fill="{e}"/>
    <rect x="26" y="8" width="2" height="3" fill="{e}"/>
    <rect x="19" y="8" width="1" height="1" fill="#fffaf0"/>
    <rect x="26" y="8" width="1" height="1" fill="#fffaf0"/>
  </g>
  <g class="closed-eyes" fill="{o}">
    <rect x="19" y="10" width="2" height="1"/><rect x="26" y="10" width="2" height="1"/>
  </g>
  <rect x="23" y="12" width="2" height="1" fill="#d48c93"/>
  <path d="M23 14H25V13H26V15H23Z" fill="{o}"/>
  <rect x="18" y="12" width="1" height="1" fill="#df9f9f"/>
  <rect x="28" y="12" width="1" height="1" fill="#df9f9f"/>
  <g class="paws-a" fill="{o}">
    <path d="M6 16H10V20H6ZM15 16H18V19H15ZM23 16H27V20H23Z"/>
    <path d="M7 16H9V19H7ZM16 16H17V18H16ZM24 16H26V19H24Z" fill="{f}"/>
  </g>
  <g class="paws-b" fill="{o}">
    <path d="M8 16H12V20H8ZM18 16H21V19H18ZM25 16H29V20H25Z"/>
    <path d="M9 16H11V19H9ZM19 16H20V18H19ZM26 16H28V19H26Z" fill="{f}"/>
  </g>
</g>'''

def render(calendar, theme, preview=False):
    t = THEMES[theme]
    weeks = calendar["weeks"][-53:]
    counts = [max(0, int(d["contributionCount"])) for w in weeks for d in w["contributionDays"]]
    highest = max([1] + counts)
    cells, stars, styles, cats = [], [], [], []
    # Four parallel lanes, so the cats won't collide as they collect weekly stars.
    lanes = [(0, 13), (14, 26), (27, 39), (40, 52)]
    for j, (first, last) in enumerate(lanes):
        nose = 28 * SIZE
        left = max(4, START_X + first * STEP + 6 - nose - 10)
        right = START_X + last * STEP + 6 - nose + 12
        cats.append(f'<g class="walker walker-{j}" transform="translate({left:.2f} 13)">{cat(CATS[j], j)}</g>')
        styles.append(f'.walker-{j} {{animation:walk-{j} {DURATION}s linear infinite;}}'
                      f'@keyframes walk-{j} {{0% {{transform:translate({left:.2f}px,13px);opacity:0;}}'
                      f'3% {{opacity:1;}} 94% {{opacity:1;transform:translate({right:.2f}px,13px);}}'
                      f'100% {{opacity:0;transform:translate({right+4:.2f}px,13px);}}}}')
        for i in range(first, min(last+1, len(weeks))):
            week = weeks[i]
            active = False
            for d in week["contributionDays"]:
                n = max(0, int(d["contributionCount"]))
                weekday = int(d["weekday"])
                if not 0 <= weekday <= 6:
                    raise ValueError("Unexpected weekday")
                level = 0 if not n else min(4, 1 + int(3 * (n / highest) ** 0.45))
                x, y = START_X + i * STEP, TOP_Y + weekday * STEP
                label = html.escape(f'{d["date"]}: {n} contribution{"s" if n != 1 else ""}')
                cells.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="2" fill="{t["grid"][level]}"><title>{label}</title></rect>')
                active |= n > 0
            if active:
                x = START_X + i * STEP + 6
                fraction = max(.015, min(.94, (x - left - nose) * .94 / (right - left)))
                before = max(.005, fraction - .022)
                stars.append(f'<g class="collect-star star-{i}">{star(x, 42, t["star"])}</g>')
                styles.append(f'.star-{i} {{animation:collect-{i} {DURATION}s linear infinite;}}'
                              f'@keyframes collect-{i} {{0%,{before*100:.3f}% {{opacity:1;}}'
                              f'{fraction*100:.3f}%,100% {{opacity:0;}}}}')
    desc = "Four original pixel cats walking above Lara's GitHub activity calendar, collecting one star for each active week."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title desc">
<title id="title">Lara's Contribution Cats</title><desc id="desc">{desc}</desc>
<style>
.paws-a {{ animation: step-a .5s steps(1,end) infinite; }}
.paws-b {{ animation: step-b .5s steps(1,end) infinite; opacity:0; }}
.tail {{ transform-origin: 5px 13px; animation: tail 1s steps(2,end) infinite alternate; }}
.closed-eyes {{ opacity:0; animation: blink-closed 4s steps(1,end) infinite; }}
.open-eyes {{ animation: blink-open 4s steps(1,end) infinite; }}
.cat-1 .open-eyes,.cat-1 .closed-eyes {{animation-delay:.7s;}}
.cat-2 .open-eyes,.cat-2 .closed-eyes {{animation-delay:1.3s;}}
.cat-3 .open-eyes,.cat-3 .closed-eyes {{animation-delay:2.1s;}}
@keyframes blink-open {{0%,92% {{opacity:1}} 93%,96% {{opacity:0}} 97%,100% {{opacity:1}}}}
@keyframes blink-closed {{0%,92% {{opacity:0}} 93%,96% {{opacity:1}} 97%,100% {{opacity:0}}}}
@keyframes step-a {{ 0%,49% {{opacity:1;}} 50%,100% {{opacity:0;}} }}
@keyframes step-b {{ 0%,49% {{opacity:0;}} 50%,100% {{opacity:1;}} }}
@keyframes tail {{ from {{transform:rotate(-7deg);}} to {{transform:rotate(7deg);}} }}
{chr(10).join(styles)}
@media (prefers-reduced-motion: reduce) {{ .walker,.paws-a,.paws-b,.tail,.collect-star,.open-eyes,.closed-eyes {{ animation:none; }} }}
</style>
<rect width="{WIDTH}" height="{HEIGHT}" fill="{t["bg"]}"/>
{''.join(stars)}
{''.join(cats)}
{''.join(cells)}
</svg>
'''


def preview_calendar():
    # Empty placeholder, not invented activity. Replaced on first workflow run.
    today = dt.date.today()
    start = today - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday()+1)%7)
    weeks = []
    for i in range(53):
        days = []
        for j in range(7):
            day = start + dt.timedelta(days=i*7+j)
            if day <= today:
                days.append(dict(date=day.isoformat(), weekday=j, contributionCount=0))
        if days:
            weeks.append({"contributionDays": days})
    return dict(totalContributions=0, weeks=weeks)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--login", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "itu-itis26-doganl25"))
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    calendar = preview_calendar() if args.preview else fetch(args.login)
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    for theme in THEMES:
        (out / f"contribution-cat-{theme}.svg").write_text(render(calendar, theme, args.preview), encoding="utf-8")
    print("Rendered both themes.")

if __name__ == "__main__":
    main()
