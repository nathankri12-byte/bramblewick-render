"""Folge 010 (Block-3D, Stadt 2.0) – „Everybody has a superpower… except me“. Nach trainer/WISSEN.md: Huss-Anfang, You-see-Gags, Dialog, Schleife."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #10: Everybody Has a Superpower"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, everybody has a superpower… except me. Huss. Huss. Huss. 💪\n"
           "What would YOUR power be? 👇\n\n#inthistown #animation #story #superpower #huss")
YT_TITEL = "In this town, everybody has a SUPERPOWER… except me 💪"

ZEILEN = [
    "In this town, everybody has a superpower. Except me.",
    "Huss. Huss. Huss.",
    "You see, the mailman runs so fast, your letters arrive before you write them.",
    "Granny Rue floats. She hasn't touched the ground since nineteen eighty-seven.",
    "Bo talks to dogs. The dogs mostly complain about the mailman.",
    "And the baker doesn't need an oven. He just stares at the bread until it's done.",
    "Your power shows up on your thirteenth birthday. I'm thirteen and a half.",
    "Bo said, maybe your power is being late.",
    "So I train. Every. Single. Day. Huss. Huss. Huss.",
    "Then the mayor announced the Power Parade. Everyone shows their power on stage. On Friday.",
    "And Lily would be there. When Lily laughs, flowers grow.",
    "So I faked one. A leaf blower in my backpack. Wind power.",
    "At rehearsal, it blew the mayor straight into the fountain.",
    "Very powerful, he said. Please never do that again.",
    "Friday. The whole town in the square. Right before my turn, the clock struck thirteen.",
    "And every power in town just stopped.",
    "The mailman tripped. Granny Rue landed in a bush. And the giant parade balloon broke loose, with Lily's little brother on the rope.",
    "Nobody could fly. Nobody could run fast. Nobody had ever trained.",
    "Except me. Huss. Huss. Huss.",
    "Three hundred stairs. One jump. I grabbed the rope.",
    "When the powers came back, Lily laughed so hard, the whole square turned into flowers.",
    "Now, in this town, everybody has a superpower. Even me.",
    "It's called cardio. Huss. Huss. Huss.",
]
PAUSEN = {1: 0.1, 2: 0.15, 7: 0.15, 8: 0.2, 9: 0.2, 14: 0.25, 15: 0.1, 16: 0.35, 18: 0.1, 20: 0.2, 22: 0.1, 23: 0.0}

ANIMIERT = set(range(1, 24))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, 24)}
TITEL = {1: [("IN THIS TOWN #10", 330, 92, "TOWN")]}
SCHLUESSEL = {1: "SUPERPOWER.", 2: "HUSS.", 3: "FAST,", 4: "FLOATS.", 5: "DOGS.", 6: "STARES", 7: "HALF.",
              8: "LATE.", 9: "TRAIN.", 10: "PARADE.", 11: "LILY", 12: "FAKED", 13: "FOUNTAIN.", 14: "NEVER",
              15: "THIRTEEN.", 16: "STOPPED.", 17: "BALLOON", 18: "TRAINED.", 19: "ME.", 20: "JUMP.",
              21: "FLOWERS.", 22: "ME.", 23: "CARDIO."}
SFX = [(1, 0.2, "glocke", 0.25), (13, 0.6, "swoosh", 0.25), (15, 2.5, "glocke", 0.3), (16, 0.3, "swoosh", 0.2),
       (20, 1.2, "swoosh", 0.25), (21, 1.0, "glocke", 0.2)]
MUSIK = dict(modus="mystery", ereignisse=[])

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


def mk(n, vig=0.3):
    return lambda t: vignette(r3d(n), vig)


SZENEN = {_n: mk(_n) for _n in range(1, 24)}
