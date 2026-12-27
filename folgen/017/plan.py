"""Folge 017 (Block-3D, Look A, Winter) – „Everything you throw comes right back… except mine“.
Trainer-Bericht 27.12.: Eli hat die Regel verspätet (seine Würfe kommen einen Tag später zurück), Auslöser von Bo
(Schneeballschlacht Samstag 12 Uhr), wörtliche Rede (≥3 Zeilen), Steigerung zahlt sich im Finale aus
(300 Trainings-Schneebälle vom Freitag kommen Samstag Mittag zurück), Regel-Eigenschaft früh gepflanzt („it always finds you“)."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #17: Everything You Throw Comes Back"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, everything you throw comes right back to you… except mine. Mine come back TOMORROW. Huss. Huss. Huss. ❄️⛄\n"
           "What would YOU throw if it came back tomorrow? 👇\n\n#inthistown #animation #story #snowball #huss")
YT_TITEL = "In this town, everything you throw comes back… mine come back TOMORROW ❄️"

ZEILEN = [
    "In this town, everything you throw comes right back to you. Except mine.",
    "Huss. Huss. Huss.",
    "You see, you throw something, it turns around in the air. And lands back in your hand. Whoosh.",
    "The mailman throws the paper at your door. It comes back. He's delivered the same paper for six years.",
    "Granny Rue throws bread to the ducks. The ducks have never eaten. They're very angry.",
    "The mayor threw away his old speech in nineteen ninety-nine. He's still giving it.",
    "And Bo plays catch alone. Every day. He has never lost.",
    "And it always finds you. Wherever you are. Even if you hide.",
    "Then there's me, Eli. My stuff comes back too. One day later.",
    "I threw a paper plane on Monday. On Tuesday, it hit me in the middle of a math test.",
    "\"Eli! Detention!\" My teacher still thinks I did it.",
    "Then Bo showed me a poster. The Big Snowball Fight. Kids against grown-ups. Saturday, noon.",
    "Knock the flag off the other fort, and you win. The kids have never won. Not once.",
    "Because here, every snowball turns around. Right before it hits.",
    "\"But yours don't,\" Bo said. \"Yours keep going.\"",
    "Problem is, I can't throw. My best throw ever went two meters. Backwards.",
    "So on Friday, at noon, Bo trained me. Three hundred snowballs. In the river. In a tree. On Granny's roof.",
    "One flew straight to Bo. He caught it. His first catch from somebody else. He cried a little.",
    "Saturday, noon. The grown-ups' fort was as big as a house. The mayor on top, with the flag.",
    "I threw. Two meters. Everybody laughed.",
    "\"Prisoner!\" the mayor yelled. And he put me behind the fort. Right under the flag.",
    "Then I heard it. Whoosh.",
    "Noon. Exactly one day after Bo's training. Three hundred snowballs came home.",
    "From the river. From the tree. From Granny's roof. Straight to me. Straight through the fort.",
    "The fort exploded. The flag flew off. And the mayor landed in the snow.",
    "The kids won. For the first time ever.",
    "And me? Three hundred snowballs found me. I was a snowman.",
    "The mayor gave a speech. The same one from nineteen ninety-nine.",
    "Now Granny lets me feed the ducks. They finally get a whole day to eat.",
    "Now, in this town, everything you throw comes right back. Mine too. Tomorrow.",
    "So if you throw a snowball at me today, see you tomorrow. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, N + 1)}
PAUSEN.update({1: 0.1, 8: 0.25, 9: 0.2, 11: 0.2, 14: 0.2, 16: 0.2, 18: 0.25, 20: 0.2, 21: 0.15, 22: 0.25,
               23: 0.2, 25: 0.2, 26: 0.15, 27: 0.25, 29: 0.2, N: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #17", 330, 92, "TOWN")]}
SCHLUESSEL = {1: "BACK", 2: "HUSS.", 3: "WHOOSH.", 4: "YEARS.", 5: "ANGRY.", 6: "STILL", 7: "LOST.", 8: "HIDE.",
              9: "LATER.", 10: "TEST.", 11: "DETENTION!", 12: "SNOWBALL", 13: "NEVER", 14: "AROUND.", 15: "GOING.",
              16: "BACKWARDS.", 17: "HUNDRED", 18: "CRIED", 19: "HOUSE.", 20: "LAUGHED.", 21: "PRISONER!", 22: "WHOOSH.",
              23: "HOME.", 24: "THROUGH", 25: "EXPLODED.", 26: "WON.", 27: "SNOWMAN.", 28: "SAME", 29: "DAY",
              30: "TOMORROW.", 31: "TOMORROW."}
SFX = [(1, 0.3, "swoosh", 0.3), (3, 0.6, "swoosh", 0.3), (3, 1.6, "klick", 0.3), (4, 0.6, "swoosh", 0.25),
       (4, 1.4, "klick", 0.25), (5, 0.8, "swoosh", 0.2), (5, 1.8, "quietsch", 0.25), (6, 0.8, "swoosh", 0.25),
       (7, 0.6, "klick", 0.25), (7, 1.4, "klick", 0.25), (8, 1.0, "swoosh", 0.3), (9, 1.6, "pling", 0.25),
       (10, 2.0, "swoosh", 0.3), (10, 2.6, "klick", 0.35), (11, 0.2, "stampf", 0.35), (12, 0.6, "pling", 0.3),
       (13, 1.2, "boing", 0.25), (14, 1.0, "swoosh", 0.3), (15, 0.8, "pling", 0.25), (16, 1.6, "boing", 0.25),
       (17, 1.4, "swoosh", 0.25), (17, 2.4, "swoosh", 0.25), (18, 0.8, "klick", 0.3), (19, 1.0, "stampf", 0.3),
       (20, 0.6, "boing", 0.25), (21, 0.2, "stampf", 0.35), (22, 0.6, "swoosh", 0.45), (23, 1.2, "swoosh", 0.35),
       (24, 0.5, "swoosh", 0.35), (24, 2.0, "swoosh", 0.35), (25, 0.3, "stampf", 0.5), (25, 1.4, "boing", 0.3),
       (26, 0.6, "pling", 0.3), (27, 1.2, "stampf", 0.35), (28, 0.8, "pling", 0.2), (29, 1.0, "quietsch", 0.2),
       (30, 0.8, "swoosh", 0.3), (31, 1.2, "klick", 0.3)]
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
