import datetime as dt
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
