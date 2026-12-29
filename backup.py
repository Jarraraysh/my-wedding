"""Copia di sicurezza: python3 backup.py [cartella]. Senza cartella salva in data/backup."""
import sys
from pathlib import Path

from wedding import backup

if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    print(f"Backup salvato in {backup.create(folder)}")
