"""Richiesta e risposta, indipendenti dal programma che le trasporta."""
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, field
from http.cookies import CookieError, SimpleCookie
from urllib.parse import parse_qs

from pages import access

MAX_FORM = 200_000

HTML = "text/html; charset=utf-8"
PLAIN = "text/plain; charset=utf-8"


@dataclass
class Request:
    method: str
    path: str
    query: dict[str, list[str]]
    headers: object  # come un dizionario, senza badare a maiuscole e minuscole
    ip: str
    read: Callable[[int], bytes]

    # Li riempie app.py prima di passare la richiesta alla pagina.
    admin: bool = False
    household: sqlite3.Row | None = None
    tail: str = ""  # ciò che sta al posto di * nell'indirizzo

    @property
    def https(self) -> bool:
        return self.headers.get("X-Forwarded-Proto") == "https"

    @property
    def base_url(self) -> str:
        return f'{"https" if self.https else "http"}://{self.headers.get("Host", "localhost")}'

    def cookie(self, name: str) -> str:
        jar = SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
        except CookieError:
            pass
        return jar[name].value if name in jar else ""

    def body(self, limit: int) -> bytes | None:
        """None se manca la dimensione o se supera il limite."""
        try:
            size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return None
        return self.read(size) if 0 <= size <= limit else None

    def form(self) -> dict[str, str] | None:
        raw = self.body(MAX_FORM)
        if raw is None:
            return None
        values = parse_qs(raw.decode("utf-8", "replace"), keep_blank_values=True)
        return {name: value[0] for name, value in values.items()}


@dataclass
class Response:
    status: int = 200
    body: str | bytes = b""
    content_type: str = HTML
    headers: dict[str, str] = field(default_factory=dict)

    def set_cookie(self, request: Request, name: str, value: str, max_age: int) -> "Response":
        """Non leggibile dagli script e, quando il sito è in HTTPS, mai inviato in chiaro."""
        secure = "; Secure" if request.https else ""
        self.headers["Set-Cookie"] = f"{name}={value}; Path=/; HttpOnly; SameSite=Lax; Max-Age={max_age}{secure}"
        return self


def redirect(where: str) -> Response:
    return Response(303, headers={"Location": where})


def not_found() -> Response:
    """La stessa pagina muta per link sbagliati, pagine inesistenti e visitatori esterni."""
    return Response(404, access.not_found())
