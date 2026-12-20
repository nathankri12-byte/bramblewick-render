"""Folge 11 – „Everybody has their own little cloud… except me“. 30-fps-Animation in Blender (Look A, Stadt 2.0).
python3 anim3d.py <teil> <anzahl_teile>   |   python3 anim3d.py probe <szene> <t> [scale]"""
import sys, os, math, json, time, random
import numpy as np, soundfile as sf
H_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H_, "../../werkzeuge3d"))
from blockwelt import *
from blockwelt import _fin
from stadt2 import *
from wetter import *
FPS = 30
Z = json.load(open(os.path.join(H_, "_stimme/zeiten.json")))

_env = {}
def amp(nr, t):
    if nr not in _env:
        x, sr = sf.read(os.path.join(H_, "_stimme", f"{nr:02d}.wav"))
        if x.ndim > 1: x = x.mean(1)
        hop = sr // FPS
        e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x) - hop, hop)] + [0])
        _env[nr] = e / (e.max() + 1e-9)
    e = _env[nr]; i = int(t * FPS)
    return float(e[i]) if 0 <= i < len(e) else 0.0

def mund(nr, t, ruhe="smile", blink_off=0.0):
    if (t + blink_off) % 2.7 < 0.1: return "closed"
    a = amp(nr, t)
    return "o" if a > 0.55 else ("grin" if a > 0.2 else ruhe)

def lach(t, f=0.45): return "grin" if (t % f) < f * 0.6 else "closed"
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def walk(t, f=1.8, a=32): return a * math.sin(t * 2 * math.pi * f)
def wackel(t, s=0.03, f=7.0): return (s * math.sin(t * f * 6.283), s * 0.7 * math.cos(t * f * 5.1))
def lauf(t, f=1.8, a=35): return dict(arm_l=(walk(t, f, a), 0, 0), arm_r=(-walk(t, f, a), 0, 0), leg_l=(-walk(t, f, a), 0, 0), leg_r=(walk(t, f, a), 0, 0))

# ---------------- eigene Bausteine
def hund(pos, yaw=0, col="#C88A4A", kopf=0.0, schwanz=0.0):
    bpy.ops.object.empty_add(location=pos); r = bpy.context.object; r.rotation_euler = (0, 0, math.radians(yaw))
    ps = [box((0, 0, 0.55), (0.45, 0.95, 0.42), col, bevel=0.08)]
    for lx in (-0.15, 0.15):
        for ly in (-0.32, 0.32): ps.append(box((lx, ly, 0.22), (0.13, 0.13, 0.42), col, bevel=0.03))
    bpy.ops.object.empty_add(location=(0, -0.55, 0.78)); k = bpy.context.object; k.parent = r
    k.rotation_euler = (math.radians(kopf), 0, 0)
    for o in (box((0, -0.05, 0.05), (0.38, 0.38, 0.36), col, bevel=0.07), box((0, -0.28, -0.02), (0.22, 0.2, 0.18), "#F2E2C8", bevel=0.05),
              box((0, -0.39, 0.02), (0.08, 0.04, 0.07), "#1A1414", bevel=0.02), box((-0.12, -0.24, 0.12), (0.07, 0.02, 0.09), "#1A1414", bevel=0.01),
              box((0.12, -0.24, 0.12), (0.07, 0.02, 0.09), "#1A1414", bevel=0.01), box((-0.2, 0.02, 0.2), (0.08, 0.16, 0.24), "#6A4424", bevel=0.03),
              box((0.2, 0.02, 0.2), (0.08, 0.16, 0.24), "#6A4424", bevel=0.03)):
        o.parent = k
    s = hang((0, 0.48, 0.7), (0.08, 0.08, 0.4), col, (-130, math.degrees(math.sin(schwanz)) * 0.6, 0)); ps.append(s)
    for p in ps: p.parent = r
    return r

def brot(loc, glut=0.3):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=loc, segments=24, ring_count=12)
    o = bpy.context.object; o.scale = (1.4, 0.8, 0.6); o.data.materials.append(mat("#D9A055", 0.6)); return o

def tisch(x, y, w=2.2, d=1.0, h=1.1, col="#9A6A44"):
    box((x, y, h), (w, d, 0.1), col, bevel=0.03, tex="holz")
    for dx in (-w / 2 + 0.1, w / 2 - 0.1):
        for dy in (-d / 2 + 0.1, d / 2 - 0.1): box((x + dx, y + dy, h / 2), (0.09, 0.09, h), col, bevel=0.01)

def buehne(x, y, text="SKY SHOW", treppe=True):
    box((x, y, 0.5), (7.0, 3.6, 1.0), "#8A5A3A", bevel=0.05, tex="holz")
    box((x, y + 1.8, 3.0), (7.4, 0.25, 0.5), "#3A6FD8", bevel=0.05)
    text3d(text, (x, y + 1.66, 3.0), 0.42, "#FFFFFF", extrude=0.02)
    for dx in (-3.6, 3.6): cyl((x + dx, y + 1.8, 1.9), 0.12, 2.6, "#F2EEE0", verts=12)
    if treppe:
        for i in range(4):
            box((x - 4.6 + i * 0.3, y - 1.0, 0.125 * (i + 1)), (0.3, 1.2, 0.25 * (i + 1)), "#7A4E32", bevel=0.02, tex="holz")

def wimpel(y=4.0, z=5.0):
    for i in range(-9, 10):
        cone((i * 0.9, y, z - 0.15 * math.cos(i * 0.35)), 0.25, 0.5, RB[i % 6], rot=(math.radians(180), 0, 0), verts=3)

def platz_szene(sc, seed=5):
    platz(seed); himmel2(sc)

def markt(sc, dunkel=0.0):
    stadt(); himmel2(sc)
    if dunkel:
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.data.type == "SUN": o.data.energy *= (1 - 0.75 * dunkel)
        nt = sc.world.node_tree; nt.nodes["Background"].inputs[1].default_value = 1.1 * (1 - 0.7 * dunkel)

def dribbel(t, f=2.2):
    p = (t * f) % 1.0; z = 0.25 + 0.95 * abs(math.cos(p * math.pi)); return z, -40 - 30 * abs(math.cos(p * math.pi))

def leiter(x, y, h=3.2):
    for dx in (-0.35, 0.35): box((x + dx, y, h / 2), (0.1, 0.1, h), "#B07A48", bevel=0.02, tex="holz")
    for i in range(1, int(h / 0.45)): box((x, y, i * 0.45), (0.7, 0.08, 0.07), "#B07A48", bevel=0.01, tex="holz")

def angel(hand, spitze, watte=True):
    d = Vector(spitze) - Vector(hand); o = cyl(tuple((Vector(hand) + Vector(spitze)) / 2), 0.035, d.length, "#3A3A44", verts=8)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    if watte:
        sx, sy, sz = spitze
        cyl((sx, sy, sz - 0.3), 0.008, 0.6, "#EEEEEE", verts=4)
        wolkchen((sx, sy, sz - 0.85), 0.33, "#FFFFFF", 0, 1)

def glas(loc, fuell=0.0, h=0.6):
    x, y, z = loc
    o = cyl((x, y, z + h / 2), 0.25, h, "#CFEFFF", verts=24); o.data.materials[0] = mat("#D6F2FF", 0.05, tex="glatt")
    cyl((x, y, z + h + 0.04), 0.27, 0.08, "#C8A040", verts=24)
    if fuell > 0.02:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(x, y, z + h * 0.5), segments=16, ring_count=8)
        o = bpy.context.object; o.scale = (1, 1, 1.3 * fuell); _fin(o, "#FFFFFF", 0, rough=1.0, tex="glatt")

def dampf(x, y, z, t, n=8, hoch=2.0, seed=4):
    random.seed(seed)
    for i in range(n):
        ph = random.random(); k = (t * 0.6 + ph) % 1.0
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12 + 0.25 * k, location=(x + 0.3 * math.sin(i + t * 2) * k, y, z + hoch * k), segments=12, ring_count=8)
        _fin(bpy.context.object, "#F4F4F4", 0, rough=1.0, tex="glatt")

def ofen(x, y, glut=1.0):
    box((x, y, 1.3), (2.4, 1.6, 2.6), "#C46A48", bevel=0.08, tex="ziegel")
    box((x, y - 0.81, 1.1), (1.2, 0.04, 0.8), "#2A1A14", bevel=0.05)
    box((x, y - 0.8, 1.05), (1.0, 0.04, 0.55), "#FF8A2A", bevel=0.04).data.materials[0] = mat("#FF8A2A", 0.5, emit=3.0 * glut)
    cyl((x + 0.6, y + 0.3, 3.0), 0.22, 1.0, "#6A6A72", verts=16)

def bett(x, y):
    box((x, y, 0.3), (2.4, 4.2, 0.6), "#9A6A44", bevel=0.04, tex="holz")
    box((x, y, 0.7), (2.2, 4.0, 0.25), "#FFFFFF", bevel=0.08)
    box((x, y - 0.4, 0.86), (2.25, 2.8, 0.12), "#3A7BE0", bevel=0.05, tex="streifen")
    box((x, y + 1.6, 0.92), (1.2, 0.6, 0.25), "#F6F0E4", bevel=0.1)
    box((x, y + 2.15, 1.0), (2.4, 0.15, 2.0), "#9A6A44", bevel=0.04, tex="holz")

# Wer hat welche Wolke (Standard)
WOLKE = {"mailman": "regenbogen", "granny": "schnee", "baker": "zucker", "bo": "weiss", "lily": "regenbogen",
         "kid1": "weiss", "kid2": "weiss", "mayor": "weiss", "doc": "weiss"}

def leute(liste, t, art=None, gesicht="smile", yaw=0, kopfwolke_an=True):
    """liste: [(who, x, y)]. art: None = Standard, sonst fester Typ oder Funktion(i, who)."""
    for i, (w, x, y) in enumerate(liste):
        a = art(i, w) if callable(art) else (art or WOLKE.get(w, "weiss"))
        g = gesicht(i, w) if callable(gesicht) else gesicht
        figur(w, (x, y, 0), g, yaw=yaw + 4 * math.sin(t * 2 + i), head_tilt=3 * math.sin(t * 3 + i))
        if kopfwolke_an and w != "eli": kopfwolke((x, y, 0), a, t, seed=i)

MENGE = [("granny", -4.8, -2.0), ("kid1", -3.2, -2.6), ("mailman", -1.6, -2.0), ("baker", 1.6, -2.0), ("kid2", 3.2, -2.6), ("bo", 4.8, -2.0)]

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Totale: alle mit Wolke, Eli in der Mitte ohne
    platz_szene(sc)
    figur("eli", (0, 0.4, 0), "worried", yaw=0, head_tilt=8 * math.sin(t * 2), arm_l=(0, 20, 0), arm_r=(0, -20, 0))
    for i, (w, x, y) in enumerate((("mailman", -3.4, 2.0), ("granny", -1.8, 3.4), ("baker", 2.0, 3.2), ("bo", 3.5, 1.8), ("kid2", -5.0, 4.0), ("lily", 5.2, 4.2))):
        figur(w, (x, y, 0), "smile", yaw=(-1 if x > 0 else 1) * 15, head_tilt=4 * math.sin(t * 2 + i))
        kopfwolke((x, y, 0), WOLKE[w] if w != "bo" else "weiss", t, seed=i)
    k = ease(t / 2.4)
    kamera(sc, (0, -13 + 4.5 * k, 3.6 - 0.4 * k), (0, 1.5, 2.6), lens=34, fokus=12.6 - 4.5 * k, blende=4)

def s2(sc, t, nr):   # Huss – Eli dribbelt nah, über ihm nichts
    platz_szene(sc)
    bz, ar = dribbel(t, 2.6)
    figur("eli", (0, 0.4, 0.04 * abs(math.sin(t * 8))), mund(nr, t, "worried"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(0.55, -0.35, bz)
    dx, dz = wackel(t, 0.04)
    kamera(sc, (0.4 + dx, -3.6, 2.0 + dz), (0.2, 0.3, 1.8), lens=36, fokus=3.8, blende=2.0)

def s3(sc, t, nr):   # Wolke über dem Kopf zeigt das Gefühl: Kamera fährt vom Gesicht hoch zur Wolke
    platz_szene(sc, 11)
    froh = t < 1.7
    figur("kid2", (0, 0.4, 0), "grin" if froh else "worried", yaw=-5, head_tilt=5 * math.sin(t * 3))
    kopfwolke((0, 0.4, 0), "weiss" if froh else "regen", t, seed=2)
    if froh: regenbogen((0.1, 0.35, kopf_z() + 0.1), r=0.55, dicke=0.035, anteil=ease((t - 0.6) / 0.6), emit=1.2)
    k = ease(t / 1.4)
    kamera(sc, (0.3, -3.6 - 0.8 * k, 2.2 + 0.6 * k), (0, 0.4, 2.2 + 1.3 * k), lens=38, fokus=4.0 + 0.8 * k, blende=2.0)

def s4(sc, t, nr):   # Postbote rennt fröhlich, Regenbogen-Wolke fliegt mit
    platz_szene(sc, 3)
    x = -3.0 + 2.6 * t
    figur("mailman", (x, -1.0, 0.06 * abs(math.sin(t * 12))), "grin", yaw=55, **lauf(t, 2.6, 50))
    box((x, -0.6, 1.3), (0.7, 0.3, 0.6), "#8A5A3A", bevel=0.05)   # Tasche
    kopfwolke((x - 0.25, -1.0, 0), "regenbogen", t + 0.7, seed=1)
    kamera(sc, (x + 0.6, -6.0, 2.6), (x, -1.0, 2.6), lens=34, fokus=5.0, blende=2.4)

def s5(sc, t, nr):   # Granny wütend, Schnee mitten im Sommer, Kalender „JULY“
    platz_szene(sc, 4)
    figur("granny", (0, 0.4, 0), "worried", yaw=-5, arm_l=(0, 35, 0), arm_r=(0, -35, 0), head_tilt=6 * math.sin(t * 7))
    kopfwolke((0, 0.4, 0), "schnee", t, seed=3, s=0.5)
    box((-2.0, 2.0, 2.1), (1.2, 0.08, 1.4), "#FFFFFF", bevel=0.03); box((-2.0, 1.95, 2.6), (1.2, 0.04, 0.35), "#E8463C", bevel=0.01)
    text3d("JULY", (-2.0, 1.92, 2.6), 0.2, "#FFFFFF"); text3d("31", (-2.0, 1.94, 2.0), 0.45, "#342830")
    box((0, 0.4, 0.15), (1.6, 1.2, 0.05), "#FFFFFF", bevel=0.02)   # kleiner Schneehaufen
    k = ease(t / 2.4)
    kamera(sc, (0.6, -4.6 + 0.6 * k, 2.3), (-0.3, 0.4, 2.6), lens=34, fokus=4.6, blende=2.2)

def s6(sc, t, nr):   # Bäcker: Zucker rieselt aufs Brot
    platz_szene(sc, 12)
    figur("baker", (0, 0.8, 0), "smile", yaw=0, arm_l=(-60, 0, 0), arm_r=(-60, 0, 0))
    tisch(0, -0.2); brot((-0.5, -0.2, 1.35)); brot((0.5, -0.25, 1.35))
    kopfwolke((0, 0.1, 0), "zucker", t, seed=5, s=0.5)
    figur("kid1", (2.0, -0.5, 0), "o" if t > 1.4 else "smile", yaw=-50); kopfwolke((2.0, -0.5, 0), "weiss", t, seed=6)
    kamera(sc, (0.6, -4.8 + 0.5 * ease(t / 3), 2.4), (0.3, 0, 2.4), lens=34, fokus=4.8, blende=2.4)

def s7(sc, t, nr):   # Bo lügt → Donner; dann pfeift er unschuldig
    platz_szene(sc, 8)
    luege = t < 1.9
    figur("bo", (0, 0.4, 0), mund(nr, t, "grin") if luege else "o", yaw=-10 + (0 if luege else 25 * math.sin(t * 2)),
          arm_r=(-60, 0, 0) if luege else (0, -10, 0), head_tilt=0 if luege else 8 * math.sin(t * 3))
    kopfwolke((0, 0.4, 0), "donner" if luege else "weiss", t, seed=7, s=0.5)
    if not luege:
        for i in range(3):   # Pfeif-Noten
            k = ((t - 1.9) * 0.8 + i * 0.33) % 1.0
            nx, nz = 0.7 + 0.6 * k, 2.5 + 0.8 * k
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(nx, -0.3, nz)); _fin(bpy.context.object, "#342830", 0)
            box((nx + 0.06, -0.3, nz + 0.16), (0.025, 0.025, 0.32), "#342830", bevel=0)
    dx, dz = wackel(t, 0.05 if luege and (t * 3) % 1 < 0.35 else 0.0)
    kamera(sc, (0.3 + dx, -4.2, 2.5 + dz), (0, 0.4, 2.7), lens=36, fokus=4.4, blende=2.2)

def s8(sc, t, nr):   # Eli: über ihm nur Himmel – Kamera schaut hoch
    platz_szene(sc)
    figur("eli", (0, 0.4, 0), mund(nr, t, "worried"), yaw=0, head_tilt=0)
    k = ease(t / 1.2)
    kamera(sc, (0.2, -3.6, 1.5), (0, 0.4, 2.4 + 1.3 * k), lens=24, fokus=3.8, blende=2.4)

def s9(sc, t, nr):   # Arzt auf Leiter untersucht die Luft über Eli
    platz_szene(sc, 6)
    figur("eli", (0, 0.2, 0), "worried", yaw=-10)
    leiter(-0.9, 0.6); figur("doc", (-0.9, 0.9, 1.35), mund(nr, t, "o"), yaw=60, arm_r=(-110 + 15 * math.sin(t * 4), 0, 0), arm_l=(-40, 0, 0))
    cyl((-0.25, 0.3, 3.7), 0.2, 0.04, "#9FD3F5", rot=(math.radians(80), 0, math.radians(-40)), verts=24)   # Lupe
    kamera(sc, (0.6, -6.8, 3.0), (-0.3, 0.4, 3.1), lens=30, fokus=7.0, blende=2.8)

def s10(sc, t, nr):  # Verstecken: Wolken verraten alle – außer Eli. Dann Lily geht vorbei.
    platz_szene(sc, 9)
    if t < 1.3:
        for i, (w, x) in enumerate((("kid1", -2.4), ("kid2", 2.4))):
            busch(x, 0.8, 0.9); figur(w, (x, 1.4, -1.2), "grin", yaw=0); kopfwolke((x, 1.4, -0.6), "weiss", t, seed=i)
        busch(0, 0.8, 0.9); figur("eli", (0, 1.4, -0.9), "grin", yaw=0)
        figur("bo", (-3.4, -1.4, 0), "grin", yaw=150, arm_r=(-60, 0, 0)); kopfwolke((-3.4, -1.4, 0), "weiss", t, seed=4)
        kamera(sc, (0.2, -9.0, 2.6), (-0.3, 0.8, 2.0), lens=26, fokus=9.0, blende=3)
    else:
        u = t - 1.3
        figur("eli", (-0.8, 0.4, 0), "grin", yaw=40, arm_r=(0, -150 + 20 * math.sin(u * 10), 0))
        lx = 0.4 + 1.2 * u
        figur("lily", (lx, 1.0, 0), "smile", yaw=80, **lauf(u, 1.6, 28)); kopfwolke((lx, 1.0, 0), "regenbogen", u, seed=8)
        kamera(sc, (0.0, -4.4, 2.3), (0.0, 0.6, 2.4), lens=34, fokus=4.6, blende=2.2)

def s11(sc, t, nr):  # Lily lacht, großer Regenbogen; Eli daneben: nichts
    platz_szene(sc, 13)
    figur("lily", (0.7, 0.6, 0), lach(t), yaw=-15, head_tilt=8 * math.sin(t * 8), arm_l=(0, 20, 0))
    kopfwolke((0.7, 0.6, 0), "weiss", t, seed=3, s=0.48)
    regenbogen((0.8, 0.55, kopf_z() + 0.15), r=0.8, dicke=0.05, anteil=ease((t - 0.2) / 0.8), emit=1.4)
    figur("eli", (-0.9, 0.2, 0), "smile" if t < 1.8 else "worried", yaw=30, head_tilt=-10 if t > 1.8 else 0)
    k = ease(t / 3.5)
    kamera(sc, (0, -4.6 + 0.4 * k, 2.6), (0, 0.4, 2.9), lens=34, fokus=4.8, blende=2.2)

def s12(sc, t, nr):  # Bürgermeister: Sky Show, Plakat mit Regenbogen
    markt(sc); buehne(0, 3.0); wimpel()
    up = ease(t / 0.5)
    figur("mayor", (0, 2.6, 1.0), mund(nr, t), yaw=0, arm_l=(0, 130 * up, 0), arm_r=(0, -130 * up, 0)); kopfwolke((0, 2.6, 1.0), "weiss", t)
    regenbogen((0, 4.6, 3.6), r=3.4, dicke=0.16, anteil=ease((t - 1.6) / 1.4), emit=1.0)
    leute([("granny", -4.2, -2.2), ("kid1", -2.4, -2.8), ("baker", 2.4, -2.8), ("kid2", 4.2, -2.2)], t, gesicht="o" if t > 1.8 else "smile", yaw=180)
    kamera(sc, (0.6, -9.5 + 1.2 * ease(t / 4), 2.8), (0, 2.6, 3.6), lens=32, fokus=8.0, blende=3)

def s13(sc, t, nr):  # „No gaps“ – Bürgermeister nah, Zeigefinger
    markt(sc); buehne(0, 3.0, treppe=False)
    figur("mayor", (0, 2.4, 1.0), mund(nr, t, "smile"), yaw=-5, arm_r=(-95 + 10 * math.sin(t * 9), 0, 0))
    kopfwolke((0, 2.4, 1.0), "weiss", t)
    kamera(sc, (0.6, -2.4, 3.5), (0, 2.4, 3.9), lens=36, fokus=4.9, blende=2.0)

def s14(sc, t, nr):  # Die Reihe: Wolke, Wolke, Wolke … LÜCKE (Eli)
    platz_szene(sc, 2)
    reihe = ["kid1", "granny", "mailman", "bo", "eli", "baker", "kid2", "lily"]
    for i, w in enumerate(reihe):
        x = -7.0 + i * 2.0
        figur(w, (x, 0.4, 0), "worried" if w == "eli" else "smile", yaw=0)
        if w != "eli": kopfwolke((x, 0.4, 0), "weiss", t, seed=i)
    x = -3.5 + 4.5 * ease(t / 0.9)
    kamera(sc, (x, -7.5, 3.0), (x, 0.4, 2.9), lens=24, fokus=7.9, blende=3)

def s15(sc, t, nr):  # Watte-Wolke an der Angel
    platz_szene(sc, 7)
    figur("eli", (0, 0.4, 0), mund(nr, t, "grin"), yaw=-10, arm_r=(-150, 0, 0))
    angel((0.75, 0.0, 3.0), (0.2, 0.15, 4.9 + 0.05 * math.sin(t * 5)))
    k = ease(t / 2.4)
    kamera(sc, (0.6, -4.8 + 0.4 * k, 2.4), (0.1, 0.4, 2.9), lens=34, fokus=4.8, blende=2.4)

def s16(sc, t, nr):  # Bos Hund springt und frisst die Watte-Wolke
    platz_szene(sc, 7)
    weg = t > 1.0
    figur("eli", (0, 0.4, 0), "grin" if t < 0.9 else "schock", yaw=-10, arm_r=(-150, 0, 0))
    angel((0.75, 0.0, 3.0), (0.2, 0.15, 4.9), watte=not weg)
    k = ease((t - 0.4) / 0.6)
    hx, hz = 2.6 - 2.3 * k, 3.6 * math.sin(k * math.pi * 0.85)
    if weg: hx, hz = 0.3 - 1.6 * ease((t - 1.0) / 0.8), max(0.0, 3.0 - 3.0 * ease((t - 1.0) / 0.5))
    hund((hx, 0.1, hz), yaw=-90, kopf=-30 if not weg else 10, schwanz=t * 14)
    if weg: wolkchen((hx - 0.5 if True else hx, 0.0, hz + 0.6), 0.18, "#FFFFFF", t, 2)
    kamera(sc, (0.4, -6.4, 2.8), (0.3, 0.3, 2.8), lens=30, fokus=6.5, blende=2.8)

def s17(sc, t, nr):  # Dampf aus dem Ofen ins Glas
    platz_szene(sc, 12)
    ofen(-0.6, 1.5); dampf(-0.6, 0.5, 1.6, t, n=6, hoch=1.6)
    figur("eli", (0.9, 0.2, 0), "grin", yaw=-40, arm_l=(-80, 0, 0), arm_r=(-80, 0, 0))
    glas((0.35, -0.35, 1.25), fuell=ease((t - 0.4) / 1.6))
    figur("baker", (-2.4, 0.6, 0), "o", yaw=40); kopfwolke((-2.4, 0.6, 0), "zucker", t, seed=5)
    kamera(sc, (0.2, -4.4, 2.2), (0, 0.4, 1.9), lens=34, fokus=4.6, blende=2.2)

def s18(sc, t, nr):  # Eli mit Dampf-Glas über dem Kopf, alle Hunde laufen hinterher
    platz_szene(sc, 10)
    x = -2.0 + 1.6 * t
    figur("eli", (x, -1.0, 0.05 * abs(math.sin(t * 10))), "worried" if t > 1.4 else "grin", yaw=65, arm_l=(0, 170, 0), arm_r=(0, -170, 0),
          leg_l=(-walk(t, 2, 30), 0, 0), leg_r=(walk(t, 2, 30), 0, 0))
    glas((x, -1.0, 3.0), fuell=1.0); dampf(x, -1.0, 3.7, t, n=4, hoch=0.8, seed=8)
    for i, c in enumerate(("#C88A4A", "#6A5040", "#E8D8B8", "#2A2420", "#B86A3A")):
        hund((x - 1.6 - i * 1.25, -1.0 + 0.4 * (i % 2), 0.06 * abs(math.sin(t * 10 + i))), yaw=90, col=c, kopf=-10, schwanz=t * 12 + i)
    kamera(sc, (x + 3.2, -6.0, 2.6), (x - 1.6, -1.0, 1.7), lens=26, fokus=7.0, blende=3)

def s19(sc, t, nr):  # Samstag: Platz voll, Bühne, Lily neben Eli
    markt(sc); buehne(0, 4.0); wimpel(y=4.5)
    leute(MENGE, t, yaw=180)
    figur("eli", (-0.6, -3.6, 0), "smile", yaw=170); figur("lily", (0.6, -3.6, 0), "smile", yaw=190); kopfwolke((0.6, -3.6, 0), "regenbogen", t, seed=9)
    figur("mayor", (0, 3.6, 1.0), "smile", yaw=0); kopfwolke((0, 3.6, 1.0), "weiss", t)
    k = ease(t / 2.4)
    kamera(sc, (0.4, -11.5 + 1.5 * k, 3.4 + 1.5 * k), (0, 0.5, 2.6), lens=30, fokus=8.5, blende=4)

def s20(sc, t, nr):  # Bürgermeister stolpert auf der Treppe → alle nervös, Wolken grau
    markt(sc); buehne(0, 4.0); wimpel(y=4.5)
    k = ease((t - 0.3) / 0.6)
    m = figur("mayor", (-4.4 + 0.6 * k, 3.0, 0.4 + 0.3 * k), "schock" if t > 0.6 else "smile", yaw=90, arm_l=(0, 150 * k, 0), arm_r=(0, -150 * k, 0))
    m.rotation_euler[1] = math.radians(70 * k)  # kippt nach vorn (Laufrichtung +x)
    kopfwolke((-4.4 + 0.6 * k, 3.0, 0.4 + 0.3 * k), "grau" if t > 0.9 else "weiss", t)
    nerv = t > 1.4
    leute(MENGE, t, art="grau" if nerv else None, gesicht="schock" if t > 1.0 else "smile", yaw=180)
    kamera(sc, (2.0, -7.5, 5.2), (-3.4, 2.8, 1.6), lens=28, fokus=11.0, blende=4)

def s21(sc, t, nr):  # graue Wolken ziehen zusammen (Untersicht)
    markt(sc, dunkel=0.25 * ease(t / 2.5))
    leute(MENGE, t, gesicht="worried", yaw=180, kopfwolke_an=False)
    k = ease(t / 2.4)
    for i, (w, x, y) in enumerate(MENGE):
        wolkchen((x * (1 - k), y + 2.0 * k, kopf_z() + 3.0 * k), 0.45 + 0.5 * k, "#8A909C", t, i)
    kamera(sc, (0.3, -7.5, 1.4), (0, 0, 4.4), lens=26, fokus=7.5, blende=4)

def s22(sc, t, nr):  # Riesensturm über dem Platz: Donner, Wind, Regen seitwärts
    markt(sc, dunkel=0.7)
    w = 0.5 + 0.5 * ease(t / 1.5)
    sturm(t, mitte=(0, 3.0), hoehe=10.0, breite=9.0, wachstum=w)
    leute(MENGE, t, gesicht="schock", yaw=180, kopfwolke_an=False)
    regen((0, -1.0), 9.0, 8.5, 0.0, t, n=90, col="#9FC8EE", seed=3, speed=11.0, schraeg=0.45, dick=0.035)
    if (t * 2.2) % 1.0 < 0.3: blitz((2.0, 4.0, 9.0), (3.5, 4.0, 0.0), breite=0.25, seed=int(t * 2.2)); lampe((0, -3, 8), 3000, color=(0.8, 0.85, 1.0), size=3)
    dx, dz = wackel(t, 0.06, 5)
    kamera(sc, (0.0 + dx, -14.0, 2.4 + dz), (0, 2.0, 6.0), lens=24, fokus=12, blende=5)

def s23(sc, t, nr):  # „Stay calm!“ – Blitz trifft eigene Schuhe
    markt(sc, dunkel=0.6)
    hit = 1.5 < t < 1.9
    figur("mayor", (0, 0.4, 0.3 * ease((t - 1.5) / 0.15) * (1 - ease((t - 1.8) / 0.3))), "schock" if t > 1.5 else mund(nr, t, "worried"),
          yaw=0, arm_l=(0, 120 + 30 * math.sin(t * 12), 0), arm_r=(0, -120 - 30 * math.sin(t * 12), 0))
    kopfwolke((0, 0.4, 0), "grau", t, s=0.5)
    regen((0, 0.4), 0.5, kopf_z(), 0.0, t, n=10, seed=2, speed=7)
    if hit: blitz((0.1, 0.3, kopf_z()), (0.25, -0.1, 0.1), breite=0.08, seed=5)
    if t > 1.9:   # Rauch an den Schuhen
        for i in range(3):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.15 + 0.1 * i, location=(-0.2 + 0.2 * i, -0.2, 0.3 + 0.25 * i + 0.3 * (t - 1.9)))
            _fin(bpy.context.object, "#8A8A90", 0, rough=1.0, tex="glatt")
    kamera(sc, (0.3, -4.6, 2.2), (0, 0.4, 2.4), lens=32, fokus=4.8, blende=2.4)

def s24(sc, t, nr):  # Gesichter in Angst, Sturm wächst
    markt(sc, dunkel=0.75)
    sturm(t, mitte=(0, 2.0), hoehe=7.5, breite=7.0, wachstum=0.6 + 0.4 * ease(t / 3))
    for i, w in enumerate(("granny", "mailman", "lily", "baker", "bo")):
        figur(w, (-4.0 + i * 2.0, 0, 0), "schock" if i % 2 == 0 else "worried", yaw=0, head_tilt=4 * math.sin(t * 4 + i))
    regen((0, -0.8), 6.0, 7.0, 0.0, t, n=50, col="#9FC8EE", seed=5, speed=10, schraeg=0.35, dick=0.03)
    x = -4.0 + 8.0 * ease(t / 3.2)
    kamera(sc, (x, -3.8, 2.0), (x, 0, 2.6), lens=40, fokus=3.8, blende=1.8)

def s25(sc, t, nr):  # Eli: kein Wolke, kein Sturm – trocken im Lichtkegel
    markt(sc, dunkel=0.75)
    figur("eli", (0, 0.4, 0), mund(nr, t, "smile"), yaw=0, head_tilt=-4 + 4 * math.sin(t * 2))
    regen((0, 0.4), 4.0, 5.5, 0.0, t, n=45, col="#9FC8EE", seed=6, speed=10, schraeg=0.3)
    spot((0, -2.0, 7.0), (0, 0.4, 1.5), energy=900, angle=20, color=(1.0, 0.95, 0.75))
    k = ease(t / 2.3)
    kamera(sc, (0.2, -4.0 + 0.8 * k, 1.5), (0, 0.4, 2.4), lens=34, fokus=4.0 - 0.8 * k, blende=1.8)

def s26(sc, t, nr):  # Eli steigt auf die Bühne
    markt(sc, dunkel=0.7); buehne(0, 4.0)
    k = ease(t / 1.8)
    ex, ez = -5.2 + 3.2 * k, 1.0 * ease((t - 0.3) / 1.0)
    figur("eli", (ex, 3.0, ez), "smile", yaw=60, **lauf(t, 2.0, 35))
    leute([("granny", -6.8, 1.0), ("kid2", 1.6, 1.0)], t, art="grau", gesicht="worried", yaw=0)
    sturm(t, mitte=(0, 3.0), hoehe=9.0, breite=8.0, wachstum=1.0, n=24)
    spot((ex, -1.0, 8.0), (ex, 3.0, 1.5), energy=800, angle=22)
    kamera(sc, (ex + 2.2, -3.6, 2.2), (ex + 0.4, 3.0, 2.4), lens=26, fokus=7.0, blende=2.8)

def s27(sc, t, nr):  # Huss Huss Huss – Eli tanzt/dribbelt auf der Bühne
    markt(sc, dunkel=0.7); buehne(0, 4.0, treppe=False)
    bz, ar = dribbel(t, 2.8)
    figur("eli", (0, 3.6, 1.0 + 0.15 * abs(math.sin(t * 9))), mund(nr, t, "grin"), yaw=0, arm_r=(ar, 0, 0), arm_l=(0, 60 + 40 * math.sin(t * 12), 0),
          leg_l=(walk(t, 3, 30), 0, 0), leg_r=(-walk(t, 3, 30), 0, 0), head_tilt=10 * math.sin(t * 9))
    ball(0.55, 3.25, 1.0 + bz)
    spot((0, -1.0, 7.0), (0, 3.6, 2.0), energy=1200, angle=18)
    kamera(sc, (0.3, -1.5, 2.8), (0, 3.6, 2.4), lens=36, fokus=5.2, blende=2.4)

def s28(sc, t, nr):  # Bo lacht zuerst → weiße Wolke, dann Granny, dann alle; Sturm schrumpft
    s = ease((t - 1.6) / 1.4)
    markt(sc, dunkel=0.7 * (1 - s))
    sturm(t, mitte=(0, 3.0), hoehe=9.0, breite=8.0, wachstum=max(0.05, 1.0 - s), n=int(24 * (1 - s)) + 2)
    an = {"bo": 0.3, "granny": 1.2}
    def art(i, w): return "weiss" if t > an.get(w, 2.0) + 0.3 else "grau"
    def ges(i, w): return lach(t + i * 0.1) if t > an.get(w, 2.0) else "worried"
    leute([("granny", -3.0, 0.4), ("bo", 0.0, 0.0), ("kid1", 3.0, 0.4), ("mailman", -1.5, 1.6), ("baker", 1.5, 1.6)], t, art=art, gesicht=ges)
    k = ease(t / 3.2)
    kamera(sc, (0.3, -4.2 - 4.0 * k, 2.4 + 0.8 * k), (0, 0.6, 3.0 + 0.4 * k), lens=34, fokus=4.4 + 4.0 * k, blende=2.4)

def s29(sc, t, nr):  # Der größte Regenbogen über dem Platz
    markt(sc)
    regenbogen((0, 9.0, 0.0), r=11.0, dicke=0.45, anteil=ease(t / 1.6), emit=1.2)
    leute(MENGE, t, art="weiss", gesicht=lambda i, w: lach(t + i * 0.13), yaw=0)
    figur("eli", (0, -1.0, 0), "grin", yaw=0, arm_l=(0, 150, 0), arm_r=(0, -150, 0))
    figur("lily", (1.2, -1.2, 0), lach(t), yaw=-20); kopfwolke((1.2, -1.2, 0), "regenbogen", t, seed=9)
    k = ease(t / 2.8)
    kamera(sc, (0.2, -8.0 - 6.0 * k, 2.0 + 0.6 * k), (0, 4.0, 3.5 + 2.5 * k), lens=28 - 4 * k, fokus=8 + 6 * k, blende=5)

def s30(sc, t, nr):  # Lily: „That was you?“
    markt(sc)
    figur("lily", (0.4, 0.4, 0), mund(nr, t, "o") if t < 1.0 else "smile", yaw=-25, head_tilt=-8)
    kopfwolke((0.4, 0.4, 0), "weiss", t, seed=9)
    regenbogen((0.5, 0.35, kopf_z() + 0.1), r=0.55, dicke=0.035, anteil=ease((t - 0.7) / 0.6), emit=1.2)
    figur("eli", (-1.2, -0.2, 0), "o", yaw=30)
    kamera(sc, (1.4, -3.4, 2.3), (0.1, 0.4, 2.6), lens=38, fokus=3.6, blende=1.8)

def s31(sc, t, nr):  # Am nächsten Morgen: winziges Wölkchen über Elis Bett
    sc_ = sc; himmel2(sc_)
    box((0, 2.0, -0.1), (10, 10, 0.2), "#B88A5A", bevel=0, tex="holz")
    box((0, 4.3, 3.0), (10, 0.3, 6.2), "#BFE3F4", bevel=0.02)
    box((-3.6, 0, 3.0), (0.3, 10, 6.2), "#BFE3F4", bevel=0.02)
    box((1.8, 4.12, 3.2), (2.0, 0.1, 1.6), "#FFFFFF", bevel=0.03); box((1.8, 4.06, 3.2), (1.8, 0.05, 1.4), "#FFE9A8", bevel=0.02, rough=0.1)
    bett(-1.2, 1.6)
    sitz = 1.0
    e = figur("eli", (-1.2, 0.9 + 0.3 * sitz, -0.05 + 0.75 * (1 - sitz)), "closed" if t < 0.8 else ("schock" if t < 1.6 else "grin"), yaw=0,
              leg_l=(-90, 0, 0), leg_r=(-90, 0, 0), arm_l=(0, 15, 0), arm_r=(0, -15, 0))
    e.rotation_euler[0] = math.radians(-80 * (1 - sitz))
    wolkchen((-1.2, 0.8, 4.0 + 0.1 * math.sin(t * 3)), 0.2, "#FFFFFF", t, 3)
    lampe((0.5, -1.0, 4.0), 500, color=(1.0, 0.9, 0.75), size=1.0)
    kamera(sc, (0.8, -4.8, 2.6), (-1.0, 1.0, 2.4), lens=30, fokus=5.4, blende=2.4)

def s32(sc, t, nr):  # „Even me.“ – wie Szene 1, jetzt mit Mini-Wolke
    platz_szene(sc)
    figur("eli", (0, 0.4, 0), mund(nr, t, "grin"), yaw=0, arm_l=(0, 20, 0), arm_r=(0, -20, 0))
    wolkchen((0, 0.4, kopf_z() - 0.2), 0.2, "#FFFFFF", t, 3)
    for i, (w, x, y) in enumerate((("mailman", -3.4, 2.0), ("granny", -1.8, 3.4), ("baker", 2.0, 3.2), ("bo", 3.5, 1.8), ("lily", 5.2, 4.2))):
        figur(w, (x, y, 0), "grin", yaw=(-1 if x > 0 else 1) * 15); kopfwolke((x, y, 0), WOLKE[w], t, seed=i)
    k = ease(t / 2.6)
    kamera(sc, (0, -12 + 6.0 * k, 3.4 - 0.6 * k), (0, 1.0, 2.6), lens=34, fokus=11.6 - 6.0 * k, blende=3)

def s33(sc, t, nr):  # Mini-Wolke regnet, wenn Eli rennt – Huss
    platz_szene(sc)
    x = -0.5 + 1.0 * t
    figur("eli", (x, 0.4, 0.06 * abs(math.sin(t * 12))), mund(nr, t, "grin"), yaw=55, **lauf(t, 2.6, 50))
    wolkchen((x - 0.1, 0.4, kopf_z() - 0.2), 0.2, "#FFFFFF", t, 3)
    if t > 0.4: regen((x - 0.1, 0.4), 0.18, kopf_z() - 0.2, 0.2, t, n=12, seed=4, speed=6, dick=0.04)
    dx, dz = wackel(t, 0.03)
    kamera(sc, (x + 0.8 + dx, -5.6, 2.4 + dz), (x, 0.4, 2.4), lens=30, fokus=6.0, blende=2.0)

SZ = {i: globals()[f"s{i}"] for i in range(1, 34)}

def jobs():
    J = []
    for nr, a, b, _ in Z:
        dur = (b - a) + (0.75 if nr == Z[-1][0] else 0.05)
        J += [(nr, k) for k in range(int(math.ceil(dur * FPS)) + 1)]
    return J

if __name__ == "__main__":
    if sys.argv[1] == "probe":
        nr, t = int(sys.argv[2]), float(sys.argv[3]); sc_ = int(sys.argv[4]) if len(sys.argv) > 4 else 25
        sc = reset(); SZ[nr](sc, t, nr); sc.cycles.use_adaptive_sampling = True
        render(sc, os.path.join(H_, "_probe", f"{nr:02d}_{t:.1f}.png"), 4, sc_); sys.exit()
    teil, teile = int(sys.argv[1]), int(sys.argv[2])
    J = jobs()
    if teil == -1: print(len(J)); sys.exit()
    for idx, (nr, k) in enumerate(J):
        if idx % teile != teil: continue
        out = os.path.join(H_, "render3d", f"{nr:02d}", f"{k:04d}.png")
        if os.path.exists(out): continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        t0 = time.time(); sc = reset(); SZ[nr](sc, k / FPS, nr)
        sc.cycles.use_adaptive_sampling = True
        render(sc, out, 4, 50)
        print("F", nr, k, round(time.time() - t0, 1), flush=True)
