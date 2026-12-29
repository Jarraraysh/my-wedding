"""Contenuti del sito degli invitati."""
import re

from tests.site_test import SiteTest
from wedding import database, settings


class GuestSite(SiteTest):
    def test_pages_find_all_their_files(self):
        guest = f"invito={self.household('Famiglia Esempio')[0]['token']}"
        for page, cookie in (("/", guest), ("/admin", self.admin_cookie()), ("/admin/lista", self.admin_cookie())):
            files = set(re.findall(r'"(/static/[^"]+)"', self.ask(page, cookie)[1]))
            self.assertTrue(files, page)
            for style in [name for name in files if name.endswith(".css")]:
                files |= {f"/static/{name}" for name in re.findall(r"url\(\.\./([^)]+)\)", self.ask(style, cookie)[1])}
                files |= {f"/static/css/{name}" for name in re.findall(r'@import "([^"]+)"', self.ask(style, cookie)[1])}
            for name in files:
                self.assertEqual(self.ask(name, cookie)[0].status, 200, name)

    def test_calendar_follows_the_invitation(self):
        self.ask("/admin/invitati", self.admin_cookie(), {"elenco": "Calendario Sera: Dino Finto", "invito": "sera"})
        day = f"invito={self.household('Famiglia Esempio')[0]['token']}"
        h, _ = self.household("Calendario Sera")
        evening = f"invito={h['token']}"
        res, text = self.ask("/matrimonio.ics", day)
        self.assertTrue(res.getheader("Content-Type").startswith("text/calendar"))
        self.assertIn("DTSTART;TZID=Europe/Rome:20270918T153000\r\n", text)
        self.assertIn("LOCATION:Casale degli Ulivi\\, Strada dei Colli 12\\, Borgo Esempio\r\n", text)
        text = self.ask("/matrimonio.ics", evening)[1]
        self.assertIn("T193000", text)
        self.assertNotIn("T153000", text)
        self.assertNotIn(h["token"], text)
        with database.connect() as con:
            before = settings.load(con)
            settings.save(con, {**before, "programma_sera": "", "luogo_nome": "Cà " + "è" * 90 + "\nX:1"})
        text = self.ask("/matrimonio.ics", evening)[1]
        self.assertIn("DTSTART;VALUE=DATE:20270918\r\n", text)  # nessun orario, e nessun indizio su quello del giorno
        self.assertNotIn("T153000", text)
        self.assertNotIn("\nX:1", text)
        self.assertTrue(all(len(line.encode()) <= 75 for line in text.split("\r\n")))
        with database.connect() as con:
            settings.save(con, {**before, "data": ""})
        self.assertEqual(self.ask("/matrimonio.ics", day)[0].status, 404)
        self.assertNotIn("matrimonio.ics", self.ask("/", day)[1])
        with database.connect() as con:
            settings.save(con, before)

    def test_useful_information(self):
        cookie = f"invito={self.household('Famiglia Esempio')[0]['token']}"
        with database.connect() as con:
            before = settings.load(con)
            settings.save(con, {**before, "scadenza": "2020-01-01", "domande": "C'è <b>posto</b>? | Sì | certo",
                                   "contatti": "Ada | 333 000 0000\nCasa | 0444 000000\nZoe | +44 7700 900123\nChiedete a Ugo"})
        text = self.ask("/", cookie)[1]
        self.assertIn("&lt;b&gt;posto", text)
        self.assertIn("<p>Sì | certo</p>", text)
        self.assertIn('href="#contatti">scriveteci', text)
        for link in ("tel:+393330000000", "wa.me/393330000000", "tel:+390444000000", "wa.me/447700900123", "<h3>Chiedete a Ugo</h3>"):
            self.assertIn(link, text)
        self.assertNotIn("wa.me/390444000000", text)
        with database.connect() as con:
            settings.save(con, {**before, "domande": "", "contatti": ""})
        text = self.ask("/", cookie)[1]
        with database.connect() as con:
            settings.save(con, before)
        for missing in ('id="info"', 'href="#info"', 'id="contatti"'):
            self.assertNotIn(missing, text)

    def test_deadline(self):
        h, guests = self.household("Nonna Teresa")
        with database.connect() as con:
            before = settings.load(con)
            settings.save(con, {**before, "scadenza": "2020-01-01"})
        self.ask("/conferma", f"invito={h['token']}", {f"presenza_{guests[0]['id']}": "si"})
        self.assertIsNone(self.household("Nonna Teresa")[1][0]["attending"])
        with database.connect() as con:
            settings.save(con, before)
