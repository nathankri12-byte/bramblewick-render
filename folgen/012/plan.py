"""Folge 012 (Block-3D, Look A) – „Everybody leaves glowing footprints… except me“.
Trainer-Bericht 22.12.: Konzept am Boden + Nacht-Leuchten, Wendung aus der Regel selbst, Spiel mit Mitternachts-Frist, Callback-Ende."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #12: Everybody Leaves Glowing Footprints"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, everybody leaves glowing footprints… except me. Huss. Huss. Huss. 👣✨\n"
           "What color would YOUR footprints be? 👇\n\n#inthistown #animation #story #footprints #huss")
YT_TITEL = "In this town, everybody leaves GLOWING footprints… except me 👣"

ZEILEN = [
    "In this town, everybody leaves glowing footprints. Except me.",
    "Huss. Huss. Huss.",
    "You see, every step you take glows for a whole day. And everybody has their own color.",
    "The mailman's are blue. They go to every house twice. He always forgets a letter.",
    "Granny Rue's are purple. Seven trips to the bakery a day. Exercise, she says.",
    "Bo's are green. Every night, straight to the cookie jar. Bo blames the cat.",
    "Nobody gets lost. Nobody can sneak. Hide and seek takes eleven seconds.",
    "Then there's me, Eli. I walk. Nothing. Not even a smudge.",
    "The doctor sprinkled flour on the floor. I walked across. Nothing. Light feet, he said.",
    "Sounds cool. Until the school bus leaves without me. Every day.",
    "Lily follows everybody's footprints to the ice cream truck. Nobody follows mine.",
    "Then the mayor announced the Great Hide. Friday night, the whole town hides. He searches.",
    "Hide until midnight, win the Golden Boot. Nobody has won in forty years.",
    "I looked down at my feet. Nobody would ever find me.",
    "Then Lily walked over. Want to be on my team?",
    "Problem. Lily's footprints are bright pink. You can see them from the moon.",
    "So we walked backwards. Bo just followed the trail backwards. And found us.",
    "Then Lily tried roller skates. Now it was one long pink line. Right to us.",
    "Friday night. The mayor counted to one hundred. And the whole town ran.",
    "From the hill, the town looked like a giant scribble of light.",
    "In three minutes, he found Granny at the bakery. Bo at the cookie jar. The mailman, twice.",
    "By eleven, only Lily and I were left. Behind the fountain. One pink trail pointing right at us.",
    "Then a flashlight came around the corner. I see pink, the mayor sang.",
    "I panicked and jumped on her trail. Where I stepped, the pink went out.",
    "My feet don't leave footprints. They eat them.",
    "So I ran back along the whole trail. Step. Gone. Step. Gone. Huss. Huss. Huss.",
    "The mayor stopped at the fountain. The trail just ended. In nothing.",
    "Then the town clock struck twelve.",
    "We stepped out. The whole town gasped. Lily held up the Golden Boot. Team Eli!",
    "Now, in this town, everybody leaves glowing footprints. Except me.",
    "I clean them up. Bo pays me in cookies. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {i: 0.12 for i in range(1, 32)}
PAUSEN.update({1: 0.1, 8: 0.2, 14: 0.2, 17: 0.2, 23: 0.15, 25: 0.2, 27: 0.2, 28: 0.25, 31: 0.0})

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #12", 330, 92, "TOWN")]}
SCHLUESSEL = {1: "FOOTPRINTS.", 2: "HUSS.", 3: "COLOR.", 4: "TWICE.", 5: "SEVEN", 6: "CAT.", 7: "ELEVEN",
              8: "NOTHING.", 9: "FLOUR", 10: "BUS", 11: "MINE.", 12: "HIDE.", 13: "MIDNIGHT", 14: "FEET.",
              15: "TEAM?", 16: "PINK.", 17: "BACKWARDS.", 18: "LINE.", 19: "RAN.", 20: "LIGHT.", 21: "TWICE.",
              22: "FOUNTAIN.", 23: "PINK,", 24: "OUT.", 25: "EAT", 26: "GONE.", 27: "NOTHING.", 28: "TWELVE.",
              29: "ELI!", 30: "ME.", 31: "COOKIES."}
SFX = [(1, 0.2, "glocke", 0.25), (6, 2.0, "boing", 0.25), (9, 1.6, "pling", 0.2), (10, 1.2, "swoosh", 0.3),
       (16, 0.6, "pling", 0.25), (17, 2.4, "boing", 0.25), (19, 1.6, "swoosh", 0.3), (23, 0.3, "klick", 0.3),
       (24, 1.6, "pling", 0.25), (26, 0.9, "pling", 0.2), (26, 1.5, "pling", 0.2), (28, 0.3, "glocke", 0.35),
       (29, 0.8, "stampf", 0.3), (31, 0.8, "pling", 0.2)]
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
