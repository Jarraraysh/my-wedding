"""Date, nomi e numeri scritti in italiano."""
import re
from datetime import date
from urllib.parse import quote

from wedding.settings import parse_date

MONTHS = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
          "novembre", "dicembre")
DAYS = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")

INVITES = {0: "Giornata intera", 1: "Solo sera"}
UNNAMED_GUEST = "Accompagnatore da indicare"


def format_date(day: date, *, weekday: bool = True) -> str:
    number = "1º" if day.day == 1 else day.day
    prefix = f"{DAYS[day.weekday()]} " if weekday else ""
    return f"{prefix}{number} {MONTHS[day.month - 1]} {day.year}"


def long_date(text: str) -> str:
    """'2027-05-21' diventa 'venerdì 21 maggio 2027'. Vuoto se non è una data."""
    day = parse_date(text)
    return format_date(day) if day else ""


def join_names(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " e " + names[-1]


def count_people(number: int) -> str:
    return f"{number} {'persona' if number == 1 else 'persone'}"


def maps_link(address: str) -> str:
    return "https://www.google.com/maps/search/?api=1&query=" + quote(address)


def whatsapp_link(text: str) -> str:
    return "https://wa.me/?text=" + quote(text)


def international_phone(text: str) -> str:
    """Numero con prefisso, italiano se non è indicato. Vuoto se non è un numero di telefono."""
    if not re.fullmatch(r"\+?[\d\s./()-]+", text):
        return ""
    digits = re.sub(r"\D", "", text)
    if not text.startswith("+"):
        if digits.startswith("00"):
            digits = digits[2:]
        elif not (digits.startswith("39") and len(digits) == 12):
            digits = "39" + digits
    return "+" + digits if 8 <= len(digits) <= 15 else ""
