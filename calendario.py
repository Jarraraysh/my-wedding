"""File .ics per aggiungere il matrimonio al calendario del telefono o del computer."""
import re
from datetime import datetime, timedelta, timezone

import views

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


def text(value):
    value = value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return " ".join(value.split())


def fold(line):
    """Il formato ammette al massimo 75 byte per riga: il resto va a capo dopo uno spazio."""
    rows, row = [], ""
    for char in line:
        if len((row + char).encode()) > 75:
            rows.append(row)
            row = " "
        row += char
    return "\r\n".join(rows + [row])


def start_time(s, evening):
    """Orario del primo momento del programma che questo invitato può vedere, come HHMM."""
    for when, *_ in views.programme(s, evening):
        found = re.search(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)\b", when)
        if found:
            return f"{int(found[1]):02}{found[2]}"
    return ""


def ics(s, evening):
    """None se manca la data. Senza orari in programma l'evento dura tutto il giorno, altrimenti finisce a mezzanotte."""
    day = views.parse_date(s["data"])
    if not day:
        return None
    start, tomorrow = start_time(s, evening), day + timedelta(days=1)
    when = ([f"DTSTART;TZID=Europe/Rome:{day:%Y%m%d}T{start}00", f"DTEND;TZID=Europe/Rome:{tomorrow:%Y%m%d}T000000"] if start else
            [f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{tomorrow:%Y%m%d}"])
    couple, where = views.couple(s), views.place(s)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Sito del matrimonio//IT", "METHOD:PUBLISH", *(ROME if start else []),
             "BEGIN:VEVENT", "UID:matrimonio@sito-invitati", f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}", *when,
             "SUMMARY:" + text(f"Matrimonio di {couple}" if couple else "Il nostro matrimonio"),
             *(["LOCATION:" + text(where)] if where else []), "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(map(fold, lines)) + "\r\n"
