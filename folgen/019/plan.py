"""Folge 019 (Block-3D, Look A, heller Wintertag) – „Everybody jumps one meter when they hiccup… except me“.
Trainer-Bericht 29.12.: Elis Regel trifft die Person neben ihm, Auslöser Lily (Katze auf dem Uhrturm, Glocke um 12),
wörtliche Rede (≥5 Zeilen), früh gepflanzte Regel-Eigenschaft („nervous → bigger“) entscheidet das Finale, Höhe als Konzept-Bild."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #19: Hiccups Make You Jump"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, everybody jumps one meter when they hiccup… except me. My hiccups launch the person NEXT to me. Huss. Huss. Huss. 🫧\n"
           "Would YOU stand next to me? 👇\n\n#inthistown #animation #story #hiccups #huss")
YT_TITEL = "In this town, hiccups make you jump… mine launch the person NEXT to me 😳"

ZEILEN = [
    "In this town, everybody jumps one meter into the air when they hiccup. Except me.",
    "Huss. Huss. Huss.",
    "You see, you hiccup, and boing. One meter up. And you always land on your feet. Plop.",
    "Granny Rue drinks fizzy lemonade every morning. That's how she cleans her gutters.",
    "The mayor's hiccups are so big, he wears a helmet. Indoors.",
    "The mailman delivers to the second floor. Hic. Hic. No stairs.",
    "Bo once hiccupped forty times in a row. He saw the ocean.",
    "And when you're nervous, hiccups get bigger. Much bigger.",
    "Then there's me, Eli. When I hiccup, I don't jump. The person next to me does.",
    "So in every class photo, I stand alone. Two meters away.",
    "\"Not again, Eli!\" Granny yells. From the top of the fridge.",
    "Then, on Saturday, Lily ran into the square. \"My cat! She's on the clock tower!\"",
    "Sixteen meters up. And at noon, the big bell rings. Right next to the cat.",
    "Nobody had a ladder that long. The fire truck was stuck in the snow. So the whole town tried hiccups.",
    "Granny drank three lemonades. Hic. Hic. Hic. Four meters. Not even close.",
    "The mayor got to the first window. He bonked his helmet. And waved.",
    "\"Eli,\" Bo said. \"Hiccup next to me.\"",
    "I drank a whole bottle of fizzy water. Hic. Bo went up. Hic. Higher. Hic!",
    "Bo landed on the bakery roof. \"Wrong building!\"",
    "Eleven fifty-eight. The cat was shaking. And my hiccups were gone.",
    "Then Lily stood right next to me. Really close. \"Eli, please.\"",
    "I got nervous. Very nervous.",
    "Hic. Lily flew past the bakery. Past the windows. Past the clock.",
    "She grabbed the cat. Bong! Noon.",
    "And she landed on her feet. Plop. With the cat.",
    "\"Eli, that was the biggest hiccup ever!\" Then she smiled at me. Hic.",
    "Bo went up again. Wrong building again.",
    "Next hic: Granny. Top of the Christmas tree. \"Not again, Eli!\"",
    "Now, in this town, everybody hiccups themselves up. Except me.",
    "I hiccup the person next to me. So, who wants to stand next to me? Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, N + 1)}
PAUSEN.update({1: 0.1, 3: 0.2, 8: 0.25, 10: 0.2, 11: 0.25, 13: 0.25, 16: 0.2, 19: 0.25, 20: 0.3, 21: 0.25, 22: 0.3,
               23: 0.15, 24: 0.25, 25: 0.25, 27: 0.2, 28: 0.25, N: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #19", 330, 92, "TOWN")]}
SCHLUESSEL = {1: "HICCUP.", 2: "HUSS.", 3: "PLOP.", 4: "GUTTERS.", 5: "HELMET.", 6: "STAIRS.", 7: "OCEAN.", 8: "BIGGER.",
              9: "NEXT", 10: "ALONE.", 11: "FRIDGE.", 12: "TOWER!", 13: "NOON,", 14: "HICCUPS.", 15: "CLOSE.", 16: "WAVED.",
              17: "ME.", 18: "HIC!", 19: "WRONG", 20: "GONE.", 21: "PLEASE.", 22: "NERVOUS.", 23: "CLOCK.", 24: "BONG!",
              25: "PLOP.", 26: "BIGGEST", 27: "AGAIN.", 28: "TREE.", 29: "UP.", 30: "ME?"}
SFX = [(1, 2.5, "boing", 0.35), (3, 1.0, "boing", 0.35), (3, 3.1, "stampf", 0.3),
       (4, 0.5, "boing", 0.3), (4, 1.25, "boing", 0.3), (4, 2.0, "boing", 0.3), (5, 0.45, "boing", 0.35), (5, 0.9, "klick", 0.35),
       (5, 1.55, "boing", 0.35), (5, 2.0, "klick", 0.35), (6, 1.62, "boing", 0.3), (6, 1.97, "boing", 0.3),
       (7, 0.4, "swoosh", 0.35), (8, 1.1, "boing", 0.3), (8, 1.63, "boing", 0.45), (9, 1.17, "boing", 0.35), (10, 1.0, "klick", 0.35),
       (11, 0.3, "quietsch", 0.25), (12, 1.6, "stampf", 0.35), (13, 1.8, "glocke", 0.2), (14, 3.4, "boing", 0.3),
       (15, 1.23, "boing", 0.3), (15, 1.43, "boing", 0.3), (15, 1.62, "boing", 0.35), (16, 0.2, "boing", 0.35), (16, 1.55, "klick", 0.4),
       (17, 1.0, "pling", 0.25), (18, 1.6, "boing", 0.35), (18, 2.28, "boing", 0.4), (18, 2.78, "boing", 0.45), (18, 3.0, "swoosh", 0.35),
       (19, 0.1, "stampf", 0.4), (20, 1.6, "klick", 0.2), (21, 1.4, "pling", 0.3), (22, 0.6, "quietsch", 0.2),
       (23, 0.05, "boing", 0.5), (23, 0.4, "swoosh", 0.45), (24, 1.0, "glocke", 0.5),
       (25, 1.25, "stampf", 0.35), (26, 2.4, "boing", 0.35), (27, 0.2, "swoosh", 0.35), (27, 1.0, "stampf", 0.35),
       (28, 0.25, "boing", 0.35), (28, 1.05, "stampf", 0.3), (29, 0.2, "boing", 0.25), (29, 1.3, "boing", 0.25), (30, 2.8, "stampf", 0.35)]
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
