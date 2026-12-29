"""Accesso admin, limite ai tentativi e protezioni valide per tutte le risposte."""
import hashlib
import hmac
import os
import secrets
import threading
import time
from urllib.parse import urlsplit

from wedding import config

ADMIN_SECONDS = 12 * 3600
MAX_ATTEMPTS = 8
ATTEMPTS_SECONDS = 15 * 60

# Niente motori di ricerca, niente copie in cache condivise, niente contenuti da altri siti.
_HEADERS = {
    "X-Robots-Tag": "noindex, nofollow, noarchive",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
    "Cache-Control": "private, no-store",
    "Content-Security-Policy": (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; "
        "form-action 'self'; frame-ancestors 'none'; base-uri 'none'"),
}


def https() -> bool:
    return config.SITE_URL.startswith("https://")


def headers() -> dict[str, str]:
    """Da aggiungere a ogni risposta. In HTTPS il browser impara a non usare più l'indirizzo non protetto."""
    return _HEADERS | ({"Strict-Transport-Security": "max-age=31536000"} if https() else {})


def same_origin(headers) -> bool:
    """Falso se il modulo è stato inviato dalla pagina di un altro sito."""
    ours = urlsplit(config.SITE_URL).netloc or headers.get("Host")
    return urlsplit(headers.get("Origin", "")).netloc == ours


def client_ip(headers, connected: str) -> str:
    """In HTTPS si collega sempre il server dell'hosting, che aggiunge in fondo a X-Forwarded-For chi sta chiedendo.

    Senza HTTPS quell'intestazione potrebbe averla scritta chiunque, quindi non viene letta.
    """
    forwarded = headers.get("X-Forwarded-For", "") if https() else ""
    return forwarded.rpartition(",")[2].strip() or connected


# --- password -------------------------------------------------------------

def admin_password() -> str:
    """Quella in ADMIN_PASSWORD, altrimenti quella nel file, creato al primo avvio con una password casuale."""
    if config.ADMIN_PASSWORD:
        return config.ADMIN_PASSWORD
    path = config.PASSWORD_FILE
    if not path.exists():
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as file:
            file.write(secrets.token_urlsafe(12) + "\n")
    return path.read_text().strip()


def is_admin_password(text: str) -> bool:
    return hmac.compare_digest(text.encode(), admin_password().encode())


# --- sessione admin -------------------------------------------------------
# Il cookie contiene scadenza e firma. La firma dipende dalla password: cambiandola, tutti gli accessi decadono.

def new_admin_session() -> str:
    expires = str(int(time.time()) + ADMIN_SECONDS)
    return f"{expires}.{_sign(expires)}"


def is_admin_session(value: str) -> bool:
    expires, _, signature = value.partition(".")
    if not hmac.compare_digest(signature.encode(), _sign(expires).encode()):
        return False
    return int(expires) > time.time()  # firmata da noi, quindi è di sicuro un numero


def _sign(expires: str) -> str:
    return hmac.new(admin_password().encode(), f"admin:{expires}".encode(), hashlib.sha256).hexdigest()


# --- tentativi di accesso -------------------------------------------------

class LoginLimiter:
    """Blocca un indirizzo IP dopo troppe password sbagliate. Si azzera al riavvio del sito."""

    def __init__(self) -> None:
        self._failures: dict[str, list[float]] = {}
        self._lock = threading.Lock()  # le richieste arrivano in parallelo

    def blocked(self, ip: str) -> bool:
        with self._lock:
            return len(self._recent(ip)) >= MAX_ATTEMPTS

    def failed(self, ip: str) -> None:
        with self._lock:
            self._failures[ip] = self._recent(ip) + [time.time()]

    def succeeded(self, ip: str) -> None:
        with self._lock:
            self._failures.pop(ip, None)

    def _recent(self, ip: str) -> list[float]:
        start = time.time() - ATTEMPTS_SECONDS
        return [moment for moment in self._failures.get(ip, []) if moment > start]
