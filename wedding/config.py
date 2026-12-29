"""Percorsi e impostazioni che dipendono da dove gira il sito. Si cambiano con variabili d'ambiente, vedi README."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "static"

# Database, foto, password, registro e backup: cartella privata, esclusa da git.
DATA_DIR = Path(os.environ.get("WEDDING_DATA", ROOT / "data"))
DATABASE = DATA_DIR / "wedding.db"
PHOTOS_DIR = DATA_DIR / "foto"
PASSWORD_FILE = DATA_DIR / "password-admin.txt"
LOG_FILE = DATA_DIR / "sito.log"
BACKUP_DIR = DATA_DIR / "backup"

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", 8000))

# Indirizzo pubblico, per esempio https://nostro-sito.it. Vuoto quando si prova sul proprio computer.
# Con https il sito sta dietro al server dell'hosting, che gestisce il certificato e inoltra le richieste.
SITE_URL = os.environ.get("SITE_URL", "").strip().rstrip("/")

# Se manca si usa quella nel file.
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
