"""Le stesse liste di lists.py, come file CSV da aprire con Excel."""
import csv
import io
from collections.abc import Iterable

from pages.formatting import INVITES, UNNAMED_GUEST
from pages.lists import ANSWERS
from wedding import reports

BOM = "\ufeff"  # con questo Excel riconosce gli accenti
FORMULA_STARTS = ("=", "+", "-", "@")


def catering(con) -> str:
    rows = [("Invito", "Persone", "Di cui bambini", "Esigenze alimentari")]
    for group in reports.catering(con):
        label = INVITES[group.evening]
        rows.append((label, group.coming, group.children, "Totale confermati"))
        rows += [(label, need.people, need.children, need.text) for need in group.needs]
        if group.waiting:
            rows.append((label, group.waiting, "", "In attesa di risposta"))
    return _to_csv(rows)


def complete(con) -> str:
    rows = [("Nucleo", "Persona", "Bambino", "Invito", "Risposta", "Esigenze alimentari", "Messaggio", "Ultima risposta")]
    for guest in reports.all_guests(con):
        rows.append((
            guest["household"], guest["name"] or UNNAMED_GUEST, "Sì" if guest["child"] else "",
            INVITES[guest["evening"]], ANSWERS[guest["attending"]], guest["diet"], guest["message"],
            (guest["responded_at"] or "")[:16]))
    return _to_csv(rows)


def _to_csv(rows: Iterable[tuple]) -> str:
    """Separato da punto e virgola: Excel in italiano lo apre già diviso in colonne."""
    out = io.StringIO()
    csv.writer(out, delimiter=";").writerows([_safe(value) for value in row] for row in rows)
    return BOM + out.getvalue()


def _safe(value: object) -> str:
    """Un testo scritto da un invitato non deve mai essere eseguito come formula."""
    text = " ".join(str(value).split())
    return "'" + text if text.startswith(FORMULA_STARTS) else text
