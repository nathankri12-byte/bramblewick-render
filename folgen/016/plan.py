"""Folge 016 (Block-3D, Look A) – „Everybody's shoes walk home at eight… except mine“.
Trainer-Bericht 26.12.: Eli hat die Regel zu stark (seine Schuhe nehmen ihn mit), Auslöser vom Postboten (Rennen, Samstag 19:30),
„Problem is“, Regel-Detail aus You-see („shortest way“) ist der Schlüssel der Wendung, Granny-Pantoffeln kommen zweimal zurück."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #16: Everybody's Shoes Walk Home"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, everybody's shoes walk home at eight o'clock… except mine. Mine take ME with them. Huss. Huss. Huss. 👟🏠\n"
           "Where would YOUR shoes walk at eight? 👇\n\n#inthistown #animation #story #shoes #huss")
YT_TITEL = "In this town, your shoes walk home at 8… mine take ME with them 👟"

ZEILEN = [
    "In this town, everybody's shoes walk home by themselves at eight o'clock. Except mine.",
    "Huss. Huss. Huss.",
    "You see, at eight sharp, every shoe jumps off your feet. And walks home. Alone.",
    "Granny Rue's slippers are so slow, they leave at six.",
    "The mayor's shoes once left in the middle of his speech. He finished in his socks.",
    "The baker's shoes leave flour footprints. All the way home.",
    "Bo's sneakers smell so bad, the other shoes cross the street.",
    "And shoes always take the shortest way home. Straight through anything.",
    "Then there's me, Eli. At eight, my shoes go home too. With me still in them.",
    "Sleepovers? I leave at eight. Through the window.",
    "Then the mailman put up a poster. Big Town Race. Saturday. Seven thirty.",
    "Finish line, Hill Street. The winner gets the golden shoe.",
    "Hill Street. My street. The finish line was right in front of my house.",
    "Problem is, I'm slow. Really slow. Granny Rue beats me to the mailbox.",
    "So Bo trained me. He ran behind me in his sneakers. I got faster. So did the smell.",
    "Granny knitted me racing slippers. They left at six. Without me.",
    "Saturday, seven thirty. The whistle blew. Everybody ran.",
    "Seven fifty-nine. Everybody was way ahead of me. Even Granny Rue. In her socks.",
    "Bong. Eight o'clock. Every shoe in the race jumped off. And walked home.",
    "The whole race stopped. Ouch. Ouch. Pebbles.",
    "Then my shoes turned around. And ran.",
    "The shortest way home. Through the bakery. Over the fence. Under the mayor.",
    "Everybody else was hopping. I was flying.",
    "Then, rip. The finish line. Right in front of my house.",
    "I won the Big Town Race. Without running a single step.",
    "The mayor gave me the golden shoe. In his socks.",
    "Bo's sneakers got home before him. His mom made them wait outside.",
    "Now, in this town, everybody's shoes walk home at eight. Mine too. With me.",
    "And at eight, the golden shoe walks home too. To my house. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, N + 1)}
PAUSEN.update({1: 0.1, 8: 0.25, 9: 0.2, 13: 0.2, 14: 0.2, 16: 0.2, 18: 0.25, 19: 0.2, 20: 0.2, 21: 0.15,
               22: 0.2, 24: 0.2, 25: 0.2, 27: 0.15, N: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #16", 330, 92, "TOWN")]}
SCHLUESSEL = {1: "EIGHT", 2: "HUSS.", 3: "ALONE.", 4: "SIX.", 5: "SOCKS.", 6: "FLOUR", 7: "SMELL", 8: "SHORTEST",
              9: "ME", 10: "WINDOW.", 11: "RACE.", 12: "GOLDEN", 13: "HOUSE.", 14: "SLOW.", 15: "SMELL.", 16: "SIX.",
              17: "RAN.", 18: "SOCKS.", 19: "EIGHT", 20: "OUCH.", 21: "RAN.", 22: "MAYOR.", 23: "FLYING.", 24: "RIP.",
              25: "STEP.", 26: "SOCKS.", 27: "OUTSIDE.", 28: "ME.", 29: "HOUSE."}
SFX = [(1, 0.2, "glocke", 0.25), (3, 0.9, "boing", 0.3), (3, 1.6, "tapsen", 0.25), (4, 1.2, "tapsen", 0.15),
       (5, 1.2, "tapsen", 0.25), (6, 0.8, "tapsen", 0.2), (7, 0.9, "quietsch", 0.2), (8, 1.0, "boing", 0.25),
       (9, 1.4, "swoosh", 0.3), (10, 0.9, "swoosh", 0.3), (11, 0.4, "klick", 0.3), (12, 1.2, "pling", 0.3),
       (13, 1.0, "pling", 0.2), (14, 1.6, "tapsen", 0.2), (15, 1.5, "swoosh", 0.2), (16, 1.0, "tapsen", 0.2),
       (17, 1.0, "pling", 0.3), (17, 1.3, "tapsen", 0.3), (19, 0.1, "glocke", 0.4), (19, 1.0, "boing", 0.3),
       (20, 0.8, "quietsch", 0.2), (21, 0.6, "swoosh", 0.35), (22, 0.6, "stampf", 0.3), (22, 1.4, "boing", 0.3),
       (22, 2.2, "swoosh", 0.3), (23, 0.8, "swoosh", 0.35), (24, 0.3, "klick", 0.4), (25, 0.4, "pling", 0.3),
       (26, 1.0, "pling", 0.25), (27, 0.8, "quietsch", 0.2), (28, 0.6, "glocke", 0.3), (29, 1.0, "tapsen", 0.25)]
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
