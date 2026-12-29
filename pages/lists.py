"""Liste da stampare: una per il catering, senza nomi, e una completa per gli sposi."""
from datetime import date
from html import escape as e

from pages.formatting import INVITES, UNNAMED_GUEST, count_people, format_date, long_date
from pages.layout import CHILD_TAG, page
from wedding import reports, settings

ANSWERS = {1: "Viene", 0: "Non viene", None: "In attesa"}
NO_GUESTS = "<p>Non ci sono ancora invitati.</p>"


def catering(con) -> str:
    body = "".join(_catering_group(group) for group in reports.catering(con) if group.coming or group.waiting)
    return _sheet(con, "Lista per il catering", body or NO_GUESTS, "/admin/catering.csv")


def complete(con) -> str:
    guests, body = reports.all_guests(con), ""
    for evening, label in INVITES.items():
        group = [guest for guest in guests if guest["evening"] == evening]
        if group:
            body += _complete_group(label, group)
    return _sheet(con, "Lista completa degli invitati", body or NO_GUESTS, "/admin/invitati.csv")


def _sheet(con, title: str, body: str, download: str) -> str:
    info = settings.load(con)
    couple = settings.couple(info)
    heading = f"Matrimonio di {couple}" if couple else "Matrimonio"
    about = ", ".join(part for part in (long_date(info["data"]), settings.place(info)) if part)
    return page(title, (
        '<main class="admin sheet"><div class="actions tools"><a class="quiet" href="/admin#liste">Torna all\'admin</a>'
        '<button class="button" type="button" data-print>Stampa o salva in PDF</button>'
        f'<a class="quiet" href="{download}">Scarica per Excel</a></div>'
        f'<h1>{e(title)}</h1><p>{e(heading)}<br>{e(about)}</p>'
        f'<p class="muted">Situazione al {format_date(date.today(), weekday=False)}</p>{body}</main>'
    ), styles=("admin", "lists"), script="lists")


def _catering_group(group: reports.CateringGroup) -> str:
    children = waiting = ""
    if group.children:
        children = f', di cui <b>{group.children}</b> {"bambino" if group.children == 1 else "bambini"}'
    if group.waiting:
        waiting = f", {group.waiting} ancora in attesa di risposta"
    needs = "<p>Nessuna esigenza alimentare segnalata.</p>"
    if group.needs:
        rows = "".join(
            f'<tr><td>{need.people}</td><td>{need.children or ""}</td><td>{e(need.text)}</td></tr>' for need in group.needs)
        needs = ('<table><thead><tr><th>Persone</th><th>Di cui bambini</th><th>Esigenze alimentari</th></tr></thead>'
                 f'<tbody>{rows}</tbody></table>')
    return (
        f'<section><h2>{INVITES[group.evening]}</h2><p class="total"><b>{group.coming}</b> '
        f'{"confermato" if group.coming == 1 else "confermati"}{children}{waiting}</p>{needs}</section>')


def _complete_group(label: str, guests) -> str:
    def count(answer) -> int:
        return sum(guest["attending"] == answer for guest in guests)

    rows, previous = "", None
    for guest in guests:
        rows += _complete_row(guest, first=guest["household_id"] != previous)
        previous = guest["household_id"]
    return (
        f'<section><h2>{label}</h2><p class="total">{count_people(len(guests))}: '
        f'<b>{count(1)}</b> sì, <b>{count(0)}</b> no, <b>{count(None)}</b> in attesa</p>'
        '<div class="scroll"><table><thead><tr><th>Nucleo</th><th>Persona</th><th>Risposta</th>'
        f'<th>Esigenze alimentari</th></tr></thead><tbody>{rows}</tbody></table></div></section>')


def _complete_row(guest, *, first: bool) -> str:
    """Nome del nucleo e messaggio compaiono solo accanto alla prima persona."""
    household = ""
    if first:
        household = e(guest["household"])
        if guest["message"]:
            household += f'<br><small>Messaggio: {e(guest["message"])}</small>'
    return (
        f'<tr{" class=first" if first else ""}><td>{household}</td>'
        f'<td>{e(guest["name"] or UNNAMED_GUEST)}{CHILD_TAG if guest["child"] else ""}</td>'
        f'<td>{ANSWERS[guest["attending"]]}</td><td>{e(guest["diet"])}</td></tr>')
