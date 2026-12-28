"""Pagine HTML. Ogni testo che arriva dal database passa da e()."""
import re
from datetime import date
from html import escape as e
from urllib.parse import quote

import db

MONTHS = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
DAYS = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split()


def parse_date(text):
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def long_date(text, weekday=True):
    d = parse_date(text)
    if not d:
        return ""
    day = "1º" if d.day == 1 else d.day
    return (f"{DAYS[d.weekday()]} " if weekday else "") + f"{day} {MONTHS[d.month - 1]} {d.year}"


def closed(s, today):
    deadline = parse_date(s["scadenza"])
    return bool(deadline and today > deadline)


def join_names(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " e " + names[-1]


def paragraphs(text):
    return "".join(f"<p>{e(p.strip())}</p>" for p in text.splitlines() if p.strip())


def maps(address):
    return "https://www.google.com/maps/search/?api=1&query=" + quote(address)


def rows(text, columns):
    """Righe 'uno | due | tre' scritte dall'admin, sempre con lo stesso numero di colonne. Salta quelle senza la prima."""
    split = ([p.strip() for p in line.split("|", columns - 1)] for line in text.splitlines())
    return [parts + [""] * (columns - len(parts)) for parts in split if parts[0]]


def programme(s, evening):
    return rows(s["programma_sera" if evening else "programma"], 3)


def couple(s):
    return " e ".join(n for n in (s["nome1"], s["nome2"]) if n)


def place(s):
    return ", ".join(x for x in (s["luogo_nome"], s["luogo_indirizzo"]) if x)


def phone(text):
    """Numero in formato internazionale, senza prefisso si intende italiano. Vuoto se non è un numero."""
    if not re.fullmatch(r"\+?[\d\s./()-]+", text):
        return ""
    digits = re.sub(r"\D", "", text)
    if text.startswith("+"):
        pass
    elif digits.startswith("00"):
        digits = digits[2:]
    elif not (digits.startswith("39") and len(digits) == 12):
        digits = "39" + digits
    return "+" + digits if 8 <= len(digits) <= 15 else ""


def page(title, body, script=""):
    return (f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{e(title)}</title>'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">'
            '<link rel="icon" href="data:,"><link rel="stylesheet" href="/static/site.css"></head>'
            f'<body>{body}{f"<script src=/static/{script} defer></script>" if script else ""}</body></html>')


BARE = ('<!doctype html><html lang="it"><head><meta charset="utf-8"><title>{0}</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">'
        '<link rel="icon" href="data:,"><style>body{{font:16px/1.5 system-ui,sans-serif;color:#333;background:#fff;'
        'margin:0;min-height:100vh;display:grid;place-content:center;padding:16px}}form{{display:grid;gap:12px;width:min(300px,85vw)}}'
        'input,button{{font:inherit;padding:11px;border:1px solid #888;border-radius:6px;width:100%;box-sizing:border-box}}'
        'button{{background:#333;color:#fff}}</style></head><body>{1}</body></html>')


def nothing():
    return BARE.format("Pagina non trovata", "<p>Pagina non trovata.</p>")


def login(error=""):
    return BARE.format("Accesso", '<form method="post" action="/admin/login"><label for="password">Password</label>'
                       '<input id="password" name="password" type="password" autocomplete="current-password" required autofocus>'
                       f'<button>Entra</button><div role="alert">{e(error)}</div></form>')


# --- sito degli invitati ------------------------------------------------

def picture(slot, alt, fallback):
    path = db.photo(slot)
    if path:
        return f'<img src="/foto/{slot}?v={int(path.stat().st_mtime)}" alt="{e(alt)}">'
    return fallback


def flowers(kind, name="rosa"):
    """Fiori ricavati dall'invito: decorazione, oppure segnaposto finché manca la foto."""
    return f'<img class="{kind}" src="/static/img/{name}.webp" alt="">'


def placeholder(name=""):
    return f'<div class="empty">{flowers("bloom", name) if name else ""}</div>'


def rsvp_guest(g, disabled):
    gid = g["id"]
    name = g["name"] or "Il tuo accompagnatore o accompagnatrice"
    yes, no = (" checked" if g["attending"] == v else "" for v in (1, 0))
    extra = ""
    if g["plus_one"]:
        extra = (f'<label for="nome_{gid}">Nome e cognome</label>'
                 f'<input id="nome_{gid}" name="nome_{gid}" maxlength="120" value="{e(g["name"])}">')
    return (f'<fieldset class="guest"{" disabled" if disabled else ""}><legend>{e(name)}</legend>'
            f'<div class="choice"><label><input type="radio" name="presenza_{gid}" value="si"{yes}><span>Ci sarò</span></label>'
            f'<label><input type="radio" name="presenza_{gid}" value="no"{no}><span>Non potrò</span></label></div>'
            f'<div class="details">{extra}'
            f'<label for="dieta_{gid}">Preferenze alimentari, allergie e intolleranze</label>'
            f'<textarea id="dieta_{gid}" name="dieta_{gid}" rows="2" maxlength="300" placeholder="Per esempio: vegetariano, celiachia, frutta secca">{e(g["diet"])}</textarea>'
            '</div></fieldset>')


def rsvp(con, s, household, saved):
    if not household:
        return ('<section class="rsvp" id="conferma"><div class="paper"><h2>Conferma la presenza</h2>'
                '<p>Stai guardando il sito come admin. Per vedere il modulo, apri il link di un nucleo.</p></div></section>')
    guests = db.guests_of(con, household["id"])
    many = len(guests) > 1
    is_closed = closed(s, date.today())
    if is_closed:
        write = '<a href="#contatti">scriveteci direttamente</a>' if s["contatti"] else "scriveteci direttamente"
        note = f"Il termine per rispondere è passato. Per un cambiamento dell'ultimo minuto, {write}."
    elif s["scadenza"]:
        note = f"{'Rispondete' if many else 'Rispondi'} entro {long_date(s['scadenza'])}. Fino ad allora si può sempre cambiare idea."
    else:
        note = "La risposta si può sempre cambiare."
    status = ""
    if saved:
        status = '<p class="saved" role="status">Risposta salvata, grazie!</p>'
    elif household["responded_at"]:
        status = '<p class="saved">Abbiamo già la vostra risposta. Eccola qui sotto.</p>' if many else \
                 '<p class="saved">Abbiamo già la tua risposta. Eccola qui sotto.</p>'
    send = "" if is_closed else (
        '<p class="privacy">Preferenze, allergie e intolleranze servono solo per il menu. Le leggiamo noi sposi, il catering riceve '
        'solo quello che serve in cucina.</p><button class="button">Invia la risposta</button>')
    return (f'<section class="rsvp" id="conferma"><div class="paper">{flowers("corner")}<h2>{"Ci sarete?" if many else "Ci sarai?"}</h2>'
            f'<p>{note}</p>{status}<form method="post" action="/conferma">'
            + "".join(rsvp_guest(g, is_closed) for g in guests)
            + f'<label for="messaggio">Un messaggio per noi</label><textarea id="messaggio" name="messaggio" rows="3" maxlength="1000"'
              f'{" disabled" if is_closed else ""}>{e(household["message"])}</textarea>{send}</form></div></section>')


def contact(name, number):
    tel = phone(number)
    if not tel:
        return f'<li><h3>{e(name)}</h3>{f"<p>{e(number)}</p>" if number else ""}</li>'
    chat = "" if tel.startswith("+390") else (  # i numeri fissi italiani non hanno WhatsApp
        f'<a class="button light" href="https://wa.me/{tel[1:]}" target="_blank" rel="noopener noreferrer" aria-label="Scrivi su WhatsApp a {e(name)}">WhatsApp</a>')
    return (f'<li><h3>{e(name)}</h3><p>{e(number)}</p><div class="pair">'
            f'<a class="button light" href="tel:{tel}" aria-label="Chiama {e(name)}">Chiama</a>{chat}</div></li>')


def useful(s):
    """Domande frequenti e contatti: ogni metà compare solo se è compilata."""
    faq = "".join(f"<li><h3>{e(q)}</h3><p>{e(a)}</p></li>" for q, a in rows(s["domande"], 2))
    people = "".join(contact(*r) for r in rows(s["contatti"], 2))
    if not faq and not people:
        return ""
    return ('<section class="useful" id="info">'
            + (f"<div><h2>Informazioni utili</h2><ul>{faq}</ul></div>" if faq else "")
            + (f'<div id="contatti"><h2>Per contattarci</h2><ul>{people}</ul></div>' if people else "") + "</section>")


def site(con, household, admin, saved):
    s = db.settings(con)
    evening = bool(household and household["evening"])
    title = couple(s) or "Il nostro matrimonio"
    heading = e(title)
    greeting = ""
    if household:
        people = [g["first_name"] or g["name"].split()[0] for g in db.guests_of(con, household["id"]) if g["name"] and not g["plus_one"]]
        if people:
            verb = "vi aspettiamo" if len(people) > 1 else "ti aspettiamo"
            greeting = f'<p class="greeting">{e(join_names(people))}, {verb} {"per festeggiare il" if evening else "al"} matrimonio di</p>'

    events = [f"<li><time>{e(when)}</time><div><h3>{e(what)}</h3><p>{e(more)}</p></div></li>"
              for when, what, more in programme(s, evening)]
    where = place(s)
    info = useful(s)
    gift = s["regalo"] or s["iban"]

    nav = [("conferma", "Conferma")]
    nav += [("programma", "Programma")] if events else []
    nav += [("luogo", "Luogo")] if where else []
    nav += [("noi", "Noi due")] if s["storia"] else []
    nav += [("regalo", "Lista nozze")] if gift else []
    nav += [("festa", "Foto e giochi")]
    nav += [("info", "Info")] if info else []

    links = "".join(f'<a href="#{i}">{t}</a>' for i, t in nav)
    body = []
    if s["demo"]:
        body.append('<p class="demo">Bozza con nomi, luoghi e IBAN di esempio</p>')
    body.append(f'<div class="bar" id="inizio"><a class="mark" href="#inizio">{heading}</a><nav class="inline-nav">{links}</nav>'
                f'<details><summary>Menu</summary><nav>{links}</nav></details></div>')
    cover = picture("copertina", title, "")
    cover = f'<div class="cover">{cover}</div>' if cover else ""
    lead = f'<p class="lead">{e(s["messaggio"])}</p>' if s["messaggio"] else ""
    calendar = '<a class="button light" href="/matrimonio.ics">Aggiungi al calendario</a>' if parse_date(s["data"]) else ""
    body.append(
        f'<header class="hero">{flowers("crown")}{greeting}<h1>{heading}</h1><p class="when">{long_date(s["data"])}</p>{lead}'
        f'<div class="pair"><a class="button" href="#conferma">Conferma la presenza</a>{calendar}</div>{cover}</header>')
    body.append(rsvp(con, s, household, saved))
    if events:
        body.append(f'<section class="day" id="programma"><div><h2>Il programma della {"serata" if evening else "giornata"}</h2>{flowers("sprig", "bocciolo")}</div>'
                    f'<ol>{"".join(events)}</ol></section>')
    if where:
        notes = f'<p class="notes">{e(s["note_luogo"])}</p>' if s["note_luogo"] else ""
        body.append(f'<section class="where" id="luogo"><div class="wide">{picture("location", "La location", placeholder())}</div>'
                    f'<div class="info"><h2>{e(s["luogo_nome"]) or "Dove ci troviamo"}</h2><p class="address">{e(s["luogo_indirizzo"])}</p>'
                    + ("" if evening else '<p>Cerimonia e festa sono qui, nello stesso posto.</p>') +
                    f'<a class="button" href="{e(maps(where))}" target="_blank" rel="noopener noreferrer">Apri in Maps</a>{notes}</div></section>')
    if s["storia"]:
        body.append(f'<section class="us" id="noi"><div class="shots"><div class="big">{picture("sposi1", title, placeholder())}</div>'
                    f'<div class="small">{picture("sposi2", title, placeholder("ortensia"))}</div></div>'
                    f'<div class="story"><h2>Noi due</h2>{paragraphs(s["storia"])}</div></section>')
    if gift:
        bank = ""
        if s["iban"]:
            owner = f'<p>Intestato a {e(s["intestatario"])}</p>' if s["intestatario"] else ""
            bank = (f'<div class="bank">{owner}<p class="iban" id="iban">{e(s["iban"])}</p>'
                    '<button class="button light" type="button" data-copy="iban">Copia IBAN</button></div>')
        body.append(f'<section class="gift" id="regalo">{flowers("sprig", "ortensia")}<h2>Lista nozze</h2>{paragraphs(s["regalo"])}{bank}</section>')
    body.append('<section class="fun" id="festa"><div><h2>Le vostre foto</h2><p>Dal giorno della festa potrete caricare qui foto e video, '
                'e rivedere quelli degli altri invitati.</p></div><div><h2>La lotteria</h2><p>Ci sarà un gioco a premi. '
                'Le regole arrivano più avanti, su questa pagina.</p></div></section>')
    body.append(info)
    body.append(f'<footer><p class="names">{heading}</p><p>Questa pagina è riservata agli invitati: '
                'il link è personale, non inoltratelo.</p>' + ('<p><a href="/admin">Torna all\'area admin</a></p>' if admin else "") + '</footer>')
    return page(title, "".join(body), "site.js")


# --- area admin ---------------------------------------------------------

def post(action, label, hidden, confirm="", css="quiet"):
    fields = "".join(f'<input type="hidden" name="{k}" value="{v}">' for k, v in hidden.items())
    ask = f' data-confirm="{e(confirm)}"' if confirm else ""
    return f'<form method="post" action="/admin/{action}"{ask}>{fields}<button class="{css}">{label}</button></form>'


def name_fields(uid, first="", last="", suffix="", child=False):
    return (f'<div><label for="nome-{uid}">Nome</label><input id="nome-{uid}" name="nome{suffix}" value="{e(first)}" maxlength="60" autocomplete="off" required></div>'
            f'<div><label for="cognome-{uid}">Cognome</label><input id="cognome-{uid}" name="cognome{suffix}" value="{e(last)}" maxlength="60" autocomplete="off"></div>'
            f'<label class="kid"><input type="checkbox" name="bambino{suffix}" value="1"{" checked" if child else ""}><span>Bambino</span></label>')


def pills(name, options):
    return '<div class="choice">' + "".join(
        f'<label><input type="radio" name="{name}" value="{value}"{" checked" if i == 0 else ""}><span>{label}</span></label>'
        for i, (value, label) in enumerate(options)) + "</div>"


def new_household():
    rows = "".join(f'<div class="person">{name_fields(f"nuovo-{i}", suffix=f"_{i}")}'
                   '<button class="quiet" type="button" data-remove>Togli</button></div>' for i in range(3))
    return ('<form method="post" action="/admin/nuovo-nucleo" class="new" id="nuovo"><h3>Nuovo invito</h3>'
            '<fieldset><legend>Chi inviti?</legend>'
            + pills("tipo", (("singola", "Persona singola"), ("coppia", "Coppia"), ("famiglia", "Famiglia")))
            + '</fieldset><fieldset><legend>Per quando?</legend>'
            + pills("invito", (("giorno", "Giornata intera"), ("sera", "Solo sera")))
            + f'</fieldset><div class="people">{rows}</div>'
            '<button class="quiet" type="button" data-more>Aggiungi un\'altra persona</button>'
            '<label class="check"><input type="checkbox" name="accompagnatore" value="1"><span>Può portare un accompagnatore, scriverà lui o lei il nome</span></label>'
            '<div><label for="nome_nucleo">Nome del nucleo, facoltativo</label><input id="nome_nucleo" name="nome_nucleo" maxlength="120" autocomplete="off">'
            '<small>Lo vedete solo voi. Se lo lasci vuoto lo creiamo dai nomi, per esempio "Famiglia Rossi".</small></div>'
            '<button class="button">Crea invito</button></form>'
            '<details class="paste"><summary>Hai già un elenco? Incollalo qui</summary><form method="post" action="/admin/invitati" class="stacked">'
            '<label for="elenco">Un nucleo per riga</label>'
            '<textarea id="elenco" name="elenco" rows="4" required placeholder="Famiglia Rossi: Marco Rossi, Anna Rossi&#10;Luca Bianchi: Luca Bianchi, +1"></textarea>'
            '<small>Nome del nucleo, due punti, poi le persone separate da virgola. +1 indica un accompagnatore.</small>'
            + pills("invito", (("giorno", "Giornata intera"), ("sera", "Solo sera")))
            + '<button class="button">Aggiungi elenco</button></form></details>')


TAG = '<b class="tag">bambino</b>'


def admin_guest(g):
    state = {1: ("si", "viene"), 0: ("no", "non viene"), None: ("", "in attesa")}[g["attending"]]
    name = g["name"] or "Accompagnatore da indicare"
    edit = ""
    if not g["plus_one"]:
        first = g["first_name"] or g["name"].split()[0]
        edit = (f'<form method="post" action="/admin/modifica-persona" class="edit"><input type="hidden" name="persona" value="{g["id"]}">'
                f'{name_fields(g["id"], first, g["name"][len(first):].strip(), child=g["child"])}<button class="quiet">Salva</button></form>')
    return (f'<li><details><summary><span>{e(name)}{TAG if g["child"] else ""}</span><b class="state {state[0]}">{state[1]}</b><i>Modifica</i></summary>{edit}'
            + post("togli-persona", "Togli dal nucleo", {"persona": g["id"]}, "Togliere questa persona e la sua risposta?", "quiet danger")
            + "</details>" + (f"<em>{e(g['diet'])}</em>" if g["diet"] else "") + "</li>")


def admin_household(con, h, base):
    link = f"{base}/i/{h['token']}"
    people = "".join(admin_guest(g) for g in db.guests_of(con, h["id"]))
    message = f'<blockquote>{e(h["message"])}</blockquote>' if h["message"] else ""
    when = f'Ultima risposta: {h["responded_at"][:16]}' if h["responded_at"] else "Non ha ancora risposto"
    share = "https://wa.me/?text=" + quote(f"Ecco il vostro invito personale: {link}")
    hid = f'<input type="hidden" name="nucleo" value="{h["id"]}">'
    return (f'<article><div><h3>{e(h["name"])}</h3><p class="muted">{when}</p></div><ul>{people}</ul>{message}'
            f'<div class="actions"><button class="quiet" type="button" data-link="{e(link)}">Copia link</button>'
            f'<a class="quiet" href="{e(share)}" target="_blank" rel="noopener noreferrer">WhatsApp</a>'
            f'<a class="quiet" href="{e(link)}" target="_blank">Apri</a></div>'
            '<details class="manage"><summary>Gestisci nucleo</summary>'
            f'<form method="post" action="/admin/aggiungi-persona" class="edit">{hid}{name_fields(f"n{h["id"]}")}<button class="quiet">Aggiungi</button></form>'
            f'<form method="post" action="/admin/rinomina-nucleo" class="edit one">{hid}<div><label for="nucleo-{h["id"]}">Nome del nucleo</label>'
            f'<input id="nucleo-{h["id"]}" name="nome" value="{e(h["name"])}" maxlength="120" required></div><button class="quiet">Salva</button></form><div class="actions">'
            + post("aggiungi-persona", "Aggiungi accompagnatore", {"nucleo": h["id"], "accompagnatore": 1})
            + post("cambia-invito", "Passa a giornata intera" if h["evening"] else "Passa a solo sera", {"nucleo": h["id"]})
            + post("nuovo-link", "Rigenera link", {"nucleo": h["id"]}, "Il link attuale smetterà di funzionare. Continuare?")
            + post("elimina-nucleo", "Elimina nucleo", {"nucleo": h["id"]}, "Eliminare il nucleo e tutte le sue risposte?", "quiet danger")
            + '</div></details></article>')


def admin(con, base, done):
    s = db.settings(con)
    count = lambda where: con.execute(f"select count(*) from guests where {where}").fetchone()[0]
    stats = "".join(f"<div><b>{n}</b>{label}</div>" for label, n in (
        ("invitati", count("1")), ("vengono", count("attending = 1")),
        ("non vengono", count("attending = 0")), ("in attesa", count("attending is null"))))
    coming = "".join(
        f"<li>{label}: <b>{r['yes']}</b> su {r['n']}{f', bambini: {r["kids"]}' if r["kids"] else ""}</li>" for evening, label in ((0, "Giornata intera"), (1, "Solo sera"))
        for r in con.execute("select count(*) n, coalesce(sum(attending = 1), 0) yes, coalesce(sum(attending = 1 and child), 0) kids from guests g "
                             "join households h on h.id = household_id where evening = ?", (evening,)))
    diets = "".join(f"<li>{e(r['name'] or 'Accompagnatore')}{' (bambino)' if r['child'] else ''}{' (sera)' if r['evening'] else ''}: {e(r['diet'])}</li>" for r in con.execute(
        "select g.name, diet, evening, child from guests g join households h on h.id = household_id "
        "where attending = 1 and diet != '' order by g.name"))
    households = con.execute("select * from households order by name collate nocase").fetchall()
    has_demo = s["demo"] or any(h["demo"] for h in households)

    groups = ""
    for evening, title in ((0, "Giornata intera"), (1, "Solo sera")):
        cards = [admin_household(con, h, base) for h in households if h["evening"] == evening]
        if cards:
            total = con.execute("select count(*) from guests where household_id in (select id from households where evening = ?)", (evening,)).fetchone()[0]
            groups += f'<h3 class="group">{title}: {total} {"persona" if total == 1 else "persone"}</h3><div class="households">{"".join(cards)}</div>'

    fields = []
    for key, label, kind, hint in db.FIELDS:
        help_text = f"<small>{e(hint)}</small>" if hint else ""
        if kind == "area":
            control = f'<textarea id="{key}" name="{key}" rows="5">{e(s[key])}</textarea>'
        else:
            control = f'<input id="{key}" name="{key}" type="{kind}" value="{e(s[key])}">'
        fields.append(f'<div class="{kind}"><label for="{key}">{e(label)}</label>{control}{help_text}</div>')
    photos = "".join(
        f'<div class="slot"><div class="thumb">{picture(slot, label, "Nessuna foto")}</div><label for="f-{slot}">{e(label)}</label>'
        f'<input type="file" id="f-{slot}" accept="image/*" data-slot="{slot}"><small role="status"></small></div>'
        for slot, label in db.PHOTO_SLOTS.items())

    return page("Admin", (
        '<main class="admin"><header><h1>Area admin</h1><nav><a href="#invitati">Invitati</a><a href="#liste">Liste</a><a href="#informazioni">Informazioni</a>'
        f'<a href="#foto">Foto</a><a href="/">Vedi il sito</a></nav>{post("esci", "Esci", {})}</header>'
        + (f'<p class="saved" role="status">{e(done)}</p>' if done else "")
        + ('<div class="warning"><p>Ci sono ancora dati di esempio. Toglili prima di mandare i link veri.</p>'
           + post("svuota-esempi", "Elimina i dati di esempio", {}, "Eliminare nuclei e informazioni di esempio?") + '</div>' if has_demo else "")
        + f'<section class="stats">{stats}</section>'
        f'<section class="kitchen"><div><h2>Confermati</h2><ul>{coming}</ul></div>'
        f'<div><h2>Esigenze alimentari</h2><ul>{diets or "<li>Nessuna segnalata</li>"}</ul></div></section>'
        f'<section id="invitati"><h2>Invitati</h2>{new_household()}{groups}</section>'
        '<section id="liste"><h2>Liste</h2><div class="lists"><div><h3>Per il catering</h3><p>Quanti vengono e le esigenze alimentari, senza nomi.</p>'
        '<div class="actions"><a class="quiet" href="/admin/catering">Vedi e stampa</a><a class="quiet" href="/admin/catering.csv">Scarica per Excel</a></div></div>'
        '<div><h3>Per noi</h3><p>Tutti gli invitati con risposte, esigenze e messaggi.</p>'
        '<div class="actions"><a class="quiet" href="/admin/lista">Vedi e stampa</a><a class="quiet" href="/admin/invitati.csv">Scarica per Excel</a></div></div></div></section>'
        f'<section id="informazioni"><h2>Informazioni del sito</h2><p class="muted">Le sezioni lasciate vuote non compaiono.</p>'
        f'<form method="post" action="/admin/impostazioni" class="settings">{"".join(fields)}<button class="button">Salva le informazioni</button></form></section>'
        f'<section id="foto"><h2>Foto</h2><p class="muted">Vengono ridotte prima dell\'invio e perdono i dati di posizione.</p><div class="slots">{photos}</div></section></main>'
    ), "admin.js")
