# Sito del matrimonio (bozza locale)

Serve solo Python 3, senza installare altro.

    PORT=8090 python3 server.py

- Sito: http://localhost:8090 (senza link personale risponde "Pagina non trovata")
- Admin: http://localhost:8090/admin, password in `data/password-admin.txt`
- Test: `python3 -m unittest`

Database, foto e password stanno in `data/`, esclusa da git: non va mai caricata su GitHub.
Per ripartire da zero, ferma il server e cancella `data/`.

| File | Contenuto |
|---|---|
| `server.py` | avvio |
| `web/app.py` | elenco degli indirizzi e di chi può usarli |
| `web/guest_routes.py`, `web/admin_routes.py` | cosa succede a ogni indirizzo |
| `web/security.py` | password, accesso admin, limite ai tentativi |
| `web/messages.py`, `web/handler.py` | richieste, risposte e collegamento al server HTTP |
| `wedding/config.py` | cartelle, indirizzo e porta |
| `wedding/database.py` | connessione, tabelle, aggiornamento dei database vecchi |
| `wedding/settings.py` | informazioni del sito compilate dagli sposi |
| `wedding/households.py` | nuclei, invitati, link personali, conferme |
| `wedding/photos.py` | foto caricate dall'admin |
| `wedding/demo.py` | dati di esempio |
| `wedding/reports.py` | conteggi ed elenchi ricavati dalle risposte |
| `pages/site.py` | sito degli invitati |
| `pages/admin.py`, `pages/admin_guests.py` | area admin, sezione Invitati |
| `pages/lists.py`, `pages/spreadsheets.py` | liste da stampare e per Excel |
| `pages/calendar_file.py` | file per aggiungere il matrimonio al calendario |
| `pages/access.py` | pagina non trovata e accesso admin |
| `pages/layout.py`, `pages/forms.py`, `pages/formatting.py` | parti comuni: struttura, moduli, date e numeri |
| `tests/` | verifiche automatiche, soprattutto sulla privacy |
| `static/css/` | stile: `base` ovunque, poi `site`, `admin` e `lists` |
| `static/js/` | script di sito, area admin e liste |
| `static/fonts/`, `static/img/` | caratteri e fiori ricavati dall'invito |

Prima di andare online servono HTTPS e un hosting con disco persistente e backup.
