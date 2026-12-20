"""Folge 011 (Block-3D, Look A) – „Everybody has their own little cloud… except me“.
Trainer-Bericht 20.12.: länger (30+ Zeilen), Konzept-Bild in jeder Szene, dauernde Bewegung, Dialog, Schleife."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../werkzeuge"))
from kulissen import *  # noqa

HIER = os.path.dirname(os.path.abspath(__file__))
TITEL_FOLGE = "In this town #11: Everybody Has Their Own Little Cloud"
REIHE = "In this town"
STIMME = "kokoro:am_adam"
TEMPO = 1.0
PITCH = 1.0
SPEEDUP = 1.38
FPS_ANIM = 30
MUSIK_AN = False   # Musik kommt beim Hochladen aus der App-Bibliothek ("Numbers")
CAPTION = ("In this town, everybody has their own little cloud… except me. Huss. Huss. Huss. ☁️\n"
           "What would YOUR cloud do? 👇\n\n#inthistown #animation #story #cloud #huss")
YT_TITEL = "In this town, everybody has their own little CLOUD… except me ☁️"

ZEILEN = [
    "In this town, everybody has their own little cloud. Except me.",
    "Huss. Huss. Huss.",
    "You see, your cloud floats right above your head. And it shows exactly how you feel.",
    "When the mailman is happy, his cloud makes tiny rainbows.",
    "When Granny Rue gets angry, hers snows. In July.",
    "The baker's cloud rains powdered sugar. Nobody asks questions.",
    "And when Bo tells a lie, his cloud thunders. So Bo doesn't lie. Bo just whistles.",
    "Then there's me, Eli. Nothing. Just sky.",
    "The doctor checked with a ladder. It's probably shy, he said.",
    "Which is great for hide and seek. And terrible with Lily.",
    "Because Lily's cloud makes the best rainbows in town. And I have nothing to show her.",
    "Then the mayor announced the Sky Show. On Saturday, every cloud in town makes one giant rainbow.",
    "Everybody stands in one line, he said. No gaps.",
    "I would be the gap.",
    "So I made a cloud. Cotton balls on a fishing rod.",
    "It looked amazing. Until Bo's dog ate it.",
    "Then I caught steam from the baker's oven in a jar.",
    "My cloud smelled like fresh bread. Every dog in town followed me home.",
    "Saturday. The whole town in the square. Lily right next to me.",
    "Then the mayor tripped on the stage stairs. And everybody got nervous.",
    "Nervous clouds turn gray. And gray clouds stick together.",
    "In ten seconds, one giant storm sat over the square. Thunder. Wind. Rain going sideways.",
    "Stay calm, the mayor yelled. His cloud hit his own shoes with lightning.",
    "The more scared people got, the bigger it grew. Everybody could see everybody's fear.",
    "Everybody. Except me. No cloud. No storm.",
    "So I climbed on stage and did the only thing I'm good at.",
    "Huss. Huss. Huss.",
    "Bo laughed first. His cloud went white. Then Granny's. Then the whole square.",
    "And the storm turned into the biggest rainbow this town has ever seen.",
    "Lily looked at me. That was you?",
    "The next morning, a tiny cloud was waiting above my bed.",
    "Now, in this town, everybody has their own little cloud. Even me.",
    "It's very small. It only rains when I run. Huss. Huss. Huss.",
]
N = len(ZEILEN)
PAUSEN = {1: 0.1, 2: 0.15, 8: 0.2, 13: 0.1, 14: 0.25, 16: 0.2, 18: 0.2, 19: 0.1, 22: 0.15, 24: 0.1, 25: 0.25,
          26: 0.1, 27: 0.2, 29: 0.15, 30: 0.25, 31: 0.15, 32: 0.1, 33: 0.0}

ANIMIERT = set(range(1, N + 1))
KAMERA = {i: (1.0, 1.0, 0, 0, 0) for i in range(1, N + 1)}
TITEL = {1: [("IN THIS TOWN #11", 330, 92, "TOWN")]}
SCHLUESSEL = {1: "CLOUD.", 2: "HUSS.", 3: "FEEL.", 4: "RAINBOWS.", 5: "SNOWS.", 6: "SUGAR.", 7: "THUNDERS.",
              8: "SKY.", 9: "SHY,", 10: "LILY.", 11: "NOTHING", 12: "RAINBOW.", 13: "GAPS.", 14: "GAP.",
              15: "COTTON", 16: "ATE", 17: "STEAM", 18: "DOG", 19: "SATURDAY.", 20: "NERVOUS.", 21: "GRAY.",
              22: "STORM", 23: "LIGHTNING.", 24: "FEAR.", 25: "ME.", 26: "STAGE", 27: "HUSS.", 28: "LAUGHED",
              29: "RAINBOW", 30: "YOU?", 31: "TINY", 32: "ME.", 33: "RUN."}
SFX = [(1, 0.2, "glocke", 0.25), (7, 1.2, "stampf", 0.3), (16, 1.0, "boing", 0.25), (20, 0.8, "stampf", 0.35),
       (22, 0.4, "swoosh", 0.3), (22, 2.2, "stampf", 0.35), (23, 1.6, "stampf", 0.3), (29, 0.6, "glocke", 0.3),
       (31, 1.0, "pling", 0.2)]
MUSIK = dict(modus="mystery", ereignisse=[])

_C = {}


def r3d(n):
    """Gerendertes Blender-Bild laden und kräftiger, wärmer färben."""
    if n not in _C:
        im = cv2.cvtColor(cv2.imread(os.path.join(HIER, "render3d", f"{n:02d}.png")), cv2.COLOR_BGR2RGB)
        if im.shape[1] != W:
            im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        _C[n] = im
    return _C[n]


def mk(n, vig=0.3):
    return lambda t: vignette(r3d(n), vig)


SZENEN = {_n: mk(_n) for _n in range(1, N + 1)}
