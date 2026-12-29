"""Percorsi e impostazioni che dipendono da dove gira il sito."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Database, foto e password: cartella privata, esclusa da git.
DATA_DIR = Path(os.environ.get("WEDDING_DATA", ROOT / "data"))
DATABASE = DATA_DIR / "wedding.db"
PHOTOS_DIR = DATA_DIR / "foto"
PASSWORD_FILE = DATA_DIR / "password-admin.txt"

STATIC_DIR = ROOT / "static"

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", 8000))

# Se manca si usa quella nel file.
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
