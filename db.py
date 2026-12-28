"""Dati del sito: SQLite in locale, dentro data/ (cartella esclusa da git)."""
import json
import os
import re
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DATA = Path(os.environ.get("WEDDING_DATA", Path(__file__).parent / "data"))
PHOTOS = DATA / "foto"

MENUS = ["Classico", "Vegetariano", "Vegano", "Bambino"]
PHOTO_SLOTS = {
    "copertina": "Copertina (verticale)",
    "sposi1": "Noi due, foto grande (verticale)",
    "sposi2": "Noi due, foto piccola (quadrata)",
    "location": "Location (orizzontale)",
}

# chiave, etichetta, tipo di campo, aiuto
FIELDS = [
    ("nome1", "Primo nome", "text", ""),
    ("nome2", "Secondo nome", "text", ""),
    ("data", "Data del matrimonio", "date", ""),
    ("scadenza", "Conferme entro il", "date", "Dopo questo giorno le risposte non si possono più modificare."),
    ("messaggio", "Messaggio di benvenuto", "area", ""),
    ("luogo_nome", "Nome della location", "text", ""),
    ("luogo_indirizzo", "Indirizzo", "text", "Il link a Maps si crea da solo da qui."),
    ("note_luogo", "Parcheggio, navetta, pernottamento", "area", ""),
    ("programma", "Programma per chi viene tutto il giorno", "area", "Una riga per momento: ora | titolo | descrizione"),
    ("programma_sera", "Programma per chi viene solo la sera", "area", "Chi è invitato solo la sera vede unicamente questo. Se è vuoto, non vede nessun programma."),
    ("storia", "La vostra storia", "area", "Vai a capo per iniziare un nuovo paragrafo."),
    ("regalo", "Testo lista nozze", "area", ""),
    ("intestatario", "Intestatario del conto", "text", ""),
    ("iban", "IBAN", "text", ""),
    ("contatti", "Contatti per gli invitati", "text", ""),
]

SCHEMA = """
create table if not exists settings (id integer primary key check (id = 1), data text not null, demo integer not null default 0);
create table if not exists households (
  id integer primary key, name text not null, token text not null unique,
  message text not null default '', responded_at text, demo integer not null default 0,
  evening integer not null default 0);
create table if not exists guests (
  id integer primary key,
  household_id integer not null references households(id) on delete cascade,
  name text not null default '', plus_one integer not null default 0,
  attending integer, menu text not null default 'Classico', diet text not null default '');
create index if not exists guests_household on guests(household_id);
"""

DEMO_SETTINGS = {
    "nome1": "Sofia", "nome2": "Lorenzo", "data": "2027-09-18", "scadenza": "2027-07-31",
    "messaggio": "Ci sposiamo in campagna, a fine estate, con le persone a cui vogliamo bene.",
    "luogo_nome": "Casale degli Ulivi", "luogo_indirizzo": "Strada dei Colli 12, Borgo Esempio",
    "note_luogo": "Il parcheggio è all'ingresso del casale. Dopo il tramonto rinfresca: portate qualcosa per coprire le spalle.",
    "programma": "15:30 | Arrivo degli ospiti | Un bicchiere fresco all'ombra degli ulivi\n"
                 "16:00 | Cerimonia | Prendete posto dove preferite\n"
                 "17:30 | Aperitivo in giardino | Tra gli ulivi, con musica dal vivo\n"
                 "20:00 | Cena | Lunghe tavolate sotto le luci\n"
                 "22:30 | Taglio della torta | E poi si balla",
    "programma_sera": "19:30 | Buffet della sera | Con il taglio della torta",
    "storia": "Ci siamo conosciuti a una cena tra amici, seduti ai due capi opposti del tavolo. A fine serata eravamo gli ultimi rimasti a parlare.\n\n"
              "Da allora ci sono stati due traslochi, molti viaggi e un ulivo in vaso che resiste a tutto. Ora manca solo la festa.",
    "regalo": "Avervi con noi è già un regalo. Se volete farci un pensiero, ci aiuterete a partire per il viaggio di nozze.",
    "intestatario": "Sofia e Lorenzo", "iban": "IT60 X054 2811 1010 0000 0123 456", "contatti": "",
}
DEMO_HOUSEHOLDS = """Famiglia Esempio: Marco Esempio, Anna Esempio, Giulia Esempio
Chiara Prova: Chiara Prova, +1
Nonna Teresa: Teresa Campione"""


def new_token():
    return secrets.token_urlsafe(18)  # 144 bit: impossibile da indovinare


@contextmanager
def connect():
    con = sqlite3.connect(DATA / "wedding.db", timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("pragma foreign_keys = on")
    try:
        with con:
            yield con
    finally:
        con.close()


def init():
    PHOTOS.mkdir(parents=True, exist_ok=True)
    os.chmod(DATA, 0o700)
    with connect() as con:
        con.executescript(SCHEMA)
        if "evening" not in [c["name"] for c in con.execute("pragma table_info(households)")]:
            con.execute("alter table households add column evening integer not null default 0")
        if not con.execute("select 1 from settings").fetchone():
            con.execute("insert into settings values (1, ?, 1)", (json.dumps(DEMO_SETTINGS),))
            import_households(con, DEMO_HOUSEHOLDS, demo=1)
        merge_places(con)


def merge_places(con):
    """Le prime versioni avevano due luoghi separati: ora è uno solo."""
    data = json.loads(con.execute("select data from settings").fetchone()["data"])
    if "festa_nome" not in data:
        return
    for part in ("nome", "indirizzo"):
        ceremony, party = data.pop(f"cerimonia_{part}", ""), data.pop(f"festa_{part}", "")
        data.setdefault(f"luogo_{part}", party or ceremony)
    con.execute("update settings set data = ?", (json.dumps(data),))


def settings(con):
    row = con.execute("select data, demo from settings").fetchone()
    data = {key: "" for key, *_ in FIELDS}
    data.update(json.loads(row["data"]))
    data["demo"] = row["demo"]
    return data


def save_settings(con, form):
    data = {key: form.get(key, "").replace("\r\n", "\n").strip()[:4000] for key, *_ in FIELDS}
    con.execute("update settings set data = ?, demo = 0", (json.dumps(data),))


def clear_demo(con):
    con.execute("delete from households where demo = 1")
    con.execute("update settings set data = '{}', demo = 0 where demo = 1")


def import_households(con, text, demo=0, evening=0):
    """Una riga per nucleo: 'Nome nucleo: persona, persona, +1'. Restituisce quanti nuclei ha creato."""
    count = 0
    for line in text.splitlines():
        label, colon, people = line.strip().partition(":")
        names = [n.strip() for n in re.split(r"[,;]", people if colon else label) if n.strip()]
        label = label.strip()
        if not label or not names:
            continue
        cur = con.execute("insert into households (name, token, demo, evening) values (?, ?, ?, ?)",
                          (label[:120], new_token(), demo, int(evening)))
        for name in names:
            add_guest(con, cur.lastrowid, name)
        count += 1
    return count


def add_guest(con, household_id, name):
    plus = name.strip() == "+1"
    con.execute("insert into guests (household_id, name, plus_one) values (?, ?, ?)",
                (household_id, "" if plus else name.strip()[:120], int(plus)))


def household_by_token(con, token):
    if not token:
        return None
    return con.execute("select * from households where token = ?", (token,)).fetchone()


def guests_of(con, household_id):
    return con.execute("select * from guests where household_id = ? order by id", (household_id,)).fetchall()


def save_rsvp(con, household_id, form):
    """Si parte dalle persone del nucleo nel database: id di altri nuclei nel modulo vengono ignorati."""
    for g in guests_of(con, household_id):
        answer = form.get(f"presenza_{g['id']}")
        attending = {"si": 1, "no": 0}.get(answer)
        menu = form.get(f"menu_{g['id']}", "")
        diet = form.get(f"dieta_{g['id']}", "").strip()[:300]
        name = form.get(f"nome_{g['id']}", "").strip()[:120] if g["plus_one"] else g["name"]
        if attending != 1:  # chi non viene non lascia dati alimentari
            menu, diet = "Classico", ""
        con.execute("update guests set attending = ?, menu = ?, diet = ?, name = ? where id = ?",
                    (attending, menu if menu in MENUS else "Classico", diet, name, g["id"]))
    con.execute("update households set message = ?, responded_at = datetime('now', 'localtime') where id = ?",
                (form.get("messaggio", "").strip()[:1000], household_id))


def photo(slot):
    path = PHOTOS / f"{slot}.jpg"
    return path if slot in PHOTO_SLOTS and path.exists() else None
