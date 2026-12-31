"""Folge 021 (Block-3D, Look A, Wintertag bis Sonnenuntergang) – „Everybody's shadow does their chores… except mine“.
Trainer-Bericht 31.12.: Elis Version hat einen eigenen Willen, Auslöser Bürgermeister (Schneemann-Wettbewerb Samstag
bei Sonnenuntergang, goldene Schaufel + Regel „Shadows build. People watch.“), Huss als Pflanze, Zeile 8 pflanzt
„bei Sonnenuntergang werden Schatten riesig“, ≥7 Dialogzeilen, Look: Sonnenuntergang im Schnee."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #21: Shadow Chores"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, everybody's shadow does their chores… except mine. Mine only plays basketball. Huss. Huss. Huss. 🏀🌇\n"
           "What chore would YOUR shadow do? 👇\n\n#inthistown #animation #story #shadow #huss")
YT_TITEL = "In this town, your shadow does your chores… mine only plays basketball 😳"

ZEILEN = [
    "In this town, everybody's shadow does their chores. Except mine.",
    "Huss. Huss. Huss.",
    "You see, your shadow does all the work. You just watch.",
    "Granny Rue's shadow knits her a scarf every morning. She has three hundred scarves.",
    "The mailman's shadow carries all the letters. The mailman carries a sandwich.",
    "The mayor's shadow gives all his speeches. Nobody has heard the real mayor talk in six years.",
    "Bo's shadow does his homework. His teacher says the handwriting is a little dark.",
    "And at sunset, shadows get long. Really long. Taller than a house.",
    "Then there's me, Eli. My shadow doesn't do chores. My shadow only plays basketball.",
    "I say, \"Shovel the snow!\" It dribbles. I say, \"Please!\" It does a spin move.",
    "\"Eli! Your sidewalk!\" Granny yells. Every single morning.",
    "Then the mayor's shadow put up a poster. The Big Snowman Contest. Saturday, sunset.",
    "\"The biggest snowman wins the golden shovel!\" the shadow announced.",
    "\"One rule. Shadows build. People watch.\"",
    "Problem is, my shadow has never touched snow. Except to throw it at me.",
    "On Friday, I begged. \"Just one snowball?\" It made one. And threw it at Bo.",
    "\"Hey!\" Bo yelled. Then Lily walked by. \"Hi, Eli.\" Her shadow waved. Mine dribbled.",
    "Saturday, four o'clock. Every shadow in town started rolling snow.",
    "Granny's shadow built a castle. Bo's built a dinosaur. The mayor's built a snow mayor.",
    "My shadow sat on the bench, spinning the ball on one finger.",
    "\"Eli has nothing!\" the mayor's shadow said. \"Five minutes to sunset!\"",
    "Then the sun touched the hills. And every shadow got long. Really long.",
    "My shadow stood up. Taller than the town hall. And it picked up a snowball.",
    "It dribbled down Main Street. Huss. Huss. Huss.",
    "With every bounce, the snowball got bigger. Car size. House size.",
    "Then it jumped. And slam-dunked it. Right on top of the town hall.",
    "The biggest snowman in history. The town hall was its belly.",
    "\"Eli wins!\" the mayor yelled. His real voice. First time in six years.",
    "\"Eli! Your sidewalk!\" Granny yelled. My shadow cleared it. With one bounce.",
    "Now, in this town, everybody's shadow does their chores. Except mine.",
    "Mine plays basketball. But on snow days, it's undefeated. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, N + 1)}
PAUSEN.update({1: 0.1, 3: 0.2, 8: 0.3, 9: 0.2, 10: 0.2, 11: 0.25, 14: 0.25, 16: 0.2, 17: 0.25, 20: 0.25, 21: 0.25, 22: 0.3,
               23: 0.2, 24: 0.25, 25: 0.2, 26: 0.3, 27: 0.25, 28: 0.25, 29: 0.25, N: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #21", 330, 92, "TOWN")]}
SCHLUESSEL = {1: 'MINE.', 2: 'HUSS.', 3: 'WATCH.', 4: 'SCARVES.', 5: 'SANDWICH.', 6: 'SIX', 7: 'DARK.', 8: 'LONG.', 9: 'BASKETBALL.',
              10: 'SPIN', 11: 'SIDEWALK!', 12: 'SNOWMAN', 13: 'GOLDEN', 14: 'WATCH.', 15: 'ME.', 16: 'BO.', 17: 'DRIBBLED.',
              18: 'ROLLING', 19: 'DINOSAUR.', 20: 'FINGER.', 21: 'NOTHING!', 22: 'LONG.', 23: 'TALLER', 24: 'HUSS.', 25: 'HOUSE.',
              26: 'SLAM-DUNKED', 27: 'BELLY.', 28: 'REAL', 29: 'BOUNCE.', 30: 'MINE.', 31: 'UNDEFEATED.'}
SFX = [(2, 0.15, 'stampf', 0.3), (2, 0.45, 'stampf', 0.3), (2, 0.76, 'stampf', 0.3), (1, 1.0, 'swoosh', 0.25), (3, 0.5, 'swoosh', 0.3), (3, 1.5, 'swoosh', 0.3), (4, 2.43, 'pling', 0.3), (6, 3.4, 'pling', 0.3), (7, 2.06, 'klick', 0.3), (8, 0.66, 'swoosh', 0.4), (8, 1.93, 'boing', 0.3), (10, 1.24, 'stampf', 0.25), (10, 1.57, 'stampf', 0.25), (10, 2.36, 'swoosh', 0.4), (11, 0.15, 'quietsch', 0.2), (12, 1.41, 'klick', 0.35), (13, 1.17, 'pling', 0.35), (14, 0.53, 'stampf', 0.3), (14, 1.19, 'stampf', 0.3), (15, 2.21, 'swoosh', 0.4), (15, 2.7, 'stampf', 0.45), (16, 2.54, 'swoosh', 0.4), (16, 3.04, 'stampf', 0.45), (17, 1.97, 'pling', 0.25), (18, 0.1, 'glocke', 0.35), (19, 0.95, 'pling', 0.3), (19, 1.81, 'pling', 0.3), (19, 3.04, 'pling', 0.3), (21, 1.78, 'klick', 0.3), (22, 1.34, 'swoosh', 0.4), (22, 2.19, 'boing', 0.3), (23, 0.65, 'stampf', 0.5), (23, 2.07, 'swoosh', 0.3), (24, 1.35, 'stampf', 0.5), (24, 1.61, 'stampf', 0.5), (24, 1.87, 'stampf', 0.5), (25, 0.52, 'stampf', 0.55), (25, 1.59, 'stampf', 0.55), (25, 2.66, 'stampf', 0.55), (26, 0.36, 'swoosh', 0.45), (26, 1.28, 'stampf', 0.6), (27, 0.3, 'pling', 0.25), (27, 0.7, 'pling', 0.25), (27, 1.1, 'pling', 0.25), (28, 0.26, 'pling', 0.3), (29, 0.15, 'quietsch', 0.2), (29, 2.62, 'stampf', 0.6), (29, 2.67, 'swoosh', 0.4), (30, 2.32, 'stampf', 0.2), (31, 2.3, 'stampf', 0.35), (31, 2.53, 'stampf', 0.35), (31, 2.77, 'stampf', 0.35)]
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
