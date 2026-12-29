"""Creazione degli inviti e liste."""
from tests.site_test import SiteTest


class Admin(SiteTest):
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
