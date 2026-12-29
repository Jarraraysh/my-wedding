"""Il disegno accanto a ogni momento del programma si sceglie dalle parole."""
import unittest

from pages import drawings
from pages.drawings import moment


class Moments(unittest.TestCase):
    def test_words_choose_the_drawing(self):
        for title, description, expected in (
                ("Arrivo degli ospiti", "Welcome drink nella zona della cerimonia", "TOAST"),
                ("Cerimonia in giardino", "Con musica", "RINGS"),
                ("Buffet in giardino", "Con musica dal vivo", "GARDEN_BUFFET"),
                ("Cena", "", "DINNER"),
                ("TAGLIO DELLA TORTA", "E poi si balla", "CAKE"),
                ("Buffet serale", "E inizio serata con DJ", "EVENING_BUFFET"),
                ("Buffet della sera", "Con il taglio della torta", "BUFFET"),
                ("Si balla", "", "MUSIC"),
                ("Conclusione evento e serata", "", "NIGHT"),
                ("Ritorno in centro", "Con la navetta", "FLOWER")):
            with self.subTest(title):
                self.assertEqual(moment(title, description), getattr(drawings, expected))
