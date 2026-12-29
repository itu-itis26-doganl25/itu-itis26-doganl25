"""Two original, season-independent pixel landscapes with a real 53-week calendar.

The base artwork is embedded in each SVG so it works as a single image in
a profile README. The calendar and independently animated cats are SVG layers.
"""
from base64 import b64encode
from functools import lru_cache
import html
from pathlib import Path
import random
import re

from generate_garden import CATS, cat, sleeping_cat, sitting_cat

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT, STEP = 960, 410, 14
SCENES = ("cottage", "willow")
SCENE_CHOICES = ("classic", *SCENES, "paired")
# Grid origins and cat foot-anchor zones, measured on the matching backgrounds.
# The four disjoint zones keep flowers unobstructed and preserve scene perspective.
LAYOUTS = {
    "cottage": {
        "grid": (112, 223),
        "zones": ((190, 405, 198, 204), (520, 760, 198, 204),
                  (150, 405, 370, 383), (565, 810, 371, 385)),
        "banner_ink": "#39263e", "banner_shadow": "#f4c3bc",
        "banner_crop": 96, "name": "Sunset Cottage",
    },
    "willow": {
        "grid": (109, 199),
        "zones": ((146, 390, 169, 178), (502, 697, 170, 178),
                  (150, 405, 365, 380), (565, 810, 367, 384)),
        "banner_ink": "#333958", "banner_shadow": "#f9e5ed",
        "banner_crop": 94, "name": "Willow Meadow",
    },
}
POSES = ("walk", "sit", "sleep", "groom", "play")
SCALE = 2.05
FLOWERS = (
    ("#a94170", "#ff78b2", "#ffd0de"),
    ("#bf742c", "#ffc34c", "#fff1a3"),
    ("#b75251", "#ff827a", "#ffd0a9"),
    ("#784cb1", "#c68aff", "#efd1ff"),
)


def scene_for_theme(selection, theme):
    """Paired mode uses the meadow by day and the cottage for dark appearance."""
    if selection not in SCENE_CHOICES or theme not in ("light", "dark"):
        raise ValueError("Unknown scene or appearance")
    return ("willow" if theme == "light" else "cottage") if selection == "paired" else selection


@lru_cache(maxsize=4)
def artwork(scene, kind):
    if scene not in SCENES or kind not in ("garden", "banner"):
        raise ValueError("Unknown artwork")
    data = (ROOT / "assets" / "scenes" / f"{scene}-{kind}.png").read_bytes()
    return "data:image/png;base64," + b64encode(data).decode("ascii")


def cell(x, y, level, label, delay):
    title = f"<title>{html.escape(label)}</title>"
    start = f'<g class="day-cell" transform="translate({x} {y})">{title}'
    if not level:
        return (start + '<path d="M1 1H13V13H1Z" fill="#4c302c" stroke="#80564a" stroke-width=".7"/>'
                '<path d="M2 10H12V12H2Z" fill="#432b2b" opacity=".45"/></g>')
    edge, petal, light = FLOWERS[level - 1]
    # The entire tile is the flower, not a tiny flower inside a colored square.
    return (start + f'<g class="flower-bloom" style="animation-delay:{delay:.2f}s">'
        '<path d="M6 8H8V14H6ZM3 10H6V12H3ZM8 11H11V13H8Z" fill="#8dab4d"/>'
        '<path d="M4 0H10V2H12V4H14V8H12V10H10V12H4V10H2V8H0V4H2V2H4Z" '
        f'fill="{edge}"/>'
        '<path d="M5 1H9V3H11V5H13V7H11V9H9V11H5V9H3V7H1V5H3V3H5Z" '
        f'fill="{petal}"/>'
        f'<path d="M5 1H8V3H5ZM2 5H4V7H2ZM9 3H11V5H9ZM4 8H6V9H4Z" fill="{light}"/>'
        '<path d="M5 4H9V8H5Z" fill="#ad762e"/><path d="M5 4H8V7H5Z" fill="#ffe29a"/>'
        '<path d="M6 5H8V7H6Z" fill="#e9ae3d"/></g></g>')


def field(calendar, scene):
    x, y = LAYOUTS[scene]["grid"]
    weeks = calendar["weeks"][-53:]
    highest = max([1] + [max(0, int(d["contributionCount"]))
                         for week in weeks for d in week["contributionDays"]])
    by_position = {}
    for col, week in enumerate(weeks):
        for day in week["contributionDays"]:
            row = int(day["weekday"])
            if not 0 <= row <= 6:
                raise ValueError("Unexpected weekday")
            by_position[col, row] = day
    result = []
    for col in range(53):
        for row in range(7):
            day = by_position.get((col, row))
            if day is None:
                # Empty padding is not a real calendar day.
                result.append(f'<rect class="unused-cell" x="{x+col*STEP+1}" y="{y+row*STEP+1}" width="12" height="12" fill="#573831" opacity=".5"/>')
                continue
            n = max(0, int(day["contributionCount"]))
            level = 0 if n == 0 else min(4, 1 + int(3 * (n / highest) ** .45))
            label = f'{day["date"]}: {n} contribution{"s" if n != 1 else ""}'
            result.append(cell(x+col*STEP, y+row*STEP, level, label, .026*col+.055*row))
    return '<g id="contribution-field" shape-rendering="crispEdges">' + "".join(result) + '</g>'


def cat_schedule(scene, index, seed):
    """Daily-seeded closed loop with independent routes, directions and poses.

    Positions are foot anchors. Four safe zones (two above and two below the
    bed) allow movement without drawing cats over the data.
    """
    rng = random.Random(f"{seed}:{scene}:cat:{index}")
    lo, hi, top, bottom = LAYOUTS[scene]["zones"][index]

    def point():
        return rng.randint(lo, hi), rng.randint(top, bottom)

    home = point()
    pos, face = home, 1 if index % 2 == 0 else -1
    segments = []

    def pause(pose, seconds=None):
        duration = seconds if seconds is not None else rng.uniform(3.5, 8.5)
        segments.append((duration, pos, pos, face, pose))

    def move(destination):
        nonlocal pos, face
        if destination == pos:
            return
        dx, dy = destination[0]-pos[0], destination[1]-pos[1]
        if dx:
            face = 1 if dx > 0 else -1
        duration = max(.6, (dx*dx + dy*dy)**.5 / rng.uniform(19, 28))
        segments.append((duration, pos, destination, face, "walk"))
        pos = destination

    first = ("sleep", "play", "sit", "walk")[index]
    if first == "walk":
        move(point())
    else:
        pause(first)
    choices = ["sit", "sleep", "groom", "play"]
    if first in choices:
        choices.remove(first)
    rng.shuffle(choices)
    for pose in choices:
        move(point())
        pause(pose, rng.uniform(4, 10) if pose == "sleep" else None)
    move(home)
    # End at home, with the first pose/facing used at the loop boundary.
    return segments


def recolor(svg, replacements):
    return re.sub(r"#[0-9a-fA-F]{6}", lambda m: replacements.get(m[0], m[0]), svg)


def cat_poses(palette, index):
    palette = dict(palette)
    # Deeper outlines and brighter ginger / calico markings match the landscape.
    palette["outline"] = ("#26242d", "#633925", "#49362f", "#424253")[index]
    if index == 1:
        palette.update(fur="#efa054", shade="#c17737", highlight="#ffc77e")
    walk = cat(palette, index)
    sit = recolor(sitting_cat(), {
        "#505569": palette["outline"], "#a1aaba": palette["fur"],
        "#788399": palette["shade"], "#f0f1ed": palette["muzzle"],
        "#3e4855": palette["eyes"], "#d7a3ac": palette["ear"],
    })
    sleep = recolor(sleeping_cat(), {
        "#87543d": palette["outline"], "#e8a264": palette["fur"],
        "#be7546": palette["shade"], "#f1b779": palette["highlight"],
        "#fff0d9": palette["muzzle"], "#f9ca8b": palette["highlight"],
    })
    if palette["name"] == "calico":
        # Distinct color patches remain visible when this cat sits or sleeps.
        sit = sit.replace('<path d="M9 11H12V10H16V11H19V13H17V14H11V13H9Z"',
          '<path d="M7 6H11V8H10V11H6V7H7ZM18 4H21V10H19V8H18Z" fill="#df9c60"/>'
          '<path d="M17 14H21V17H22V20H18V18H17Z" fill="#554b56"/><path d="M9 11H12V10H16V11H19V13H17V14H11V13H9Z"')
        sleep = sleep.replace('<path d="M21 10H23V11H21ZM25 10H27V11H25Z"',
          '<path d="M8 6H13V5H17V8H15V10H10V9H8Z" fill="#df9c60"/>'
          '<path d="M22 6H24V4H25V7H24V9H22Z" fill="#554b56"/>'
          '<path d="M21 10H23V11H21ZM25 10H27V11H25Z"')

    def align(sprite, height):
        sprite = sprite.replace("scale(2.35)", f"scale({SCALE})")
        sprite = recolor(sprite, {"#b99b71": "#556744", "#98b875":"#556744", "#d5b78a":"#556744"})
        return f'<g transform="translate({-15*SCALE:.2f} {-height*SCALE:.2f})">{sprite}</g>'

    return {"walk":align(walk,21), "sit":align(sit,23),
            "sleep":align(sleep,17), "groom":align(sit,23),
            "play":f'<g class="hop">{align(walk,21)}</g>'}


def keyframes(name, frames):
    return "@keyframes " + name + " {" + "".join(f"{p:.6f}%{{{v}}}" for p,v in frames) + "}"


def animated_cats(scene, seed):
    css, body = [], []
    for index, palette in enumerate(CATS):
        segments = cat_schedule(scene, index, seed)
        total = sum(s[0] for s in segments)
        first = segments[0]
        home, face, pose = first[1], first[3], first[4]
        cat_id = f"indie-cat-{index}"
        elapsed = 0.
        motion = [(0., home)]
        states = []
        for seconds, start, end, facing, action in segments:
            states.append((100*elapsed/total, facing, action))
            elapsed += seconds
            motion.append((100*elapsed/total, end))
        states.append((100., face, pose))
        css += [
            f'.{cat_id}{{animation:{cat_id}-route {total:.4f}s linear infinite}}',
            keyframes(cat_id+"-route", [(p, f"transform:translate({x}px,{y}px)") for p,(x,y) in motion]),
            f'.{cat_id} .facing{{transform-origin:0 0;animation:{cat_id}-face {total:.4f}s steps(1,end) infinite}}',
            keyframes(cat_id+"-face", [(p, f"transform:scaleX({f})") for p,f,a in states]),
        ]
        sprites = []
        for action, sprite in cat_poses(palette, index).items():
            name = f"{cat_id}-{action}"
            css.append(f'.{cat_id} .pose-{action}{{animation:{name} {total:.4f}s steps(1,end) infinite}}')
            css.append(keyframes(name, [(p, f"opacity:{int(a==action)}") for p,f,a in states]))
            sprites.append(f'<g class="pose-{action}" opacity="{int(pose==action)}">{sprite}</g>')
        x,y = home
        # Colors distinguish the four sprites; each acts independently.
        body.append(f'<g class="{cat_id}" transform="translate({x} {y})"><g class="facing" transform="scale({face} 1)">'
                    + "".join(sprites) + "</g>")
        if index == 1:
            # The butterfly appears only during the ginger cat's play breaks.
            body.append(f'<g class="pose-play" opacity="{int(pose=="play")}"><g transform="translate(30 -39)">'
                '<g class="flutter"><path d="M-7 -5H-3V-7H-1V-3H1V-7H3V-5H7V1H3V4H-3V1H-7Z" fill="#b97239"/>'
                '<path d="M-6 -4H-2V-2H-1V2H-4V0H-6ZM1-2H2V-4H6V0H4V2H1Z" fill="#ffe38c"/>'
                '<path d="M-1 -3H1V4H-1Z" fill="#564034"/></g></g></g>')
        body.append("</g>")
    return "\n".join(css), "".join(body)


MOTION_CSS = """
.flower-bloom{transform-box:fill-box;transform-origin:center;animation:bloom .8s steps(4,end) both}
@keyframes bloom{from{transform:scale(.25);opacity:0}to{transform:scale(1);opacity:1}}
.paws-b,.closed-eyes{opacity:0}
.pose-walk .paws-a,.pose-play .paws-a{animation:step-a .58s steps(1,end) infinite}
.pose-walk .paws-b,.pose-play .paws-b{animation:step-b .58s steps(1,end) infinite}
@keyframes step-a{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes step-b{0%,49%{opacity:0}50%,100%{opacity:1}}
.open-eyes{animation:blink-open 5.2s steps(1,end) infinite}
.closed-eyes{animation:blink-closed 5.2s steps(1,end) infinite}
@keyframes blink-open{0%,91%,97%,100%{opacity:1}92%,96%{opacity:0}}
@keyframes blink-closed{0%,91%,97%,100%{opacity:0}92%,96%{opacity:1}}
.tail,.sitting-tail{transform-box:fill-box;transform-origin:bottom right;animation:tail 1.6s steps(3,end) infinite alternate}
.sleep-tail{transform-box:fill-box;transform-origin:right bottom;animation:tail 4s steps(3,end) infinite alternate}
@keyframes tail{from{transform:rotate(-6deg)}to{transform:rotate(8deg)}}
.sleep-breath{transform-box:fill-box;transform-origin:center bottom;animation:breathe 3.5s ease-in-out infinite}
@keyframes breathe{0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.06)}}
.pose-groom .groom-paw{transform-box:fill-box;transform-origin:bottom left;animation:groom 2.8s steps(3,end) infinite}
@keyframes groom{0%,45%,100%{transform:rotate(0)}55%,70%,85%{transform:rotate(-25deg)}}
.hop{animation:hop 1.9s steps(5,end) infinite}
@keyframes hop{0%,32%,70%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}
.flutter{transform-origin:center;animation:flutter .27s steps(2,end) infinite alternate}
@keyframes flutter{from{transform:scaleX(.4) translateY(-2px)}to{transform:scaleX(1) translateY(2px)}}
@media(prefers-reduced-motion:reduce){g{animation:none!important}.flower-bloom{opacity:1;transform:none}}
"""


def render_garden(calendar, scene, seed="preview"):
    css, cats = animated_cats(scene, seed)
    data = artwork(scene, "garden")
    name = LAYOUTS[scene]["name"]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title desc">
<title id="title">{name} — Contribution Garden</title><desc id="desc">GitHub contributions bloom into flowers in a pixel garden; four cats independently wander, sit, groom, sleep and play.</desc>
<style>{MOTION_CSS}{css}</style>
<image width="{WIDTH}" height="{HEIGHT}" xlink:href="{data}" image-rendering="pixelated"/>
{field(calendar,scene)}
{cats}
<text x="946" y="402" text-anchor="end" font-family="monospace" font-size="11" font-weight="bold" fill="#fce3b7" stroke="#263e35" stroke-width="2.3" paint-order="stroke fill">by LD</text>
</svg>'''


def render_banner(scene, display_name="Developer", tagline=""):
    data = artwork(scene, "banner")
    layout = LAYOUTS[scene]
    name = html.escape(display_name)
    subtitle = html.escape(tagline)
    ink, shadow = layout["banner_ink"], layout["banner_shadow"]
    # Keep the same sky/landscape, but leave the single sun in the garden.
    # Both banners use the same crop geometry and typographic proportions.
    # Clamp text length visually without introducing external fonts.
    font_size = min(40, max(19, int(690 / max(1, len(display_name)) * 1.5)))
    subtitle_size = min(17, max(10, int(735 / max(1, len(tagline)) * 1.5)))
    title_y = 84 if tagline else 98
    text_style = f'font-family="monospace" font-weight="bold" text-anchor="middle" fill="{ink}" stroke="{shadow}" stroke-width="2.4" paint-order="stroke fill" stroke-linejoin="round"'
    sub_style = text_style.replace('stroke-width="2.4"', 'stroke-width="1.7"')
    sub = (f'<text x="480" y="111" {sub_style} font-size="{subtitle_size}">{subtitle}</text>'
           if tagline else "")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="960" height="180" viewBox="0 0 960 180" role="img" aria-labelledby="title">
<title id="title">{name} — profile banner</title>
<image width="960" height="320" y="-{layout["banner_crop"]}" xlink:href="{data}" image-rendering="pixelated"/>
<text x="480" y="{title_y}" {text_style} font-size="{font_size}">{name}</text>
{sub}
</svg>'''
