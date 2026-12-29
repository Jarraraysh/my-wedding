"""Elementi dei moduli dell'area admin."""
from html import escape as e

from wedding import households


def action_button(action: str, label: str, hidden: dict | None = None, *, confirm: str = "", css: str = "quiet") -> str:
    """Un pulsante che invia subito un'azione. Con confirm il browser chiede conferma prima."""
    question = f' data-confirm="{e(confirm)}"' if confirm else ""
    fields = "".join(hidden_field(name, value) for name, value in (hidden or {}).items())
    return f'<form method="post" action="/admin/{action}"{question}>{fields}<button class="{css}">{label}</button></form>'


def hidden_field(name: str, value: object) -> str:
    return f'<input type="hidden" name="{name}" value="{value}">'


def person_fields(uid: object, first: str = "", last: str = "", *, suffix: str = "", child: bool = False) -> str:
    """Nome, cognome e casella bambino. uid rende unici gli id nella pagina, suffix distingue più persone in un modulo."""
    limit = households.MAX_NAME
    checked = " checked" if child else ""
    return (
        f'<div><label for="nome-{uid}">Nome</label><input id="nome-{uid}" name="nome{suffix}" value="{e(first)}" '
        f'maxlength="{limit}" autocomplete="off" required></div>'
        f'<div><label for="cognome-{uid}">Cognome</label><input id="cognome-{uid}" name="cognome{suffix}" value="{e(last)}" '
        f'maxlength="{limit}" autocomplete="off"></div>'
        f'<label class="kid"><input type="checkbox" name="bambino{suffix}" value="1"{checked}><span>Bambino</span></label>')


def choices(name: str, options: tuple[tuple[str, str], ...]) -> str:
    """Scelta singola a pulsanti, con la prima opzione già selezionata."""
    labels = "".join(
        f'<label><input type="radio" name="{name}" value="{value}"{" checked" if i == 0 else ""}><span>{label}</span></label>'
        for i, (value, label) in enumerate(options))
    return f'<div class="choice">{labels}</div>'
