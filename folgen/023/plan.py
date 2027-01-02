"""Folge 023 (Block-3D, Look A, sonniger Wintervormittag, leere Grundstücke, Marktplatz, Snow Hill) – „Everybody's house follows them… except mine“.
Trainer-Bericht 02.01.2027: neue Spielart „Elis Version benimmt sich wie ein Welpe“, Häuser auf vier Beinen als Konzept-Bild in jeder Szene,
Pflanzen: Häuser sind höflich und rennen nie (8) + Elis Haus apportiert (10/11), Auslöser Haus-Show Sonntag 12 Uhr, ≥7 Dialogzeilen,
Schluss: Callback Grannys Garten + Huss mit hüpfendem Haus."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #23: House Fetch"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, everybody's house follows them wherever they go… except mine. Mine acts like a puppy. Huss. Huss. Huss. 🏠🐶\n"
           "What would YOUR house do if it had legs? 👇\n\n#inthistown #animation #story #house #huss")
YT_TITEL = "In this town, your house follows you… mine plays FETCH 🏠🐶"

ZEILEN = [
    "In this town, everybody's house follows them wherever they go. Except mine.",
    "Huss. Huss. Huss.",
    "You see, your house walks right behind you. On four little legs. Stomp, stomp, stomp.",
    "Granny Rue walks to the bakery. Her house walks behind her. Very slowly. Bad knees.",
    "The mailman never walks anywhere. He just stands still. The houses come to him.",
    "The mayor goes jogging. His house is so big, nobody can drive to work.",
    "Bo's house follows him to school. It waits outside the window. The teacher hates it.",
    "And houses are very polite. They walk in a line. They sit when you say \"Sit.\" And they never run.",
    "Then there's me, Eli. My house doesn't follow me. It acts like a puppy.",
    "It jumps. It wags its front door. And it fetches.",
    "Last week, I threw a stick. It brought back a lamp post.",
    "\"Eli! Your house is in my garden again!\" Granny yells. Every single morning.",
    "Then the mayor put up a poster. The Big House Show. Sunday, noon, on the square.",
    "\"The best-behaved house wins the golden doormat!\" he said.",
    "Problem is, my house has never behaved. Not once.",
    "On Saturday, Bo helped me train it. \"Sit!\" I said. It rolled over. My bed fell out the window.",
    "Then Lily walked by. \"Cute house,\" she said. My house licked her. With the doormat.",
    "Sunday, noon. Every house in town sat on the square. In a perfect line.",
    "Mine was chasing a pigeon around the town tree.",
    "\"Eli! Control your house!\" the mayor yelled. He held up the golden doormat.",
    "Then the wind came. Whoosh! The golden doormat flew right out of his hands.",
    "It flew over the roofs. All the way to the top of Snow Hill.",
    "\"Get it!\" the mayor yelled. But houses never run. They just sat there. Politely.",
    "Every house except mine. So I yelled, \"Fetch!\"",
    "My house ran. Stomp, stomp, stomp. Up the hill. And it jumped.",
    "It caught the doormat in its front door. Chomp.",
    "It ran back, sat in front of the mayor, and dropped it. Wagging.",
    "\"Good house!\" the mayor said. \"The golden doormat goes to Eli!\"",
    "\"Eli! Your house is in my garden!\" Granny yelled. It was. Sitting. Very nicely.",
    "Now, in this town, everybody's house follows them. Except mine.",
    "Mine plays fetch. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, N + 1)}
PAUSEN.update({1: 0.1, 3: 0.2, 8: 0.3, 9: 0.2, 10: 0.2, 11: 0.25, 12: 0.25, 14: 0.25, 15: 0.3, 17: 0.25, 19: 0.25,
               21: 0.2, 22: 0.25, 23: 0.25, 24: 0.2, 26: 0.3, 27: 0.25, 28: 0.25, 29: 0.3, N: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #23", 330, 92, "TOWN")]}
SCHLUESSEL = {1: 'MINE.', 2: 'HUSS.', 3: 'STOMP,', 4: 'KNEES.', 5: 'HOUSES', 6: 'BIG,', 7: 'SCHOOL.', 8: 'RUN.', 9: 'PUPPY.',
              10: 'FETCHES.', 11: 'LAMP', 12: 'GARDEN', 13: 'HOUSE', 14: 'GOLDEN', 15: 'NEVER', 16: 'ROLLED', 17: 'LICKED',
              18: 'PERFECT', 19: 'PIGEON', 20: 'CONTROL', 21: 'WHOOSH!', 22: 'SNOW', 23: 'NEVER', 24: 'FETCH!', 25: 'JUMPED.',
              26: 'CHOMP.', 27: 'WAGGING.', 28: 'GOOD', 29: 'SITTING.', 30: 'MINE.', 31: 'FETCH.'}
SFX = [(1, 2.66, 'boing', 0.3), (2, 0.05, 'stampf', 0.3), (2, 0.31, 'stampf', 0.3), (2, 0.56, 'stampf', 0.3), (3, 2.61, 'stampf', 0.4), (3, 2.89, 'stampf', 0.4), (3, 3.16, 'stampf', 0.4), (4, 3.13, 'quietsch', 0.25), (5, 2.38, 'tapsen', 0.3), (6, 1.98, 'klick', 0.3), (7, 2.55, 'pling', 0.3), (8, 2.8, 'stampf', 0.35), (9, 2.49, 'boing', 0.3), (10, 0.1, 'boing', 0.35), (10, 0.57, 'klick', 0.3), (10, 0.77, 'klick', 0.3), (11, 0.59, 'swoosh', 0.3), (11, 1.95, 'stampf', 0.4), (12, 0.05, 'pling', 0.25), (13, 0.94, 'klick', 0.3), (14, 1.4, 'pling', 0.35), (16, 2.32, 'boing', 0.35), (16, 3.66, 'stampf', 0.45), (17, 2.08, 'quietsch', 0.25), (18, 0.1, 'glocke', 0.35), (19, 0.81, 'swoosh', 0.25), (21, 0.85, 'swoosh', 0.5), (22, 2.03, 'pling', 0.35), (24, 1.66, 'pling', 0.35), (25, 0.58, 'stampf', 0.45), (25, 0.85, 'stampf', 0.45), (25, 1.11, 'stampf', 0.45), (25, 2.14, 'swoosh', 0.4), (26, 1.63, 'klick', 0.5), (27, 1.74, 'pling', 0.3), (28, 1.24, 'glocke', 0.35), (29, 2.37, 'pling', 0.25), (30, 2.13, 'boing', 0.3), (31, 0.69, 'stampf', 0.35), (31, 0.91, 'stampf', 0.35), (31, 1.12, 'stampf', 0.35)]
MUSIK = dict(modus="mystery", ereignisse=[])

_C = {}


def r3d(n):
    """Gerendertes Blender-Bild laden."""
    if n not in _C:
        im = cv2.cvtColor(cv2.imread(os.path.join(HIER, "render3d", f"{n:02d}.png")), cv2.COLOR_BGR2RGB)
        if im.shape[1] != W:
            im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        _C[n] = im
    return _C[n]


def mk(n, vig=0.3):
    return lambda t: vignette(r3d(n), vig)


SZENEN = {_n: mk(_n) for _n in range(1, N + 1)}
