"""Un sito vero acceso su una porta libera, con dati temporanei."""
import http.client
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock
from urllib.parse import urlencode

from web.handler import Handler
from wedding import database, households


class SiteTest(unittest.TestCase):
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

    def ask(self, path, cookie="", form=None, origin=True, raw=None, headers=None):
        con = http.client.HTTPConnection("127.0.0.1", self.port)
        headers = {"Cookie": cookie, **(headers or {})}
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
