"""Avvio del sito: python3 server.py. Indirizzo e porta si scelgono con HOST e PORT."""
from http.server import ThreadingHTTPServer

from web import security
from web.handler import Handler
from wedding import config, database


def main() -> None:
    database.init()
    security.admin_password()  # al primo avvio crea il file con la password
    site = f"http://localhost:{config.PORT}"
    print(f"Sito:  {site}   Admin: {site}/admin", flush=True)
    ThreadingHTTPServer((config.HOST, config.PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
