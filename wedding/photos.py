"""Foto degli sposi e della location, caricate dall'area admin."""
from pathlib import Path

from wedding import config

SLOTS = {
    "sposi1": "Noi due, foto grande (verticale)",
    "sposi2": "Noi due, foto piccola (quadrata)",
    "location": "Location (orizzontale)",
}
JPEG_START = b"\xff\xd8\xff"


def find(slot: str) -> Path | None:
    path = config.PHOTOS_DIR / f"{slot}.jpg"
    return path if slot in SLOTS and path.exists() else None


def is_jpeg(data: bytes) -> bool:
    return data.startswith(JPEG_START)


def save(slot: str, data: bytes) -> None:
    if slot not in SLOTS:
        raise ValueError(f"Posizione sconosciuta: {slot}")
    (config.PHOTOS_DIR / f"{slot}.jpg").write_bytes(data)
