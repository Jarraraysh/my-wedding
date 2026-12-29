"""Area admin: riepilogo, invitati, liste, informazioni del sito, foto e colori."""
from html import escape as e

from pages import admin_guests
from pages.formatting import INVITES
from pages.forms import action_button
from pages.layout import page, picture
from wedding import colors, households, photos, reports, settings


def render(con, base_url: str, done: str = "") -> str:
    """done è il messaggio dell'ultima azione eseguita."""
    info = settings.load(con)
    all_households = households.all_by_name(con)
    has_demo = info["demo"] or any(household["demo"] for household in all_households)
    return page("Admin", "".join((
        '<main class="admin">',
        _header(),
        f'<p class="saved" role="status">{e(done)}</p>' if done else "",
        _demo_warning() if has_demo else "",
        _totals(con),
        _confirmed(con),
        admin_guests.section(con, all_households, base_url),
        _lists(),
        _settings_form(info),
        _photos(),
        _colors(),
        "</main>",
    )), styles=("admin",), script="admin")


def _header() -> str:
    return (
        '<header><h1>Area admin</h1><nav><a href="#invitati">Invitati</a><a href="#liste">Liste</a>'
        '<a href="#informazioni">Informazioni</a><a href="#foto">Foto</a>'
        '<a href="#colori">Colori</a><a href="/">Vedi il sito</a></nav>'
        f'{action_button("esci", "Esci")}</header>')


def _demo_warning() -> str:
    button = action_button("svuota-esempi", "Elimina i dati di esempio",
                           confirm="Eliminare nuclei e informazioni di esempio?")
    return ('<div class="warning"><p>Ci sono ancora dati di esempio. Toglili prima di mandare i link veri.</p>'
            f'{button}</div>')


def _totals(con) -> str:
    totals = reports.totals(con)
    boxes = "".join(f"<div><b>{totals[key]}</b>{label}</div>" for key, label in (
        ("invited", "invitati"), ("coming", "vengono"), ("declined", "non vengono"), ("waiting", "in attesa")))
    return f'<section class="stats">{boxes}</section>'


def _confirmed(con) -> str:
    coming = ""
    for evening, label in INVITES.items():
        count = reports.attendance(con, evening)
        children = f', bambini: {count["children"]}' if count["children"] else ""
        coming += f'<li>{label}: <b>{count["coming"]}</b> su {count["invited"]}{children}</li>'
    needs = "".join(_need(guest) for guest in reports.dietary_needs(con)) or "<li>Nessuna segnalata</li>"
    return (
        f'<section class="kitchen"><div><h2>Confermati</h2><ul>{coming}</ul></div>'
        f'<div><h2>Esigenze alimentari</h2><ul>{needs}</ul></div></section>')


def _need(guest) -> str:
    child = " (bambino)" if guest["child"] else ""
    evening = " (sera)" if guest["evening"] else ""
    return f'<li>{e(guest["name"] or "Accompagnatore")}{child}{evening}: {e(guest["diet"])}</li>'


def _lists() -> str:
    def card(title: str, text: str, view: str, download: str) -> str:
        return (
            f'<div><h3>{title}</h3><p>{text}</p><div class="actions"><a class="quiet" href="{view}">Vedi e stampa</a>'
            f'<a class="quiet" href="{download}">Scarica per Excel</a></div></div>')
    return (
        '<section id="liste"><h2>Liste</h2><div class="lists">'
        + card("Per il catering", "Quanti vengono e le esigenze alimentari, senza nomi.",
               "/admin/catering", "/admin/catering.csv")
        + card("Per noi", "Tutti gli invitati con risposte, esigenze e messaggi.",
               "/admin/lista", "/admin/invitati.csv")
        + "</div></section>")


def _settings_form(info: dict) -> str:
    fields = "".join(_setting(field, info[field.key]) for field in settings.FIELDS)
    return (
        '<section id="informazioni"><h2>Informazioni del sito</h2>'
        '<p class="muted">Le sezioni lasciate vuote non compaiono.</p>'
        f'<form method="post" action="/admin/impostazioni" class="settings">{fields}'
        '<button class="button">Salva le informazioni</button></form></section>')


def _setting(field: settings.Field, value: str) -> str:
    key, kind = field.key, field.kind
    if kind == "area":
        control = f'<textarea id="{key}" name="{key}" rows="5">{e(value)}</textarea>'
    else:
        control = f'<input id="{key}" name="{key}" type="{kind}" value="{e(value)}">'
    hint = f"<small>{e(field.hint)}</small>" if field.hint else ""
    return f'<div class="{kind}"><label for="{key}">{e(field.label)}</label>{control}{hint}</div>'


def _photos() -> str:
    slots = "".join(
        f'<div class="slot"><div class="thumb">{picture(slot, label, "Nessuna foto")}</div>'
        f'<label for="f-{slot}">{e(label)}</label>'
        f'<input type="file" id="f-{slot}" accept="image/*" data-slot="{slot}"><small role="status"></small></div>'
        for slot, label in photos.SLOTS.items())
    return (
        '<section id="foto"><h2>Foto</h2>'
        '<p class="muted">Vengono ridotte prima dell\'invio e perdono i dati di posizione.</p>'
        f'<div class="slots">{slots}</div></section>')


def _colors() -> str:
    """Solo da guardare: i colori si cambiano in static/css/colors.css."""
    groups = "".join(
        f'<h3 class="group">{e(group)}</h3><div class="colors">{"".join(_color(color) for color in found)}</div>'
        for group, found in colors.groups())
    return (
        '<section id="colori"><h2>Colori</h2>'
        '<p class="muted">Tutti i colori del sito e dove si trovano. I nomi in grassetto sono le voci del menu e le parti '
        f'della pagina.</p>{groups}</section>')


def _color(color: colors.Color) -> str:
    uses = "".join(f"<li><b>{e(place)}</b>: {e(what)}</li>" for place, what in color.uses)
    return (
        f'<article class="color"><div class="swatch" style="background:var(--{color.variable})"></div>'
        f'<div><h4>{e(color.name)}</h4><small>{e(color.code)}</small><ul>{uses}</ul></div></article>')
