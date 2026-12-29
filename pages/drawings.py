"""Disegni vettoriali ad acquerello inseriti nelle pagine.

I colori li dà static/css/site.css: "wash" è una macchia malva, "leaf" una verde, "line" il tratto a penna.
"""
import re

# Va messo una volta sola nella pagina. Rende irregolari bordi e intensità delle macchie, come un acquerello.
WATERCOLOR = (
    '<svg class="defs" width="0" height="0" aria-hidden="true">'
    '<filter id="watercolor" x="-20%" y="-20%" width="140%" height="140%">'
    '<feTurbulence type="fractalNoise" baseFrequency=".045" numOctaves="3" seed="4" result="noise"/>'
    '<feDisplacementMap in="SourceGraphic" in2="noise" scale="5" result="uneven"/>'
    '<feColorMatrix in="noise" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.6 0 0 0 .1" result="density"/>'
    '<feComposite in="uneven" in2="density" operator="in"/></filter></svg>')

# --- lista nozze ----------------------------------------------------------

# Visto dall'alto, con la punta in su: la stessa sagoma serve per il colore e per il contorno.
_AIRPLANE_SHAPE = (
    "M0-54C4.6-50 6.4-41 6.4-31V-13L51 17C53 18.6 53.4 21.5 52.6 25L6.2 11.5 4.6 36 19 46.5"
    "C20 47.5 20.2 49.5 19.7 51.5L0 46.5-19.7 51.5C-20.2 49.5-20 47.5-19 46.5L-4.6 36-6.2 11.5-52.6 25"
    "C-53.4 21.5-53 18.6-51 17L-6.4-13V-31C-6.4-41-4.6-50 0-54Z")

AIRPLANE = (
    '<svg class="drawing airplane" viewBox="0 0 300 130" aria-hidden="true">'
    f'<defs><path id="airplane-shape" d="{_AIRPLANE_SHAPE}"/></defs>'
    '<path class="line trail" d="M8 104C44 122 92 118 112 88 126 66 104 46 90 62 76 80 108 104 150 92 176 85 196 76 214 66"/>'
    '<g transform="translate(246 48) rotate(62) scale(.82)"><g transform="translate(2 2)">'
    '<use class="wash" href="#airplane-shape"/></g>'
    '<use class="tint" href="#airplane-shape"/><use class="line" href="#airplane-shape"/></g></svg>')


# --- momenti del programma ------------------------------------------------

def _moment(content: str) -> str:
    return f'<svg class="drawing moment" viewBox="0 0 80 80" aria-hidden="true">{content}</svg>'


_GLASS = (
    '<path class="wash" d="M-7.4-15C-6.8-6-4 .5 0 3 4 .5 6.8-6 7.4-15Z"/>'
    '<path class="line" d="M-7-29C-8.5-12-5 0 0 3 5 0 8.5-12 7-29ZM-7.4-15C-3-13.5 3-16.5 7.4-15M0 3V25M-8 26.500C-4 24.5 4 24.5 8 26.5"/>')
TOAST = _moment(
    f'<g transform="translate(23 46) rotate(15)">{_GLASS}</g><g transform="translate(57 46) rotate(-15)">{_GLASS}</g>'
    '<path class="line" d="M40 13V6M32.5 14 29 8M47.5 14 51 8"/>')

RINGS = _moment(
    '<path class="wash" d="M30 32a16 16 0 1 0 .1 0ZM30 36a12 12 0 1 1-.1 0Z"/>'
    '<path class="wash" d="M51 32a16 16 0 1 0 .1 0ZM51 36a12 12 0 1 1-.1 0Z"/>'
    '<circle class="line" cx="30" cy="48" r="16"/><circle class="line" cx="30" cy="48" r="12"/>'
    '<circle class="line" cx="51" cy="48" r="16"/><circle class="line" cx="51" cy="48" r="12"/>'
    '<path class="leaf" d="M43 21 47 15H55L59 21 51 31Z"/>'
    '<path class="line" d="M43 21 47 15H55L59 21 51 31ZM43 21H59M47.5 21 51 31 54.5 21 51 15Z"/>')

_CLOCHE = (
    '<path class="wash" d="M14 54C14 36 26 27 40 27S66 36 66 54Z"/>'
    '<path class="line" d="M14 54C14 36 26 27 40 27S66 36 66 54M8 54H72M12 54C13 59 17 60.5 21 60.500H59C63 60.5 67 59 68 54'
    'M21 48C22 40.5 26.5 35.5 33 33.5"/><circle class="line" cx="40" cy="23.5" r="3.5"/>')
_SMALL_NOTES = (
    '<ellipse class="wash" cx="57" cy="20" rx="4" ry="3.2"/><ellipse class="wash" cx="68" cy="17" rx="4" ry="3.2"/>'
    '<ellipse class="line" cx="57" cy="20" rx="3.6" ry="2.8"/><ellipse class="line" cx="68" cy="17" rx="3.6" ry="2.8"/>'
    '<path class="line" d="M60.6 19.500V6L71.6 3V16.500M60.6 9.5 71.6 6.5"/>')
_TWIG = (
    '<path class="leaf" d="M57 21C52 19 51 14 53 11 57 12 59 17 57 21ZM62 14C59 10 60 5 63 3 66 6 65 11 62 14ZM61 18C64 13 69 12 72 14 70 18 65 20 61 18Z"/>'
    '<path class="line" d="M52 29C55 24 59 18 62 12M57 21C52 19 51 14 53 11 57 12 59 17 57 21ZM62 14C59 10 60 5 63 3 66 6 65 11 62 14Z'
    'M61 18C64 13 69 12 72 14 70 18 65 20 61 18Z"/>')
BUFFET = _moment(_CLOCHE)
GARDEN_BUFFET = _moment(_CLOCHE + _TWIG)
EVENING_BUFFET = _moment(_CLOCHE + _SMALL_NOTES)

DINNER = _moment(
    '<circle class="wash" cx="40" cy="41" r="19"/><circle class="line" cx="40" cy="41" r="19"/>'
    '<circle class="line" cx="40" cy="41" r="12.5"/>'
    '<path class="line" d="M7 20V30C7 36 15 36 15 30V20M11 20V62M71 62V20C66 24 64.5 35 66 43H71"/>'
    '<path class="leaf" d="M34 46C34 38 40 34 46 35 46 42 41 47 34 46Z"/>'
    '<path class="line" d="M34 46C34 38 40 34 46 35 46 42 41 47 34 46ZM32 48 41 40"/>')

CAKE = _moment(
    '<path class="wash" d="M17 48H63V63H17ZM25 34H55V48H25ZM32 22H48V34H32Z"/>'
    '<path class="line" d="M17 63V50C17 48.5 18 48 19 48H61C62 48 63 48.5 63 50V63M25 48V36C25 34.5 26 34 27 34H53C54 34 55 34.5 55 36V48'
    'M32 34V24C32 22.5 33 22 34 22H46C47 22 48 22.5 48 24V34M10 63H70M16 67.500H64'
    'M17 52C19 56 23 56 25 52 27 56 31 56 33 52 35 56 38 56 40 52 42 56 45 56 47 52 49 56 53 56 55 52 57 56 61 56 63 52'
    'M25 38C27 41 30 41 32 38 34 41 38 41 40 38 42 41 46 41 48 38 50 41 53 41 55 38"/>'
    '<path class="wash" d="M40 19C34 15 33 11 35.5 9 37.5 7.5 39.5 9 40 11 40.5 9 42.5 7.5 44.5 9 47 11 46 15 40 19Z"/>'
    '<path class="line" d="M40 19C34 15 33 11 35.5 9 37.5 7.5 39.5 9 40 11 40.5 9 42.5 7.5 44.5 9 47 11 46 15 40 19Z"/>')

MUSIC = _moment(
    '<path class="wash" d="M32 26 60 18V27L32 35Z"/>'
    '<ellipse class="wash" cx="25" cy="58" rx="8" ry="6"/><ellipse class="wash" cx="53" cy="50" rx="8" ry="6"/>'
    '<ellipse class="line" cx="25" cy="58" rx="7.5" ry="5.5" transform="rotate(-18 25 58)"/>'
    '<ellipse class="line" cx="53" cy="50" rx="7.5" ry="5.5" transform="rotate(-18 53 50)"/>'
    '<path class="line" d="M32 56V26L60 18V48M32 35 60 27"/>')

NIGHT = _moment(
    '<path class="wash" d="M42 14A27 27 0 1 0 66 52 23 23 0 0 1 42 14Z"/>'
    '<path class="line" d="M42 14A27 27 0 1 0 66 52 23 23 0 0 1 42 14Z"/>'
    '<path class="leaf" d="M60 18C61 24 62 25 68 26 62 27 61 28 60 34 59 28 58 27 52 26 58 25 59 24 60 18Z"/>'
    '<path class="line" d="M60 18C61 24 62 25 68 26 62 27 61 28 60 34 59 28 58 27 52 26 58 25 59 24 60 18ZM71 38V44M68 41H74M53 39.500V43.500M51 41.500H55"/>')

FLOWER = _moment(
    '<path class="wash" d="M40 32C30 30 28 18 36 13 44 12 48 24 40 32ZM40 32C44 22 56 21 60 29 60 37 48 40 40 32Z'
    'M40 32C50 35 51 47 43 51 35 51 32 40 40 32ZM40 32C36 41 24 42 20 34 21 26 32 24 40 32Z"/>'
    '<path class="line" d="M40 32C30 30 28 18 36 13 44 12 48 24 40 32ZM40 32C44 22 56 21 60 29 60 37 48 40 40 32Z'
    'M40 32C50 35 51 47 43 51 35 51 32 40 40 32ZM40 32C36 41 24 42 20 34 21 26 32 24 40 32ZM42 51C42 58 40 64 36 70"/>'
    '<path class="leaf" d="M39 63C44 56 52 56 56 59 53 65 45 67 39 63Z"/><path class="line" d="M39 63C44 56 52 56 56 59 53 65 45 67 39 63Z"/>')

# Disegno, inizio di una parola nel titolo e, se serve, di una nella descrizione. Vale la prima riga adatta.
_MOMENTS = (
    (CAKE, "tort", ""),
    (RINGS, r"cerimoni|rito\b|messa\b|promess", ""),
    (NIGHT, r"conclusion|fine\b|salut|chiusur|buonanotte", ""),
    (EVENING_BUFFET, "buffet|rinfresc", "dj|ball|danz"),
    (GARDEN_BUFFET, "(?:buffet|rinfresc).* giardin", ""),
    (BUFFET, "buffet|rinfresc|antipast", ""),
    (TOAST, "arriv|accoglien|benvenut|aperitiv|brindis|cocktail|drink", ""),
    (DINNER, "cena|cenone|pranz", ""),
    (MUSIC, "dj|ball|danz|music|fest|serata", ""),
)


def moment(title: str, description: str) -> str:
    """Il disegno adatto a un momento del programma, scelto dalle parole. Un fiore se nessuna è riconosciuta."""
    for drawing, in_title, in_description in _MOMENTS:
        if _has_word(in_title, title) and (not in_description or _has_word(in_description, description)):
            return drawing
    return FLOWER


def _has_word(beginnings: str, text: str) -> bool:
    return bool(re.search(rf"\b(?:{beginnings})", text, re.IGNORECASE))
