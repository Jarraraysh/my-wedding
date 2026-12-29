"""Collega l'applicazione al server HTTP della libreria standard."""
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit

from pages import access
from web import app, security
from web.logs import logger, safe_path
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
        try:
            url = urlsplit(self.path)
            response = app.handle(Request(
                method=method, path=url.path, query=parse_qs(url.query), headers=self.headers,
                ip=security.client_ip(self.headers, self.client_address[0]), read=self.rfile.read))
        except (ConnectionError, TimeoutError):
            self.close_connection = True  # il visitatore ha chiuso o si è fermato a metà invio
            return
        except Exception:
            logger.exception("Errore in %s %s", method, safe_path(self.path))
            response = Response(500, access.error())
        self._send(response)

    def _send(self, response: Response) -> None:
        body = response.body.encode() if isinstance(response.body, str) else response.body
        headers = {"Content-Type": response.content_type, "Content-Length": str(len(body))}
        if response.status == 304:
            headers = {}
        try:
            self.send_response(response.status)
            for name, value in (headers | security.headers() | response.headers).items():
                self.send_header(name, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
        except (ConnectionError, TimeoutError):
            self.close_connection = True

    def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
        """Richieste malformate o di tipo sconosciuto: la solita pagina muta, non quella predefinita di Python."""
        self.close_connection = True
        self._send(Response(code, access.not_found()))

    def log_request(self, code: object = "-", size: object = "-") -> None:
        path = safe_path(getattr(self, "path", "") or "")
        if not path.startswith("/static/") or int(code) >= 400:
            self.log_message("%s %s %s", self.command or "-", path, int(code))

    def log_message(self, format: str, *args) -> None:
        logger.info(format, *args)
