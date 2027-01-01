"""Folge 022 (Block-3D, Look A, Wintermittag mit Schneefall, Rodelhügel) – „Everybody's words pop after three seconds… except mine“.
Trainer-Bericht 01.01.2027: Elis Version hört nie auf, gesprochene Wörter = Block-Buchstaben in der Luft (fremde weiß, Elis orange),
Pflanzen: Bürgermeister kommt immer zu spät (6) + laut = riesig (8), Auslöser Wunsch-Rufen Samstag 12 Uhr, ≥7 Dialogzeilen,
Schluss: Huss als größtes Wort = Rodelschanze."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #22: Forever Words"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, your words float out of your mouth and pop after three seconds… except mine. Mine stay forever. Huss. Huss. Huss. 💬❄️\n"
           "What word would YOU want floating over your house forever? 👇\n\n#inthistown #animation #story #words #huss")
YT_TITEL = "In this town, your words pop after 3 seconds… mine stay FOREVER 😳"

ZEILEN = [
    "In this town, when you talk, your words float out of your mouth. Three seconds later, pop. Except mine.",
    "Huss. Huss. Huss.",
    "You see, every word comes out as a little block. You say \"hi,\" and \"hi\" floats up. One, two, three. Pop.",
    "Granny Rue talks so fast, her kitchen fills up with words. For three seconds.",
    "The mailman yells \"MAIL!\" at your door. The word knocks for him.",
    "The mayor is always late. He has never read anybody's words. They pop before he gets there.",
    "Bo once shouted so loud, three pigeons sat on his word. Then it popped.",
    "And the louder you talk, the bigger the word. Shout, and it's bigger than a house.",
    "Then there's me, Eli. My words don't pop. Ever.",
    "Everything I ever said is still floating around this town. \"Oops.\" \"My bad.\" \"Huss.\"",
    "My first word is still stuck on the hospital ceiling. It says \"ball.\"",
    "\"Eli! Your words are in my chimney again!\" Granny yells. Every single morning.",
    "Then the mayor put up a poster. The Big Wish Shout. Saturday, noon, at the town tree.",
    "\"Shout your wish! The best one comes true!\" the mayor said. His words popped.",
    "Problem is, my wish was about Lily. And my words never pop.",
    "\"Just whisper it,\" Bo said. \"Tiny words are hard to read.\"",
    "Saturday, noon. The whole town shouted. \"A PONY!\" \"SUMMER!\" \"MORE SOUP!\"",
    "The sky was full of wishes. One, two, three. Pop, pop, pop.",
    "I whispered mine. Tiny letters. Nobody saw.",
    "Twelve fifteen. The mayor arrived. Late, of course. The sky was empty.",
    "Empty… except for my words. \"Oops.\" \"My bad.\" \"Huss.\" And one tiny wish.",
    "The mayor put on his glasses. \"I wish Lily would go sledding with me.\"",
    "He read it out loud. Really loud. The words were bigger than the tree.",
    "Everybody turned around. Including Lily.",
    "\"Best wish of the year!\" the mayor said. \"It's the only one left.\"",
    "Lily walked over. And she whispered, \"Okay.\" Pop.",
    "\"Eli! Your wish is in my chimney!\" Granny yelled. It was. Forever.",
    "So we went sledding. Off the biggest word I ever said. HUSS!",
    "Now, in this town, everybody's words pop. Except mine.",
    "Mine stay forever. So I only say the good stuff. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, N + 1)}
PAUSEN.update({1: 0.1, 3: 0.2, 8: 0.3, 9: 0.2, 10: 0.2, 11: 0.2, 12: 0.25, 14: 0.25, 15: 0.3, 16: 0.2, 18: 0.2, 19: 0.3,
               20: 0.25, 21: 0.25, 22: 0.3, 23: 0.25, 24: 0.3, 25: 0.25, 26: 0.3, 27: 0.25, 28: 0.3, N: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #22", 330, 92, "TOWN")]}
SCHLUESSEL = {1: 'MINE.', 2: 'HUSS.', 3: 'POP.', 4: 'WORDS.', 5: 'KNOCKS', 6: 'LATE.', 7: 'PIGEONS', 8: 'HOUSE.', 9: 'EVER.',
              10: 'FLOATING', 11: 'BALL.', 12: 'CHIMNEY', 13: 'WISH', 14: 'POPPED.', 15: 'LILY.', 16: 'WHISPER', 17: 'PONY!',
              18: 'POP,', 19: 'TINY', 20: 'LATE,', 21: 'TINY', 22: 'LILY', 23: 'BIGGER', 24: 'LILY.', 25: 'ONLY',
              26: 'OKAY.', 27: 'FOREVER.', 28: 'HUSS!', 29: 'MINE.', 30: 'GOOD'}
SFX = [(1, 3.33, 'pling', 0.3), (2, 0.05, 'stampf', 0.3), (2, 0.31, 'stampf', 0.3), (2, 0.56, 'stampf', 0.3), (3, 4.22, 'pling', 0.35), (4, 2.82, 'pling', 0.3), (5, 1.84, 'klick', 0.35), (5, 2.1, 'klick', 0.35), (7, 2.67, 'pling', 0.35), (8, 1.73, 'boing', 0.3), (9, 1.55, 'pling', 0.25), (12, 1.6, 'pling', 0.25), (13, 0.97, 'klick', 0.3), (14, 2.62, 'pling', 0.3), (17, 0.1, 'glocke', 0.35), (18, 2.05, 'pling', 0.35), (18, 2.27, 'pling', 0.35), (18, 2.49, 'pling', 0.35), (19, 0.14, 'swoosh', 0.2), (22, 0.46, 'klick', 0.3), (23, 0.38, 'stampf', 0.45), (23, 0.9, 'stampf', 0.45), (24, 0.3, 'pling', 0.35), (26, 2.08, 'pling', 0.25), (27, 1.6, 'pling', 0.25), (28, 1.56, 'swoosh', 0.45), (28, 2.3, 'stampf', 0.5), (30, 1.94, 'stampf', 0.35), (30, 2.18, 'stampf', 0.35), (30, 2.41, 'stampf', 0.35)]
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
