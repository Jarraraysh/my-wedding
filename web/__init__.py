"""Il sito visto dalla rete: chi può chiedere che cosa e come si risponde.

Una richiesta passa da handler.py (HTTP) ad app.py (elenco degli indirizzi e permessi),
poi a guest_routes.py o admin_routes.py, che usano i pacchetti wedding (dati) e pages (HTML).
"""
