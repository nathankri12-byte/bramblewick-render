"""Folge 013 (Block-3D, Look A) – „Everybody's house grows one floor every birthday… except mine“.
Trainer-Bericht 23.12.: Wendung = Eli bekommt es doch (alles auf einmal), Auslöser von Lily statt Bürgermeister,
Konzept senkrecht (Skyline), Abendrot statt Nacht, zwei Callbacks am Ende."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #13: Everybody's House Grows Every Birthday"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, everybody's house grows one floor every birthday… except mine. Huss. Huss. Huss. 🏠🎂\n"
           "How many floors would YOUR house have? 👇\n\n#inthistown #animation #story #birthday #huss")
YT_TITEL = "In this town, your house grows a FLOOR every birthday… except mine 🏠"

ZEILEN = [
    "In this town, everybody's house grows one floor every birthday. Except mine.",
    "Huss. Huss. Huss.",
    "You see, you blow out your candles, and boom. One more floor. Right on top.",
    "Granny Rue is ninety-one. Her bedroom is above the clouds. She packs a lunch to go to bed.",
    "The baker is forty. He sends bread down in a basket. It takes a while.",
    "Bo's house has thirteen floors. When Bo jumps, the whole thing wobbles. Bo jumps a lot.",
    "And the mailman doesn't climb. He uses a slingshot.",
    "Then there's me, Eli. Thirteen birthdays. One floor.",
    "Bo measured it with a ruler. Maybe it grows on the inside, he said.",
    "Lily lives on floor twelve. From her roof, you can see the whole world.",
    "From my window, you can see a fence.",
    "Then Lily leaned over her railing. The comet comes Saturday at nine. Watch it with me? Up here?",
    "Saturday was also my birthday. Number fourteen. Still one floor. Probably.",
    "So I built my own floors. Three cardboard boxes. A lot of tape.",
    "Then Bo jumped. His house wobbled. My floors flew away.",
    "So I climbed Lily's house. Floor one. Floor two.",
    "Then the baker's bread basket came down. Right on my head.",
    "Saturday night. Everybody was up on their roofs, waiting for the comet.",
    "Me? I was in my kitchen. Fourteen candles. Eight fifty-nine.",
    "I made a wish. And I blew.",
    "Then the floor shook. The cups rattled. And my whole house went up.",
    "Five floors. Ten floors. It didn't stop.",
    "My house wasn't broken. It was saving up. Thirteen birthdays, all at once.",
    "It stopped right next to Lily's roof. Two floors higher.",
    "Lily's jaw dropped. Eli? Your house grew! Saving up, I said.",
    "Then the comet came. And I could see the whole world.",
    "Even Granny Rue, waving from above the clouds. With her lunch.",
    "Now, in this town, everybody's house grows one floor every birthday. Me? I save them up.",
    "The mailman hates it. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, N + 1)}
PAUSEN.update({1: 0.1, 8: 0.2, 11: 0.25, 13: 0.2, 17: 0.2, 20: 0.3, 22: 0.15, 23: 0.2, 25: 0.2, 27: 0.2, 28: 0.15, N: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #13", 330, 92, "TOWN")]}
SCHLUESSEL = {1: "FLOOR", 2: "HUSS.", 3: "BOOM.", 4: "CLOUDS.", 5: "WHILE.", 6: "WOBBLES.", 7: "SLINGSHOT.",
              8: "ONE", 9: "INSIDE,", 10: "WORLD.", 11: "FENCE.", 12: "COMET", 13: "PROBABLY.", 14: "TAPE.",
              15: "AWAY.", 16: "TWO.", 17: "HEAD.", 18: "ROOFS,", 19: "FOURTEEN", 20: "BLEW.", 21: "UP.",
              22: "STOP.", 23: "ONCE.", 24: "HIGHER.", 25: "GREW!", 26: "WORLD.", 27: "LUNCH.", 28: "SAVE", 29: "HATES"}
SFX = [(1, 0.2, "glocke", 0.25), (3, 1.4, "boing", 0.3), (6, 1.6, "boing", 0.25), (7, 1.2, "swoosh", 0.3),
       (11, 0.8, "pling", 0.2), (15, 1.3, "swoosh", 0.3), (17, 1.0, "stampf", 0.35), (20, 1.0, "swoosh", 0.3),
       (21, 0.5, "stampf", 0.35), (21, 1.6, "stampf", 0.35), (24, 0.3, "klick", 0.3), (26, 0.4, "glocke", 0.3),
       (29, 0.5, "swoosh", 0.3), (29, 1.0, "boing", 0.25)]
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
