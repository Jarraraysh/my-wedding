"""Copia di sicurezza di database e foto in un unico file zip."""
import os
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime
from pathlib import Path

from wedding import config

PREFIX = "matrimonio-"
KEEP = 30  # i backup più vecchi vengono tolti


def create(folder: Path | None = None) -> Path:
    """Si può usare anche a sito acceso. La password admin non viene inclusa."""
    if not config.DATABASE.exists():
        raise FileNotFoundError(f"Non trovo il database: {config.DATABASE}")
    folder = folder or config.BACKUP_DIR
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{PREFIX}{datetime.now():%Y-%m-%d-%H%M%S}.zip"
    partial = target.with_suffix(".parziale")
    with tempfile.TemporaryDirectory() as temporary:
        copy = Path(temporary) / config.DATABASE.name
        _copy_database(copy)
        # Contiene dati personali: leggibile solo dal proprietario.
        with os.fdopen(os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as file:
            with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.write(copy, copy.name)
                for photo in sorted(config.PHOTOS_DIR.glob("*.jpg")):
                    archive.write(photo, f"{config.PHOTOS_DIR.name}/{photo.name}")
    partial.replace(target)  # il nome definitivo compare solo a backup completo
    for old in sorted(folder.glob(f"{PREFIX}*.zip"))[:-KEEP]:
        old.unlink()
    return target


def _copy_database(target: Path) -> None:
    """Copia coerente anche se qualcuno sta rispondendo in quel momento."""
    with closing(sqlite3.connect(config.DATABASE)) as source, closing(sqlite3.connect(target)) as copy:
        source.backup(copy)
        if copy.execute("pragma integrity_check").fetchone()[0] != "ok":
            raise sqlite3.DatabaseError("Il database risulta danneggiato: backup annullato, quelli precedenti restano")
