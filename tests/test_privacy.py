"""Regole di privacy verificate su un server vero con dati temporanei."""
import http.client
import re
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock
from urllib.parse import urlencode

from web import app
from web.handler import Handler
from wedding import config, database, households, settings


class Privacy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database.init()
        cls.enterClassContext(mock.patch.object(Handler, "log_message"))
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def ask(self, path, cookie="", form=None, origin=True, raw=None):
        con = http.client.HTTPConnection("127.0.0.1", self.port)
        headers = {"Cookie": cookie}
        body = raw if raw is not None else urlencode(form) if form is not None else None
        if body is not None and origin:
            headers["Origin"] = f"http://127.0.0.1:{self.port}"
        con.request("GET" if body is None else "POST", path, body, headers)
        res = con.getresponse()
        text = res.read().decode("utf-8", "replace")
        con.close()
        return res, text

    def household(self, name):
        with database.connect() as con:
            h = con.execute("select * from households where name = ?", (name,)).fetchone()
            return h, households.guests_of(con, h["id"])

    def admin_cookie(self):
        res, _ = self.ask("/admin/login", form={"password": "password-di-prova"})
        return res.getheader("Set-Cookie").split(";")[0]

    def test_outsider_sees_nothing(self):
        (config.PHOTOS_DIR / "location.jpg").write_bytes(b"\xff\xd8\xff")
        _, reference = self.ask("/inesistente")
        for path in ("/", "/i/sbagliato", "/i/", "/foto/location", "/matrimonio.ics", "/static/css/site.css", "/data/wedding.db", "/static/../server.py"):
            res, text = self.ask(path)
            self.assertEqual((res.status, text), (404, reference), path)
        for word in ("Sofia", "Lorenzo", "IBAN", "matrimonio", "sposi"):
            self.assertNotIn(word, reference + self.ask("/admin")[1])

    def test_pages_find_all_their_files(self):
        guest = f"invito={self.household('Famiglia Esempio')[0]['token']}"
        for page, cookie in (("/", guest), ("/admin", self.admin_cookie()), ("/admin/lista", self.admin_cookie())):
            files = set(re.findall(r'"(/static/[^"]+)"', self.ask(page, cookie)[1]))
            self.assertTrue(files, page)
            for style in [name for name in files if name.endswith(".css")]:
                files |= {f"/static/{name}" for name in re.findall(r"url\(\.\./([^)]+)\)", self.ask(style, cookie)[1])}
            for name in files:
                self.assertEqual(self.ask(name, cookie)[0].status, 200, name)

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

    def test_guided_form(self):
        admin = self.admin_cookie()
        self.ask("/admin/nuovo-nucleo", admin, {"tipo": "famiglia", "invito": "sera", "nome_0": "Maria Grazia", "cognome_0": "De Prova",
                                               "nome_1": "Ugo", "cognome_1": "Altro", "nome_2": "", "cognome_2": ""})
        h, guests = self.household("Famiglia De Prova")
        self.assertEqual((h["evening"], [g["name"] for g in guests]), (1, ["Maria Grazia De Prova", "Ugo Altro"]))
        self.assertIn("Maria Grazia e Ugo,<br>vi aspettiamo", self.ask("/", f"invito={h['token']}")[1])
        self.ask("/admin/modifica-persona", admin, {"persona": guests[1]["id"], "nome": "Ugo", "cognome": "Giusto"})
        self.assertEqual(self.household("Famiglia De Prova")[1][1]["name"], "Ugo Giusto")
        self.ask("/admin/nuovo-nucleo", admin, {"tipo": "singola", "nome_0": "Rita", "cognome_0": "Sola", "accompagnatore": "1"})
        self.assertEqual([g["plus_one"] for g in self.household("Rita Sola")[1]], [0, 1])
        res, _ = self.ask("/admin/nuovo-nucleo", admin, {"tipo": "singola", "nome_0": "Rita", "cognome_0": "Sola"})
        self.assertIn("lista", res.getheader("Location"))

    def test_lists(self):
        admin = self.admin_cookie()
        self.ask("/admin/nuovo-nucleo", admin, {"tipo": "coppia", "nome_0": "Olga", "cognome_0": "Lista", "nome_1": "Pino", "cognome_1": "Lista"})
        h, guests = self.household("Olga e Pino")
        cookie = f"invito={h['token']}"
        self.ask("/conferma", cookie, {f"presenza_{guests[0]['id']}": "si", f"dieta_{guests[0]['id']}": "Celiachia grave",
                                       f"presenza_{guests[1]['id']}": "si", f"dieta_{guests[1]['id']}": "=1+1<b>", "messaggio": "Ciao"})
        for path in ("/admin/catering", "/admin/catering.csv"):
            text = self.ask(path, admin)[1]
            self.assertIn("Celiachia grave", text)
            for private in ("Olga", "Pino", "Lista;", h["token"]):
                self.assertNotIn(private, text)
        page, sheet = self.ask("/admin/lista", admin)[1], self.ask("/admin/invitati.csv", admin)[1]
        self.assertIn("Olga Lista", page)
        self.assertNotIn("1<b>", page)
        self.assertIn("Olga e Pino;Olga Lista;;Giornata intera;Viene;Celiachia grave;Ciao", sheet)
        self.assertIn(";'=1+1", sheet)
        self.assertNotIn(h["token"], page + sheet)
        for path in ("/admin/catering", "/admin/lista", "/admin/catering.csv", "/admin/invitati.csv"):
            for who in ("", cookie):
                self.assertEqual(self.ask(path, who)[0].status, 404)

    def test_children_are_set_by_admin_only(self):
        admin = self.admin_cookie()
        self.ask("/admin/nuovo-nucleo", admin, {"tipo": "famiglia", "invito": "sera", "nome_0": "Ivo", "cognome_0": "Bimbi",
                                               "nome_1": "Leo", "cognome_1": "Bimbi", "bambino_1": "1"})
        h, guests = self.household("Famiglia Bimbi")
        self.assertEqual([g["child"] for g in guests], [0, 1])
        cookie = f"invito={h['token']}"
        self.ask("/conferma", cookie, {f"presenza_{g['id']}": "si" for g in guests} | {f"dieta_{guests[1]['id']}": "Pasta in bianco", "bambino": "1",
                                       f"bambino_{guests[0]['id']}": "1"})
        self.assertEqual([g["child"] for g in self.household("Famiglia Bimbi")[1]], [0, 1])
        self.assertNotIn("ambino", self.ask("/", cookie)[1])
        self.assertIn("Solo sera;1;1;Pasta in bianco", self.ask("/admin/catering.csv", admin)[1])
        self.assertIn("Leo Bimbi;Sì;Solo sera", self.ask("/admin/invitati.csv", admin)[1])
        self.ask("/admin/modifica-persona", admin, {"persona": guests[1]["id"], "nome": "Leo", "cognome": "Bimbi"})
        self.assertEqual(self.household("Famiglia Bimbi")[1][1]["child"], 0)
        self.ask("/admin/elimina-nucleo", admin, {"nucleo": h["id"]})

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
