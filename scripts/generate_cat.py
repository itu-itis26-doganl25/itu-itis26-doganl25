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
WIDTH, HEIGHT = 900, 210
START_X, STEP, TOP_Y = 47, 15, 85
DURATION = 22
THEMES = {
    "dark": dict(bg="#10192b", edge="#344058", text="#e7edf7", muted="#a8b6cc",
                 grid=("#253349", "#65583b", "#987441", "#c2964f", "#f4cc75"),
                 cat="#090f1b", outline="#72829d", inner="#29364c", eye="#ffdc83", star="#ffdc83"),
    "light": dict(bg="#f6f8fc", edge="#d5deea", text="#26364d", muted="#586b84",
                  grid=("#e0e6ee", "#f3e6be", "#e9cf86", "#d9ad50", "#bd8930"),
                  cat="#172135", outline="#52607a", inner="#34445d", eye="#ffe198", star="#b27820")
}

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

def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'

def star(x, y, color, scale=1):
    return (f'<g transform="translate({x} {y}) scale({scale})" fill="{color}">'
            '<path d="M0 -6H2V-2H6V2H2V6H-2V2H-6V-2H-2V-6Z"/></g>')

# Original hand-drawn pixel sprite. Facing right, with two paw poses and a swaying tail.
def cat(t):
    col, edge, inner, eye = t["cat"], t["outline"], t["inner"], t["eye"]
    return f'''
<g shape-rendering="crispEdges" transform="scale(1.65)">
  <g class="tail">
    <path d="M2 14H5V11H3V7H0V4H-2V9H0V13H2Z" fill="{edge}"/>
    <path d="M3 12H1V8H-1V6H-2V9H0V13H3Z" fill="{col}"/>
  </g>
  <path d="M4 9H9V7H14V4H16V0H19V3H23V0H25V4H27V12H25V15H22V18H5V16H3V12H4Z" fill="{edge}"/>
  <path d="M5 10H10V8H15V4H17V2H18V5H24V2H25V5H26V12H24V14H21V17H6V15H4V12H5Z" fill="{col}"/>
  <path d="M7 11H13V9H15V13H11V15H7Z" fill="{inner}"/>
  <path d="M17 3H18V5H17ZM24 3H25V5H24Z" fill="#c28e92"/>
  <rect x="18" y="8" width="2" height="2" fill="{eye}"/>
  <rect x="23" y="8" width="2" height="2" fill="{eye}"/>
  <rect x="22" y="11" width="2" height="1" fill="#e7a3a6"/>
  <path d="M17 12H19M25 12H27" stroke="{edge}" fill="none"/>
  <g class="paws-a" fill="{col}" stroke="{edge}" stroke-width=".5">
    <rect x="5" y="16" width="3" height="4"/><rect x="13" y="16" width="3" height="2"/>
    <rect x="19" y="16" width="3" height="4"/>
  </g>
  <g class="paws-b" fill="{col}" stroke="{edge}" stroke-width=".5">
    <rect x="8" y="16" width="3" height="4"/><rect x="16" y="16" width="3" height="2"/>
    <rect x="22" y="16" width="3" height="4"/>
  </g>
</g>'''

def render(calendar, theme, preview=False):
    t = THEMES[theme]
    weeks = calendar["weeks"]
    if len(weeks) > 53:
        weeks = weeks[-53:]
    counts = [max(0, int(d["contributionCount"])) for w in weeks for d in w["contributionDays"]]
    highest = max([1] + counts)
    cells = []
    stars = []
    star_styles = []
    month_labels = []
    last_month = None
    for i, week in enumerate(weeks):
        active = False
        for d in week["contributionDays"]:
            n = max(0, int(d["contributionCount"]))
            weekday = int(d["weekday"])
            if not 0 <= weekday <= 6:
                raise ValueError("Unexpected weekday")
            # Use nonlinear relative intensity to keep sparse histories legible.
            level = 0 if not n else min(4, 1 + int(3 * (n / highest) ** 0.45))
            x, y = START_X + i * STEP, TOP_Y + weekday * STEP
            label = html.escape(f'{d["date"]}: {n} contribution{"s" if n != 1 else ""}')
            cells.append(f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{t["grid"][level]}"><title>{label}</title></rect>')
            active |= n > 0
        if week["contributionDays"]:
            day = dt.date.fromisoformat(week["contributionDays"][0]["date"])
            month = day.strftime("%b")
            if month != last_month:
                if i > 1 and i < 51:
                    month_labels.append(f'<text x="{START_X+i*STEP}" y="78" class="month">{month}</text>')
                last_month = month
        if active:
            # The cat approaches each star with its nose, then the star disappears.
            x = START_X + i * STEP + 5
            fraction = max(.015, min(.94, (x - 52) / 863.5))
            before = max(.005, fraction - .012)
            stars.append(f'<g class="collect-star star-{i}">{star(x, 56, t["star"], .52)}</g>')
            star_styles.append(f'.star-{i} {{animation:collect-{i} {DURATION}s linear infinite;}}'
                               f'@keyframes collect-{i} {{0%,{before*100:.3f}% {{opacity:1;}}'
                               f'{fraction*100:.3f}%,100% {{opacity:0;}}}}')
    total = calendar["totalContributions"]
    description = "Waiting for first GitHub update" if preview else f"{total:,} contributions · one star per active week"
    text = t["text"]
    muted = t["muted"]
    colors = "".join(rect(780 + j*15, 192, 11, 11, color, 'rx="2"') for j, color in enumerate(t["grid"]))
    stationary = cat(t)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title desc">
<title id="title">Lara's Contribution Cat</title><desc id="desc">A pixel-art black cat walks above Lara's GitHub activity calendar. {description}.</desc>
<style>
text {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }}
.month {{ font-size: 9px; fill: {muted}; }}
.paws-a {{ animation: step-a .44s steps(1,end) infinite; }}
.paws-b {{ animation: step-b .44s steps(1,end) infinite; opacity:0; }}
.tail {{ transform-origin: 4px 13px; animation: tail .88s steps(2,end) infinite alternate; }}
@keyframes step-a {{ 0%,49% {{opacity:1;}} 50%,100% {{opacity:0;}} }}
@keyframes step-b {{ 0%,49% {{opacity:0;}} 50%,100% {{opacity:1;}} }}
@keyframes tail {{ from {{transform:rotate(-8deg);}} to {{transform:rotate(9deg);}} }}
.walker {{ animation: walk {DURATION}s linear infinite; }}
@keyframes walk {{ 0% {{ transform:translate(8px,35px);opacity:0; }} 2% {{opacity:1;}} 96% {{opacity:1;transform:translate(837px,35px);}} 100% {{opacity:0;transform:translate(846px,35px);}} }}
{chr(10).join(star_styles)}
@media (prefers-reduced-motion: reduce) {{ .walker,.paws-a,.paws-b,.tail,.collect-star {{ animation:none; }} .walker {{ transform:translate(8px,35px); }} }}
</style>
<rect width="{WIDTH}" height="{HEIGHT}" rx="14" fill="{t["bg"]}"/>
<rect x=".5" y=".5" width="{WIDTH-1}" height="{HEIGHT-1}" rx="13.5" fill="none" stroke="{t["edge"]}"/>
{star(25, 20, t["star"], .7)}
<text x="40" y="24" fill="{text}" font-size="15" font-weight="600">Contribution Cat</text>
<text x="875" y="24" text-anchor="end" fill="{muted}" font-size="10">{description}</text>
<path d="M16 69H884" stroke="{t["edge"]}" stroke-dasharray="3 5"/>
{''.join(stars)}
<g class="walker" transform="translate(8 35)">{stationary}</g>
{''.join(month_labels)}
<g fill="{muted}" font-size="9"><text x="14" y="109">Mon</text><text x="14" y="139">Wed</text><text x="14" y="169">Fri</text></g>
{''.join(cells)}
<text x="16" y="201" fill="{muted}" font-size="10">Little steps, big things.</text>
<text x="770" y="201" text-anchor="end" fill="{muted}" font-size="9">Less</text>
{colors}<text x="859" y="201" fill="{muted}" font-size="9">More</text>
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
