"""Il sito che vede un invitato dopo aver aperto il suo link personale.

Chi è invitato solo la sera non deve ricevere nella pagina nulla che riguardi il resto della giornata.
"""
from datetime import date
from html import escape as e

from pages.drawings import AIRPLANE, WATERCOLOR, moment
from pages.formatting import international_phone, join_names, long_date, maps_link
from pages.layout import flowers, page, paragraphs, picture
from wedding import households, settings


def render(con, household, *, admin: bool, saved: bool) -> str:
    """household è None quando l'admin guarda il sito senza un link personale."""
    info = settings.load(con)
    guests = households.guests_of(con, household["id"]) if household else []
    evening = bool(household and household["evening"])
    title = settings.couple(info) or "Il nostro matrimonio"

    # Una sezione vuota non compare né nella pagina né nel menu.
    sections = [section for section in (
        ("conferma", "Conferma", _rsvp(info, household, guests, saved)),
        ("programma", "Programma", _programme(info, evening)),
        ("luogo", "Luogo", _place(info, evening)),
        ("noi", "Noi due", _story(info, title)),
        ("regalo", "Lista nozze", _gift(info)),
        ("festa", "Foto e giochi", _party()),
        ("info", "Info", _useful(info)),
    ) if section[2]]

    return page(title, "".join((
        '<p class="demo">Bozza con nomi, luoghi e IBAN di esempio</p>' if info["demo"] else "",
        WATERCOLOR,
        _menu(title, sections),
        _hero(info, title, _greeting(guests, evening)),
        *(html for _, _, html in sections),
        _footer(title, admin),
    )), styles=("site",), script="site")


# --- testata e chiusura ---------------------------------------------------

def _menu(title: str, sections: list[tuple[str, str, str]]) -> str:
    links = "".join(f'<a href="#{anchor}">{label}</a>' for anchor, label, _ in sections)
    return (
        f'<div class="bar" id="inizio"><a class="mark" href="#inizio">{e(title)}</a>'
        f'<nav class="inline-nav">{links}</nav>'
        f'<details><summary>Menu</summary><nav>{links}</nav></details></div>')


def _greeting(guests, evening: bool) -> str:
    names = [g["first_name"] or g["name"].split()[0] for g in guests if g["name"] and not g["plus_one"]]
    if not names:
        return ""
    verb = "vi" if len(names) > 1 else "ti"
    verb = verb + " aspettiamo con immensa gioia"
    occasion = "per festeggiare il" if evening else "al"
    return f'<p class="greeting">{e(join_names(names))},<br>{verb} {occasion} nostro matrimonio</p>'


def _hero(info: dict, title: str, greeting: str) -> str:
    lead = f'<p class="lead">{e(info["messaggio"])}</p>' if info["messaggio"] else ""
    calendar = ""
    if settings.parse_date(info["data"]):
        calendar = '<a class="calendar" href="/matrimonio.ics">Aggiungi al calendario</a>'
    return (
        f'<header class="hero"><div class="ring">{greeting}<h1>{e(title)}</h1>'
        f'<p class="when">{long_date(info["data"])}</p></div>{lead}'
        f'<a class="button" href="#conferma">Conferma la presenza</a>{calendar}</header>')


def _footer(title: str, admin: bool) -> str:
    back = '<p><a href="/admin">Torna all\'area admin</a></p>' if admin else ""
    return (
        f'<footer><p class="names">{e(title)}</p><p>Questa pagina è riservata agli invitati: '
        f'il link è personale, non inoltratelo.</p>{back}</footer>')


# --- conferma della presenza ----------------------------------------------

def _rsvp(info: dict, household, guests, saved: bool) -> str:
    if not household:
        return (
            '<section class="rsvp" id="conferma"><div class="paper"><h2>Conferma la presenza</h2>'
            '<p>Stai guardando il sito come admin. Per vedere il modulo, apri il link di un nucleo.</p></div></section>')
    many = len(guests) > 1
    closed = settings.rsvp_closed(info, date.today())
    disabled = " disabled" if closed else ""
    people = "".join(_rsvp_guest(guest, disabled) for guest in guests)
    send = "" if closed else (
        '<p class="privacy">Preferenze, allergie e intolleranze servono solo per il menu. '
        'Le leggiamo noi sposi, il catering riceve solo quello che serve in cucina.</p>'
        '<button class="button">Invia la risposta</button>')
    return (
        f'<section class="rsvp" id="conferma"><div class="paper">{flowers("corner")}'
        f'<h2>{"Ci sarete?" if many else "Ci sarai?"}</h2>'
        f'<p>{_rsvp_deadline(info, closed, many)}</p>{_rsvp_status(household, saved, many)}'
        f'<form method="post" action="/conferma">{people}'
        '<label for="messaggio">Un messaggio per noi</label>'
        f'<textarea id="messaggio" name="messaggio" rows="3" maxlength="{households.MAX_MESSAGE}"{disabled}>'
        f'{e(household["message"])}</textarea>{send}</form></div></section>')


def _rsvp_deadline(info: dict, closed: bool, many: bool) -> str:
    if closed:
        write = '<a href="#contatti">scriveteci direttamente</a>' if info["contatti"] else "scriveteci direttamente"
        return f"Il termine per rispondere è passato. Per un cambiamento dell'ultimo minuto, {write}."
    if info["scadenza"]:
        verb = "Rispondete" if many else "Rispondi"
        return f'{verb} cortesemente entro {long_date(info["scadenza"])}.'
    return "La risposta si può sempre cambiare."


def _rsvp_status(household, saved: bool, many: bool) -> str:
    if saved:
        return '<p class="saved" role="status">Risposta salvata, grazie!</p>'
    if household["responded_at"]:
        return f'<p class="saved">Abbiamo già la {"vostra" if many else "tua"} risposta. Eccola qui sotto.</p>'
    return ""


def _rsvp_guest(guest, disabled: str) -> str:
    gid = guest["id"]
    name = guest["name"] or "Il tuo accompagnatore o accompagnatrice"
    yes = " checked" if guest["attending"] == 1 else ""
    no = " checked" if guest["attending"] == 0 else ""
    name_field = ""
    if guest["plus_one"]:
        name_field = (
            f'<label for="nome_{gid}">Nome e cognome</label>'
            f'<input id="nome_{gid}" name="nome_{gid}" maxlength="{households.MAX_FULL_NAME}" value="{e(guest["name"])}">')
    return (
        f'<fieldset class="guest"{disabled}><legend>{e(name)}</legend><div class="choice">'
        f'<label><input type="radio" name="presenza_{gid}" value="si"{yes}><span>Ci sarò</span></label>'
        f'<label><input type="radio" name="presenza_{gid}" value="no"{no}><span>Non potrò</span></label></div>'
        f'<div class="details">{name_field}'
        f'<label for="dieta_{gid}">Preferenze alimentari, allergie e intolleranze</label>'
        f'<textarea id="dieta_{gid}" name="dieta_{gid}" rows="2" maxlength="{households.MAX_DIET}" '
        f'placeholder="Per esempio: vegetariano, celiachia, frutta secca">{e(guest["diet"])}</textarea>'
        '</div></fieldset>')


# --- sezioni informative --------------------------------------------------

def _programme(info: dict, evening: bool) -> str:
    events = "".join(
        f"<li><time>{e(when)}</time>{moment(what, more)}<div><h3>{e(what)}</h3><p>{e(more)}</p></div></li>"
        for when, what, more in settings.programme(info, evening))
    if not events:
        return ""
    return (
        f'<section class="day" id="programma"><div><h2>Il programma della {"serata" if evening else "giornata"}</h2>'
        f'{flowers("sprig", "bocciolo")}</div><ol>{events}</ol></section>')


def _place(info: dict, evening: bool) -> str:
    where = settings.place(info)
    if not where:
        return ""
    ceremony = "" if evening else "<p>Cerimonia e festa sono qui, nello stesso posto.</p>"
    notes = f'<p class="notes">{e(info["note_luogo"])}</p>' if info["note_luogo"] else ""
    return (
        f'<section class="where" id="luogo"><div class="wide">{picture("location", "La location", _empty_photo())}</div>'
        f'<div class="info"><h2>{e(info["luogo_nome"]) or "Dove ci troviamo"}</h2>'
        f'<p class="address">{e(info["luogo_indirizzo"])}</p>{ceremony}'
        f'<a class="button" href="{e(maps_link(where))}" target="_blank" rel="noopener noreferrer">Apri in Maps</a>'
        f'{notes}</div></section>')


def _story(info: dict, title: str) -> str:
    if not info["storia"]:
        return ""
    return (
        '<section class="us" id="noi"><div class="shots">'
        f'<div class="big">{picture("sposi1", title, _empty_photo())}</div>'
        f'<div class="small">{picture("sposi2", title, _empty_photo("ortensia"))}</div></div>'
        f'<div class="story"><h2>Noi due</h2>{paragraphs(info["storia"])}</div></section>')


def _empty_photo(flower: str = "") -> str:
    return f'<div class="empty">{flowers("bloom", flower) if flower else ""}</div>'


def _gift(info: dict) -> str:
    if not info["regalo"] and not info["iban"]:
        return ""
    bank = ""
    if info["iban"]:
        owner = f'<p>Intestato a {e(info["intestatario"])}</p>' if info["intestatario"] else ""
        bank = (
            f'<div class="bank">{owner}<p class="iban" id="iban">{e(info["iban"])}</p>'
            '<button class="button light" type="button" data-copy="iban">Copia IBAN</button></div>')
    return (
        f'<section class="gift" id="regalo">{AIRPLANE}'
        f'{paragraphs(info["regalo"])}{bank}</section>')


def _party() -> str:
    """Segnaposto: caricamento delle foto e lotteria sono ancora da realizzare."""
    return (
        '<section class="fun" id="festa"><div><h2>Le vostre foto</h2><p>Dal giorno della festa potrete caricare qui '
        'foto e video, e rivedere quelli degli altri invitati.</p></div><div><h2>La lotteria</h2>'
        '<p>Ci sarà un gioco a premi. Le regole arrivano più avanti, su questa pagina.</p></div></section>')


def _useful(info: dict) -> str:
    """Domande frequenti e contatti: ogni metà compare solo se è compilata."""
    questions = "".join(
        f"<li><h3>{e(question)}</h3><p>{e(answer)}</p></li>"
        for question, answer in settings.split_rows(info["domande"], 2))
    contacts = "".join(_contact(name, number) for name, number in settings.split_rows(info["contatti"], 2))
    if not questions and not contacts:
        return ""
    left = f"<div><h2>Informazioni utili</h2><ul>{questions}</ul></div>" if questions else ""
    right = f'<div id="contatti"><h2>Per contattarci</h2><ul>{contacts}</ul></div>' if contacts else ""
    return f'<section class="useful" id="info">{left}{right}</section>'


def _contact(name: str, number: str) -> str:
    phone = international_phone(number)
    if not phone:
        text = f"<p>{e(number)}</p>" if number else ""
        return f"<li><h3>{e(name)}</h3>{text}</li>"
    chat = ""
    if not phone.startswith("+390"):  # i numeri fissi italiani non hanno WhatsApp
        chat = (
            f'<a class="button light" href="https://wa.me/{phone[1:]}" target="_blank" rel="noopener noreferrer" '
            f'aria-label="Scrivi su WhatsApp a {e(name)}">WhatsApp</a>')
    return (
        f'<li><h3>{e(name)}</h3><p>{e(number)}</p><div class="pair">'
        f'<a class="button light" href="tel:{phone}" aria-label="Chiama {e(name)}">Chiama</a>{chat}</div></li>')
