"""Avvio del sito: python3 server.py. Le impostazioni sono spiegate nel README."""
import signal
import sys
from http.server import ThreadingHTTPServer

from web import logs, security
from web.handler import Handler
from wedding import config, database


def main() -> None:
    if config.SITE_URL and not config.SITE_URL.startswith(("https://", "http://")):
        sys.exit("SITE_URL deve essere l'indirizzo completo, per esempio https://nostro-sito.it")
    database.init()
    logs.set_up()
    security.admin_password()  # al primo avvio crea il file con la password

    signal.signal(signal.SIGTERM, lambda *_: sys.exit())  # così l'hosting ferma il sito
    site = config.SITE_URL or f"http://localhost:{config.PORT}"
    with ThreadingHTTPServer((config.HOST, config.PORT), Handler) as server:
        logs.logger.info("Sito acceso: %s   Admin: %s/admin", site, site)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            logs.logger.info("Sito spento")


if __name__ == "__main__":
    main()
