"""Folge 018 (Block-3D, Look A, Winternacht/Silvester) – „Every time you sneeze, a firework shoots out… except mine“.
Trainer-Bericht 28.12.: Eli hat die Regel zu klein (Wunderkerze statt Feuerwerk), Auslöser vom Arzt (Silvester, Mitternacht),
wörtliche Rede (≥4 Zeilen), Regel-Eigenschaft früh gepflanzt („contagious“) entscheidet das Finale, Nacht-Look mit Leuchtfarben."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #18: Every Sneeze Is a Firework"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, every time you sneeze, a firework shoots out… except mine. Mine is a tiny SPARKLER. Huss. Huss. Huss. 🎆✨\n"
           "What color would YOUR sneeze be? 👇\n\n#inthistown #animation #story #newyear #huss")
YT_TITEL = "In this town, every sneeze is a firework… mine is a tiny SPARKLER 🎆"

ZEILEN = [
    "In this town, every time you sneeze, a firework shoots out. Except mine.",
    "Huss. Huss. Huss.",
    "You see, you sneeze, and boom. A real firework. Straight up into the sky.",
    "Granny Rue's sneezes are pink. Her ceiling has forty-two holes.",
    "The mayor is allergic to flowers. So spring here is very, very loud.",
    "The baker sneezes from the flour. Every morning at six, the bakery is a light show.",
    "Bo's sneezes are green. And they never go up. Always sideways.",
    "And sneezes here are contagious. One sneeze, and the whole street goes boom.",
    "But nobody can sneeze on purpose. So on New Year's Eve, the doctor brings a truck full of pepper.",
    "At midnight, the whole town sniffs. Best fireworks in the world.",
    "Then there's me, Eli. My sneeze is tiny. Pff. A little sparkler.",
    "\"Is that it?\" Granny asks. Every single time.",
    "Then, this year, New Year's Eve, seven o'clock. The doctor ran into the square. \"Bad news!\"",
    "\"Bo sneezed. Sideways. Right into the pepper truck.\"",
    "The truck rolled into the lake. All the pepper. Gone.",
    "\"No pepper, no sneezes,\" said the doctor. \"No sneezes, no New Year.\"",
    "So the whole town tried. The mayor sniffed a plastic flower. Granny sniffed her scarf. Nothing.",
    "Bo tickled my nose with a feather. Then he sneezed. Sideways. Right into the snowman.",
    "Eleven fifty-nine. The whole town stood in the snow. Looking up. Silent.",
    "Then a snowflake landed on my nose.",
    "Bong. Midnight. My nose tickled. Pff. One tiny sparkler. Everybody sighed.",
    "The sparkler floated down. Right onto the mayor's nose.",
    "The mayor sneezed. A giant gold one. Boom.",
    "And sneezes here are contagious. Granny. The baker. The doctor. The whole town.",
    "The sky exploded. Pink, gold, white and green. The biggest New Year's ever.",
    "Bo's went sideways. Down Main Street. Every window lit up.",
    "\"Smallest sneeze I ever saw,\" the doctor said. \"Biggest New Year.\"",
    "And Granny? \"Is that it?\" \"Yes, Granny. That's it.\"",
    "Now, in this town, every sneeze is a firework. Mine is just a sparkler.",
    "But every New Year, the whole town waits for mine. Happy New Year. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, N + 1)}
PAUSEN.update({1: 0.1, 8: 0.2, 10: 0.25, 12: 0.25, 15: 0.2, 16: 0.2, 18: 0.25, 19: 0.3, 20: 0.3, 21: 0.25,
               23: 0.2, 25: 0.25, 26: 0.2, 28: 0.25, N: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #18", 330, 92, "TOWN")]}
SCHLUESSEL = {1: "FIREWORK", 2: "HUSS.", 3: "BOOM.", 4: "HOLES.", 5: "LOUD.", 6: "SHOW.", 7: "SIDEWAYS.", 8: "CONTAGIOUS.",
              9: "PEPPER.", 10: "BEST", 11: "TINY.", 12: "IT?", 13: "NEWS!", 14: "TRUCK.", 15: "GONE.", 16: "NO",
              17: "NOTHING.", 18: "SNOWMAN.", 19: "SILENT.", 20: "NOSE.", 21: "SIGHED.", 22: "NOSE.", 23: "BOOM.",
              24: "WHOLE", 25: "EXPLODED.", 26: "LIT", 27: "BIGGEST", 28: "IT.", 29: "SPARKLER.", 30: "MINE."}
SFX = [(1, 0.6, "pling", 0.3), (1, 1.6, "stampf", 0.35), (3, 0.8, "swoosh", 0.3), (3, 1.4, "stampf", 0.4),
       (4, 0.8, "stampf", 0.3), (5, 1.6, "stampf", 0.3), (6, 1.4, "stampf", 0.3), (7, 1.4, "swoosh", 0.35),
       (8, 1.6, "stampf", 0.4), (9, 2.2, "klick", 0.25), (10, 1.0, "swoosh", 0.3), (11, 1.4, "pling", 0.3),
       (12, 0.3, "quietsch", 0.2), (13, 2.6, "stampf", 0.35), (14, 1.0, "swoosh", 0.35), (15, 0.5, "boing", 0.3),
       (16, 0.6, "klick", 0.25), (17, 2.4, "quietsch", 0.2), (18, 1.6, "swoosh", 0.35), (18, 2.3, "stampf", 0.4),
       (19, 1.2, "klick", 0.2), (20, 0.4, "pling", 0.3), (21, 0.1, "glocke", 0.4), (21, 1.6, "pling", 0.3),
       (22, 0.8, "pling", 0.25), (23, 0.9, "stampf", 0.5), (24, 0.6, "stampf", 0.4), (24, 1.4, "stampf", 0.4),
       (25, 0.2, "stampf", 0.5), (25, 1.2, "stampf", 0.45), (26, 0.6, "swoosh", 0.4), (27, 0.8, "pling", 0.25),
       (28, 1.2, "pling", 0.25), (29, 1.6, "pling", 0.3), (30, 1.6, "stampf", 0.35)]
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
