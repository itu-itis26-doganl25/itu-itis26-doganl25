#!/usr/bin/env python3
"""Render an original animated pixel-art garden from a public GitHub contribution calendar."""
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
WIDTH, HEIGHT = 900, 298
START_X, STEP, TOP_Y = 77, 14, 127
# Both GitHub themes share the original sunny farm scene.
THEMES = ("light", "dark")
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
  <path d="M4 20H28V21H4Z" fill="#b99b71" opacity=".7"/>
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

# Original scenery in a small pixel grid. The field is the real contribution calendar.
def scene(theme, season):
    pieces = ['''<g shape-rendering="crispEdges">
<rect width="900" height="298" fill="#a5c877"/>
<rect width="900" height="66" fill="#b9e1e3"/>
<path d="M0 51H32V43H58V36H98V29H142V37H173V45H210V58H246V49H274V38H316V27H354V36H384V45H426V56H458V46H493V35H535V28H574V37H614V50H656V42H701V33H741V41H780V50H840V38H876V29H900V66H0Z" fill="#9bc68f"/>
<path d="M0 61H38V56H88V49H130V54H182V62H223V55H276V47H319V51H354V59H411V51H469V46H526V53H581V58H640V49H701V55H746V63H798V53H852V46H900V76H0Z" fill="#77aa75"/>
<path d="M0 78H40V72H122V75H199V70H296V75H369V72H457V76H530V72H620V76H697V70H790V74H861V71H900V109H860V107H780V113H661V108H536V112H439V109H335V113H248V108H153V112H48V109H0Z" fill="#cfae79"/>
<path d="M0 82H40V77H120V80H200V75H297V80H370V77H457V81H530V77H620V81H697V75H791V79H860V76H900V103H860V102H780V107H661V103H536V106H439V104H335V108H248V103H153V106H48V104H0Z" fill="#ecd3a0"/>
<path d="M0 229H52V234H148V229H243V233H344V229H433V235H528V230H631V234H723V229H827V233H900V284H838V280H732V284H630V280H536V285H447V281H350V285H243V280H149V285H51V280H0Z" fill="#b9d489"/>
<!-- Warm tilled field with a pixel-stepped border -->
<path d="M67 119H74V114H826V119H833V233H826V238H74V233H67Z" fill="#896448"/>
<path d="M72 120H78V119H822V120H828V232H72Z" fill="#c6a078"/>
<path d="M74 122H826V230H74Z" fill="#b58c64"/>
<path d="M74 122H826V125H74Z" fill="#d5b087"/>
</g>''']
    def rect(x,y,w,h,c):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'
    def cloud(x,y,w):
        return (f'<g transform="translate({x},{y})" shape-rendering="crispEdges"><path d="M0 13H7V7H20V2H33V7H44V10H{w}V21H0Z" fill="#e9f4eb"/><path d="M7 17H{w-4}V21H7Z" fill="#d5e9e1"/></g>')
    pieces += [cloud(168,10,62), cloud(430,4,78), cloud(670,15,65)]
    # Fence, set behind the path and the cats.
    for x in range(111,752,40):
        pieces.append(rect(x,55,38,4,"#a77754"))
        pieces.append(rect(x,65,38,4,"#b78960"))
        pieces.append(rect(x,49,5,24,"#805b45"))
        pieces.append(rect(x+1,49,3,23,"#c79b71"))
        pieces.append(rect(x+1,47,3,3,"#e0b88a"))
    # Individual hand-drawn props, not copied from any game.
    pieces.append('''<g transform="translate(17 7)" shape-rendering="crispEdges">
<path d="M27 43H39V69H25V62H30V49Z" fill="#77533e"/>
<path d="M29 41H34V65H29Z" fill="#ac794c"/>
<path d="M8 17H15V9H27V4H46V9H57V17H66V33H61V41H48V46H22V42H10V36H3V24H8Z" fill="#4b805a"/>
<path d="M12 17H19V11H31V7H44V13H54V20H62V31H56V36H44V40H24V36H13V32H8V25H12Z" fill="#6ca268"/>
<path d="M19 16H30V12H42V17H35V21H22V25H14V20H19Z" fill="#91bc79"/>
<path d="M42 27H55V32H49V36H37V32H42Z" fill="#558b58"/>
</g>
<g transform="translate(761 5)" shape-rendering="crispEdges">
<path d="M3 32H15V23H28V12H40V1H50V12H62V23H74V32H85V39H3Z" fill="#874f48"/>
<path d="M5 31H19V21H31V11H40V5H49V11H59V21H70V31H83V35H5Z" fill="#c87962"/>
<path d="M14 36H74V70H14Z" fill="#b68c62"/>
<path d="M18 40H70V66H18Z" fill="#f0d3a3"/>
<path d="M18 50H70V52H18ZM18 60H70V62H18Z" fill="#d6ad80"/>
<path d="M38 44H53V70H38Z" fill="#865e4a"/><path d="M41 47H50V70H41Z" fill="#ad805b"/>
<rect x="47" y="57" width="2" height="2" fill="#f7dc9a"/>
<path d="M22 44H33V56H22Z" fill="#956c50"/>
<rect x="24" y="46" width="7" height="8" fill="#9bd1d3"/>
<path d="M59 44H68V56H59Z" fill="#956c50"/>
<rect x="61" y="46" width="5" height="8" fill="#9bd1d3"/>
</g>''')
    # Small original wildflowers and grass tufts in the margins, not over the grid.
    for x,y in [(15,119),(24,211),(41,252),(159,256),(211,283),(398,244),(463,277),(516,247),(658,281),(705,255),(853,242),(871,119),(880,207)]:
        pieces.append(f'<g transform="translate({x},{y})" shape-rendering="crispEdges"><path d="M0 5H2V1H4V5H6V3H8V8H0Z" fill="#6b9c5f"/><rect x="3" y="0" width="2" height="2" fill="#f6df86"/></g>')
    for x,y,color in [(22,244,"#f9e6aa"),(55,273,"#e6a6ae"),(184,242,"#f6e0a0"),(405,274,"#edaab3"),(462,250,"#f2dd98"),(558,283,"#f6e6ae"),(675,247,"#e8a8a8"),(865,258,"#f7e4a5"),(886,279,"#e1a1ad"),(872,151,"#f9e7ae")]:
        pieces.append(f'<g transform="translate({x},{y})" shape-rendering="crispEdges"><path d="M0 5H3V11H1V8H-2V6H0Z" fill="#629451"/><path d="M-2 0H0V-2H3V0H5V3H3V5H0V3H-2Z" fill="{color}"/><rect x="1" y="1" width="2" height="2" fill="#c68a50"/></g>')
    # Quiet path texture.
    for x,y in [(29,86),(135,98),(340,91),(420,101),(500,88),(684,95),(745,101),(880,87)]:
        pieces.extend([rect(x,y,5,2,"#d2b078"),rect(x+7,y+3,3,2,"#dfba83")])
    art = "".join(pieces)
    sky,mid,horizon,hill,near,grass,front,tree,leaves,leaflight,path,edge,ink,subtitle = season_palette(theme, season)
    # Draw the setting sun behind the stepped hills rather than in front of them.
    art = art.replace('<rect width="900" height="66" fill="#b9e1e3"/>',
                      sunset_sky(theme, season, 66)+pixel_sun(theme,625,22))
    palette = {
        "#a5c877":grass, "#b9d489":front, "#9bc68f":hill, "#77aa75":near,
        "#4b805a":tree, "#6ca268":leaves, "#91bc79":leaflight, "#558b58":tree,
        "#cfae79":edge, "#ecd3a0":path, "#d2b078":edge, "#dfba83":edge,
    }
    if season == "winter":
        palette.update({"#6b9c5f":"#91b0b1","#629451":"#819fa2","#f6df86":"#ffffff"})
    elif season == "autumn":
        palette.update({"#6b9c5f":"#aa8751","#629451":"#997243","#f6df86":"#ffd077"})
    if theme == "dark":
        palette.update({
            "#e9f4eb":"#887a94","#d5e9e1":"#71677d",
            "#896448":"#514046","#c6a078":"#8c7165","#b58c64":"#74594d","#d5b087":"#ac8d77",
            "#a77754":"#715b58","#b78960":"#8b7165","#805b45":"#504448","#c79b71":"#9b7e70",
            "#e0b88a":"#a88e79","#77533e":"#543d40","#ac794c":"#80624f",
            "#874f48":"#75465c","#c87962":"#aa6c77","#b68c62":"#927163",
            "#f0d3a3":"#c4a48b","#d6ad80":"#997c69","#9bd1d3":"#ffdf87",
        })
    else:
        palette.update({"#e9f4eb":"#fff0df", "#d5e9e1":"#edc6c3"})
    # Replace original swatches exactly once, avoiding chained replacements.
    import re
    art = re.sub(r"#[0-9a-fA-F]{6}", lambda m: palette.get(m[0], m[0]), art)
    return art + seasonal_particles(theme, season)


def tile(x, y, level, label, delay):
    # No square behind an active flower. Petals fill the full 14px tile.
    if not level:
        return (f'<g transform="translate({x},{y})"><title>{label}</title>'
                '<rect width="12" height="12" rx="1" fill="#dfbf94"/>'
                '<path d="M2 9H10V10H2Z" fill="#cba77e"/></g>')
    shades = ["", "#c78a16", "#c44e1d", "#b62e61", "#793cb8"]
    colors = ["", "#ffd437", "#ff8d35", "#ff5897", "#c383ff"]
    lights = ["", "#fff190", "#ffb36b", "#ff9cc7", "#e4baff"]
    # A larger, eight-petal blossom with crisp highlights and a golden center.
    return (f'<g transform="translate({x-1},{y-1})"><title>{label}</title>'
            f'<g class="flower-bloom" style="animation-delay:{delay:.2f}s" shape-rendering="crispEdges">'
            f'<path d="M5 0H9V2H11V1H12V2H13V3H14V6H12V8H14V11H13V12H12V13H11V12H9V14H5V12H3V13H2V12H1V11H0V8H2V6H0V3H1V2H2V1H3V2H5Z" fill="{shades[level]}"/>'
            f'<path d="M5 1H9V3H11V2H12V3H13V6H11V8H13V11H12V12H11V11H9V13H5V11H3V12H2V11H1V8H3V6H1V3H2V2H3V3H5Z" fill="{colors[level]}"/>'
            f'<path d="M5 1H8V3H5ZM1 3H3V5H1ZM10 3H12V5H10ZM3 9H5V11H3Z" fill="{lights[level]}"/>'
            '<path d="M5 5H9V9H5Z" fill="#aa7138"/><path d="M5 5H8V8H5Z" fill="#fff2a3"/><rect x="6" y="6" width="2" height="2" fill="#ffce46"/>'
            '</g></g>')

def sleeping_cat():
    return '''<g transform="scale(2.35)" shape-rendering="crispEdges">
<path d="M2 15H27V17H2Z" fill="#98b875"/>
<g class="sleep-breath">
<path d="M3 8H6V5H10V3H18V4H22V6H27V8H29V13H27V15H5V13H2V10H3Z" fill="#87543d"/>
<path d="M4 9H7V6H11V4H18V5H21V7H26V9H28V12H26V14H6V12H3V10H4Z" fill="#e8a264"/>
<path d="M8 7H11V5H16V6H19V9H17V7H12V9H8Z" fill="#be7546"/>
<path d="M21 5H23V2H25V5H27V3H28V8H29V12H27V14H21V13H19V10H20V7H21Z" fill="#87543d"/>
<path d="M22 6H24V4H25V6H27V5H28V11H27V13H21V12H20V10H21V7H22Z" fill="#f1b779"/>
<path d="M21 10H23V11H21ZM25 10H27V11H25Z" fill="#87543d"/>
<path d="M23 12H26V13H23Z" fill="#fff0d9"/><rect x="24" y="11" width="1" height="1" fill="#d48c93"/>
<path d="M6 12H13V10H17V11H15V13H12V14H6Z" fill="#f9ca8b"/>
</g>
<g class="sleep-tail"><path d="M4 9H2V11H3V13H9V12H15V10H18V11H19V13H16V15H5V14H2V12H1V10H2V8H4Z" fill="#87543d"/><path d="M3 9V12H9V13H15V12H18V11H16V13H13V14H5V13H3Z" fill="#e8a264"/></g>
</g>'''

def sitting_cat(palette="gray"):
    svg = '''<g transform="scale(2.35)" shape-rendering="crispEdges">
<path d="M4 22H25V23H4Z" fill="#d5b78a"/>
<path d="M7 12H20V14H23V20H20V22H7V21H5V17H6V14H7Z" fill="#505569"/>
<path d="M8 13H19V15H22V20H19V21H8V20H6V17H7V15H8Z" fill="#a1aaba"/>
<path d="M11 14H17V17H19V20H9V17H11Z" fill="#f0f1ed"/>
<g class="sitting-tail"><path d="M21 19H24V17H26V14H28V17H27V20H24V22H21Z" fill="#505569"/><path d="M22 20H24V18H26V16H27V18H26V20H24V21H22Z" fill="#788399"/></g>
<path d="M5 5H7V1H9V2H11V4H17V2H19V1H21V5H23V12H22V14H19V16H9V14H6V12H5Z" fill="#505569"/>
<path d="M6 6H8V3H9V5H11V6H17V5H19V3H20V6H22V12H21V13H18V15H10V13H7V12H6Z" fill="#a1aaba"/>
<path d="M8 3H9V5H10V6H8ZM19 3H20V6H18V5H19Z" fill="#d7a3ac"/>
<path d="M11 6H13V8H11ZM15 6H17V8H15Z" fill="#788399"/>
<path d="M9 11H12V10H16V11H19V13H17V14H11V13H9Z" fill="#f0f1ed"/>
<path d="M9 9H11V10H9ZM17 9H19V10H17Z" fill="#3e4855"/>
<rect x="13" y="11" width="2" height="1" fill="#d48c93"/>
<g class="groom-paw"><path d="M7 18H11V15H13V13H15V16H13V19H11V20H7Z" fill="#505569"/><path d="M8 18H11V16H13V14H14V16H12V19H8Z" fill="#a1aaba"/></g>
</g>'''
    if palette == "black":
        for source, target in {
            "#505569":"#292733", "#a1aaba":"#454151", "#788399":"#34313f",
            "#f0f1ed":"#777284", "#3e4855":"#f6d883", "#d7a3ac":"#cf929c",
            "#d5b78a":"#b99b71"
        }.items():
            svg = svg.replace(source, target)
    return svg

def butterfly():
    return '''<g class="butterfly" transform="translate(800 222)" shape-rendering="crispEdges">
<g class="butterfly-wings"><path d="M-5 -4H-2V-2H0V2H-4V0H-5Z" fill="#f8d88c"/><path d="M0 -2H2V-4H5V0H4V2H0Z" fill="#e8a4a9"/><rect x="-1" y="-2" width="2" height="5" fill="#84634d"/></g></g>'''


# Seasons follow the configured timezone and Northern Hemisphere calendar.
def current_season(now=None, timezone="UTC"):
    if now is None:
        from zoneinfo import ZoneInfo
        now = dt.datetime.now(ZoneInfo(timezone))
    month = now.month
    return ("winter" if month in (12, 1, 2) else
            "spring" if month in (3, 4, 5) else
            "summer" if month in (6, 7, 8) else "autumn")

# sky top / middle / horizon, distant hill, near hill, meadow, foreground,
# tree shadow / mid / light, path, path edge, title / subtitle
SEASONS = {
    "spring": {
        "light": ("#efafbb","#f8c2b0","#ffdda9","#b2cbab","#83b28a","#a5cf89","#bce0a3","#916782","#da8eaa","#f7b5c7","#edc99d","#cba477","#563f54","#684e5a"),
        "dark": ("#2e2b51","#594267","#b16e80","#47566a","#365f5a","#466e61","#5a8271","#674b73","#bc749b","#e5a4bd","#a88b83","#78696c","#ffeadb","#f0c7c5"),
    },
    "summer": {
        "light": ("#f4ac9d","#ffc19b","#ffe59c","#9ac48f","#6ba975","#8cbf65","#b0d381","#47754b","#66a460","#a2cf70","#f0c88c","#cea16c","#523d42","#735747"),
        "dark": ("#30294d","#624565","#bd736e","#47596a","#345b51","#477252","#5f815a","#315347","#559561","#8db87b","#a78970","#806a5c","#ffedd6","#e5c7a9"),
    },
    "autumn": {
        "light": ("#e8a0a3","#f6b28d","#ffd891","#cfad79","#b38a65","#c5a05c","#e2ba76","#955944","#d48146","#efb95c","#f2ce9d","#c79b6e","#603d3a","#795644"),
        "dark": ("#382a4a","#694460","#c27770","#69606b","#6a624e","#806e48","#a08658","#6b4b51","#b76b4a","#dc9d5a","#af8c73","#80665b","#ffe8cf","#ebbfaa"),
    },
    "winter": {
        "light": ("#d6b7d6","#f2c4c7","#ffdfb3","#b4c5d3","#9dacc8","#d0dfe3","#e8edf0","#76869e","#a9bdcc","#eff6f3","#edcdb6","#ba9da2","#51465f","#6b526a"),
        "dark": ("#322f54","#625170","#c08487","#5d6687","#697c95","#8aa2b3","#a9bbce","#445b78","#7895ad","#d9e8f1","#a896a6","#786c83","#fff0df","#e9cadc"),
    },
}

def season_palette(theme, season):
    return SEASONS[season][theme]

def sunset_sky(theme, season, height=66):
    a,b,c,*_ = season_palette(theme, season)
    return (f'<rect width="900" height="{height}" fill="{a}"/>'
            f'<rect y="{height//3}" width="900" height="{height-height//3}" fill="{b}"/>'
            f'<rect y="{2*height//3}" width="900" height="{height-2*height//3}" fill="{c}"/>')

def pixel_sun(theme, x=625, y=19):
    if theme == "dark":
        return (f'<g transform="translate({x} {y})" shape-rendering="crispEdges">'
                '<path d="M-7 -11H7V-7H11V7H7V11H-7V7H-11V-7H-7Z" fill="#f9d5b0"/>'
                '<path d="M1 -11H7V-7H11V7H7V11H-4V7H4V-7H1Z" fill="#d7a7a4"/></g>')
    return (f'<g transform="translate({x} {y})" shape-rendering="crispEdges">'
            '<path d="M-10 -15H10V-10H15V10H10V15H-10V10H-15V-10H-10Z" fill="#ffdf92"/>'
            '<path d="M-15 4H15V8H12V11H8V15H-8V11H-12V8H-15Z" fill="#ffc178"/></g>')

def seasonal_particles(theme, season, banner=False):
    # Keep effects in the sky and outer lawn, never over contribution days.
    positions = ([(28,24),(105,9),(173,19),(244,14),(286,22),(376,6),(475,16),(550,12),(706,18),(868,11)]
                 if banner else [(106,9),(145,22),(253,10),(292,16),(386,5),(476,20),(542,12),(588,5),(726,7),(866,16),(20,130),(48,221),(182,265),(466,276),(685,253),(858,261)])
    parts = []
    for i,(x,y) in enumerate(positions):
        if season == "winter":
            shape = '<path d="M-1 -3H1V-1H3V1H1V3H-1V1H-3V-1H-1Z" fill="#fff5ed"/>'
        elif season == "spring":
            shape = '<path d="M-3 -2H0V-1H3V1H0V3H-2V1H-3Z" fill="#ffc2d8"/><rect x="-1" y="0" width="2" height="1" fill="#e889ac"/>'
        elif season == "autumn":
            shape = '<path d="M-2 -3H1V-2H3V1H1V3H-2V1H-3V-1H-2Z" fill="#ffb15d"/><rect x="0" y="1" width="1" height="2" fill="#c86a43"/>'
        elif theme == "dark":
            shape = '<path d="M-1 -3H1V-1H3V1H1V3H-1V1H-3V-1H-1Z" fill="#ffe0a2"/>'
        else:
            shape = '<rect x="-1" y="-1" width="2" height="2" fill="#ffefaf"/>'
        parts.append(f'<g transform="translate({x} {y})"><g class="season-fx" style="animation-delay:{i*.39:.2f}s">{shape}</g></g>')
    if theme == "dark" and season != "summer":
        for i,(x,y) in enumerate([(55,6),(215,5),(332,13),(471,4),(581,10),(749,11),(835,3)]):
            parts.append(f'<g transform="translate({x} {y})"><g class="night-spark" style="animation-delay:{i*.63:.2f}s"><path d="M-1 -3H1V-1H3V1H1V3H-1V1H-3V-1H-1Z" fill="#ffe6af"/></g></g>')
    return "".join(parts)

def render_banner(theme, season=None, display_name="Developer", tagline=""):
    season = season or current_season()
    name = (display_name.strip() or "Developer")[:50]
    tagline = tagline.strip()[:110]
    greeting = f"Hi, I'm {name}!"
    heading_size = min(34, int(820 / max(1, len(greeting) * .64)))
    tagline_size = min(13, int(820 / max(1, len(tagline) * .64)))
    greeting, tagline = html.escape(greeting), html.escape(tagline)
    tagline_svg = (f'<text x="450" y="84" font-size="{tagline_size}" font-weight="500" fill="{{subtitle}}">{tagline}</text>' if tagline else "")
    sky,mid,horizon,hill,near,grass,front,tree,leaves,leaflight,path,edge,ink,subtitle = season_palette(theme, season)
    cloud = "#f9e1df" if theme == "light" else "#8b7897"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 150" width="900" height="150" role="img" aria-labelledby="title">
<title id="title">{greeting}</title>
<style>
.night-spark {{animation:glimmer 3s steps(3,end) infinite alternate;}}
@keyframes glimmer {{0%,100% {{opacity:.9}} 50% {{opacity:.2}}}}
.season-fx {{animation:drift-particle 5s ease-in-out infinite alternate;}}
@keyframes drift-particle {{0% {{transform:translate(-3px,-4px);opacity:.65}} 100% {{transform:translate(5px,5px);opacity:1}}}}
.cloud {{animation:drift 14s ease-in-out infinite alternate;}}
@keyframes drift {{from {{transform:translateX(-8px)}} to {{transform:translateX(12px)}}}}
@media(prefers-reduced-motion:reduce) {{g {{animation:none!important;}}}}
</style>
<g shape-rendering="crispEdges">
{sunset_sky(theme,season,118)}
<g class="cloud" fill="{cloud}"><path d="M37 47H46V41H59V32H75V39H94V44H109V54H37Z"/><path d="M657 35H668V27H684V22H702V28H716V35H733V43H657Z"/></g>
<path d="M0 90H26V80H56V70H87V63H129V72H151V81H180V90H224V80H261V74H300V84H339V95H379V83H423V73H472V79H521V93H563V79H613V66H653V75H687V85H734V78H779V70H820V81H857V75H900V150H0Z" fill="{hill}"/>
<path d="M0 109H47V100H88V94H126V100H173V110H217V105H262V97H310V103H367V112H424V103H479V96H529V105H585V111H634V101H688V96H737V106H799V112H852V99H900V150H0Z" fill="{near}"/>
<path d="M0 132H69V127H130V133H200V128H272V134H346V129H424V134H500V128H580V134H650V128H728V133H805V126H900V150H0Z" fill="{front}"/>
{seasonal_particles(theme,season,True)}
</g>
<g font-family="ui-monospace,SFMono-Regular,Consolas,monospace" text-anchor="middle">
<text x="450" y="{60 if tagline else 72}" font-size="{heading_size}" font-weight="700" fill="{ink}">{greeting}</text>
{tagline_svg.replace("{subtitle}", subtitle)}
</g>
</svg>'''



def render(calendar, theme, preview=False, season=None):
    season = season or current_season()
    if theme not in THEMES:
        raise ValueError("Unknown theme")
    weeks = calendar["weeks"][-53:]
    counts = [max(0, int(d["contributionCount"])) for w in weeks for d in w["contributionDays"]]
    highest = max([1] + counts)
    cells = []
    for i, week in enumerate(weeks):
        for d in week["contributionDays"]:
            n = max(0, int(d["contributionCount"]))
            weekday = int(d["weekday"])
            if not 0 <= weekday <= 6:
                raise ValueError("Unexpected weekday")
            level = 0 if not n else min(4, 1 + int(3 * (n / highest) ** .45))
            label = html.escape(f'{d["date"]}: {n} contribution{"s" if n != 1 else ""}')
            cells.append(tile(START_X+i*STEP, TOP_Y+weekday*STEP, level, label, .035*i+.08*weekday))
    field = "".join(cells)
    if theme == "dark":
        field = field.replace('fill="#dfbf94"', 'fill="#8a745d"').replace('fill="#cba77e"', 'fill="#6d5849"')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title desc">
<title id="title">Contribution Garden</title><desc id="desc">An original pixel-art farm with four cats and flowers blooming on days with GitHub contributions. Inactive days remain bare soil.</desc>
<style>
.paws-a {{ animation: step-a .54s steps(1,end) infinite; }}
.paws-b {{ animation: step-b .54s steps(1,end) infinite; opacity:0; }}
.tail {{ transform-origin: 5px 13px; animation: tail 1s steps(2,end) infinite alternate; }}
.closed-eyes {{ opacity:0; animation: blink-closed 4s steps(1,end) infinite; }}
.open-eyes {{ animation: blink-open 4s steps(1,end) infinite; }}
@keyframes blink-open {{0%,92% {{opacity:1}} 93%,96% {{opacity:0}} 97%,100% {{opacity:1}}}}
@keyframes blink-closed {{0%,92% {{opacity:0}} 93%,96% {{opacity:1}} 97%,100% {{opacity:0}}}}
@keyframes step-a {{0%,49% {{opacity:1;}} 50%,100% {{opacity:0;}}}}
@keyframes step-b {{0%,49% {{opacity:0;}} 50%,100% {{opacity:1;}}}}
@keyframes tail {{from {{transform:rotate(-7deg);}} to {{transform:rotate(7deg);}}}}
 .season-fx {{animation:drift-particle 5s ease-in-out infinite alternate;}}
@keyframes drift-particle {{0% {{transform:translate(-3px,-4px);opacity:.65}} 100% {{transform:translate(5px,5px);opacity:1}}}}
.night-spark {{animation:glimmer 3.6s steps(3,end) infinite alternate;}}
@keyframes glimmer {{0%,100% {{opacity:.94}} 50% {{opacity:.2}}}}
.flower-bloom {{transform-box:fill-box;transform-origin:center bottom;animation:bloom .72s steps(4,end) both;}}
@keyframes bloom {{0% {{transform:scale(.2);opacity:0;}} 100% {{transform:scale(1);opacity:1;}}}}
.wander {{animation:wander 39s linear infinite;}}
@keyframes wander {{
  0%,100% {{transform:translate(5px,145px);}} 12% {{transform:translate(5px,61px);}} 29%,36% {{transform:translate(213px,61px);}} 49% {{transform:translate(5px,61px);}} 63% {{transform:translate(5px,145px);}} 75% {{transform:translate(5px,235px);}} 85%,89% {{transform:translate(108px,239px);}} 95% {{transform:translate(5px,235px);}}
}}
.wander-dir {{transform-origin:35px center;animation:wander-direction 39s steps(1,end) infinite;}}
@keyframes wander-direction {{0%,35% {{transform:scaleX(1)}} 36%,62% {{transform:scaleX(-1)}} 63%,88% {{transform:scaleX(1)}} 89%,99% {{transform:scaleX(-1)}} 100% {{transform:scaleX(1)}}}}
 .wander .paws-a,.wander .paws-b {{animation-duration:.6s;}}
.wander-walk {{animation:wander-walk 39s steps(1,end) infinite;}}
.wander-rest {{opacity:0;animation:wander-rest 39s steps(1,end) infinite;}}
@keyframes wander-walk {{0%,28%,36%,84%,90%,100% {{opacity:1}} 29%,35%,85%,89% {{opacity:0}}}}
@keyframes wander-rest {{0%,28%,36%,84%,90%,100% {{opacity:0}} 29%,35%,85%,89% {{opacity:1}}}}
.chase-walk {{animation:chase-walk 23s steps(1,end) infinite;}}
.chase-rest {{opacity:0;animation:chase-rest 23s steps(1,end) infinite;}}
@keyframes chase-walk {{0%,87%,95%,100% {{opacity:1}} 88%,94% {{opacity:0}}}}
@keyframes chase-rest {{0%,87%,95%,100% {{opacity:0}} 88%,94% {{opacity:1}}}}
.chase-rest .paws-a,.chase-rest .paws-b {{animation:none;}}
.chaser {{animation:chase 23s linear infinite;}}
@keyframes chase {{
  0%,100% {{transform:translate(722px,241px);}} 18% {{transform:translate(821px,237px);}} 32% {{transform:translate(821px,181px);}} 39% {{transform:translate(821px,161px);}} 44% {{transform:translate(821px,177px);}} 58% {{transform:translate(821px,102px);}} 64% {{transform:translate(821px,116px);}} 76% {{transform:translate(821px,237px);}} 88%,94% {{transform:translate(722px,241px);}}
}}
.chase-dir {{transform-origin:35px center;animation:chase-direction 23s steps(1,end) infinite;}}
@keyframes chase-direction {{0%,75% {{transform:scaleX(1)}} 76%,99% {{transform:scaleX(-1)}} 100% {{transform:scaleX(1)}}}}
.butterfly {{animation:flutter 23s linear infinite;}}
@keyframes flutter {{
  0%,100% {{transform:translate(793px,240px);}} 18% {{transform:translate(886px,230px);}} 32% {{transform:translate(880px,166px);}} 39% {{transform:translate(869px,132px);}} 44% {{transform:translate(883px,146px);}} 58% {{transform:translate(884px,83px);}} 64% {{transform:translate(865px,91px);}} 76% {{transform:translate(812px,231px);}} 88%,94% {{transform:translate(696px,240px);}}
}}
.butterfly-wings {{animation:wings .24s steps(2,end) infinite alternate;}}
@keyframes wings {{from {{transform:scaleX(.35);}} to {{transform:scaleX(1);}}}}
.sleep-breath {{transform-box:fill-box;transform-origin:center bottom;animation:breathe 3.4s ease-in-out infinite;}}
@keyframes breathe {{0%,100% {{transform:scaleY(1)}} 50% {{transform:scaleY(1.07)}}}}
.sleep-tail {{transform-origin:3px 11px;animation:sleep-tail 6s steps(2,end) infinite;}}
@keyframes sleep-tail {{0%,82%,100% {{transform:rotate(0)}} 86%,92% {{transform:rotate(-9deg)}}}}
.groom-paw {{transform-origin:9px 19px;animation:groom 3.6s steps(3,end) infinite;}}
@keyframes groom {{0%,30%,100% {{transform:rotate(0)}} 40%,48%,64%,72% {{transform:rotate(-20deg)}} 55%,79% {{transform:rotate(-5deg)}}}}
.sitting-tail {{transform-origin:22px 20px;animation:tail 2s steps(2,end) infinite alternate;}}
@media(prefers-reduced-motion:reduce) {{g {{animation:none!important;}} .flower-bloom {{opacity:1;transform:none;}}}}
</style>
{scene(theme, season)}
{field}
<g class="wander" transform="translate(5 145)"><g class="wander-dir"><g class="wander-walk">{cat(CATS[0],0)}</g><g class="wander-rest">{sitting_cat("black")}</g></g></g>
<g transform="translate(288 252)">{sleeping_cat()}</g>
<g transform="translate(576 60)">{sitting_cat()}</g>
<g class="chaser" transform="translate(722 241)"><g class="chase-dir"><g class="chase-walk">{cat(CATS[2],2)}</g><g class="chase-rest">{cat(CATS[2],2)}</g></g></g>
{butterfly()}
</svg>'''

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
    parser = argparse.ArgumentParser(description="Build an animated Contribution Garden.")
    parser.add_argument("--login", default=os.environ.get("GARDEN_USERNAME") or os.environ.get("GITHUB_REPOSITORY_OWNER"))
    parser.add_argument("--display-name", default=os.environ.get("GARDEN_DISPLAY_NAME",""))
    parser.add_argument("--tagline", default=os.environ.get("GARDEN_TAGLINE",""))
    parser.add_argument("--timezone", default=os.environ.get("GARDEN_TIMEZONE") or "UTC")
    from indie_garden import SCENE_CHOICES, scene_for_theme, render_garden, render_banner as render_indie_banner
    parser.add_argument("--scene", choices=SCENE_CHOICES, default=os.environ.get("GARDEN_SCENE") or "classic",
                        help="Choose a classic seasonal or fixed indie landscape.")
    parser.add_argument("--season", choices=["auto", *SEASONS], default=os.environ.get("GARDEN_SEASON") or "auto")
    parser.add_argument("--preview", action="store_true", help="Generate a blank garden offline, without accessing GitHub.")
    parser.add_argument("--output", type=Path, default=ROOT / "assets")
    args = parser.parse_args()
    if args.scene not in SCENE_CHOICES:
        parser.error("Invalid GARDEN_SCENE; use classic, cottage, willow, or paired.")
    if args.season not in ["auto", *SEASONS]:
        parser.error("Invalid GARDEN_SEASON; use auto, spring, summer, autumn, or winter.")
    if not args.preview and not args.login:
        parser.error("Specify --login, GARDEN_USERNAME, or GITHUB_REPOSITORY_OWNER.")
    if args.login and not __import__("re").fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", args.login):
        parser.error("Invalid GitHub username.")
    try:
        season = current_season(timezone=args.timezone) if args.season == "auto" else args.season
    except Exception as exc:
        parser.error(f"Cannot select season: {exc}. Use an IANA timezone, such as UTC or Europe/Istanbul.")
    name = args.display_name or args.login or "Developer"
    calendar = preview_calendar() if args.preview else fetch(args.login)
    args.output.mkdir(parents=True, exist_ok=True)
    seed = "preview"
    if args.scene != "classic":
        from zoneinfo import ZoneInfo
        try:
            seed = f"{args.login or 'preview'}:{dt.datetime.now(ZoneInfo(args.timezone)).date()}"
        except Exception as exc:
            parser.error(f"Cannot select timezone: {exc}. Use an IANA timezone, such as UTC or Europe/Istanbul.")
    for theme in THEMES:
        scene = scene_for_theme(args.scene, theme)
        if scene == "classic":
            garden_svg = render(calendar, theme, args.preview, season)
            banner_svg = render_banner(theme, season, name, args.tagline)
        else:
            garden_svg = render_garden(calendar, scene, seed)
            banner_svg = render_indie_banner(scene, name, args.tagline)
        (args.output / f"garden-{theme}.svg").write_text(garden_svg, encoding="utf-8")
        (args.output / f"banner-{theme}.svg").write_text(banner_svg, encoding="utf-8")
    print(f"Rendered {args.scene} light and dark garden and banners.")

if __name__ == "__main__":
    main()
