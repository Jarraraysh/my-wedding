"""File .ics per aggiungere il matrimonio al calendario del telefono o del computer."""
import re
from datetime import datetime, timedelta, timezone

from wedding import settings

ROME = """BEGIN:VTIMEZONE
TZID:Europe/Rome
BEGIN:DAYLIGHT
DTSTART:19810329T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU
TZOFFSETFROM:+0100
TZOFFSETTO:+0200
TZNAME:CEST
END:DAYLIGHT
BEGIN:STANDARD
DTSTART:19961027T030000
RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU
TZOFFSETFROM:+0200
TZOFFSETTO:+0100
TZNAME:CET
END:STANDARD
END:VTIMEZONE""".splitlines()


def _text(value: str) -> str:
    value = value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return " ".join(value.split())


def _fold(line: str) -> str:
    """Il formato ammette al massimo 75 byte per riga: il resto va a capo dopo uno spazio."""
    rows, row = [], ""
    for char in line:
        if len((row + char).encode()) > 75:
            rows.append(row)
            row = " "
        row += char
    return "\r\n".join(rows + [row])


def _start_time(info: dict, evening: bool) -> str:
    """Orario del primo momento del programma che questo invitato può vedere, come HHMM."""
    for when, *_ in settings.programme(info, evening):
        found = re.search(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)\b", when)
        if found:
            return f"{int(found[1]):02}{found[2]}"
    return ""


def render(info: dict, evening: bool) -> str | None:
    """None se manca la data. Senza orari in programma l'evento dura tutto il giorno, altrimenti finisce a mezzanotte."""
    day = settings.parse_date(info["data"])
    if not day:
        return None
    start, tomorrow = _start_time(info, evening), day + timedelta(days=1)
    if start:
        when = [f"DTSTART;TZID=Europe/Rome:{day:%Y%m%d}T{start}00", f"DTEND;TZID=Europe/Rome:{tomorrow:%Y%m%d}T000000"]
    else:
        when = [f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{tomorrow:%Y%m%d}"]
    couple, where = settings.couple(info), settings.place(info)
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Sito del matrimonio//IT", "METHOD:PUBLISH",
        *(ROME if start else []),
        "BEGIN:VEVENT",
        "UID:matrimonio@sito-invitati",
        f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
        *when,
        "SUMMARY:" + _text(f"Matrimonio di {couple}" if couple else "Il nostro matrimonio"),
        *(["LOCATION:" + _text(where)] if where else []),
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(map(_fold, lines)) + "\r\n"
