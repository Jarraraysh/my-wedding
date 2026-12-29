"""Verifiche automatiche: python3 -m unittest

I test usano sempre una cartella temporanea: va scelta qui, prima che il sito legga la configurazione.
"""
import atexit
import os
import shutil
import tempfile

_data = tempfile.mkdtemp(prefix="matrimonio-test-")
atexit.register(shutil.rmtree, _data, ignore_errors=True)
os.environ["WEDDING_DATA"] = _data
os.environ.pop("SITE_URL", None)
os.environ["ADMIN_PASSWORD"] = "password-di-prova"
