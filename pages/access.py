"""Le uniche pagine visibili a chi non è invitato. Non citano il matrimonio e non usano file del sito."""
from html import escape as e

STYLE = (
    'body{font:16px/1.5 system-ui,sans-serif;color:#333;background:#fff;'
    'margin:0;min-height:100vh;display:grid;place-content:center;padding:16px}'
    'form{display:grid;gap:12px;width:min(300px,85vw)}'
    'input,button{font:inherit;padding:11px;border:1px solid #888;border-radius:6px;width:100%;box-sizing:border-box}'
    'button{background:#333;color:#fff}')


def _bare_page(title: str, body: str) -> str:
    return (
        f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{title}</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">'
        f'<link rel="icon" href="data:,"><style>{STYLE}</style></head><body>{body}</body></html>')


def not_found() -> str:
    return _bare_page("Pagina non trovata", "<p>Pagina non trovata.</p>")


def error() -> str:
    return _bare_page("Errore", "<p>Qualcosa non ha funzionato. Riprova tra qualche minuto.</p>")


def login(error: str = "") -> str:
    return _bare_page("Accesso", (
        '<form method="post" action="/admin/login"><label for="password">Password</label>'
        '<input id="password" name="password" type="password" autocomplete="current-password" required autofocus>'
        f'<button>Entra</button><div role="alert">{e(error)}</div></form>'))
