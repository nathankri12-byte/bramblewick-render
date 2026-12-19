"""Folge 009 (Block-3D) – „In this town #9: The Rule Board“. Trainer-Regeln: Regel sofort sichtbar, schnelle Schnitte, Schleifen-Ende."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #9: The Rule Board"
REIHE = "Mystery"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, rule three is: never ask why. Nobody knows who wrote it. 📜\n"
           "Which rule would YOU ask about? 👇\n\n#inthistown #animation #story #mystery #rules")
YT_TITEL = "In this town, rule three is: never ask WHY… so I asked 📜"

ZEILEN = [
    "In this town, rule three is: never ask why.",
    "Nobody knows who wrote it.",
    "Rule one: no running.",
    "Rule two: no singing after eight.",
    "And I have always hated rule three.",
    "But everyone follows them. Even the mayor.",
    "So I asked him. Who wrote rule three?",
    "He didn't know.",
    "That night, Bo and I checked the back of the board.",
    "Tiny letters. Written by the kids of Bramblewick. Nineteen fifty-two.",
    "Kids. Just like us.",
    "So I added rule four.",
    "Ask why. Every time.",
    "Which rule would you ask about? Careful, though. In this town, rule three is",
]
PAUSEN = {1: 0.15, 2: 0.15, 3: 0.1, 4: 0.2, 8: 0.4, 10: 0.4, 11: 0.3, 13: 0.3, 14: 0.0}

ANIMIERT = set(range(1, 15))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, 15)}
TITEL = {1: [("IN THIS TOWN #9", 330, 96, "TOWN")],
         14: [("WHICH RULE", 290, 90, None), ("WOULD YOU ASK?", 410, 86, "ASK?")]}
SCHLUESSEL = {1: "WHY.", 2: "WROTE", 3: "RUNNING.", 4: "SINGING", 5: "HATED", 6: "MAYOR.", 7: "THREE?",
              8: "KNOW.", 9: "BACK", 10: "KIDS", 11: "US.", 12: "FOUR.", 13: "WHY.", 14: "ASK"}
SFX = [(1, 0.2, "glocke", 0.25), (3, 0.1, "klick", 0.2), (4, 0.1, "klick", 0.2), (7, 1.0, "swoosh", 0.2),
       (10, 0.3, "glocke", 0.25), (12, 0.3, "swoosh", 0.2)]
MUSIK = dict(modus="mystery", ereignisse=[(8, "leise"), (10, "still"), (12, "leise")])

_C = {}


def r3d(n):
    """Gerendertes Blender-Bild laden und kräftiger, wärmer färben."""
    if n not in _C:
        im = cv2.cvtColor(cv2.imread(os.path.join(HIER, "render3d", f"{n:02d}.png")), cv2.COLOR_BGR2RGB)
        if im.shape[1] != W:
            im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        hsv = cv2.cvtColor(im, cv2.COLOR_RGB2HSV)
        hsv[:, :, 1] = cv2.LUT(hsv[:, :, 1], np.clip(np.arange(256) * 1.25, 0, 255).astype(np.uint8))
        im = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
        lut = np.clip((np.arange(256) - 128) * 1.08 + 128 + 4, 0, 255).astype(np.uint8)
        im = cv2.LUT(im, lut)
        _C[n] = grade(im, (255, 214, 170), 0.08)
    return _C[n]


def s01(t):
    img = r3d(1)
    a = 0.5 + 0.5 * math.sin(t * 6)
    img = glow(img, 540, 1010, 360, color=(255, 90, 80), strength=0.25 + 0.25 * a)
    return vignette(img, 0.3)


def mk(n, vig=0.3):
    return lambda t: vignette(r3d(n), vig)


SZENEN = {1: s01}
for _n in range(2, 15):
    SZENEN[_n] = mk(_n, 0.4 if _n in (9, 10, 11) else 0.3)
