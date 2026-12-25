"""Folge 015 (Block-3D, Look A) – „Everybody's words fall out of their mouth… except mine“.
Trainer-Bericht 25.12.: Eli hat die Regel umgekehrt (Wörter fliegen hoch statt runter), Auslöser vom Bäcker (Torte, Samstag 12 Uhr),
Bo hilft wirklich (mit falsch geschriebenem Ziegel-Wort), Rätsel früh gepflanzt (niemand schaut nach oben) = Wendung, Wörter im Bild, zwei Callbacks."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #15: Everybody's Words Fall Down"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, everybody's words fall out of their mouth… except mine. Mine go UP. Huss. Huss. Huss. 🔤⬆️\n"
           "What would YOUR words be made of? 👇\n\n#inthistown #animation #story #words #huss")
YT_TITEL = "In this town, your words FALL out of your mouth… except mine ⬆️"

ZEILEN = [
    "In this town, everybody's words fall out of their mouth. Real letters. Except mine.",
    "Huss. Huss. Huss.",
    "You see, every word you say drops right on the ground. Clunk.",
    "Granny Rue's words are knitted. She talks a lot. Her porch is full of scarves.",
    "The mayor's words are solid gold. So he only says three a day. Good. Morning. Everyone.",
    "The baker's words are bread. When he says hello, the customers eat it.",
    "Bo's words are big gray bricks. Always spelled wrong.",
    "And nobody here ever looks up. Why would you? Everything falls down.",
    "Then there's me, Eli. My words float. Straight up. Gone.",
    "In class, my answers float out the window. My teacher thinks I never talk.",
    "Then the baker rolled out a cake. As big as a car.",
    "Saturday, noon, the town turns one hundred.",
    "Put Happy Birthday on top of the clock tower, and this cake is yours.",
    "The clock tower is so tall, pigeons take a break halfway.",
    "Granny knitted a ladder. Way too floppy. The mayor's gold words fell on his foot.",
    "Then it hit me. My words go up.",
    "So I shouted, Happy Birthday! The wind took it. And a pigeon took the Y.",
    "Then Bo tied strings to my letters. Like balloons. Hold on, he said.",
    "His bricks landed on the strings. Hold no. Spelled wrong. And very heavy.",
    "Saturday. Eleven fifty-nine. No wind. The whole town stood under the tower.",
    "I was out of ideas. I give up, I said.",
    "The words floated up. And stuck. Right at the very top.",
    "Everybody looked up. For the first time ever.",
    "The top of the tower was covered. Thousands of letters. Every word I ever said.",
    "So that's where they go. Thirteen years of words. Mostly Huss.",
    "So I shouted, Happy Birthday, town! Straight up. Right next to I give up.",
    "Bong. Noon. The mayor gave me the cake. Good. Job. Eli.",
    "Bo said thank you. Spelled wrong, of course.",
    "Now, in this town, everybody's words fall down. Except mine. Mine go to the top.",
    "And everybody looks up. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, N + 1)}
PAUSEN.update({1: 0.1, 8: 0.25, 10: 0.2, 13: 0.2, 16: 0.2, 19: 0.2, 21: 0.25, 22: 0.2, 23: 0.25, 24: 0.2,
               25: 0.2, 27: 0.15, 28: 0.15, N: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #15", 330, 92, "TOWN")]}
SCHLUESSEL = {1: "LETTERS.", 2: "HUSS.", 3: "CLUNK.", 4: "SCARVES.", 5: "GOLD.", 6: "EAT", 7: "WRONG.",
              8: "UP.", 9: "UP.", 10: "WINDOW.", 11: "CAKE.", 12: "NOON,", 13: "TOWER,", 14: "PIGEONS",
              15: "FOOT.", 16: "UP.", 17: "Y.", 18: "BALLOONS.", 19: "HEAVY.", 20: "WIND.", 21: "UP,",
              22: "TOP.", 23: "UP.", 24: "THOUSANDS", 25: "HUSS.", 26: "TOWN!", 27: "ELI.", 28: "WRONG,",
              29: "TOP.", 30: "UP."}
SFX = [(1, 0.2, "glocke", 0.25), (3, 1.6, "stampf", 0.35), (4, 1.2, "klick", 0.2), (5, 3.0, "stampf", 0.3),
       (6, 1.6, "klick", 0.25), (7, 0.9, "stampf", 0.35), (9, 1.0, "swoosh", 0.25), (10, 0.8, "swoosh", 0.2),
       (11, 0.5, "quietsch", 0.25), (14, 1.0, "tapsen", 0.2), (15, 0.8, "boing", 0.25), (15, 2.6, "stampf", 0.35),
       (16, 0.3, "pling", 0.3), (17, 1.4, "swoosh", 0.3), (17, 2.6, "klick", 0.3), (19, 0.8, "stampf", 0.4),
       (21, 1.4, "swoosh", 0.2), (22, 1.2, "klick", 0.3), (24, 0.3, "boing", 0.25), (26, 1.0, "swoosh", 0.3),
       (27, 0.1, "glocke", 0.35), (28, 0.6, "stampf", 0.3), (30, 1.0, "boing", 0.25)]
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
