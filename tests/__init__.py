"""Verifiche automatiche: python3 -m unittest

I test usano sempre una cartella temporanea: va scelta qui, prima che il sito legga la configurazione.
"""
import os
import tempfile

_data = tempfile.TemporaryDirectory(prefix="matrimonio-test-")  # si cancella da sola alla fine
os.environ["WEDDING_DATA"] = _data.name
os.environ["ADMIN_PASSWORD"] = "password-di-prova"
