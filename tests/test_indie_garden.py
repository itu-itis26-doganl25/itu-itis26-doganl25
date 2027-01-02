import datetime as dt
from math import hypot
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import indie_garden as indie

NS = {"s": "http://www.w3.org/2000/svg"}

def calendar():
    start = dt.date(2025, 12, 28)
    weeks = []
    for col in range(53):
        days = []
        for row in range(7):
            days.append({"date": (start + dt.timedelta(days=col*7+row)).isoformat(),
                         "weekday": row, "contributionCount": (col+row) % 5})
        weeks.append({"contributionDays": days})
    return {"weeks": weeks}

class IndieGardenTests(unittest.TestCase):
    def test_all_371_cells_and_active_flowers(self):
        cal = calendar()
        expected = sum(d["contributionCount"] > 0 for w in cal["weeks"] for d in w["contributionDays"])
        for scene in indie.SCENES:
            xml = indie.render_garden(cal, scene, "test")
            root = ET.fromstring(xml)
            self.assertEqual(len(root.findall('.//s:g[@class="day-cell"]', NS)), 371)
            self.assertEqual(len(root.findall('.//s:g[@class="flower-bloom"]', NS)), expected)
            self.assertIn("2025-12-28: 0 contributions", xml)
            self.assertIn("by LD", xml)
            self.assertNotIn("<script", xml)
            self.assertIn("data:image/png;base64,", xml)

    def test_partial_calendar_keeps_empty_padding_off_data(self):
        c = {"weeks": [{"contributionDays":[{"date":"2026-12-29","weekday":2,"contributionCount":3}]}]}
        root = ET.fromstring(indie.render_garden(c, "cottage"))
        self.assertEqual(len(root.findall('.//s:g[@class="day-cell"]', NS)), 1)
        self.assertEqual(len(root.findall('.//s:rect[@class="unused-cell"]', NS)), 370)
        self.assertEqual(len(root.findall('.//s:g[@class="flower-bloom"]', NS)), 1)

    def test_cat_routes_are_repeatable_but_change_with_date(self):
        for scene in indie.SCENES:
            for i in range(4):
                a = indie.cat_schedule(scene,i,"2026-12-29")
                b = indie.cat_schedule(scene,i,"2026-12-30")
                self.assertEqual(a, indie.cat_schedule(scene,i,"2026-12-29"))
                self.assertNotEqual(a,b)
                self.assertEqual(a[0][1],a[-1][2])
                self.assertEqual({s[4] for s in a}, set(indie.POSES))
                gx, gy = indie.LAYOUTS[scene]["grid"]
                for duration,start,end,face,pose in a:
                    self.assertGreater(duration,0)
                    for x,y in (start,end):
                        self.assertTrue(y <= gy or y - 48 >= gy + 7*indie.STEP)
                        self.assertTrue(25 <= x <= 935 and 40 <= y <= 410)

    def test_shared_clock_and_safe_edges(self):
        # Multiple seeds exercise both directions and different chase orders.
        for scene in indie.SCENES:
            gx, gy = indie.LAYOUTS[scene]["grid"]
            for seed in range(100):
                cats, butterfly = indie.world_schedule(scene, seed)
                for i, route in enumerate(cats):
                    lane = indie.LAYOUTS[scene]["lanes"][i]
                    edges = {frozenset((a, b)) for a, b in zip(lane, lane[1:])}
                    self.assertAlmostEqual(sum(s[0] for s in route), indie.LOOP)
                    self.assertEqual(route[-1][2], route[0][1])
                    self.assertEqual({s[4] for s in route}, set(indie.POSES))
                    for j, (duration, start, end, face, pose) in enumerate(route):
                        self.assertGreater(duration, 0)
                        self.assertEqual(end, route[(j+1) % len(route)][1])
                        self.assertIn(start, lane)
                        self.assertIn(end, lane)
                        if start != end:
                            self.assertIn(frozenset((start, end)), edges)
                            self.assertIn(pose, ("walk", "chase"))
                            self.assertEqual(face, 1 if end[0] > start[0] else -1)
                        for k in range(11):
                            x = start[0] + (end[0]-start[0])*k/10
                            y = start[1] + (end[1]-start[1])*k/10
                            # Conservative sprite bounds incl. tail, ears and hop.
                            self.assertTrue(34 <= x <= indie.WIDTH-34)
                            self.assertTrue(51 <= y <= indie.HEIGHT)
                            self.assertTrue(y <= gy or y-51 >= gy+7*indie.STEP)
                self.assertAlmostEqual(sum(s[0] for s in butterfly), indie.LOOP)
                self.assertEqual(butterfly[-1][2], butterfly[0][1])
                for j, (duration, start, end) in enumerate(butterfly):
                    self.assertGreater(duration, 0)
                    self.assertEqual(end, butterfly[(j+1) % len(butterfly)][1])
                    for x,y in (start,end):
                        self.assertTrue(12 <= x <= indie.WIDTH-12)
                        self.assertTrue(22 <= y <= indie.HEIGHT-12)

    def test_every_chase_follows_the_butterfly(self):
        def position(route, time):
            for segment in route:
                duration, a, b = segment[:3]
                if time < duration:
                    t = time / duration
                    return (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t)
                time -= duration
            return route[-1][2]

        for scene in indie.SCENES:
            for seed in range(100):
                cats, butterfly = indie.world_schedule(scene, seed)
                active = set()
                for i, route in enumerate(cats):
                    elapsed = 0.
                    for duration, a, b, face, pose in route:
                        if pose == "chase":
                            active.add(i)
                            for f in (.05, .25, .5, .75, .95):
                                t = elapsed + duration*f
                                x, y = position(route, t)
                                bx, by = position(butterfly, t)
                                # Butterfly must be ahead, above, and within sight.
                                self.assertTrue(29 <= (bx-x)*face <= 60)
                                self.assertTrue(15 <= y-by <= 58)
                                self.assertLess(hypot(bx-x, by-y), 82)
                        elapsed += duration
                self.assertEqual(active, set(range(4)))
                # Cat lanes remain separated for the full loop.
                for tick in range(int(indie.LOOP*2)):
                    positions = [position(route, tick/2) for route in cats]
                    for i, a in enumerate(positions):
                        for b in positions[i+1:]:
                            self.assertGreater(hypot(a[0]-b[0], a[1]-b[1]), 68)

    def test_butterfly_is_an_independent_visible_svg_actor(self):
        for scene in indie.SCENES:
            root = ET.fromstring(indie.render_garden(calendar(), scene, "demo"))
            butterfly = root.find('s:g[@class="butterfly-flight"]', NS)
            self.assertIsNotNone(butterfly)
            self.assertIsNone(butterfly.get("opacity"))
            self.assertIsNotNone(butterfly.find('.//s:g[@class="butterfly-left"]', NS))
            self.assertIsNotNone(butterfly.find('.//s:g[@class="butterfly-right"]', NS))
            self.assertFalse(any(g.get("opacity") == "0" for g in butterfly.iter()))
            css = root.find("s:style", NS).text
            self.assertIn("animation:butterfly-route 72.0000s linear infinite", css)
            self.assertNotIn(".flutter{", css)

    def test_animated_scenery_is_scene_specific_and_behind_actors(self):
        for scene in indie.SCENES:
            xml = indie.render_garden(calendar(), scene, "demo")
            root = ET.fromstring(xml)
            water = root.find('s:g[@class="water-reflections"]', NS)
            self.assertIsNotNone(water)
            glints = water.findall('.//s:g[@class="water-shimmer"]', NS)
            self.assertEqual(len(glints), len(indie.WATER_GLINTS[scene]))
            for x, y in indie.WATER_GLINTS[scene]:
                self.assertTrue(10 <= x <= indie.WIDTH-10)
                self.assertLess(y, indie.LAYOUTS[scene]["grid"][1])
            for glint in glints:
                self.assertIn("animation-duration:", glint.get("style"))
                self.assertIn("animation-delay:-", glint.get("style"))
            self.assertLess(list(root).index(water), list(root).index(root.find('s:g[@class="indie-cat-0"]', NS)))
            lamps = root.findall('s:g[@class="lantern-light"]', NS)
            smoke = root.findall('.//s:g[@class="smoke-wisp"]', NS)
            self.assertEqual(len(lamps), 2 if scene == "cottage" else 0)
            self.assertEqual(len(smoke), 4 if scene == "cottage" else 0)
            css = root.find('s:style', NS).text
            for animation in ("water-shimmer", "lantern-light", "smoke-wisp"):
                self.assertIn("@keyframes " + animation, css)
            self.assertIn("prefers-reduced-motion:reduce", css)
            self.assertNotIn("<script", xml)

    def test_sunset_reflection_changes_light_not_geometry(self):
        for scene in indie.SCENES:
            root = ET.fromstring(indie.render_garden(calendar(), scene, "demo"))
            lights = root.findall('.//s:g[@class="sun-reflection-light"]', NS)
            if scene == "willow":
                self.assertEqual(lights, [])
                continue
            self.assertEqual(len(lights), len(indie.SUN_REFLECTION_PIXELS))
            for light, expected in zip(lights, indie.SUN_REFLECTION_PIXELS):
                self.assertEqual(light.find("s:path", NS).get("d"), expected)
                self.assertIsNone(light.get("transform"))
                self.assertIsNone(light.find("s:use", NS))
            self.assertEqual(len(set(g.get("style") for g in lights)), len(lights))
            css = root.find("s:style", NS).text
            start = css.index(".water-shimmer{animation:")
            end = css.index(".lantern-light{animation:")
            water_css = css[start:end]
            self.assertNotIn("transform", water_css)
            self.assertNotIn("translate", water_css)
            self.assertIn("@keyframes sun-reflection-light", water_css)
            self.assertIn("fill:#fff8dc", water_css)

    def test_ambient_motion_is_deterministic(self):
        for scene in indie.SCENES:
            self.assertEqual(indie.ambient_scenery(scene, "2027-01-02"),
                             indie.ambient_scenery(scene, "2027-01-02"))
            self.assertNotEqual(indie.ambient_scenery(scene, "2027-01-02"),
                                indie.ambient_scenery(scene, "2027-01-03"))

    def test_light_dark_and_fixed_choices(self):
        self.assertEqual(indie.scene_for_theme("paired", "light"),"willow")
        self.assertEqual(indie.scene_for_theme("paired", "dark"),"cottage")
        for scene in ("classic", "cottage", "willow"):
            self.assertEqual(indie.scene_for_theme(scene,"light"),scene)
            self.assertEqual(indie.scene_for_theme(scene,"dark"),scene)

    def test_banners_safe_and_self_contained(self):
        for scene in indie.SCENES:
            xml = indie.render_banner(scene, "Lara & <Friends>", "x < y")
            ET.fromstring(xml)
            self.assertIn("Lara &amp; &lt;Friends&gt;",xml)
            self.assertIn("x &lt; y",xml)
            self.assertIn("data:image/png;base64,",xml)
            self.assertNotIn("<script",xml)

if __name__ == "__main__":
    unittest.main()
