# Sito del matrimonio

Sito privato: ogni nucleo riceve un link personale, vede solo le proprie informazioni e risponde solo per sé.
Chi non ha un link vede "Pagina non trovata". Gli sposi gestiscono tutto dall'area admin.

Serve solo Python, senza installare altro. Il codice richiede la versione 3.10 o successiva (3.11 per i test),
ma finora è stato provato solo con la 3.14.

## Provarlo sul proprio computer

    PORT=8090 python3 server.py

- Area admin: http://localhost:8090/admin, password in `data/password-admin.txt`
- Test: `python3 -m unittest`

Il sito degli invitati si apre dal link di un nucleo, oppure dall'area admin con "Vedi il sito".

## Dati

Database, foto, password, registro e backup stanno in `data/`, esclusa da git: **non va mai caricata su GitHub**.
Per ripartire da zero, ferma il server e cancella `data/`: si perdono invitati e risposte, quindi fai prima un backup.

### Backup

    python3 backup.py                   # salva in data/backup
    python3 backup.py /altra/cartella   # salva altrove

Funziona anche a sito acceso e tiene gli ultimi 30. Contiene i dati degli invitati e i loro link, quindi va conservato
in un posto privato. Un backup che resta solo sul server non protegge se il server si perde: scaricane una copia.

Per ripristinare: ferma il server, estrai lo zip dentro `data/` sostituendo i file, riavvia.

### Registro

`data/sito.log` contiene accessi, tentativi con password sbagliata ed errori. Non contiene link personali né nomi.

## Mettere online

L'hosting deve offrire:

- Python e un programma sempre acceso, non solo pagine statiche o PHP
- un disco che non si cancella a ogni aggiornamento, dove tenere `data/`
- HTTPS, con il passaggio automatico da http a https attivo

Impostazioni, come variabili d'ambiente:

| Nome | Valore | Se manca |
|---|---|---|
| `SITE_URL` | indirizzo pubblico, per esempio `https://nostro-sito.it` | si comporta come in prova, senza protezioni HTTPS |
| `ADMIN_PASSWORD` | password lunga e usata solo qui | usa quella in `data/password-admin.txt` |
| `WEDDING_DATA` | cartella sul disco permanente | `data/` nel progetto |
| `HOST` | `0.0.0.0` se l'hosting lo richiede | `127.0.0.1` |
| `PORT` | di solito la imposta l'hosting | `8000` |

`SITE_URL` è indispensabile online: attiva i cookie protetti, crea i link giusti e distingue i visitatori tra loro
nel blocco dopo 8 password sbagliate.

Prima di mandare i link:

1. Se l'hosting controlla che il sito risponda, indica `/admin`: la pagina iniziale risponde 404 di proposito.
2. Elimina i dati di esempio dall'area admin e controlla IBAN, orari e testi.
3. Apri il link di un nucleo da un telefono e invia una risposta di prova.
4. Apri l'indirizzo del sito in una finestra anonima: deve comparire solo "Pagina non trovata".
5. Programma `backup.py` una volta al giorno e prova un ripristino.

## Com'è fatto

Una richiesta passa da `web` (chi può chiedere cosa), che usa `wedding` (dati e regole) e `pages` (HTML).

| File | Contenuto |
|---|---|
| `server.py`, `backup.py` | avvio e copia di sicurezza |
| `web/app.py` | elenco degli indirizzi e di chi può usarli |
| `web/guest_routes.py`, `web/admin_routes.py` | cosa succede a ogni indirizzo |
| `web/security.py` | password, accesso admin, limite ai tentativi, HTTPS |
| `web/logs.py` | registro |
| `web/messages.py`, `web/handler.py` | richieste, risposte e collegamento al server HTTP |
| `wedding/config.py` | cartelle e impostazioni |
| `wedding/database.py` | connessione, tabelle, aggiornamento dei database vecchi |
| `wedding/settings.py` | informazioni del sito compilate dagli sposi |
| `wedding/households.py` | nuclei, invitati, link personali, conferme |
| `wedding/reports.py` | conteggi ed elenchi ricavati dalle risposte |
| `wedding/photos.py`, `wedding/colors.py`, `wedding/backup.py`, `wedding/demo.py` | foto, colori, backup, dati di esempio |
| `pages/site.py` | sito degli invitati |
| `pages/admin.py`, `pages/admin_guests.py` | area admin, sezione Invitati |
| `pages/lists.py`, `pages/spreadsheets.py` | liste da stampare e per Excel |
| `pages/calendar_file.py` | file per aggiungere il matrimonio al calendario |
| `pages/access.py` | pagina non trovata, errore e accesso admin |
| `pages/layout.py`, `pages/forms.py`, `pages/formatting.py` | parti comuni: struttura, moduli, date e numeri |
| `pages/drawings.py` | disegni: momenti del programma e aereo della lista nozze |
| `static/css/colors.css` | tutti i colori e dove si trovano, visibili nell'area admin alla voce Colori |
| `static/css/`, `static/js/` | stile (`base` ovunque, poi `site`, `admin`, `lists`) e script |
| `static/fonts/`, `static/img/` | caratteri e fiori ricavati dall'invito |
| `tests/` | verifiche automatiche, soprattutto sulla privacy |

Per aggiungere una pagina: una funzione in `web/guest_routes.py` o `web/admin_routes.py` e una riga in `web/app.py`,
che dichiara chi può vederla.
