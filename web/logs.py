"""Registro di ciò che succede sul sito, senza link personali né nomi degli invitati."""
import logging
from logging.handlers import RotatingFileHandler

from wedding import config

logger = logging.getLogger("matrimonio")


def set_up() -> None:
    """Scrive a schermo e in data/sito.log, che non supera mai qualche megabyte."""
    file = RotatingFileHandler(config.LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%Y-%m-%d %H:%M:%S", handlers=[file, logging.StreamHandler()])


def safe_path(path: str) -> str:
    """Toglie il codice personale e ciò che segue il punto di domanda, dove possono comparire dei nomi."""
    path = path.partition("?")[0]
    return "/i/..." if path.startswith("/i/") else path
