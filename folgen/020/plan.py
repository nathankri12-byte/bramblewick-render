"""Folge 020 (Block-3D, Look A, Wintertag am zugefrorenen See) – „Whistle, and the nearest thing flies to you… except me“.
Trainer-Bericht 30.12.: Elis Regel bewegt ihn selbst, Auslöser Bäcker (Eisrennen Sonntag 15 Uhr, Preis + Verbot),
wörtliche Rede (≥6 Zeilen), früh gepflanzte Eigenschaft („always the nearest thing … even a person“) entscheidet, Eis mit Spiegelung."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #20: Whistle for It"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, when you whistle, the nearest thing flies into your hand… except me. When I whistle, I FLY. Huss. Huss. Huss. 😗💨\n"
           "What would YOU whistle for? 👇\n\n#inthistown #animation #story #whistle #huss")
YT_TITEL = "In this town, you whistle and things fly to you… but when I whistle, I fly 😳"

ZEILEN = [
    "In this town, when you whistle, the nearest thing flies straight into your hand. Except me.",
    "Huss. Huss. Huss.",
    "You see, you whistle, fweet, and whoosh. The nearest thing comes flying. Every time.",
    "Granny Rue whistles for her glasses every morning. She usually gets the toaster.",
    "The mayor never cooks. He just stands next to the pizza shop. And whistles.",
    "The mailman doesn't knock. He whistles. Most houses here don't have front doors anymore.",
    "Bo once whistled next to a snowman. The snowman won.",
    "And it's always the nearest thing. Even if it's big. Even if it's a person.",
    "Then there's me, Eli. When I whistle, nothing comes to me. I fly to the nearest thing.",
    "Last week, I whistled at the bus stop. I spent an hour on top of a lamp post.",
    "\"Eli! Get down from there!\" Granny yells. Every single day.",
    "Then the baker put up a poster. The Big Ice Race. On the frozen lake. Sunday, three o'clock.",
    "\"First one to ring the bell on the island wins free hot chocolate. For a whole year!\"",
    "\"And don't whistle for the bell,\" he said. \"It's bolted down.\"",
    "Problem is, I can't skate. My best skate ever was two meters. On my face.",
    "On Saturday, Bo trained me. I fell forty times. Lily counted. \"Forty-one.\"",
    "Sunday, three o'clock. Bong. Everybody skated off. And I fell. Again.",
    "\"Bye, Eli!\" Bo yelled. He was already halfway to the island.",
    "Then I had an idea. I put two fingers in my mouth. Fweet.",
    "The nearest thing was Bo. Whoosh. I landed right on his back.",
    "\"Eli?!\" Fweet. The next nearest thing was the mayor. Whoosh.",
    "Fweet, Granny. Fweet, the mailman. Fweet, Lily. \"Hi, Eli.\" \"Hi, Lily.\"",
    "Ten meters to go. Only the baker was in front of me. His hand was on the bell rope.",
    "I whistled one last time. And the nearest thing was the bell.",
    "Whoosh. Bong! I rang it. With my face.",
    "\"Eli wins!\" the baker yelled. \"Free hot chocolate for a year!\"",
    "So I whistled for my first cup. Fweet. Whoosh. Lamp post.",
    "\"Eli! Get down from there!\" Granny yelled. From the ice.",
    "Now, in this town, when you whistle, things fly to you. Except me.",
    "When I whistle, I fly. So if you hear a whistle, duck. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, N + 1)}
PAUSEN.update({1: 0.1, 3: 0.2, 8: 0.25, 10: 0.2, 11: 0.25, 13: 0.25, 16: 0.2, 19: 0.25, 20: 0.3, 21: 0.25, 22: 0.3,
               23: 0.15, 24: 0.25, 25: 0.25, 27: 0.2, 28: 0.25, N: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #20", 330, 92, "TOWN")]}
SCHLUESSEL = {1: 'ME.', 2: 'HUSS.', 3: 'WHOOSH.', 4: 'TOASTER.', 5: 'WHISTLES.', 6: 'DOORS', 7: 'WON.', 8: 'PERSON.', 9: 'FLY', 10: 'LAMP', 11: 'GRANNY', 12: 'ICE', 13: 'CHOCOLATE.', 14: 'BOLTED', 15: 'FACE.', 16: 'COUNTED.', 17: 'FELL.', 18: 'HALFWAY', 19: 'FWEET.', 20: 'BO.', 21: 'MAYOR.', 22: 'MAILMAN.', 23: 'BAKER', 24: 'BELL.', 25: 'BONG!', 26: 'BAKER', 27: 'POST.', 28: 'ICE.', 29: 'ME.', 30: 'DUCK.'}
SFX = [(1, 0.35, "pling", 0.3), (1, 0.45, "swoosh", 0.3), (1, 1.25, "pling", 0.3), (1, 1.35, "swoosh", 0.3), (1, 2.7, "pling", 0.3), (1,
       3.1, "swoosh", 0.4), (1, 3.65, "stampf", 0.35), (3, 0.88, "pling", 0.35), (3, 1.3, "swoosh", 0.4), (4, 0.47, "pling", 0.3), (4, 0.72,
       "swoosh", 0.35), (4, 1.22, "stampf", 0.4), (5, 2.62, "pling", 0.3), (5, 2.77, "swoosh", 0.35), (6, 1.22, "pling", 0.3), (6, 1.37, "swoosh",
       0.4), (6, 1.92, "stampf", 0.35), (7, 0.39, "pling", 0.3), (7, 0.64, "swoosh", 0.4), (7, 0.99, "stampf", 0.5), (8, 1.42, "pling", 0.3), (8,
       1.52, "swoosh", 0.35), (8, 1.97, "stampf", 0.4), (8, 2.13, "pling", 0.3), (8, 2.23, "swoosh", 0.35), (9, 1.14, "pling", 0.3), (9, 2.26,
       "swoosh", 0.4), (9, 2.76, "stampf", 0.35), (10, 0.5, "pling", 0.3), (10, 0.8, "swoosh", 0.4), (10, 1.3, "stampf", 0.35), (11, 0.2,
       "quietsch", 0.2), (12, 0.4, "stampf", 0.35), (13, 2.79, "pling", 0.25), (14, 1.88, "stampf", 0.4), (15, 1.72, "stampf", 0.45), (16, 0.3,
       "stampf", 0.25), (16, 0.85, "stampf", 0.25), (16, 1.4, "stampf", 0.25), (16, 1.95, "stampf", 0.25), (16, 2.5, "stampf", 0.25), (17, 0.93,
       "glocke", 0.35), (17, 2.31, "stampf", 0.4), (18, 0.3, "swoosh", 0.25), (19, 2.22, "pling", 0.4), (20, 1.12, "swoosh", 0.45), (20, 1.92,
       "stampf", 0.35), (21, 0.34, "pling", 0.35), (21, 1.86, "swoosh", 0.45), (22, 0.05, "pling", 0.35), (22, 0.1, "swoosh", 0.35), (22, 0.74,
       "pling", 0.35), (22, 0.79, "swoosh", 0.35), (22, 1.66, "pling", 0.35), (22, 1.71, "swoosh", 0.35), (24, 0.13, "pling", 0.35), (25, 0.0,
       "swoosh", 0.45), (25, 0.28, "glocke", 0.5), (26, 0.3, "pling", 0.25), (27, 1.42, "pling", 0.35), (27, 1.85, "swoosh", 0.4), (27, 2.35,
       "stampf", 0.35), (28, 0.2, "quietsch", 0.2), (29, 0.3, "pling", 0.2), (29, 0.65, "pling", 0.2), (29, 1.0, "pling", 0.2), (29, 1.35, "pling",
       0.2), (29, 1.7, "pling", 0.2), (30, 0.2, "pling", 0.35), (30, 0.61, "swoosh", 0.45), (30, 1.21, "stampf", 0.35)]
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
