"""Struttura comune delle pagine e piccoli elementi usati in più punti."""
from html import escape as e

from wedding import photos

CHILD_TAG = '<b class="tag">bambino</b>'


def page(title: str, body: str, *, styles: tuple[str, ...], script: str) -> str:
    """styles e script sono nomi di file in static/css e static/js. Lo stile di base c'è sempre."""
    links = "".join(f'<link rel="stylesheet" href="/static/css/{name}.css">' for name in ("base", *styles))
    return (
        f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{e(title)}</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">'
        '<link rel="icon" href="data:,">'
        f'{links}<script src="/static/js/{script}.js" defer></script></head><body>{body}</body></html>')


def paragraphs(text: str) -> str:
    return "".join(f"<p>{e(line.strip())}</p>" for line in text.splitlines() if line.strip())


def picture(slot: str, alt: str, fallback: str) -> str:
    """La foto caricata dall'admin, oppure fallback finché manca."""
    path = photos.find(slot)
    if not path:
        return fallback
    version = int(path.stat().st_mtime)  # cambia con la foto, così il browser non mostra quella vecchia
    return f'<img src="/foto/{slot}?v={version}" alt="{e(alt)}">'


def flowers(css: str, name: str = "rosa") -> str:
    """Fiori ricavati dall'invito, solo decorativi."""
    return f'<img class="{css}" src="/static/img/{name}.webp" alt="">'
