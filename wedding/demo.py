"""Dati di esempio con cui parte un database nuovo, da eliminare prima di mandare i link veri."""
import json
import sqlite3

from wedding import households

SETTINGS = {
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
HOUSEHOLDS = """Famiglia Esempio: Marco Esempio, Anna Esempio, Giulia Esempio
Chiara Prova: Chiara Prova, +1
Nonna Teresa: Teresa Campione"""


def fill(con: sqlite3.Connection) -> None:
    con.execute("insert into settings values (1, ?, 1)", (json.dumps(SETTINGS),))
    households.import_list(con, HOUSEHOLDS, demo=True)


def clear(con: sqlite3.Connection) -> None:
    """Toglie solo gli esempi: quello che gli sposi hanno già inserito o salvato resta."""
    con.execute("delete from households where demo = 1")
    con.execute("update settings set data = '{}', demo = 0 where demo = 1")
