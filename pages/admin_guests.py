"""Area admin, sezione Invitati: modulo per i nuovi inviti e schede dei nuclei."""
from html import escape as e

from pages.formatting import INVITES, UNNAMED_GUEST, count_people, whatsapp_link
from pages.forms import action_button, choices, hidden_field, person_fields
from pages.layout import CHILD_TAG
from wedding import households

HOUSEHOLD_KINDS = (("singola", "Persona singola"), ("coppia", "Coppia"), ("famiglia", "Famiglia"))
INVITE_KINDS = (("giorno", INVITES[0]), ("sera", INVITES[1]))
STARTING_ROWS = 3  # le altre righe le aggiunge admin.js

ATTENDANCE = {1: ("si", "viene"), 0: ("no", "non viene"), None: ("", "in attesa")}  # classe CSS, testo


def section(con, all_households, base_url: str) -> str:
    groups = ""
    for evening, title in INVITES.items():
        group = [(h, households.guests_of(con, h["id"])) for h in all_households if h["evening"] == evening]
        if group:
            total = sum(len(guests) for _, guests in group)
            cards = "".join(_household_card(household, guests, base_url) for household, guests in group)
            groups += (f'<h3 class="group">{title}: {count_people(total)}</h3>'
                       f'<div class="households">{cards}</div>')
    return f'<section id="invitati"><h2>Invitati</h2>{_new_household()}{_paste_list()}{groups}</section>'


# --- nuovi inviti ---------------------------------------------------------

def _new_household() -> str:
    rows = "".join(
        f'<div class="person">{person_fields(f"nuovo-{i}", suffix=f"_{i}")}'
        '<button class="quiet" type="button" data-remove>Togli</button></div>' for i in range(STARTING_ROWS))
    return (
        '<form method="post" action="/admin/nuovo-nucleo" class="new" id="nuovo"><h3>Nuovo invito</h3>'
        f'<fieldset><legend>Chi inviti?</legend>{choices("tipo", HOUSEHOLD_KINDS)}</fieldset>'
        f'<fieldset><legend>Per quando?</legend>{choices("invito", INVITE_KINDS)}</fieldset>'
        f'<div class="people" data-max="{households.MAX_PEOPLE}">{rows}</div>'
        '<button class="quiet" type="button" data-more>Aggiungi un\'altra persona</button>'
        '<label class="check"><input type="checkbox" name="accompagnatore" value="1">'
        '<span>Può portare un accompagnatore, scriverà lui o lei il nome</span></label>'
        '<div><label for="nome_nucleo">Nome del nucleo, facoltativo</label>'
        f'<input id="nome_nucleo" name="nome_nucleo" maxlength="{households.MAX_FULL_NAME}" autocomplete="off">'
        '<small>Lo vedete solo voi. Se lo lasci vuoto lo creiamo dai nomi, per esempio "Famiglia Rossi".</small></div>'
        '<button class="button">Crea invito</button></form>')


def _paste_list() -> str:
    return (
        '<details class="paste"><summary>Hai già un elenco? Incollalo qui</summary>'
        '<form method="post" action="/admin/invitati" class="stacked"><label for="elenco">Un nucleo per riga</label>'
        '<textarea id="elenco" name="elenco" rows="4" required '
        'placeholder="Famiglia Rossi: Marco Rossi, Anna Rossi&#10;Luca Bianchi: Luca Bianchi, +1"></textarea>'
        '<small>Nome del nucleo, due punti, poi le persone separate da virgola. +1 indica un accompagnatore.</small>'
        f'{choices("invito", INVITE_KINDS)}<button class="button">Aggiungi elenco</button></form></details>')


# --- schede dei nuclei ----------------------------------------------------

def _household_card(household, guests, base_url: str) -> str:
    link = f'{base_url}/i/{household["token"]}'
    share = whatsapp_link(f"Ecco il vostro invito personale: {link}")
    people = "".join(_guest_row(guest) for guest in guests)
    message = f'<blockquote>{e(household["message"])}</blockquote>' if household["message"] else ""
    answered = household["responded_at"]
    when = f"Ultima risposta: {answered[:16]}" if answered else "Non ha ancora risposto"
    return (
        f'<article><div><h3>{e(household["name"])}</h3><p class="muted">{when}</p></div><ul>{people}</ul>{message}'
        f'<div class="actions"><button class="quiet" type="button" data-link="{e(link)}">Copia link</button>'
        f'<a class="quiet" href="{e(share)}" target="_blank" rel="noopener noreferrer">WhatsApp</a>'
        f'<a class="quiet" href="{e(link)}" target="_blank">Apri</a></div>{_manage_household(household)}</article>')


def _manage_household(household) -> str:
    hid = household["id"]
    this = {"nucleo": hid}
    other_invite = "Passa a giornata intera" if household["evening"] else "Passa a solo sera"
    buttons = "".join((
        action_button("aggiungi-persona", "Aggiungi accompagnatore", this | {"accompagnatore": 1}),
        action_button("cambia-invito", other_invite, this),
        action_button("nuovo-link", "Rigenera link", this,
                      confirm="Il link attuale smetterà di funzionare. Continuare?"),
        action_button("elimina-nucleo", "Elimina nucleo", this,
                      confirm="Eliminare il nucleo e tutte le sue risposte?", css="quiet danger"),
    ))
    return (
        '<details class="manage"><summary>Gestisci nucleo</summary>'
        f'<form method="post" action="/admin/aggiungi-persona" class="edit">{hidden_field("nucleo", hid)}'
        f'{person_fields(f"n{hid}")}<button class="quiet">Aggiungi</button></form>'
        f'<form method="post" action="/admin/rinomina-nucleo" class="edit one">{hidden_field("nucleo", hid)}'
        f'<div><label for="nucleo-{hid}">Nome del nucleo</label><input id="nucleo-{hid}" name="nome" '
        f'value="{e(household["name"])}" maxlength="{households.MAX_FULL_NAME}" required></div>'
        f'<button class="quiet">Salva</button></form><div class="actions">{buttons}</div></details>')


def _guest_row(guest) -> str:
    css, state = ATTENDANCE[guest["attending"]]
    tag = CHILD_TAG if guest["child"] else ""
    diet = f'<em>{e(guest["diet"])}</em>' if guest["diet"] else ""
    remove = action_button("togli-persona", "Togli dal nucleo", {"persona": guest["id"]},
                           confirm="Togliere questa persona e la sua risposta?", css="quiet danger")
    return (
        f'<li><details><summary><span>{e(guest["name"] or UNNAMED_GUEST)}{tag}</span>'
        f'<b class="state {css}">{state}</b><i>Modifica</i></summary>{_edit_guest(guest)}{remove}</details>{diet}</li>')


def _edit_guest(guest) -> str:
    if guest["plus_one"]:  # il suo nome lo scrive l'invitato
        return ""
    first = guest["first_name"] or guest["name"].split()[0]
    last = guest["name"][len(first):].strip()
    return (
        f'<form method="post" action="/admin/modifica-persona" class="edit">{hidden_field("persona", guest["id"])}'
        f'{person_fields(guest["id"], first, last, child=guest["child"])}<button class="quiet">Salva</button></form>')
