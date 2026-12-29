"""Conteggi ed elenchi ricavati dalle risposte, per l'area admin, il catering e gli sposi."""
import sqlite3
from typing import NamedTuple

EVENING_VALUES = (0, 1)  # prima chi viene tutto il giorno, poi chi viene solo la sera


class Need(NamedTuple):
    text: str
    people: int
    children: int


class CateringGroup(NamedTuple):
    evening: int
    coming: int
    children: int
    waiting: int
    needs: list[Need]


def totals(con: sqlite3.Connection) -> sqlite3.Row:
    return con.execute(
        "select count(*) invited, coalesce(sum(attending = 1), 0) coming, "
        "coalesce(sum(attending = 0), 0) declined, coalesce(sum(attending is null), 0) waiting from guests").fetchone()


def attendance(con: sqlite3.Connection, evening: int) -> sqlite3.Row:
    """Invitati, presenti e bambini presenti per un tipo di invito."""
    return con.execute(
        "select count(*) invited, coalesce(sum(attending = 1), 0) coming, "
        "coalesce(sum(attending = 1 and child), 0) children from guests g "
        "join households h on h.id = g.household_id where h.evening = ?", (evening,)).fetchone()


def dietary_needs(con: sqlite3.Connection) -> list[sqlite3.Row]:
    """Esigenze di chi viene, con il nome: solo per gli sposi."""
    return con.execute(
        "select g.name, g.diet, g.child, h.evening from guests g join households h on h.id = g.household_id "
        "where g.attending = 1 and g.diet != '' order by g.name").fetchall()


def all_guests(con: sqlite3.Connection) -> list[sqlite3.Row]:
    """Ogni persona con i dati del suo nucleo, nell'ordine in cui va stampata."""
    return con.execute(
        "select h.name household, h.evening, h.message, h.responded_at, g.* from guests g "
        "join households h on h.id = g.household_id "
        "order by h.evening, h.name collate nocase, h.id, g.id").fetchall()


def catering(con: sqlite3.Connection) -> list[CateringGroup]:
    """Per ogni tipo di invito: confermati, in attesa ed esigenze raggruppate. Mai i nomi."""
    guests = all_guests(con)
    groups = []
    for evening in EVENING_VALUES:
        group = [g for g in guests if g["evening"] == evening]
        coming = [g for g in group if g["attending"] == 1]
        groups.append(CateringGroup(
            evening=evening,
            coming=len(coming),
            children=sum(g["child"] for g in coming),
            waiting=sum(g["attending"] is None for g in group),
            needs=_group_needs(coming),
        ))
    return groups


def _group_needs(guests: list[sqlite3.Row]) -> list[Need]:
    """Unisce le esigenze scritte uguali, senza badare a maiuscole e spazi. Prima le più frequenti."""
    needs: dict[str, Need] = {}
    for guest in guests:
        text = " ".join(guest["diet"].split())
        if text:
            known = needs.get(text.casefold(), Need(text, 0, 0))
            needs[text.casefold()] = Need(known.text, known.people + 1, known.children + guest["child"])
    return sorted(needs.values(), key=lambda need: (-need.people, need.text.casefold()))
