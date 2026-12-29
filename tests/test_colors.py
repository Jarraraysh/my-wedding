"""Il file dei colori deve restare completo e l'unico posto in cui si scelgono."""
import re

from tests.site_test import SiteTest
from wedding import colors, config


class Colors(SiteTest):
    def setUp(self):
        self.colors = [color for _, found in colors.groups() for color in found]
        self.styles = {file.name: file.read_text() for file in (config.STATIC_DIR / "css").glob("*.css")}

    def test_every_color_is_explained(self):
        declared = re.findall(r"^\s*--([\w-]+):", self.styles["colors.css"], re.M)
        self.assertEqual([color.variable for color in self.colors], declared)
        for color in self.colors:
            self.assertTrue(all(place and what for place, what in color.uses), color.name)

    def test_colors_are_chosen_only_there_and_all_used(self):
        others = {name: text for name, text in self.styles.items() if name != "colors.css"}
        for name, text in others.items():
            self.assertEqual(re.findall(r"#[0-9a-fA-F]{3,8}\b|(?:rgb|hsl)a?\(", text), [], name)
        for color in self.colors:
            self.assertIn(f"var(--{color.variable})", "".join(others.values()))

    def test_admin_shows_them(self):
        page = self.ask("/admin", self.admin_cookie())[1]
        for color in self.colors:
            self.assertIn(f"background:var(--{color.variable})", page)
            self.assertIn(color.code, page)
