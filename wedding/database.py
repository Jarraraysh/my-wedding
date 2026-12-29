"""Connessione a SQLite, tabelle e aggiornamento dei database creati da versioni precedenti."""
import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from wedding import config, demo

SCHEMA = """
create table if not exists settings (
  id integer primary key check (id = 1),
  data text not null,
  demo integer not null default 0
);
create table if not exists households (
  id integer primary key,
  name text not null,
  token text not null unique,
  message text not null default '',
  responded_at text,
  demo integer not null default 0,
  evening integer not null default 0
);
create table if not exists guests (
  id integer primary key,
  household_id integer not null references households(id) on delete cascade,
  name text not null default '',
  first_name text not null default '',
  plus_one integer not null default 0,
  attending integer,                    -- 1 viene, 0 non viene, null non ha risposto
  diet text not null default '',
  child integer not null default 0
);
create index if not exists guests_household on guests(household_id);
"""


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """Una transazione: conferma tutto alla fine, annulla tutto in caso di errore."""
    con = sqlite3.connect(config.DATABASE, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("pragma foreign_keys = on")
    try:
        with con:
            yield con
    finally:
        con.close()


def init() -> None:
    """Prepara cartelle e tabelle. Si può richiamare a ogni avvio. Un database nuovo parte con dati di esempio."""
    config.PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(config.DATA_DIR, 0o700)
    with connect() as con:
        con.executescript(SCHEMA)
        _migrate(con)
        if not con.execute("select 1 from settings").fetchone():
            demo.fill(con)


def _migrate(con: sqlite3.Connection) -> None:
    _add_column(con, "households", "evening", "integer not null default 0")
    _add_column(con, "guests", "child", "integer not null default 0")
    _add_column(con, "guests", "first_name", "text not null default ''")
    _merge_places(con)


def _add_column(con: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    if column not in [c["name"] for c in con.execute(f"pragma table_info({table})")]:
        con.execute(f"alter table {table} add column {column} {definition}")


def _merge_places(con: sqlite3.Connection) -> None:
    """Le prime versioni avevano due luoghi, cerimonia e festa: ora è uno solo."""
    row = con.execute("select data from settings").fetchone()
    data = json.loads(row["data"]) if row else {}
    if "festa_nome" not in data:
        return
    for part in ("nome", "indirizzo"):
        ceremony, party = data.pop(f"cerimonia_{part}", ""), data.pop(f"festa_{part}", "")
        data.setdefault(f"luogo_{part}", party or ceremony)
    con.execute("update settings set data = ?", (json.dumps(data),))
