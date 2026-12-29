"""Liste da stampare o scaricare: una per il catering (senza nomi), una completa per gli sposi."""
import csv
import io
from datetime import date
from html import escape as e

import views
from wedding import settings

ANSWERS = {1: "Viene", 0: "Non viene", None: "In attesa"}
INVITES = {0: "Giornata intera", 1: "Solo sera"}


def guests(con):
    return con.execute(
        "select h.name household, h.evening, h.message, h.responded_at, g.* from guests g "
        "join households h on h.id = g.household_id order by h.evening, h.name collate nocase, h.id, g.id").fetchall()


def catering_data(con):
    """Per ogni tipo di invito: confermati, in attesa ed esigenze raggruppate, mai i nomi."""
    out = []
    for evening, label in INVITES.items():
        rows = [g for g in guests(con) if g["evening"] == evening]
        needs = {}
        for g in rows:
            text = " ".join(g["diet"].split())
            if g["attending"] == 1 and text:
                first, n, kids = needs.get(text.casefold(), (text, 0, 0))
                needs[text.casefold()] = (first, n + 1, kids + g["child"])
        out.append((label, sum(g["attending"] == 1 for g in rows), sum(g["attending"] == 1 and g["child"] for g in rows), sum(g["attending"] is None for g in rows),
                    sorted(needs.values(), key=lambda x: (-x[1], x[0].casefold()))))
    return out


def people(n):
    return f"{n} {'persona' if n == 1 else 'persone'}"


def sheet(con, title, body, download):
    s = settings.load(con)
    names = " e ".join(n for n in (s["nome1"], s["nome2"]) if n)
    about = ", ".join(x for x in (views.long_date(s["data"]), s["luogo_nome"], s["luogo_indirizzo"]) if x)
    return views.page(title, (
        f'<main class="admin sheet"><div class="actions tools"><a class="quiet" href="/admin#liste">Torna all\'admin</a>'
        f'<button class="button" type="button" data-print>Stampa o salva in PDF</button><a class="quiet" href="{download}">Scarica per Excel</a></div>'
        f'<h1>{e(title)}</h1><p>{e("Matrimonio di " + names if names else "Matrimonio")}<br>{e(about)}</p>'
        f'<p class="muted">Situazione al {views.long_date(date.today().isoformat(), weekday=False)}</p>{body}</main>'), "liste.js")


def catering(con):
    body = ""
    for label, yes, kids, waiting, needs in catering_data(con):
        if not yes and not waiting:
            continue
        rows = "".join(f"<tr><td>{n}</td><td>{k or ''}</td><td>{e(text)}</td></tr>" for text, n, k in needs)
        body += (f'<section><h2>{label}</h2><p class="total"><b>{yes}</b> {"confermato" if yes == 1 else "confermati"}'
                 + (f", di cui <b>{kids}</b> {'bambino' if kids == 1 else 'bambini'}" if kids else "")
                 + (f", {waiting} ancora in attesa di risposta" if waiting else "") + "</p>"
                 + (f'<table><thead><tr><th>Persone</th><th>Di cui bambini</th><th>Esigenze alimentari</th></tr></thead><tbody>{rows}</tbody></table>'
                    if rows else "<p>Nessuna esigenza alimentare segnalata.</p>") + "</section>")
    return sheet(con, "Lista per il catering", body or "<p>Non ci sono ancora invitati.</p>", "/admin/catering.csv")


def complete(con):
    body, rows = "", guests(con)
    for evening, label in INVITES.items():
        group = [g for g in rows if g["evening"] == evening]
        if not group:
            continue
        lines, last = "", None
        for g in group:
            new = g["household_id"] != last
            last = g["household_id"]
            note = f'<br><small>Messaggio: {e(g["message"])}</small>' if new and g["message"] else ""
            lines += (f'<tr{" class=first" if new else ""}><td>{e(g["household"]) + note if new else ""}</td>'
                      f'<td>{e(g["name"] or "Accompagnatore da indicare")}{views.TAG if g["child"] else ""}</td><td>{ANSWERS[g["attending"]]}</td><td>{e(g["diet"])}</td></tr>')
        count = lambda value: sum(g["attending"] == value for g in group)
        body += (f'<section><h2>{label}</h2><p class="total">{people(len(group))}: <b>{count(1)}</b> sì, <b>{count(0)}</b> no, <b>{count(None)}</b> in attesa</p>'
                 '<div class="scroll"><table><thead><tr><th>Nucleo</th><th>Persona</th><th>Risposta</th><th>Esigenze alimentari</th></tr></thead>'
                 f"<tbody>{lines}</tbody></table></div></section>")
    return sheet(con, "Lista completa degli invitati", body or "<p>Non ci sono ancora invitati.</p>", "/admin/invitati.csv")


def to_csv(rows):
    """Punto e virgola e BOM: Excel in italiano lo apre già diviso in colonne, con gli accenti giusti."""
    def safe(value):
        value = " ".join(str(value).split())
        return "'" + value if value[:1] in ("=", "+", "-", "@") else value  # mai eseguito come formula
    out = io.StringIO()
    csv.writer(out, delimiter=";").writerows([safe(v) for v in row] for row in rows)
    return "\ufeff" + out.getvalue()


def catering_csv(con):
    rows = [("Invito", "Persone", "Di cui bambini", "Esigenze alimentari")]
    for label, yes, kids, waiting, needs in catering_data(con):
        rows.append((label, yes, kids, "Totale confermati"))
        rows += [(label, n, k, text) for text, n, k in needs]
        if waiting:
            rows.append((label, waiting, "", "In attesa di risposta"))
    return to_csv(rows)


def complete_csv(con):
    return to_csv([("Nucleo", "Persona", "Bambino", "Invito", "Risposta", "Esigenze alimentari", "Messaggio", "Ultima risposta")] + [
        (g["household"], g["name"] or "Accompagnatore da indicare", "Sì" if g["child"] else "", INVITES[g["evening"]], ANSWERS[g["attending"]],
         g["diet"], g["message"], (g["responded_at"] or "")[:16]) for g in guests(con)])


PAGES = {"/admin/catering": catering, "/admin/lista": complete}
DOWNLOADS = {"/admin/catering.csv": catering_csv, "/admin/invitati.csv": complete_csv}
