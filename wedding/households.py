"""Nuclei e invitati.

Un nucleo è un gruppo di persone che riceve un unico link personale e risponde insieme.
"""
import re
import secrets
import sqlite3

MAX_PEOPLE = 20  # persone nel modulo "Nuovo invito"
MAX_NAME = 60
MAX_FULL_NAME = 120
MAX_DIET = 300
MAX_MESSAGE = 1000

ANSWERS = {"si": 1, "no": 0}


# --- lettura --------------------------------------------------------------

def by_token(con: sqlite3.Connection, token: str) -> sqlite3.Row | None:
    if not token:
        return None
    return con.execute("select * from households where token = ?", (token,)).fetchone()


def all_by_name(con: sqlite3.Connection) -> list[sqlite3.Row]:
    return con.execute("select * from households order by name collate nocase").fetchall()


def guests_of(con: sqlite3.Connection, household_id: int) -> list[sqlite3.Row]:
    return con.execute("select * from guests where household_id = ? order by id", (household_id,)).fetchall()


# --- creazione ------------------------------------------------------------

def new_token() -> str:
    return secrets.token_urlsafe(18)  # 144 bit: impossibile da indovinare


def create(con: sqlite3.Connection, name: str, *, evening: bool = False, demo: bool = False) -> int:
    cursor = con.execute("insert into households (name, token, demo, evening) values (?, ?, ?, ?)",
                         (name[:MAX_FULL_NAME], new_token(), int(demo), int(evening)))
    return cursor.lastrowid


def create_from_form(con: sqlite3.Connection, form: dict[str, str]) -> str:
    """Dal modulo guidato, con le persone in nome_0, cognome_0, nome_1... Restituisce il messaggio da mostrare."""
    people = _people_in(form)
    if not people:
        return "Scrivi almeno un nome"
    name = form.get("nome_nucleo", "").strip() or _default_name(people, form.get("tipo") == "famiglia")
    duplicates = _already_invited(con, [f"{first} {last}".strip() for first, last, _ in people])

    household_id = create(con, name, evening=form.get("invito") == "sera")
    for first, last, child in people:
        add_guest(con, household_id, first, last, child=child)
    if form.get("accompagnatore"):
        add_plus_one(con, household_id)

    warning = f". Attenzione, già in lista: {', '.join(duplicates)}" if duplicates else ""
    return f"Aggiunto: {name}{warning}"


def _people_in(form: dict[str, str]) -> list[tuple[str, str, bool]]:
    """Nome, cognome e se è un bambino. Le righe senza nome vengono saltate."""
    rows = ((form.get(f"nome_{i}", "").strip(), form.get(f"cognome_{i}", "").strip(), f"bambino_{i}" in form)
            for i in range(MAX_PEOPLE))
    return [row for row in rows if row[0]]


def _default_name(people: list[tuple[str, str, bool]], family: bool) -> str:
    first, last, _ = people[0]
    if len(people) == 1:
        return f"{first} {last}".strip()
    if family and last:
        return f"Famiglia {last}"
    names = [person[0] for person in people]
    return ", ".join(names[:-1]) + " e " + names[-1]


def _already_invited(con: sqlite3.Connection, names: list[str]) -> list[str]:
    known = {row["name"].casefold() for row in con.execute("select name from guests where name != ''")}
    return [name for name in names if name.casefold() in known]


def import_list(con: sqlite3.Connection, text: str, *, evening: bool = False, demo: bool = False) -> int:
    """Una riga per nucleo: 'Nome nucleo: persona, persona, +1'. Restituisce quanti nuclei ha creato."""
    count = 0
    for line in text.splitlines():
        label, colon, people = line.strip().partition(":")
        names = [name.strip() for name in re.split(r"[,;]", people if colon else label) if name.strip()]
        label = label.strip()
        if not label or not names:
            continue
        household_id = create(con, label, evening=evening, demo=demo)
        for name in names:
            if name == "+1":
                add_plus_one(con, household_id)
            else:
                first, _, last = name.partition(" ")
                add_guest(con, household_id, first, last)
        count += 1
    return count


# --- modifica di un nucleo ------------------------------------------------

def rename(con: sqlite3.Connection, household_id: str, name: str) -> None:
    name = name.strip()[:MAX_FULL_NAME]
    if name:
        con.execute("update households set name = ? where id = ?", (name, household_id))


def renew_link(con: sqlite3.Connection, household_id: str) -> None:
    """Il link precedente smette subito di funzionare."""
    con.execute("update households set token = ? where id = ?", (new_token(), household_id))


def toggle_evening(con: sqlite3.Connection, household_id: str) -> None:
    con.execute("update households set evening = 1 - evening where id = ?", (household_id,))


def delete(con: sqlite3.Connection, household_id: str) -> None:
    con.execute("delete from households where id = ?", (household_id,))


# --- modifica delle persone -----------------------------------------------

def add_guest(con: sqlite3.Connection, household_id: int | str, first: str, last: str = "", *, child: bool = False) -> None:
    """Non fa nulla se manca il nome o se il nucleo non esiste."""
    first, last = first.strip()[:MAX_NAME], last.strip()[:MAX_NAME]
    if first:
        con.execute("insert into guests (household_id, name, first_name, child) select id, ?, ?, ? from households where id = ?",
                    (f"{first} {last}".strip(), first, int(child), household_id))


def add_plus_one(con: sqlite3.Connection, household_id: int | str) -> None:
    """Accompagnatore: il nome lo scriverà l'invitato."""
    con.execute("insert into guests (household_id, plus_one) select id, 1 from households where id = ?", (household_id,))


def edit_guest(con: sqlite3.Connection, guest_id: str, first: str, last: str, *, child: bool) -> None:
    first, last = first.strip()[:MAX_NAME], last.strip()[:MAX_NAME]
    if first:
        con.execute("update guests set name = ?, first_name = ?, child = ? where id = ? and not plus_one",
                    (f"{first} {last}".strip(), first, int(child), guest_id))


def remove_guest(con: sqlite3.Connection, guest_id: str) -> None:
    con.execute("delete from guests where id = ?", (guest_id,))


# --- risposta degli invitati ----------------------------------------------

def save_rsvp(con: sqlite3.Connection, household_id: int, form: dict[str, str]) -> None:
    """Si parte dalle persone del nucleo nel database: gli id di altri nuclei nel modulo vengono ignorati."""
    for guest in guests_of(con, household_id):
        gid = guest["id"]
        attending = ANSWERS.get(form.get(f"presenza_{gid}"))
        # chi non viene non lascia dati alimentari
        diet = form.get(f"dieta_{gid}", "").strip()[:MAX_DIET] if attending else ""
        # solo l'accompagnatore può scrivere il proprio nome
        name = form.get(f"nome_{gid}", "").strip()[:MAX_FULL_NAME] if guest["plus_one"] else guest["name"]
        con.execute("update guests set attending = ?, diet = ?, name = ? where id = ?", (attending, diet, name, gid))
    con.execute("update households set message = ?, responded_at = datetime('now', 'localtime') where id = ?",
                (form.get("messaggio", "").strip()[:MAX_MESSAGE], household_id))
