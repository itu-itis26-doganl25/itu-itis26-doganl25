"""Two original, season-independent pixel landscapes with a real 53-week calendar.

The base artwork is embedded in each SVG so it works as a single image in
a profile README. The calendar and independently animated cats are SVG layers.
"""
from base64 import b64encode
from functools import lru_cache
import html
from math import hypot
from pathlib import Path
import random
import re

from generate_garden import CATS, cat, sleeping_cat, sitting_cat

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT, STEP = 960, 410, 14
SCENES = ("cottage", "willow")
SCENE_CHOICES = ("classic", *SCENES, "paired")
# Grid origins and hand-mapped walking lanes (foot anchors) on each background.
# Interpolate only between consecutive points: no shortcuts through the pond,
# house, bridge, tree, foreground flower clusters, or contribution plot.
# The lanes are separated by more than a cat's width.
LAYOUTS = {
    "cottage": {
        "grid": (112, 223),
        "lanes": (
            ((225, 203), (285, 201), (326, 203), (390, 202)),
            ((476, 203), (526, 194), (579, 184), (632, 193)),
            ((155, 372), (215, 387), (280, 397), (335, 379), (391, 373)),
            ((536, 373), (587, 375), (650, 389), (710, 392), (774, 373)),
        ),
        "banner_ink": "#39263e", "banner_shadow": "#f4c3bc",
        "banner_crop": 96, "name": "Sunset Cottage",
    },
    "willow": {
        "grid": (109, 199),
        "lanes": (
            ((190, 176), (245, 176), (310, 174), (376, 177)),
            ((494, 177), (550, 173), (611, 174), (664, 179)),
            ((154, 356), (209, 350), (260, 349), (312, 353), (384, 354)),
            ((555, 367), (611, 359), (670, 352), (731, 351), (794, 348)),
        ),
        "banner_ink": "#333958", "banner_shadow": "#f9e5ed",
        "banner_crop": 94, "name": "Willow Meadow",
    },
}
POSES = ("walk", "sit", "sleep", "groom", "play", "chase")
PHASE = 18.0
LOOP = 4 * PHASE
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


def route_durations(points, total):
    """Constant ground speed along a path, with an exact total duration."""
    lengths = [hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(points, points[1:])]
    durations = [total * distance / sum(lengths) for distance in lengths]
    durations[-1] = total - sum(durations[:-1])
    return durations


@lru_cache(maxsize=16)
def world_schedule(scene, seed):
    """One synchronized, seamless loop for all four cats and the butterfly.

    Each cat has its own walkable lane, turns at its waypoints, and performs
    independent idle behaviors. The butterfly visits the lanes in shuffled
    order; the local cat spots it, follows its lead, then loses interest.
    All actors share the same clock (no JavaScript required in README SVGs).
    """
    rng = random.Random(f"{seed}:{scene}:world")
    lanes = [tuple(reversed(lane)) if rng.randrange(2) else lane
             for lane in LAYOUTS[scene]["lanes"]]
    order = list(range(4))
    rng.shuffle(order)
    starts = [lane[0] for lane in lanes]
    positions = starts[:]
    facings = [1 if lane[-1][0] > lane[0][0] else -1 for lane in lanes]
    cats = [[] for _ in lanes]
    butterfly = []

    def pause(i, duration, pose):
        assert duration > 0
        cats[i].append((duration, positions[i], positions[i], facings[i], pose))

    def walk(i, points, duration, pose="walk"):
        assert positions[i] == points[0]
        for t, a, b in zip(route_durations(points, duration), points, points[1:]):
            face = 1 if b[0] > a[0] else -1
            cats[i].append((t, a, b, face, pose))
            positions[i], facings[i] = b, face

    # Flight is an independent world-space path, never a child of a cat.
    # The butterfly is just beyond the cat's nose during a chase, with
    # varying altitude and distance, not a fixed offset from its sprite.
    flight_paths = []
    for lane in lanes:
        direction = 1 if lane[-1][0] > lane[0][0] else -1
        points = []
        for x, y in lane:
            bx = x + direction * rng.randint(35, 53)
            by = y - rng.randint(29, 45)
            if scene == "willow" and bx < 250:
                # Stay below the hanging willow leaves at the left edge.
                by = max(by, 153)
            points.append((bx, by))
        flight_paths.append(tuple(points))

    # Put each return in the phase immediately after its chase, cyclically.
    # The last cat begins the loop at its outer waypoint, returning in phase 0.
    last = order[-1]
    positions[last] = lanes[last][-1]
    for phase, owner in enumerate(order):
        lane = lanes[owner]
        arriving = flight_paths[owner][0]
        lead = flight_paths[owner]
        notice = rng.uniform(1.1, 1.8)
        chase = rng.uniform(6.7, 8.1)
        settle = rng.uniform(.7, 1.4)
        fly_time = PHASE - notice - chase - settle

        # Flutter in front of the cat, then fly along the lane ahead of it.
        hover = (arriving[0] + rng.randint(-4, 4), arriving[1] - 6)
        butterfly.append((notice, arriving, hover))
        # Match the cat's waypoint timing but use a distinct flight path.
        timings = route_durations(lane, chase)
        flight_points = (hover, *lead[1:])
        butterfly.extend((t, a, b) for t, a, b in
                         zip(timings, flight_points, flight_points[1:]))
        end = lead[-1]
        lift = (end[0] + rng.randint(-9, 9), end[1] - 12)
        butterfly.append((settle, end, lift))
        next_start = flight_paths[order[(phase+1) % 4]][0]
        # Cross the open garden in gentle swoops, including over the flower bed.
        # No tree/house/bridge is in this central flight corridor.
        mid = ((lift[0] + next_start[0]) / 2, rng.randint(220, 268))
        butterfly.extend(((fly_time * .48, lift, mid),
                          (fly_time * .52, mid, next_start)))

        for i, own_lane in enumerate(lanes):
            if i == owner:
                facings[i] = 1 if own_lane[-1][0] > own_lane[0][0] else -1
                pause(i, notice, "sit")
                walk(i, own_lane, chase, "chase")
                pause(i, settle, "play")
                pause(i, PHASE-notice-chase-settle, "sit")
            elif i == order[(phase-1) % 4]:
                # Wander back home, then curl up for a proper nap.
                duration = rng.uniform(8.5, 10.5)
                walk(i, own_lane[::-1], duration)
                pause(i, PHASE-duration, "sleep")
            else:
                # A short excursion followed by grooming and/or lounging.
                # Both walks stay on one explicitly safe edge.
                edge = own_lane[:2]
                initial = rng.uniform(2.0, 4.0)
                travel = hypot(edge[1][0]-edge[0][0], edge[1][1]-edge[0][1]) / 19
                rest = rng.uniform(3.0, 5.0)
                pause(i, initial, rng.choice(("sleep", "sit", "groom")))
                walk(i, edge, travel)
                pause(i, rest, "groom")
                walk(i, edge[::-1], travel)
                pause(i, PHASE-initial-2*travel-rest, rng.choice(("sit", "sleep", "play")))
    return tuple(tuple(segments) for segments in cats), tuple(butterfly)


def cat_schedule(scene, index, seed):
    """Return the selected cat's part of the synchronized world schedule."""
    return world_schedule(scene, seed)[0][index]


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
            "play":f'<g class="hop">{align(walk,21)}</g>',
            "chase":f'<g class="chase-hop">{align(walk,21)}</g>'}


def keyframes(name, frames):
    return "@keyframes " + name + " {" + "".join(f"{p:.6f}%{{{v}}}" for p,v in frames) + "}"


def animated_cats(scene, seed):
    css, body = [], []
    cat_routes, butterfly = world_schedule(scene, seed)
    total = LOOP
    for index, palette in enumerate(CATS):
        segments = cat_routes[index]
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
        body.append("</g>")

    elapsed = 0.
    home = butterfly[0][1]
    motion = [(0., home)]
    for seconds, start, end in butterfly:
        elapsed += seconds
        motion.append((100*elapsed/total, end))
    css += [
        f'.butterfly-flight{{animation:butterfly-route {total:.4f}s linear infinite}}',
        keyframes("butterfly-route", [(p, f"transform:translate({x}px,{y}px)")
                                      for p,(x,y) in motion]),
    ]
    x, y = home
    # Separate flapping wing groups keep the body continuously visible.
    body.append(f'<g class="butterfly-flight" transform="translate({x} {y})" shape-rendering="crispEdges">'
        '<g class="butterfly-bob">'
        '<g class="butterfly-left"><path d="M-9 -7H-4V-9H-1V-3H0V5H-5V3H-8V0H-9Z" fill="#8b4b43"/>'
        '<path d="M-8 -6H-4V-7H-2V-2H-1V3H-5V1H-7V-1H-8Z" fill="#ffb953"/>'
        '<path d="M-7 -5H-4V-3H-6V-1H-7Z" fill="#fff0b4"/></g>'
        '<g class="butterfly-right"><path d="M9 -7H4V-9H1V-3H0V5H5V3H8V0H9Z" fill="#8b4b43"/>'
        '<path d="M8 -6H4V-7H2V-2H1V3H5V1H7V-1H8Z" fill="#ffb953"/>'
        '<path d="M7 -5H4V-3H6V-1H7Z" fill="#fff0b4"/></g>'
        '<path d="M-1 -4H1V5H-1ZM-3 -6H-2V-4H-3ZM2 -6H3V-4H2Z" fill="#54342d"/>'
        '</g></g>')
    return "\n".join(css), "".join(body)


# Hand-placed highlights on the existing pond/stream, not on the banks.
# Each coordinate is a safe center for a tiny drifting pixel reflection.
WATER_GLINTS = {
    "cottage": (
        (167, 146), (195, 152), (223, 158), (252, 150),
        (280, 163), (310, 157), (340, 166), (365, 151),
        (398, 150), (421, 161), (447, 151), (467, 165),
        (490, 157), (523, 149), (549, 151), (573, 137),
        (592, 145),
    ),
    "willow": (
        (448, 106), (475, 111), (500, 119), (527, 123),
        (549, 128), (578, 123), (606, 127), (633, 124),
        (663, 130), (696, 131), (809, 146), (837, 155),
        (865, 159), (891, 172), (917, 177), (943, 183),
    ),
}


# Fixed pixel outlines traced from the warm reflection in the original
# cottage artwork. Only these light pixels change in brightness. No water
# surface or background image is ever translated, scaled, or distorted.
SUN_REFLECTION_PIXELS = (
    "M417 141h31v1h-31zM417 142h22v1h-22zM441 142h6v1h-6zM417 143h29v1h-29zM425 144h19v1h-19zM424 145h19v1h-19z",
    "M412 146h3v1h-3zM416 146h31v1h-31zM408 147h43v1h-43zM408 148h44v1h-44zM408 149h44v1h-44zM409 150h43v1h-43z",
    "M409 151h42v1h-42zM414 152h4v1h-4zM419 152h27v1h-27zM393 153h13v1h-13zM419 153h27v1h-27zM394 154h7v1h-7zM418 154h28v1h-28zM394 155h9v1h-9zM405 155h3v1h-3zM411 155h43v1h-43z",
    "M394 156h8v1h-8zM409 156h43v1h-43zM394 157h8v1h-8zM408 157h44v1h-44zM408 158h44v1h-44zM408 159h43v1h-43zM411 160h40v1h-40z",
    "M414 161h38v1h-38zM414 162h37v1h-37zM417 163h35v1h-35zM416 164h36v1h-36zM403 165h48v1h-48z",
    "M403 166h38v1h-38zM442 166h8v1h-8zM403 167h32v1h-32zM404 168h31v1h-31zM420 169h15v1h-15zM420 170h20v1h-20z",
    "M420 171h20v1h-20zM420 172h21v1h-21zM414 173h27v1h-27zM414 174h27v1h-27zM414 175h27v1h-27z",
)


def sun_reflection(seed):
    """Soft, independently timed light changes at the painted reflection."""
    rng = random.Random(f"{seed}:cottage:reflection-light")
    pieces = ['<g class="sun-reflection" shape-rendering="crispEdges">']
    for d in SUN_REFLECTION_PIXELS:
        duration = rng.uniform(5.1, 8.6)
        delay = -rng.uniform(0, duration)
        pieces.append(f'<g class="sun-reflection-light" fill="#fff0b9" opacity=".15" '
                      f'style="animation-duration:{duration:.2f}s;animation-delay:{delay:.2f}s">'
                      f'<path d="{d}"/></g>')
    pieces.append('</g>')
    return "".join(pieces)


def ambient_scenery(scene, seed):
    """Small independent, self-contained scenery animations behind the cats."""
    rng = random.Random(f"{seed}:{scene}:ambient")
    highlights = []
    for index, (x, y) in enumerate(WATER_GLINTS[scene]):
        period = rng.uniform(5.2, 10.3)
        delay = -rng.uniform(0, period)
        gold = scene == "cottage" and 390 <= x <= 470
        color = "#ffe8ac" if gold else ("#f9d8d9" if scene == "cottage" else "#d9f8ff")
        # Mostly short ripples; two tiny glints elsewhere retain the pixel charm.
        if index in (1, 14) and not gold:
            shape = '<path d="M0 -2H1V-1H3V1H1V2H0V1H-2V-1H0Z"/>'
        else:
            half = rng.choice((2, 3, 5)) if not gold else rng.choice((3, 5, 7))
            shape = f'<path d="M{-half} 0H{half}V1H{-half}Z"/>'
        highlights.append(
            f'<g transform="translate({x} {y})">'
            f'<g class="water-shimmer" opacity=".19" fill="{color}" '
            f'style="animation-duration:{period:.2f}s;animation-delay:{delay:.2f}s">'
            f'{shape}</g></g>'
        )
    water = '<g class="water-reflections" shape-rendering="crispEdges">' + "".join(highlights) + '</g>'
    if scene == "willow":
        # Neither a chimney nor a lantern exists in this landscape.
        return water

    # Warm, restrained lighting for the tree lantern and cottage wall lantern.
    # The central painted lantern stays intact; only the surrounding light pulses.
    lighting = """
<defs>
  <radialGradient id="ambient-lantern-halo">
    <stop offset="0" stop-color="#fff1b7" stop-opacity=".66"/>
    <stop offset=".28" stop-color="#ffcc68" stop-opacity=".39"/>
    <stop offset=".58" stop-color="#ffb34a" stop-opacity=".17"/>
    <stop offset="1" stop-color="#ffb34a" stop-opacity="0"/>
  </radialGradient>
</defs>
<g class="lantern-light" opacity=".68">
  <ellipse cx="150" cy="104" rx="36" ry="32" fill="url(#ambient-lantern-halo)"/>
  <ellipse cx="150" cy="104" rx="5" ry="6" fill="#fff4bc" opacity=".36"/>
</g>
<g class="lantern-light" opacity=".68" style="animation-delay:-2.1s">
  <ellipse cx="764" cy="104" rx="25" ry="26" fill="url(#ambient-lantern-halo)"/>
  <ellipse cx="764" cy="104" rx="3" ry="5" fill="#fff4bc" opacity=".3"/>
</g>"""
    # Keep the original painted smoke as a soft base and let quiet pixel wisps
    # drift out of it toward the upper right. Staggered, seamless fade cycles.
    smoke = ['<g class="chimney-smoke" shape-rendering="crispEdges">']
    for x, y, delay, duration in (
        (896, 13, -1.2, 5.6), (906, 10, -3.6, 6.1),
        (917, 8, -4.5, 6.8), (928, 6, -2.7, 5.8),
    ):
        smoke.append(
            f'<g transform="translate({x} {y})">'
            f'<g class="smoke-wisp" opacity=".28" '
            f'style="animation-duration:{duration}s;animation-delay:{delay}s">'
            '<path d="M-7 -2H-4V-5H3V-3H7V0H5V3H-5V1H-7Z" fill="#f9d9dd"/>'
            '<path d="M-4 -3H2V-1H5V1H-4Z" fill="#ffe8e3" opacity=".53"/>'
            '</g></g>'
        )
    smoke.append('</g>')
    return sun_reflection(seed) + water + lighting + "".join(smoke)


MOTION_CSS = """
.flower-bloom{transform-box:fill-box;transform-origin:center;animation:bloom .8s steps(4,end) both}
@keyframes bloom{from{transform:scale(.25);opacity:0}to{transform:scale(1);opacity:1}}
.paws-b,.closed-eyes{opacity:0}
.pose-walk .paws-a,.pose-play .paws-a{animation:step-a .58s steps(1,end) infinite}
.pose-walk .paws-b,.pose-play .paws-b{animation:step-b .58s steps(1,end) infinite}
.pose-chase .paws-a{animation:step-a .26s steps(1,end) infinite}
.pose-chase .paws-b{animation:step-b .26s steps(1,end) infinite}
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
.chase-hop{animation:chase-hop .52s steps(4,end) infinite}
@keyframes chase-hop{0%,100%{transform:translateY(0)}45%{transform:translateY(-6px)}}
.butterfly-bob{animation:butterfly-bob 1.1s ease-in-out infinite}
@keyframes butterfly-bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
.butterfly-left,.butterfly-right{transform-box:fill-box;animation:wing-flap .19s steps(3,end) infinite alternate}
.butterfly-left{transform-origin:right center}
.butterfly-right{transform-origin:left center}
@keyframes wing-flap{from{transform:scaleX(.55)}to{transform:scaleX(1)}}
.water-shimmer{animation:water-shimmer 7s ease-in-out infinite}
@keyframes water-shimmer{
  0%,100%{opacity:.04}
  25%{opacity:.15}
  45%{opacity:.47}
  72%{opacity:.20}
}
.sun-reflection-light{animation:sun-reflection-light 6.8s ease-in-out infinite}
@keyframes sun-reflection-light{
  0%,100%{fill:#dca87e;opacity:.12}
  27%{fill:#ffe6b1;opacity:.31}
  53%{fill:#fff8dc;opacity:.56}
  79%{fill:#ffe6b1;opacity:.24}
}
.lantern-light{animation:lantern-light 5.6s ease-in-out infinite}
@keyframes lantern-light{0%,100%{opacity:.34}28%{opacity:.96}60%{opacity:.56}77%{opacity:.81}}
.smoke-wisp{animation:smoke-wisp 6s linear infinite}
@keyframes smoke-wisp{
  0%{opacity:0;transform:translate(0,2px)}
  17%{opacity:.46}
  50%{opacity:.39;transform:translate(8px,-3px)}
  85%{opacity:.10}
  100%{opacity:0;transform:translate(18px,-11px)}
}
@media(prefers-reduced-motion:reduce){g{animation:none!important}.flower-bloom{opacity:1;transform:none}}
"""


def render_garden(calendar, scene, seed="preview"):
    css, cats = animated_cats(scene, seed)
    data = artwork(scene, "garden")
    name = LAYOUTS[scene]["name"]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title desc">
<title id="title">{name} — Contribution Garden</title><desc id="desc">GitHub contributions bloom into flowers in a pixel garden; four cats wander, nap, groom and take turns chasing a butterfly through the garden; the scenery gently comes to life.</desc>
<style>{MOTION_CSS}{css}</style>
<image width="{WIDTH}" height="{HEIGHT}" xlink:href="{data}" image-rendering="pixelated"/>
{ambient_scenery(scene,seed)}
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
