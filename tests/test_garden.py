import datetime as dt
import importlib.util
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

path = Path(__file__).resolve().parents[1] / "scripts" / "generate_garden.py"
spec = importlib.util.spec_from_file_location("garden", path)
garden = importlib.util.module_from_spec(spec)
spec.loader.exec_module(garden)

class GardenTests(unittest.TestCase):
    def test_every_active_day_blooms(self):
        calendar = {"totalContributions": 8, "weeks": [
            {"contributionDays": [
                {"date":"2026-01-04","weekday":0,"contributionCount":4},
                {"date":"2026-01-05","weekday":1,"contributionCount":0},
                {"date":"2026-01-06","weekday":2,"contributionCount":4}
            ]}
        ]}
        for season in garden.SEASONS:
            for theme in garden.THEMES:
                xml = garden.render(calendar, theme, season=season)
                ET.fromstring(xml)
                self.assertEqual(xml.count('class="flower-bloom"'), 2)
                self.assertIn("2026-01-05: 0 contributions", xml)
                self.assertIn(garden.SEASONS[season][theme][0], xml)

    def test_banner_escapes_user_input_and_has_no_extra_sun(self):
        xml = garden.render_banner("dark", "winter", "A&B <C>", "x < y & z")
        ET.fromstring(xml)
        self.assertIn("A&amp;B &lt;C&gt;", xml)
        self.assertIn("x &lt; y &amp; z", xml)
        self.assertNotIn("translate(794 41)", xml)
        self.assertNotIn("Lara", xml)

    def test_seasons(self):
        for month, expected in ((1,"winter"),(4,"spring"),(7,"summer"),(10,"autumn")):
            self.assertEqual(garden.current_season(dt.date(2026,month,1)), expected)

    def test_empty_calendar(self):
        xml = garden.render(garden.preview_calendar(), "light", True, "summer")
        ET.fromstring(xml)
        self.assertNotIn('class="flower-bloom"', xml)

if __name__ == "__main__":
    unittest.main()
