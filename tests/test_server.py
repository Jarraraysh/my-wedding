"""Comportamento in rete: errori, registro, cache, HTTPS."""
import socket
from unittest import mock

from tests.site_test import SiteTest
from web import admin_routes, security
from web.handler import Handler
from web.logs import safe_path
from wedding import config, households


class Server(SiteTest):
    def guest_cookie(self):
        return f"invito={self.household('Nonna Teresa')[0]['token']}"

    def test_an_error_shows_a_neutral_page_and_is_logged(self):
        with mock.patch.object(households, "by_token", side_effect=RuntimeError("guasto")):
            with self.assertLogs("matrimonio", "ERROR") as logs:
                res, text = self.ask("/i/segreto?x=segreto")
        self.assertEqual(res.status, 500)
        self.assertIn("Riprova", text)
        self.assertNotIn("guasto", text)
        self.assertIn("RuntimeError: guasto", logs.output[0])
        self.assertNotIn("segreto", logs.output[0])

    def test_unknown_methods_get_the_usual_page(self):
        with socket.create_connection(("127.0.0.1", self.port)) as con:
            con.sendall(b"DELETE / HTTP/1.0\r\n\r\n")
            answer = con.makefile("rb").read().decode()
        self.assertTrue(answer.startswith("HTTP/1.0 501"))
        self.assertEqual(answer.partition("\r\n\r\n")[2], self.ask("/inesistente")[1])

    def test_an_interrupted_answer_is_not_saved(self):
        household, guests = self.household("Nonna Teresa")
        body = f"presenza_{guests[0]['id']}=si&dieta_{guests[0]['id']}=noc"
        host = f"127.0.0.1:{self.port}"
        with socket.create_connection(("127.0.0.1", self.port)) as con:
            con.sendall(f"POST /conferma HTTP/1.0\r\nHost: {host}\r\nOrigin: http://{host}\r\n"
                        f"Cookie: {self.guest_cookie()}\r\nContent-Length: {len(body) + 20}\r\n\r\n{body}".encode())
            con.shutdown(socket.SHUT_WR)
            con.makefile("rb").read()
        self.assertIsNone(self.household("Nonna Teresa")[1][0]["attending"])

    def test_log_never_contains_links_or_names(self):
        self.assertEqual(safe_path("/i/codice-segreto"), "/i/...")
        self.assertEqual(safe_path("/admin?ok=Aggiunto: Mario Rossi"), "/admin")
        with mock.patch.object(Handler, "log_message") as log:
            self.ask("/i/codice-segreto")
            self.ask("/admin?ok=Mario")
        lines = [call.args[0] % call.args[1:] for call in log.call_args_list]
        self.assertEqual(lines, ["GET /i/... 404", "GET /admin 200"])

    def test_browser_keeps_unchanged_files(self):
        path, guest = "/static/css/site.css", self.guest_cookie()
        version = self.ask(path, guest)[0].getheader("ETag")
        res, text = self.ask(path, guest, headers={"If-None-Match": version})
        self.assertEqual((res.status, text), (304, ""))
        self.assertEqual(self.ask(path, guest, headers={"If-None-Match": '"vecchia"'})[0].status, 200)
        self.assertEqual(self.ask(path, headers={"If-None-Match": version})[0].status, 404)  # un esterno non sa nulla

    def test_https(self):
        with mock.patch.object(config, "SITE_URL", "https://sito.example"):
            login = {"password": "password-di-prova"}
            self.assertEqual(self.ask("/admin/login", form=login)[0].status, 403)  # inviato da un altro indirizzo
            res, _ = self.ask("/admin/login", form=login, origin=False, headers={"Origin": "https://sito.example"})
            cookie = res.getheader("Set-Cookie")
            self.assertIn("; Secure", cookie)
            self.assertIn("max-age", res.getheader("Strict-Transport-Security"))
            self.assertIn("https://sito.example/i/", self.ask("/admin", cookie.split(";")[0])[1])
        self.assertNotIn("; Secure", self.ask("/admin/login", form=login)[0].getheader("Set-Cookie"))

    def test_login_limit_follows_the_visitor_and_not_the_hosting(self):
        self.enterContext(mock.patch.object(admin_routes, "login_limiter", security.LoginLimiter()))
        self.enterContext(mock.patch.object(config, "SITE_URL", "https://sito.example"))
        self.enterContext(mock.patch.object(admin_routes.logger, "warning"))

        def attempt(forwarded):
            return self.ask("/admin/login", form={"password": "no"}, origin=False, headers={
                "Origin": "https://sito.example", "X-Forwarded-For": forwarded})[0].status

        for i in range(security.MAX_ATTEMPTS):
            self.assertEqual(attempt(f"10.0.0.{i}, 1.1.1.1"), 401)  # l'inizio può essere inventato, la fine no
        self.assertEqual(attempt("9.9.9.9, 1.1.1.1"), 429)
        self.assertEqual(attempt("2.2.2.2"), 401)

    def test_forwarded_address_is_ignored_without_https(self):
        self.assertEqual(security.client_ip({"X-Forwarded-For": "1.1.1.1"}, "127.0.0.1"), "127.0.0.1")
