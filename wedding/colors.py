"""I colori del sito, letti dal file che li definisce: static/css/colors.css."""
import re
from typing import NamedTuple

from wedding import config

FILE = config.STATIC_DIR / "css" / "colors.css"

# Un gruppo: /* === Nome === */   Un colore: /* Nome | Punto: uso; Punto: uso */ --variabile: codice;
_ENTRY = re.compile(
    r"/\* === (?P<group>[^*]+?) === \*/"
    r"|/\*\s*(?P<name>[^|*]+?)\s*\|\s*(?P<uses>[^*]+?)\s*\*/\s*--(?P<variable>[\w-]+)\s*:\s*(?P<code>[^;]+);")


class Color(NamedTuple):
    name: str
    variable: str
    code: str
    uses: list[tuple[str, str]]  # punto del sito, cosa colora


def groups() -> list[tuple[str, list[Color]]]:
    """Riletto ogni volta: una modifica al file si vede subito, senza riavviare."""
    found: list[tuple[str, list[Color]]] = []
    for entry in _ENTRY.finditer(FILE.read_text(encoding="utf-8")):
        if entry["group"]:
            found.append((entry["group"], []))
            continue
        uses = [use.partition(":") for use in entry["uses"].split(";")]
        color = Color(entry["name"], entry["variable"], entry["code"].strip(),
                      [(place.strip(), what.strip()) for place, _, what in uses])
        if not found:
            found.append(("Colori", []))
        found[-1][1].append(color)
    return found
