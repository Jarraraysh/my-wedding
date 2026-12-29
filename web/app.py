"""Tutti gli indirizzi del sito e chi può usarli. Quello che non è in elenco non esiste."""
from collections.abc import Callable
from enum import Enum
from typing import NamedTuple

from pages import access, lists, spreadsheets
from web import admin_routes as admin
from web import guest_routes as guest
from web import security
from web.admin_routes import download, form_action, show
from web.messages import Request, Response, not_found
from wedding import database, households


class Who(Enum):
    ANYONE = "chiunque"
    INVITED = "chi ha un link personale, e gli sposi"
    ADMIN = "solo gli sposi"


class Route(NamedTuple):
    method: str
    path: str  # con * alla fine vale per tutto ciò che inizia così
    who: Who
    action: Callable[..., Response]


ROUTES = (
    # Aperti a tutti: servono per entrare e non dicono nulla del matrimonio.
    Route("GET", "/i/*", Who.ANYONE, guest.open_link),
    Route("GET", "/admin", Who.ANYONE, admin.home),  # senza accesso mostra solo la richiesta della password
    Route("POST", "/admin/login", Who.ANYONE, admin.login),

    # Sito degli invitati.
    Route("GET", "/", Who.INVITED, guest.home),
    Route("POST", "/conferma", Who.INVITED, guest.rsvp),
    Route("GET", "/matrimonio.ics", Who.INVITED, guest.calendar),
    Route("GET", "/foto/*", Who.INVITED, guest.photo),
    Route("GET", "/static/*", Who.INVITED, guest.static),

    # Area admin.
    Route("GET", "/admin/catering", Who.ADMIN, show(lists.catering)),
    Route("GET", "/admin/lista", Who.ADMIN, show(lists.complete)),
    Route("GET", "/admin/catering.csv", Who.ADMIN, download(spreadsheets.catering)),
    Route("GET", "/admin/invitati.csv", Who.ADMIN, download(spreadsheets.complete)),
    Route("POST", "/admin/foto/*", Who.ADMIN, admin.upload_photo),
    Route("POST", "/admin/impostazioni", Who.ADMIN, form_action(admin.save_settings, "informazioni")),
    Route("POST", "/admin/svuota-esempi", Who.ADMIN, form_action(admin.clear_demo)),
    Route("POST", "/admin/nuovo-nucleo", Who.ADMIN, form_action(admin.create_household)),
    Route("POST", "/admin/invitati", Who.ADMIN, form_action(admin.import_households)),
    Route("POST", "/admin/rinomina-nucleo", Who.ADMIN, form_action(admin.rename_household)),
    Route("POST", "/admin/nuovo-link", Who.ADMIN, form_action(admin.renew_link)),
    Route("POST", "/admin/cambia-invito", Who.ADMIN, form_action(admin.toggle_evening)),
    Route("POST", "/admin/elimina-nucleo", Who.ADMIN, form_action(admin.delete_household)),
    Route("POST", "/admin/aggiungi-persona", Who.ADMIN, form_action(admin.add_guest)),
    Route("POST", "/admin/modifica-persona", Who.ADMIN, form_action(admin.edit_guest)),
    Route("POST", "/admin/togli-persona", Who.ADMIN, form_action(admin.remove_guest)),
    Route("POST", "/admin/esci", Who.ADMIN, admin.logout),
)


def handle(request: Request) -> Response:
    if request.method == "POST" and not security.same_origin(request.headers):
        return Response(403, access.not_found())
    route = _find(request)
    if not route:
        return not_found()
    with database.connect() as con:
        request.admin = security.is_admin_session(request.cookie(admin.ADMIN_COOKIE))
        request.household = households.by_token(con, request.cookie(guest.INVITE_COOKIE))
        if not _allowed(route.who, request):
            return not_found()  # non 403: chi non può entrare non deve sapere che la pagina esiste
        return route.action(request, con)


def _find(request: Request) -> Route | None:
    for route in ROUTES:
        if route.method != request.method:
            continue
        if route.path == request.path:
            return route
        if route.path.endswith("*") and request.path.startswith(route.path[:-1]):
            request.tail = request.path[len(route.path) - 1:]
            return route
    return None


def _allowed(who: Who, request: Request) -> bool:
    if who is Who.ANYONE:
        return True
    if who is Who.INVITED:
        return request.admin or request.household is not None
    return request.admin
