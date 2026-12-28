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

PHOTO_SLOTS = {
    "copertina": "Copertina (orizzontale)",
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
    ("domande", "Domande frequenti", "area", "Una riga per domanda: domanda | risposta. Le vedono tutti, anche chi viene solo la sera."),
    ("contatti", "Contatti per gli invitati", "area", "Una riga per persona: nome | telefono. Compaiono i pulsanti per chiamare e scrivere su WhatsApp. "
                                                      "Se il numero non è italiano, scrivi anche il prefisso, per esempio +44."),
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
  name text not null default '', first_name text not null default '', plus_one integer not null default 0,
  attending integer, diet text not null default '', child integer not null default 0);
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
    "domande": "Si può dormire in zona? | Sì, a pochi minuti ci sono agriturismi e bed & breakfast.\n"
               "A che ora finisce la festa? | Si balla fino all'una.",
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
        add_column(con, "households", "evening", "integer not null default 0")
        add_column(con, "guests", "child", "integer not null default 0")
        add_column(con, "guests", "first_name", "text not null default ''")
        if not con.execute("select 1 from settings").fetchone():
            con.execute("insert into settings values (1, ?, 1)", (json.dumps(DEMO_SETTINGS),))
            import_households(con, DEMO_HOUSEHOLDS, demo=1)
        merge_places(con)


def add_column(con, table, column, kind):
    """Aggiorna i database creati dalle versioni precedenti."""
    if column not in [c["name"] for c in con.execute(f"pragma table_info({table})")]:
        con.execute(f"alter table {table} add column {column} {kind}")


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
            first, _, last = name.partition(" ")
            add_guest(con, cur.lastrowid, first, last, plus=name == "+1")
        count += 1
    return count


def add_guest(con, household_id, first="", last="", plus=False, child=False):
    first, last = ("", "") if plus else (first.strip()[:60], last.strip()[:60])
    con.execute("insert into guests (household_id, name, first_name, plus_one, child) values (?, ?, ?, ?, ?)",
                (household_id, f"{first} {last}".strip(), first, int(plus), int(child)))


def edit_guest(con, guest_id, first, last, child):
    first, last = first.strip()[:60], last.strip()[:60]
    if first:
        con.execute("update guests set name = ?, first_name = ?, child = ? where id = ? and not plus_one",
                    (f"{first} {last}".strip(), first, int(child), guest_id))


def create_household(con, form):
    """Dal modulo guidato: persone in nome_0, cognome_0, nome_1... Restituisce il messaggio da mostrare."""
    people = [(form.get(f"nome_{i}", "").strip(), form.get(f"cognome_{i}", "").strip()) for i in range(20)]
    children = [f"bambino_{i}" in form for i, p in enumerate(people) if p[0]]
    people = [p for p in people if p[0]]
    if not people:
        return "Scrivi almeno un nome"
    label = form.get("nome_nucleo", "").strip()
    if not label:
        firsts = [first for first, _ in people]
        if len(people) == 1:
            label = " ".join(people[0]).strip()
        elif form.get("tipo") == "famiglia" and people[0][1]:
            label = f"Famiglia {people[0][1]}"
        else:
            label = ", ".join(firsts[:-1]) + " e " + firsts[-1]
    known = {r["name"].casefold() for r in con.execute("select name from guests where name != ''")}
    twice = [name for name in (" ".join(p).strip() for p in people) if name.casefold() in known]
    cur = con.execute("insert into households (name, token, evening) values (?, ?, ?)",
                      (label[:120], new_token(), int(form.get("invito") == "sera")))
    for (first, last), child in zip(people, children):
        add_guest(con, cur.lastrowid, first, last, child=child)
    if form.get("accompagnatore"):
        add_guest(con, cur.lastrowid, plus=True)
    return f"Aggiunto: {label}" + (f". Attenzione, già in lista: {', '.join(twice)}" if twice else "")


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
        diet = form.get(f"dieta_{g['id']}", "").strip()[:300]
        name = form.get(f"nome_{g['id']}", "").strip()[:120] if g["plus_one"] else g["name"]
        if attending != 1:  # chi non viene non lascia dati alimentari
            diet = ""
        con.execute("update guests set attending = ?, diet = ?, name = ? where id = ?",
                    (attending, diet, name, g["id"]))
    con.execute("update households set message = ?, responded_at = datetime('now', 'localtime') where id = ?",
                (form.get("messaggio", "").strip()[:1000], household_id))


def photo(slot):
    path = PHOTOS / f"{slot}.jpg"
    return path if slot in PHOTO_SLOTS and path.exists() else None
