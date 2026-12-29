"""Chi vede che cosa: esterni, invitati, invitati solo la sera, sposi."""
from tests.site_test import SiteTest
from web import app
from wedding import config, database, settings


class Privacy(SiteTest):
    def test_outsider_sees_nothing(self):
        (config.PHOTOS_DIR / "location.jpg").write_bytes(b"\xff\xd8\xff")
        _, reference = self.ask("/inesistente")
        for path in ("/", "/i/sbagliato", "/i/", "/foto/location", "/matrimonio.ics", "/static/css/site.css", "/data/wedding.db", "/static/../server.py"):
            res, text = self.ask(path)
            self.assertEqual((res.status, text), (404, reference), path)
        for word in ("Sofia", "Lorenzo", "IBAN", "matrimonio", "sposi"):
            self.assertNotIn(word, reference + self.ask("/admin")[1])

    def test_personal_link_shows_only_own_household(self):
        h, _ = self.household("Famiglia Esempio")
        res, _ = self.ask(f"/i/{h['token']}")
        self.assertEqual(res.status, 303)
        res, text = self.ask("/", res.getheader("Set-Cookie").split(";")[0])
        self.assertEqual(res.status, 200)
        self.assertIn("Giulia Esempio", text)
        self.assertNotIn("Chiara Prova", text)
        self.assertNotIn("Teresa", text)

    def test_cannot_answer_for_others(self):
        mine, my_guests = self.household("Famiglia Esempio")
        _, others = self.household("Nonna Teresa")
        self.ask("/conferma", f"invito={mine['token']}", {
            f"presenza_{my_guests[0]['id']}": "si", f"dieta_{my_guests[0]['id']}": "noci",
            f"presenza_{others[0]['id']}": "no"})
        self.assertEqual((self.household("Famiglia Esempio")[1][0]["attending"],
                          self.household("Famiglia Esempio")[1][0]["diet"]), (1, "noci"))
        self.assertIsNone(self.household("Nonna Teresa")[1][0]["attending"])

    def test_guest_name_is_fixed_and_escaped(self):
        h, guests = self.household("Chiara Prova")
        cookie = f"invito={h['token']}"
        self.ask("/conferma", cookie, {
            f"presenza_{guests[0]['id']}": "si", f"nome_{guests[0]['id']}": "Intruso",
            f"presenza_{guests[1]['id']}": "si", f"nome_{guests[1]['id']}": "<script>x</script>"})
        after = self.household("Chiara Prova")[1]
        self.assertEqual(after[0]["name"], "Chiara Prova")
        self.assertNotIn("<script>x", self.ask("/", cookie)[1])
        self.assertNotIn("<script>x", self.ask("/admin", self.admin_cookie())[1])

    def test_admin_is_protected(self):
        h, _ = self.household("Nonna Teresa")
        guest = f"invito={h['token']}"
        for cookie in ("", guest, "admin=9999999999.falso"):
            self.assertNotIn("Famiglia Esempio", self.ask("/admin", cookie)[1])
            self.assertEqual(self.ask("/admin/elimina-nucleo", cookie, {"nucleo": h["id"]})[0].status, 404)
            self.assertEqual(self.ask("/admin/foto/copertina", cookie, raw=b"\xff\xd8\xff")[0].status, 404)
        self.assertIn("Famiglia Esempio", self.ask("/admin", self.admin_cookie())[1])

    def test_every_address_is_closed_to_whom_it_must_be(self):
        """Vale per tutto l'elenco: una pagina aggiunta in futuro viene controllata da sola."""
        _, reference = self.ask("/inesistente")
        guest = f"invito={self.household('Nonna Teresa')[0]['token']}"
        for route in app.ROUTES:
            blocked = {app.Who.ADMIN: ("", guest), app.Who.INVITED: ("",), app.Who.ANYONE: ()}[route.who]
            for cookie in blocked:
                with self.subTest(route.path, cookie=bool(cookie)):
                    form = {} if route.method == "POST" else None
                    res, text = self.ask(route.path.replace("*", "location"), cookie, form)
                    self.assertEqual((res.status, text), (404, reference))

    def test_only_entrances_are_open_to_anyone(self):
        entrances = {route.path for route in app.ROUTES if route.who is app.Who.ANYONE}
        self.assertEqual(entrances, {"/i/*", "/admin", "/admin/login"})

    def test_admin_addresses_are_reserved_to_the_couple(self):
        """L'indirizzo decide il permesso atteso: così si nota anche un permesso sbagliato nell'elenco."""
        for route in app.ROUTES:
            if route.path.startswith("/admin/") and route.path != "/admin/login":
                self.assertIs(route.who, app.Who.ADMIN, route.path)

    def test_other_sites_cannot_submit(self):
        res, _ = self.ask("/admin/svuota-esempi", self.admin_cookie(), {}, origin=False)
        self.assertEqual(res.status, 403)

    def test_regenerated_link_revokes_old_one(self):
        admin = self.admin_cookie()
        self.ask("/admin/invitati", admin, {"elenco": "Da Revocare: Luca Finto"})
        h, _ = self.household("Da Revocare")
        self.ask("/admin/nuovo-link", admin, {"nucleo": h["id"]})
        self.assertEqual(self.ask("/", f"invito={h['token']}")[0].status, 404)

    def test_evening_guests_never_receive_day_programme(self):
        admin = self.admin_cookie()
        self.ask("/admin/invitati", admin, {"elenco": "Amici Sera: Piero Finto", "invito": "sera"})
        h, guests = self.household("Amici Sera")
        cookie = f"invito={h['token']}"
        text = self.ask("/", cookie)[1]
        self.assertIn("Buffet della sera", text)
        for word in ("Cerimonia", "cerimonia", "Cena", "16:00", "solo sera", "Solo sera"):
            self.assertNotIn(word, text)
        with database.connect() as con:
            before = settings.load(con)
            settings.save(con, {**before, "programma_sera": ""})
        text = self.ask("/", cookie)[1]
        with database.connect() as con:
            settings.save(con, before)
        self.assertNotIn("Il programma della", text)
        self.ask("/admin/cambia-invito", cookie, {"nucleo": h["id"]})  # un invitato non può cambiarselo
        self.assertEqual(self.household("Amici Sera")[0]["evening"], 1)
        self.ask("/admin/cambia-invito", admin, {"nucleo": h["id"]})
        self.assertIn("Cerimonia", self.ask("/", cookie)[1])
