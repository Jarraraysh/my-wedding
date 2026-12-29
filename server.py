"""Server del sito, solo libreria standard. Avvio: python3 server.py"""
import hashlib
import hmac
import os
import secrets
import time
from datetime import date
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlsplit

from pages import access, admin, calendar_file, lists, site, spreadsheets
from wedding import config, database, demo, households, photos, settings

TYPES = {".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".woff2": "font/woff2", ".webp": "image/webp"}
MAX_FORM, MAX_PHOTO = 200_000, 6_000_000
ADMIN_HOURS = 12
LISTS = {"/admin/catering": lists.catering, "/admin/lista": lists.complete}
DOWNLOADS = {"/admin/catering.csv": spreadsheets.catering, "/admin/invitati.csv": spreadsheets.complete}
failed_logins = {}  # ip -> orari dei tentativi sbagliati


def admin_password():
    if os.environ.get("ADMIN_PASSWORD"):
        return os.environ["ADMIN_PASSWORD"]
    path = config.PASSWORD_FILE
    if not path.exists():
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_urlsafe(12) + "\n")
    return path.read_text().strip()


def sign(expires):
    return hmac.new(admin_password().encode(), f"admin:{expires}".encode(), hashlib.sha256).hexdigest()


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version = "web", ""
    timeout = 20

    # --- risposte -------------------------------------------------------
    def send(self, status, body=b"", ctype="text/html; charset=utf-8", headers=()):
        body = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        base = {
            "Content-Type": ctype, "Content-Length": str(len(body)),
            "X-Robots-Tag": "noindex, nofollow, noarchive", "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "same-origin", "Cache-Control": "private, no-store",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; "
                                       "form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
        }
        for key, value in {**base, **dict(headers)}.items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def nothing(self):
        """La stessa pagina muta per link sbagliati, pagine inesistenti e visitatori esterni."""
        self.send(404, access.not_found())

    def redirect(self, where, cookie=None):
        self.send(303, headers={"Location": where, **({"Set-Cookie": cookie} if cookie else {})})

    def cookie(self, name, value, max_age):
        secure = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
        return f"{name}={value}; Path=/; HttpOnly; SameSite=Lax; Max-Age={max_age}{secure}"

    # --- chi sta chiedendo ----------------------------------------------
    def identify(self):
        jar = SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
        except Exception:
            pass
        self.token = jar["invito"].value if "invito" in jar else ""
        expires, _, signature = (jar["admin"].value if "admin" in jar else "").partition(".")
        self.admin = (expires.isdigit() and int(expires) > time.time()
                      and hmac.compare_digest(signature, sign(expires)))

    def base_url(self):
        scheme = "https" if self.headers.get("X-Forwarded-Proto") == "https" else "http"
        return f"{scheme}://{self.headers.get('Host', 'localhost')}"

    # --- lettura --------------------------------------------------------
    def do_GET(self):
        self.identify()
        url = urlsplit(self.path)
        path, query = url.path, parse_qs(url.query)
        with database.connect() as con:
            if path.startswith("/i/"):
                token = path[3:]
                if not households.by_token(con, token):
                    return self.nothing()
                return self.redirect("/", self.cookie("invito", token, 31_536_000))

            if path == "/admin":
                if not self.admin:
                    return self.send(200, access.login())
                return self.send(200, admin.render(con, self.base_url(), query.get("ok", [""])[0]))

            if self.admin and path in LISTS:
                return self.send(200, LISTS[path](con))
            if self.admin and path in DOWNLOADS:
                filename = path.rsplit("/", 1)[1]
                return self.send(200, DOWNLOADS[path](con), "text/csv; charset=utf-8",
                                 {"Content-Disposition": f'attachment; filename="{filename}"'})

            household = households.by_token(con, self.token)
            if not household and not self.admin:
                return self.nothing()

            if path == "/":
                return self.send(200, site.render(con, household, admin=self.admin, saved="ok" in query))
            if path == "/matrimonio.ics":
                event = calendar_file.render(settings.load(con), bool(household and household["evening"]))
                if event:
                    return self.send(200, event, "text/calendar; charset=utf-8")
            if path.startswith("/foto/"):
                photo = photos.find(path[6:])
                if photo:
                    return self.send(200, photo.read_bytes(), "image/jpeg", {"Cache-Control": "private, max-age=3600"})
            if path.startswith("/static/"):
                file = (config.STATIC_DIR / path[8:]).resolve()
                if file.is_relative_to(config.STATIC_DIR.resolve()) and file.is_file() and file.suffix in TYPES:
                    return self.send(200, file.read_bytes(), TYPES[file.suffix], {"Cache-Control": "private, no-cache"})
        self.nothing()

    do_HEAD = do_GET

    # --- scrittura ------------------------------------------------------
    def body(self, limit):
        try:
            size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return None
        return self.rfile.read(size) if 0 <= size <= limit else None

    def form(self):
        raw = self.body(MAX_FORM)
        if raw is None:
            return None
        return {k: v[0] for k, v in parse_qs(raw.decode("utf-8", "replace"), keep_blank_values=True).items()}

    def do_POST(self):
        self.identify()
        path = urlsplit(self.path).path
        # niente moduli inviati da altri siti
        if urlsplit(self.headers.get("Origin", "")).netloc != self.headers.get("Host"):
            return self.send(403, access.not_found())
        if path == "/admin/login":
            return self.login()
        if path == "/conferma":
            return self.rsvp()
        if not path.startswith("/admin/") or not self.admin:
            return self.nothing()
        if path.startswith("/admin/foto/"):
            return self.photo(path[12:])

        form = self.form()
        if form is None:
            return self.send(413, "Troppi dati")
        household_id = form.get("nucleo", "")
        with database.connect() as con:
            if path == "/admin/impostazioni":
                settings.save(con, form)
                done = "Informazioni salvate"
            elif path == "/admin/nuovo-nucleo":
                done = households.create_from_form(con, form)
            elif path == "/admin/invitati":
                count = households.import_list(con, form.get("elenco", ""), evening=form.get("invito") == "sera")
                done = f"Nuclei aggiunti: {count}"
            elif path == "/admin/rinomina-nucleo":
                households.rename(con, household_id, form.get("nome", ""))
                done = "Nome del nucleo salvato"
            elif path == "/admin/nuovo-link":
                households.renew_link(con, household_id)
                done = "Link rigenerato: quello vecchio non funziona più"
            elif path == "/admin/cambia-invito":
                households.toggle_evening(con, household_id)
                done = "Invito cambiato"
            elif path == "/admin/elimina-nucleo":
                households.delete(con, household_id)
                done = "Nucleo eliminato"
            elif path == "/admin/aggiungi-persona":
                if "accompagnatore" in form:
                    households.add_plus_one(con, household_id)
                    done = "Accompagnatore aggiunto"
                else:
                    households.add_guest(con, household_id, form.get("nome", ""), form.get("cognome", ""), child="bambino" in form)
                    done = "Persona aggiunta"
            elif path == "/admin/modifica-persona":
                households.edit_guest(con, form.get("persona", ""), form.get("nome", ""), form.get("cognome", ""), child="bambino" in form)
                done = "Persona salvata"
            elif path == "/admin/togli-persona":
                households.remove_guest(con, form.get("persona", ""))
                done = "Persona tolta"
            elif path == "/admin/svuota-esempi":
                demo.clear(con)
                done = "Dati di esempio eliminati"
            elif path == "/admin/esci":
                return self.redirect("/admin", self.cookie("admin", "", 0))
            else:
                return self.nothing()
        section = "informazioni" if path == "/admin/impostazioni" else "invitati"
        self.redirect(f"/admin?ok={quote(done)}#{section}")

    def login(self):
        ip, now = self.client_address[0], time.time()
        recent = [t for t in failed_logins.get(ip, []) if now - t < 900]
        form = self.form() or {}
        if len(recent) >= 8:
            return self.send(429, access.login("Troppi tentativi. Riprova tra 15 minuti."))
        if not hmac.compare_digest(form.get("password", "").encode(), admin_password().encode()):
            failed_logins[ip] = recent + [now]
            return self.send(401, access.login("Password non corretta."))
        failed_logins.pop(ip, None)
        expires = str(int(now) + ADMIN_HOURS * 3600)
        self.redirect("/admin", self.cookie("admin", f"{expires}.{sign(expires)}", ADMIN_HOURS * 3600))

    def rsvp(self):
        form = self.form()
        with database.connect() as con:
            household = households.by_token(con, self.token)
            if not household or form is None:
                return self.nothing()
            if settings.rsvp_closed(settings.load(con), date.today()):
                return self.redirect("/#conferma")
            households.save_rsvp(con, household["id"], form)
        self.redirect("/?ok=1#conferma")

    def photo(self, slot):
        if slot not in photos.SLOTS:
            return self.nothing()
        data = self.body(MAX_PHOTO)
        if data is None:
            return self.send(413, "Foto troppo grande", "text/plain; charset=utf-8")
        if not photos.is_jpeg(data):
            return self.send(400, "Formato non valido", "text/plain; charset=utf-8")
        photos.save(slot, data)
        self.send(200, "ok", "text/plain; charset=utf-8")

    def log_message(self, fmt, *args):
        # i link segreti non finiscono nei log
        line = fmt % args
        if "/i/" in line:
            line = "apertura di un link personale"
        super().log_message("%s", line)


def main():
    database.init()
    admin_password()
    print(f"Sito:  http://localhost:{config.PORT}   Admin: http://localhost:{config.PORT}/admin", flush=True)
    ThreadingHTTPServer((config.HOST, config.PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
