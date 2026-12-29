"""Quello che può fare chi ha un link personale."""
import hashlib
from datetime import date

from pages import calendar_file, site
from web.messages import Request, Response, not_found, redirect
from wedding import config, households, photos, settings

INVITE_COOKIE = "invito"
INVITE_SECONDS = 365 * 24 * 3600

STATIC_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".woff2": "font/woff2",
    ".webp": "image/webp",
}


def open_link(request: Request, con) -> Response:
    """Il link personale lascia un cookie e porta alla pagina iniziale, così il codice non resta nell'indirizzo."""
    token = request.tail
    if not households.by_token(con, token):
        return not_found()
    return redirect("/").set_cookie(INVITE_COOKIE, token, INVITE_SECONDS)


def home(request: Request, con) -> Response:
    return Response(body=site.render(con, request.household, admin=request.admin, saved="ok" in request.query))


def rsvp(request: Request, con) -> Response:
    form = request.form()
    if not request.household or form is None:  # l'admin senza link personale non può rispondere per nessuno
        return not_found()
    if settings.rsvp_closed(settings.load(con), date.today()):
        return redirect("/#conferma")
    households.save_rsvp(con, request.household["id"], form)
    return redirect("/?ok=1#conferma")


def calendar(request: Request, con) -> Response:
    evening = bool(request.household and request.household["evening"])
    event = calendar_file.render(settings.load(con), evening)
    return Response(body=event, content_type="text/calendar; charset=utf-8") if event else not_found()


def photo(request: Request, con) -> Response:
    path = photos.find(request.tail)
    if not path:
        return not_found()
    return Response(body=path.read_bytes(), content_type="image/jpeg",
                    headers={"Cache-Control": "private, max-age=3600"})


def static(request: Request, con) -> Response:
    path = (config.STATIC_DIR / request.tail).resolve()
    inside = path.is_relative_to(config.STATIC_DIR.resolve())  # niente ../ per uscire dalla cartella
    if not inside or not path.is_file() or path.suffix not in STATIC_TYPES:
        return not_found()
    # Il browser conserva il file e ogni volta chiede solo se è cambiato: veloce, ma mai una versione vecchia.
    data = path.read_bytes()
    version = f'"{hashlib.sha256(data).hexdigest()[:20]}"'
    headers = {"Cache-Control": "private, no-cache", "ETag": version}
    if version in request.headers.get("If-None-Match", ""):
        return Response(304, headers=headers)
    return Response(body=data, content_type=STATIC_TYPES[path.suffix], headers=headers)
