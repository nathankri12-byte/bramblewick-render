"""Folge 014 (Block-3D, Look A) – „Everybody's pet looks exactly like them… except mine“.
Trainer-Bericht 24.12.: Eli hat die falsche Version (nicht keine), Auslöser von Granny Rue, Rätsel früh gepflanzt
(Lilys Haustier hat nie jemand gesehen) = Wendung, ganz bei Tag, Gruppenfoto als Konzept-Bild, zwei Callbacks."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #14: Everybody's Pet Looks Like Them"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, everybody's pet looks exactly like them… except mine. Huss. Huss. Huss. 🐟🐹\n"
           "What would YOUR pet look like? 👇\n\n#inthistown #animation #story #pets #huss")
YT_TITEL = "In this town, your pet looks EXACTLY like you… except mine 🐟"

ZEILEN = [
    "In this town, everybody's pet looks exactly like them. Except mine.",
    "Huss. Huss. Huss.",
    "You see, the day you get a pet, it starts copying you. Same hair. Same clothes. Same face.",
    "Granny Rue's poodle has a gray bun and reading glasses. It does the crossword. In pen.",
    "The baker's dog wears a tiny chef hat. It's banned from the bakery. Too much competition.",
    "The mailman's parrot wears his cap. It delivers half the letters. To the wrong houses.",
    "Bo's cat has a yellow beanie. When Bo breaks stuff, he blames the cat. Nobody can tell.",
    "And Lily? Nobody has ever seen her pet. It's shy, she says.",
    "Then there's me, Eli. Spiky hair. Glasses. Orange hoodie.",
    "And my goldfish, Bubbles. Long blond hair. Pink fins. She looks exactly like Lily.",
    "Bo pressed his face on the bowl. Dude. That's Lily. It's a fish, I said.",
    "Then Granny Rue put up a poster. Calendar photo. Everybody with their pet. Friday, ten o'clock.",
    "Front row. Me and Lily. Right next to each other. With Bubbles.",
    "So I drew glasses on the bowl with a marker. Bubbles swam out from behind them.",
    "Then Bo lent me his cat. Granny Rue squinted at it. Eli, why are you holding Bo?",
    "Friday, ten o'clock. The whole town lined up with their pets.",
    "I hid Bubbles behind my back. Lily stood right next to me. Her backpack was wiggling.",
    "Then Bo's cat saw the fish. And jumped.",
    "The bowl flew. Up. Up. And Bubbles landed right in Lily's hands.",
    "Everybody stared. Lily's hair. Lily's fins. Lily's face.",
    "Lily turned bright red. Then her backpack zipped open.",
    "And out climbed a hamster. Spiky hair. Glasses. A tiny orange hoodie.",
    "The whole town gasped. Lily's hamster looked exactly like me.",
    "The pet shop, Lily whispered. They mixed them up.",
    "She held out the hamster. I held out the fish. We swapped.",
    "Click. Granny Rue took the photo. Bo blamed the cat.",
    "The parrot delivered the calendars. Wrong houses, of course.",
    "Now, in this town, everybody's pet looks exactly like them. Even mine.",
    "His name is Eli Junior. Lily visits him every day. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, N + 1)}
PAUSEN.update({1: 0.1, 8: 0.25, 10: 0.2, 13: 0.2, 15: 0.2, 18: 0.15, 19: 0.2, 20: 0.25, 21: 0.2, 22: 0.2, 23: 0.25,
               25: 0.15, 27: 0.15, 28: 0.15, N: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #14", 330, 92, "TOWN")]}
SCHLUESSEL = {1: "EXACTLY", 2: "HUSS.", 3: "COPYING", 4: "PEN.", 5: "COMPETITION.", 6: "WRONG", 7: "CAT.",
              8: "SHY,", 9: "ELI.", 10: "LILY.", 11: "LILY.", 12: "FRIDAY,", 13: "LILY.", 14: "MARKER.",
              15: "BO?", 16: "PETS.", 17: "WIGGLING.", 18: "JUMPED.", 19: "HANDS.", 20: "FACE.", 21: "RED.",
              22: "HAMSTER.", 23: "ME.", 24: "MIXED", 25: "SWAPPED.", 26: "CLICK.", 27: "WRONG", 28: "EVEN", 29: "JUNIOR."}
SFX = [(1, 0.2, "glocke", 0.25), (3, 1.4, "pling", 0.25), (4, 2.2, "klick", 0.25), (6, 1.6, "swoosh", 0.25),
       (11, 0.4, "klick", 0.3), (12, 0.6, "pling", 0.25), (14, 1.6, "swoosh", 0.25), (15, 1.8, "boing", 0.25),
       (18, 0.9, "swoosh", 0.3), (19, 0.4, "swoosh", 0.3), (19, 1.6, "stampf", 0.3), (21, 1.2, "klick", 0.3),
       (22, 0.6, "boing", 0.25), (23, 0.3, "stampf", 0.3), (26, 0.1, "klick", 0.35), (27, 0.8, "swoosh", 0.25),
       (29, 1.2, "boing", 0.25)]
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
