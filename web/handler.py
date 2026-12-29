"""Collega l'applicazione al server HTTP della libreria standard."""
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit

from web import app, security
from web.messages import Request, Response


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version = "web", ""  # non dichiarare quale programma e quale versione rispondono
    timeout = 20

    def do_GET(self) -> None:
        self._answer("GET")

    def do_HEAD(self) -> None:
        self._answer("GET")

    def do_POST(self) -> None:
        self._answer("POST")

    def _answer(self, method: str) -> None:
        url = urlsplit(self.path)
        self._send(app.handle(Request(
            method=method, path=url.path, query=parse_qs(url.query), headers=self.headers,
            ip=self.client_address[0], read=self.rfile.read)))

    def _send(self, response: Response) -> None:
        body = response.body.encode() if isinstance(response.body, str) else response.body
        self.send_response(response.status)
        headers = {"Content-Type": response.content_type, "Content-Length": str(len(body))}
        for name, value in (headers | security.HEADERS | response.headers).items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        """I link personali non finiscono nei registri."""
        line = format % args
        super().log_message("%s", "apertura di un link personale" if "/i/" in line else line)
