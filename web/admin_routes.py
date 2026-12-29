"""Quello che possono fare gli sposi dall'area admin."""
from collections.abc import Callable
from urllib.parse import quote

from pages import access, admin
from web import security
from web.logs import logger
from web.messages import PLAIN, Request, Response, not_found, redirect
from wedding import demo, households, photos, settings

ADMIN_COOKIE = "admin"
MAX_PHOTO = 6_000_000

login_limiter = security.LoginLimiter()


# --- accesso --------------------------------------------------------------

def home(request: Request, con) -> Response:
    if not request.admin:
        return Response(body=access.login())
    return Response(body=admin.render(con, request.base_url, request.query.get("ok", [""])[0]))


def login(request: Request, con) -> Response:
    form = request.form() or {}
    if login_limiter.blocked(request.ip):
        return Response(429, access.login("Troppi tentativi. Riprova tra 15 minuti."))
    if not security.is_admin_password(form.get("password", "")):
        login_limiter.failed(request.ip)
        logger.warning("Password admin sbagliata da %s", request.ip)
        return Response(401, access.login("Password non corretta."))
    login_limiter.succeeded(request.ip)
    return redirect("/admin").set_cookie(ADMIN_COOKIE, security.new_admin_session(), security.ADMIN_SECONDS)


def logout(request: Request, con) -> Response:
    return redirect("/admin").set_cookie(ADMIN_COOKIE, "", 0)


# --- liste e foto ---------------------------------------------------------

def show(render: Callable) -> Callable[[Request, object], Response]:
    def route(request: Request, con) -> Response:
        return Response(body=render(con))
    return route


def download(render: Callable) -> Callable[[Request, object], Response]:
    def route(request: Request, con) -> Response:
        filename = request.path.rsplit("/", 1)[1]
        return Response(body=render(con), content_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{filename}"'})
    return route


def upload_photo(request: Request, con) -> Response:
    slot = request.tail
    if slot not in photos.SLOTS:
        return not_found()
    data = request.body(MAX_PHOTO)
    if data is None:
        return Response(413, "Foto troppo grande", PLAIN)
    if not photos.is_jpeg(data):
        return Response(400, "Formato non valido", PLAIN)
    photos.save(slot, data)
    return Response(body="ok", content_type=PLAIN)


# --- moduli ---------------------------------------------------------------
# Ogni funzione riceve il modulo compilato e restituisce il messaggio da mostrare agli sposi.

def form_action(action: Callable[..., str], section: str = "invitati") -> Callable[[Request, object], Response]:
    """Esegue l'azione e torna alla sezione dell'area admin da cui è partita."""
    def route(request: Request, con) -> Response:
        form = request.form()
        if form is None:
            return Response(413, "Troppi dati")
        return redirect(f"/admin?ok={quote(action(con, form))}#{section}")
    return route


def save_settings(con, form: dict[str, str]) -> str:
    settings.save(con, form)
    return "Informazioni salvate"


def clear_demo(con, form: dict[str, str]) -> str:
    demo.clear(con)
    return "Dati di esempio eliminati"


def create_household(con, form: dict[str, str]) -> str:
    return households.create_from_form(con, form)


def import_households(con, form: dict[str, str]) -> str:
    count = households.import_list(con, form.get("elenco", ""), evening=form.get("invito") == "sera")
    return f"Nuclei aggiunti: {count}"


def rename_household(con, form: dict[str, str]) -> str:
    households.rename(con, form.get("nucleo", ""), form.get("nome", ""))
    return "Nome del nucleo salvato"


def renew_link(con, form: dict[str, str]) -> str:
    households.renew_link(con, form.get("nucleo", ""))
    return "Link rigenerato: quello vecchio non funziona più"


def toggle_evening(con, form: dict[str, str]) -> str:
    households.toggle_evening(con, form.get("nucleo", ""))
    return "Invito cambiato"


def delete_household(con, form: dict[str, str]) -> str:
    households.delete(con, form.get("nucleo", ""))
    return "Nucleo eliminato"


def add_guest(con, form: dict[str, str]) -> str:
    household_id = form.get("nucleo", "")
    if "accompagnatore" in form:
        households.add_plus_one(con, household_id)
        return "Accompagnatore aggiunto"
    households.add_guest(con, household_id, form.get("nome", ""), form.get("cognome", ""), child="bambino" in form)
    return "Persona aggiunta"


def edit_guest(con, form: dict[str, str]) -> str:
    households.edit_guest(con, form.get("persona", ""), form.get("nome", ""), form.get("cognome", ""),
                          child="bambino" in form)
    return "Persona salvata"


def remove_guest(con, form: dict[str, str]) -> str:
    households.remove_guest(con, form.get("persona", ""))
    return "Persona tolta"
