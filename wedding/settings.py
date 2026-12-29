"""Informazioni del sito compilate dagli sposi: nomi, data, luogo, programma, lista nozze."""
import json
import sqlite3
from datetime import date
from typing import NamedTuple

MAX_LENGTH = 4000


class Field(NamedTuple):
    key: str
    label: str
    kind: str  # text, date oppure area
    hint: str = ""


FIELDS = (
    Field("nome1", "Primo nome", "text"),
    Field("nome2", "Secondo nome", "text"),
    Field("data", "Data del matrimonio", "date"),
    Field("scadenza", "Conferme entro il", "date", "Dopo questo giorno le risposte non si possono più modificare."),
    Field("messaggio", "Messaggio di benvenuto", "area"),
    Field("luogo_nome", "Nome della location", "text"),
    Field("luogo_indirizzo", "Indirizzo", "text", "Il link a Maps si crea da solo da qui."),
    Field("note_luogo", "Parcheggio, navetta, pernottamento", "area"),
    Field("programma", "Programma per chi viene tutto il giorno", "area",
          "Una riga per momento: ora | titolo | descrizione. Il disegno accanto si sceglie da solo dalle parole del titolo: "
          "arrivo, aperitivo, cerimonia, buffet, cena, torta, musica, conclusione. Per le altre compare un fiore."),
    Field("programma_sera", "Programma per chi viene solo la sera", "area",
          "Chi è invitato solo la sera vede unicamente questo. Se è vuoto, non vede nessun programma."),
    Field("storia", "La vostra storia", "area", "Vai a capo per iniziare un nuovo paragrafo."),
    Field("regalo", "Testo lista nozze", "area"),
    Field("intestatario", "Intestatario del conto", "text"),
    Field("iban", "IBAN", "text"),
    Field("domande", "Domande frequenti", "area",
          "Una riga per domanda: domanda | risposta. Le vedono tutti, anche chi viene solo la sera."),
    Field("contatti", "Contatti per gli invitati", "area",
          "Una riga per persona: nome | telefono. Compaiono i pulsanti per chiamare e scrivere su WhatsApp. "
          "Se il numero non è italiano, scrivi anche il prefisso, per esempio +44."),
)


def load(con: sqlite3.Connection) -> dict:
    """Tutti i campi, vuoti se non compilati, più 'demo' (1 finché i dati sono di esempio)."""
    row = con.execute("select data, demo from settings").fetchone()
    return {field.key: "" for field in FIELDS} | json.loads(row["data"]) | {"demo": row["demo"]}


def save(con: sqlite3.Connection, form: dict[str, str]) -> None:
    data = {field.key: form.get(field.key, "").replace("\r\n", "\n").strip()[:MAX_LENGTH] for field in FIELDS}
    con.execute("update settings set data = ?, demo = 0", (json.dumps(data),))


# --- lettura delle informazioni -------------------------------------------

def parse_date(text: str) -> date | None:
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def split_rows(text: str, columns: int) -> list[list[str]]:
    """Righe 'uno | due | tre', sempre con lo stesso numero di colonne. Salta quelle senza la prima."""
    lines = ([part.strip() for part in line.split("|", columns - 1)] for line in text.splitlines())
    return [parts + [""] * (columns - len(parts)) for parts in lines if parts[0]]


def programme(info: dict, evening: bool) -> list[list[str]]:
    """Momenti della giornata come [ora, titolo, descrizione], solo quelli che questo invitato può vedere."""
    return split_rows(info["programma_sera" if evening else "programma"], 3)


def couple(info: dict) -> str:
    return " e ".join(name for name in (info["nome1"], info["nome2"]) if name)


def place(info: dict) -> str:
    return ", ".join(part for part in (info["luogo_nome"], info["luogo_indirizzo"]) if part)


def rsvp_closed(info: dict, today: date) -> bool:
    deadline = parse_date(info["scadenza"])
    return bool(deadline and today > deadline)
