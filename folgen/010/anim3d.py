"""Folge 10 – „Everybody has a superpower… except me“. 30-fps-Animation in Blender (Stadt 2.0).
python3 anim3d.py <teil> <anzahl_teile>   |   python3 anim3d.py probe <szene> <t> [scale]"""
import sys, os, math, json, time, random
import numpy as np, soundfile as sf
H_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H_, "../../werkzeuge3d"))
from blockwelt import *
from blockwelt import _fin
from stadt2 import *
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

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def walk(t, f=1.8, a=32): return a * math.sin(t * 2 * math.pi * f)
def wackel(t, s=0.03, f=7.0): return (s * math.sin(t * f * 6.283), s * 0.7 * math.cos(t * f * 5.1))

# ---------------- eigene Bausteine
def hund(pos, yaw=0, col="#C88A4A", kopf=0.0, schwanz=0.0):
    bpy.ops.object.empty_add(location=pos); r = bpy.context.object; r.rotation_euler = (0, 0, math.radians(yaw))
    ps = [box((0, 0, 0.55), (0.45, 0.95, 0.42), col, bevel=0.08)]
    for lx in (-0.15, 0.15):
        for ly in (-0.32, 0.32): ps.append(box((lx, ly, 0.22), (0.13, 0.13, 0.42), col, bevel=0.03))
    bpy.ops.object.empty_add(location=(0, -0.55, 0.78)); k = bpy.context.object; k.parent = r
    k.rotation_euler = (0, math.radians(kopf), 0)
    for o in (box((0, -0.05, 0.05), (0.38, 0.38, 0.36), col, bevel=0.07), box((0, -0.28, -0.02), (0.22, 0.2, 0.18), "#F2E2C8", bevel=0.05),
              box((0, -0.39, 0.02), (0.08, 0.04, 0.07), "#1A1414", bevel=0.02), box((-0.12, -0.24, 0.12), (0.07, 0.02, 0.09), "#1A1414", bevel=0.01),
              box((0.12, -0.24, 0.12), (0.07, 0.02, 0.09), "#1A1414", bevel=0.01), box((-0.2, 0.02, 0.2), (0.08, 0.16, 0.24), "#6A4424", bevel=0.03),
              box((0.2, 0.02, 0.2), (0.08, 0.16, 0.24), "#6A4424", bevel=0.03)):
        o.parent = k
    s = hang((0, 0.48, 0.7), (0.08, 0.08, 0.4), col, (-130, math.degrees(math.sin(schwanz)) * 0.6, 0)); ps.append(s)
    for p in ps: p.parent = r
    return r

def brot(loc, glut=0.0):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=loc, segments=24, ring_count=12)
    o = bpy.context.object; o.scale = (1.4, 0.8, 0.6)
    c = "#E3B36A" if glut < 0.5 else "#B8742E"
    o.data.materials.append(mat(c, 0.6, emit=1.6 * glut)); return o

def blume(x, y, s, col):
    if s <= 0.02: return
    cyl((x, y, 0.25 * s), 0.025 * s, 0.5 * s, "#3E9A48", verts=6)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13 * s, location=(x, y, 0.55 * s), segments=10, ring_count=6)
    _fin(bpy.context.object, col, 0, rough=0.6)

BLUMEN = ["#FF7AA8", "#FFD23A", "#FF5A5A", "#B98AFF", "#FFFFFF", "#FF9A3A"]
def wiese(n, t, x0, x1, y0, y1, seed=7, dauer=1.2):
    random.seed(seed)
    for i in range(n):
        x, y = random.uniform(x0, x1), random.uniform(y0, y1); st = random.uniform(0, dauer)
        blume(x, y, 1.6 * ease((t - st) / 0.35), BLUMEN[i % len(BLUMEN)])

def brunnen(x, y):
    cyl((x, y, 0.35), 2.0, 0.7, "#CFC8BC", verts=48, bevel=0.05)
    cyl((x, y, 0.62), 1.75, 0.1, "#4FB6E8", verts=48)
    cyl((x, y, 1.2), 0.25, 1.4, "#CFC8BC", verts=24)
    cyl((x, y, 1.95), 0.7, 0.2, "#CFC8BC", verts=32, bevel=0.04)

def ballon(loc, s=1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.2 * s, location=loc, segments=32, ring_count=16)
    o = bpy.context.object; o.scale = (1, 1, 1.15); _fin(o, "#E8463C", 0, rough=0.3)
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(location=loc, major_radius=2.21 * s, minor_radius=0.12 * s,
                                         rotation=(0, math.radians(90), math.radians(i * 60)))
        _fin(bpy.context.object, "#FFE14A", 0)
    cyl((loc[0], loc[1], loc[2] - 2.55 * s), 0.25 * s, 0.3 * s, "#FFE14A", verts=16)

def seil(oben, unten):
    m = [(a + b) / 2 for a, b in zip(oben, unten)]
    d = Vector(oben) - Vector(unten); l = d.length
    o = cyl(m, 0.035, l, "#F2EEE0", verts=8)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

def buehne(x, y):
    box((x, y, 0.5), (7.0, 3.6, 1.0), "#8A5A3A", bevel=0.05)
    box((x, y + 1.8, 3.0), (7.4, 0.25, 0.5), "#3A6FD8", bevel=0.05)
    text3d("POWER PARADE", (x, y + 1.66, 3.0), 0.42, "#FFFFFF", extrude=0.02)
    for dx in (-3.6, 3.6): cyl((x + dx, y + 1.8, 1.9), 0.12, 2.6, "#F2EEE0", verts=12)

def wimpel(y=4.0, z=5.0):
    for i in range(-9, 10):
        cone((i * 0.9, y, z - 0.15 * math.cos(i * 0.35)), 0.25, 0.5, BLUMEN[i % 6], rot=(math.radians(180), 0, 0), verts=3)

def rucksack(who_root):
    for o in (box((0, 0.42, 1.55), (0.8, 0.35, 0.8), "#4A4A58", bevel=0.06), cyl((0.55, 0.0, 1.35), 0.12, 0.9, "#E8C23A", rot=(math.radians(90), 0, 0), verts=12)):
        o.parent = who_root

def platz_szene(sc, seed=5):
    platz(seed); himmel2(sc)

def markt(sc, nacht_an=False, dunkel=0.0):
    stadt(nacht_an=nacht_an); himmel2(sc)
    if dunkel:
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.data.type == "SUN": o.data.energy *= (1 - 0.7 * dunkel)
        sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.1 * (1 - 0.7 * dunkel)

def dribbel(t, f=2.2):
    """Ballhöhe und Armwinkel fürs Dribbeln."""
    p = (t * f) % 1.0; z = 0.25 + 0.95 * abs(math.cos(p * math.pi)); return z, -40 - 30 * abs(math.cos(p * math.pi))

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Totale: Superkräfte rundherum, Eli in der Mitte
    platz_szene(sc)
    figur("eli", (0, 0.5, 0), "worried", yaw=0, arm_l=(0, 25, 0), arm_r=(0, -25, 0), head_tilt=8 * math.sin(t * 2))
    figur("granny", (-3.2, 2.5, 1.6 + 0.2 * math.sin(t * 2.5)), "smile", yaw=20, leg_l=(-70, 0, 0), leg_r=(-70, 0, 0))
    mx = -12 + 30 * ((t * 0.9) % 1.0)
    figur("mailman", (mx, -4.6, 0.1), "grin", yaw=-90, arm_l=(60, 0, 0), arm_r=(-60, 0, 0), leg_l=(-55, 0, 0), leg_r=(55, 0, 0))
    figur("baker", (3.4, 2.6, 0), "smile", yaw=-25, arm_l=(-80, 0, 0), arm_r=(-80, 0, 0)); brot((3.0, 1.9, 1.75), 0.6 + 0.4 * math.sin(t * 4))
    kamera(sc, (0, -14 + 4.5 * ease(t / 2.4), 3.4 - 0.6 * ease(t / 2.4)), (0, 0.8, 2.0), lens=34, fokus=13 - 4.5 * ease(t / 2.4), blende=4)

def s2(sc, t, nr):   # Huss – Eli dribbelt nah, keucht
    platz_szene(sc)
    bz, ar = dribbel(t, 2.6)
    figur("eli", (0, 0.4, 0.04 * abs(math.sin(t * 8))), mund(nr, t, "worried"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(0.55, -0.35, bz)
    dx, dz = wackel(t, 0.04)
    kamera(sc, (0.4 + dx, -3.6, 2.0 + dz), (0.2, 0.3, 1.7), lens=36, fokus=3.8, blende=2.0)

def s3(sc, t, nr):   # Postbote: Briefe fliegen in den Kasten, bevor man schreibt
    platz_szene(sc, 11)
    mx = -7 + 16 * ease(t / 1.3)
    figur("mailman", (mx, -2.0, 0.08 * abs(math.sin(t * 20))), "grin", yaw=-90, arm_l=(walk(t, 4, 70), 0, 0), arm_r=(-walk(t, 4, 70), 0, 0),
          leg_l=(-walk(t, 4, 60), 0, 0), leg_r=(walk(t, 4, 60), 0, 0))
    for i in range(6):
        k = max(0.0, min(1.0, (t - 0.3 - i * 0.12) / 0.4))
        if k > 0: box((mx - 1.0 - i * 0.6, -2.0 + k * 3.0, 1.6 + 1.2 * math.sin(k * math.pi)), (0.5, 0.06, 0.34), "#FFFFFF", bevel=0.01,
                      rot=(0, 0, math.radians(30 * i)))
    box((2.0, 1.2, 0.6), (0.12, 0.12, 1.2), "#2F3440", bevel=0.02); box((2.0, 1.2, 1.35), (0.7, 0.5, 0.5), "#3E6FC2", bevel=0.06)
    figur("kid2", (3.6, 1.6, 0), "schock" if t > 1.2 else "smile", yaw=-30, arm_r=(-70, 0, 0))
    box((3.15, 0.9, 1.4), (0.3, 0.04, 0.4), "#FFFFFF", bevel=0.01)   # leeres Papier in der Hand
    kamera(sc, (0.5, -9.5, 2.6), (0.8, 0, 1.6), lens=30, fokus=9.8, blende=4)

def s4(sc, t, nr):   # Granny schwebt, Kamera von unten
    platz_szene(sc, 4)
    z = 1.5 + 0.25 * math.sin(t * 2.2)
    figur("granny", (0, 0.5, z), "smile", yaw=-10 + 6 * math.sin(t), leg_l=(-75, 0, 0), leg_r=(-75, 0, 0), arm_l=(-20, 10, 0),
          arm_r=(-50, 0, 0), head_tilt=5 * math.sin(t * 1.3))
    box((0.45, -0.6, z + 1.55), (0.6, 0.06, 0.45), "#F4EAD0", bevel=0.01, rot=(math.radians(-20), 0, 0))   # Zeitung
    text3d("1987", (-2.6, 3.0, 0.6), 0.6, "#C83832", extrude=0.03)
    kamera(sc, (0.6, -5.0 + 0.4 * ease(t / 3), 0.9), (0, 0.5, z + 1.2), lens=32, fokus=5.0, blende=2.4)

def s5(sc, t, nr):   # Bo redet mit Hunden
    platz_szene(sc, 8)
    figur("bo", (-0.6, 0.4, 0), mund(nr, t, "grin"), yaw=35, arm_r=(-50 - 15 * math.sin(t * 6), 0, 0), head_tilt=-8)
    hund((1.2, -0.3, 0), yaw=-110, kopf=10 * math.sin(t * 4), schwanz=t * 12)
    hund((1.6, 1.1, 0), yaw=-140, col="#6A5040", kopf=-12 + 8 * math.sin(t * 3 + 1), schwanz=t * 9)
    figur("mailman", (-6.0 + 2.0 * ease(t / 3), 4.2, 0), "worried", yaw=60)
    kamera(sc, (0.3, -5.2, 1.9), (0.4, 0.3, 1.2), lens=34, fokus=5.3, blende=2.2)

def s6(sc, t, nr):   # Bäcker starrt das Brot an, bis es glüht
    platz_szene(sc, 12)
    g = ease(t / 2.4)
    figur("baker", (0, 0.4, 0), "schock" if g > 0.4 else "o", yaw=0, arm_l=(-85, 0, 0), arm_r=(-85, 0, 0), head_tilt=0)
    brot((0, -0.55, 1.85), g); lampe((0, -1.1, 2.0), 40 + 260 * g, color=(1.0, 0.6, 0.25), size=0.4)
    kamera(sc, (0.2, -3.6 + 0.6 * g, 2.3), (0, 0, 2.05), lens=40, fokus=3.9 - 0.6 * g, blende=1.8)

def s7(sc, t, nr):   # Torte „13½“, Eli traurig
    platz_szene(sc, 6)
    figur("eli", (0, 0.6, 0), mund(nr, t, "worried"), yaw=-5, arm_l=(-70, 0, 0), arm_r=(-70, 0, 0), head_tilt=-6)
    cyl((0, -0.35, 1.6), 0.45, 0.35, "#F6E2EA", verts=32, bevel=0.05); cyl((0, -0.35, 1.8), 0.47, 0.06, "#FF7AA8", verts=32)
    text3d("13½", (0, -0.35, 2.08), 0.28, "#3A7BE0", rot=(90, 0, 0), extrude=0.03)
    kamera(sc, (0, -3.0 + 0.3 * ease(t / 2.5), 2.1), (0, 0, 2.0), lens=44, fokus=3.0, blende=1.8)

def s8(sc, t, nr):   # Bo: „Maybe your power is being late“
    platz_szene(sc, 9)
    figur("bo", (0.8, 0.4, 0), mund(nr, t, "grin"), yaw=-40, arm_l=(0, 10, 0), arm_r=(-40, 0, 0))
    figur("eli", (-0.8, 0.2, 0), "worried" if t < 1.0 else "o", yaw=40, arm_l=(0, 20, 0), arm_r=(0, -20, 0), head_tilt=6)
    kamera(sc, (0, -4.6 + 0.3 * ease(t / 2), 2.2), (0, 0.3, 2.0), lens=38, fokus=4.7, blende=2.0)

def s9(sc, t, nr):   # Training: Sprints, Kamera kreist
    platz_szene(sc)
    x = -3.0 + 6.0 * ((t * 0.55) % 1.0)
    figur("eli", (x, 0.6, 0.08 * abs(math.sin(t * 14))), mund(nr, t, "worried"), yaw=-90, arm_l=(walk(t, 3.2, 60), 0, 0),
          arm_r=(-walk(t, 3.2, 60), 0, 0), leg_l=(-walk(t, 3.2, 55), 0, 0), leg_r=(walk(t, 3.2, 55), 0, 0))
    a = -1.2 + 0.6 * t
    kamera(sc, (x + 6.5 * math.sin(a), 0.6 - 6.5 * math.cos(a), 2.2), (x, 0.6, 1.5), lens=34, fokus=6.5, blende=2.4)

def s10(sc, t, nr):  # Bürgermeister verkündet die Power Parade
    markt(sc); buehne(0, 3.0); wimpel()
    up = ease(t / 0.5)
    figur("mayor", (0, 2.6, 1.0), mund(nr, t), yaw=0, arm_l=(0, 130 * up, 0), arm_r=(0, -130 * up, 0))
    for i, w in enumerate(("granny", "kid1", "baker", "kid2")):
        figur(w, (-3.0 + i * 2.0, -2.2, 1.4 if w == "granny" else 0), "o" if t > 1.5 else "smile", yaw=180 + (i - 1.5) * 8)
    kamera(sc, (0.8, -8.5 + 1.0 * ease(t / 3.5), 2.6), (0, 2.6, 2.6), lens=36, fokus=7.5, blende=3)

def s11(sc, t, nr):  # Lily lacht, Blumen wachsen
    platz_szene(sc, 13)
    figur("lily", (0, 0.6, 0), "grin" if (t % 0.5) < 0.3 else "closed", yaw=-10, head_tilt=8 * math.sin(t * 8), arm_l=(0, 20, 0))
    wiese(28, t - 0.8, -1.6, 1.6, -0.8, 1.6, seed=3, dauer=1.0)
    figur("eli", (-1.9, -1.2, 0), "grin", yaw=200)
    kamera(sc, (0.4, -4.2, 1.8), (0, 0.4, 1.6), lens=40, fokus=4.4, blende=1.8)

def s12(sc, t, nr):  # Eli mit Laubbläser-Rucksack
    platz_szene(sc, 2)
    r = figur("eli", (0, 0.4, 0), mund(nr, t, "grin"), yaw=-30 + 20 * ease(t / 1.5), arm_r=(-80, 0, 0), arm_l=(0, 30, 0))
    rucksack(r)
    kamera(sc, (1.6, -3.8, 2.1), (0, 0.3, 1.8), lens=38, fokus=4.1, blende=2.0)

def s13(sc, t, nr):  # Bürgermeister fliegt in den Brunnen
    markt(sc); brunnen(2.5, 2.0)
    r = figur("eli", (-3.0, -0.5, 0), "schock" if t > 0.6 else "grin", yaw=-90, arm_r=(-80, 0, 0)); rucksack(r)
    k = ease((t - 0.3) / 1.3)
    mx, mz = -1.6 + 4.1 * k, 4.0 * math.sin(k * math.pi) * (1 - 0.15 * k) + 0.4 * k
    figur("mayor", (mx, -0.3 + 2.3 * k, max(0, mz)), "schock", yaw=90 + 540 * k, arm_l=(0, 150, 0), arm_r=(0, -150, 0), leg_l=(40, 0, 0), leg_r=(-40, 0, 0))
    if t > 1.6:
        for i in range(10):
            a = i * 0.63; rr = 0.6 + 1.2 * ease((t - 1.6) / 0.4)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(2.5 + rr * math.cos(a), 2.0 + rr * math.sin(a), 1.0 + 1.2 * math.sin(ease((t - 1.6) / 0.5) * math.pi)))
            _fin(bpy.context.object, "#9ED8F5", 0, rough=0.1)
    kamera(sc, (-0.5, -9.0, 3.0), (0.2, 1.0, 1.8), lens=30, fokus=9.0, blende=4)

def s14(sc, t, nr):  # nasser Bürgermeister im Brunnen
    markt(sc); brunnen(0, 1.0)
    figur("mayor", (0, 1.0, 0.0), mund(nr, t, "worried"), yaw=0, leg_l=(-80, 0, 0), leg_r=(-80, 0, 0), arm_r=(-60 + 10 * math.sin(t * 5), 0, 0),
          head_tilt=-6)
    for i in range(4):
        z = 2.7 - ((t * 1.5 + i * 0.25) % 1.0) * 1.2
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(-0.3 + i * 0.2, 0.6, z)); _fin(bpy.context.object, "#9ED8F5", 0, rough=0.1)
    kamera(sc, (0, -3.8 + 0.3 * ease(t / 2.4), 2.4), (0, 1.0, 1.7), lens=40, fokus=4.4, blende=2.0)

def menge(t, schock=False, y=-2.0):
    for i, w in enumerate(("granny", "kid1", "mailman", "lily", "baker", "kid2", "bo")):
        z = 1.3 + 0.15 * math.sin(t * 2 + i) if w == "granny" else 0
        figur(w, (-4.8 + i * 1.6, y - 0.6 * (i % 2), z), ("schock" if schock else "smile"), yaw=180 + (i - 3) * 6 + 4 * math.sin(t * 3 + i),
              head_tilt=-15 if schock else 0)

def s15(sc, t, nr):  # Freitag: Platz voll, Kamera zur Uhr hoch
    markt(sc); buehne(-6.0, 4.0); wimpel(y=4.5)
    menge(t)
    figur("eli", (-6.0, 3.6, 1.0), "worried", yaw=0)
    k = ease((t - 1.6) / 1.5)
    kamera(sc, (0.3, -11.0 + 3.0 * k, 2.6 + 3.0 * k), (0.3 - 0.3 * k, 6.0 + 5.0 * k, 2.6 + 6.6 * k), lens=30 + 14 * k, fokus=12 + 2 * k, blende=4)

def s16(sc, t, nr):  # Alles stoppt: Uhr groß, Licht geht aus
    markt(sc, dunkel=ease(t / 0.5))
    kamera(sc, (0.3, 4.0, 9.2), (0.3, 11.3, 9.2), lens=40 + 6 * t, fokus=7.3, blende=4)

def s17(sc, t, nr):  # Chaos: Postbote liegt, Granny im Busch, Ballon reißt ab
    markt(sc, dunkel=0.35)
    figur("mailman", (-4.0, -1.0, 0.3), "schock", yaw=-90, arm_l=(-170, 0, 0), arm_r=(-170, 0, 0)) .rotation_euler[1] = math.radians(90)
    busch(-1.0, 1.6, 1.0); g = figur("granny", (-1.0, 1.6, 2.4), "schock", yaw=0, leg_l=(-20, 0, 0), leg_r=(20, 0, 0))
    g.rotation_euler[0] = math.radians(180)
    bz = 5.0 + 1.6 * t
    ballon((3.0, 3.0, bz + 4.5)); seil((3.0, 3.0, bz + 2.0), (3.0, 3.0, bz - 1.2))
    figur("kid1", (3.0, 3.0, bz - 3.6), "schock", yaw=-10 + 10 * math.sin(t * 3), arm_l=(0, 175, 0), arm_r=(0, -175, 0), leg_l=(walk(t, 2, 25), 0, 0),
          leg_r=(-walk(t, 2, 25), 0, 0))
    kamera(sc, (0.0, -10.0, 2.4 + 1.2 * t), (1.0, 2.0, 2.5 + 1.4 * t), lens=26, fokus=10.5, blende=5)

def s18(sc, t, nr):  # Alle starren hoch, Kamerafahrt über Gesichter
    markt(sc, dunkel=0.35)
    for i, w in enumerate(("granny", "mailman", "lily", "baker", "mayor")):
        figur(w, (-4.0 + i * 2.0, 0, 0), "schock" if i % 2 == 0 else "worried", yaw=0, head_tilt=4 * math.sin(t * 4 + i))
    x = -4.0 + 8.0 * ease(t / 3.0)
    kamera(sc, (x, -3.6, 1.9), (x, 0, 2.5), lens=42, fokus=3.6, blende=1.8)

def s19(sc, t, nr):  # „Except me.“ Eli entschlossen, dann Sprint
    markt(sc, dunkel=0.35)
    run = ease((t - 0.8) / 0.3)
    figur("eli", (0, -0.0 + 4.0 * max(0, t - 0.9), 0.06 * run * abs(math.sin(t * 14))), mund(nr, t, "grin"), yaw=180 if run > 0.5 else 0,
          arm_l=(walk(t, 3.2, 60) * run, 0, 0), arm_r=(-walk(t, 3.2, 60) * run, 0, 0), leg_l=(-walk(t, 3.2, 55) * run, 0, 0), leg_r=(walk(t, 3.2, 55) * run, 0, 0))
    spot((0, -3, 4), (0, 0, 2.2), energy=500, angle=40)
    kamera(sc, (0.2, -2.8 - 1.0 * run, 1.5), (0, 0.5 * run, 2.2), lens=36, fokus=3.0 + 1.5 * run, blende=1.8)

def s20(sc, t, nr):  # Sprung vom Turm ans Seil
    markt(sc, dunkel=0.35)
    bz = 15.0 + 0.4 * t
    ballon((5.5, 13.0, bz + 4.5)); seil((5.5, 13.0, bz + 2.0), (5.5, 13.0, bz - 1.2))
    figur("kid1", (5.5, 13.0, bz - 3.6), "schock", yaw=-90, arm_l=(0, 175, 0), arm_r=(0, -175, 0))
    k = ease((t - 0.9) / 0.9)
    ex, ez = 0.3 + 4.6 * k, 12.2 + 3.5 * math.sin(k * math.pi * 0.8) + 0.4 * k
    figur("eli", (ex, 13.0, ez), "schock" if 0.05 < k < 0.95 else "grin", yaw=-90, arm_l=(0, 160 * k, 0), arm_r=(-150 * k, 0, 0),
          leg_l=(-50 * k, 0, 0), leg_r=(30 * k, 0, 0))
    kamera(sc, (2.6, 1.0, 13.5), (2.8, 13.0, 14.0), lens=26, fokus=12.0, blende=5)

def s21(sc, t, nr):  # Lily lacht, der ganze Platz wird zur Blumenwiese
    markt(sc)
    figur("lily", (0, 0, 0), "grin" if (t % 0.5) < 0.3 else "closed", yaw=0, head_tilt=8 * math.sin(t * 8), arm_l=(0, 40, 0), arm_r=(0, -40, 0))
    figur("eli", (-1.6, 0.3, 0), "grin", yaw=25); figur("kid1", (1.6, 0.3, 0), "grin", yaw=-25)
    wiese(110, t - 0.6, -9, 9, -4, 6, seed=11, dauer=2.4)
    k = ease(t / 3.5)
    kamera(sc, (0, -4.5 - 5.0 * k, 2.2 + 2.8 * k), (0, 0.5, 1.8), lens=36, fokus=4.6 + 5.4 * k, blende=2.8)

def s22(sc, t, nr):  # „Now… everybody has a superpower. Even me.“
    platz_szene(sc)
    figur("eli", (0, 0.5, 0), mund(nr, t, "grin"), yaw=0, arm_l=(0, 20, 0), arm_r=(0, -20, 0))
    figur("granny", (-2.8, 2.4, 1.4 + 0.2 * math.sin(t * 2.5)), "smile", yaw=20, leg_l=(-70, 0, 0), leg_r=(-70, 0, 0))
    figur("lily", (2.6, 2.0, 0), "grin", yaw=-30); wiese(14, 5.0, 1.6, 3.6, 1.0, 3.0, seed=4)
    kamera(sc, (0, -6.5 + 1.5 * ease(t / 2.4), 2.4), (0, 0.8, 2.0), lens=36, fokus=6.0 - 1.5 * ease(t / 2.4), blende=2.6)

def s23(sc, t, nr):  # „It's called cardio.“ Huss – dribbelt an der Kamera vorbei
    platz_szene(sc)
    bz, ar = dribbel(t, 2.6)
    x = -0.2 + 1.8 * ease((t - 0.6) / 1.0)
    figur("eli", (x, 0.4, 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15 - 50 * ease((t - 0.6) / 1.0), arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(walk(t, 2.6, 25), 0, 0), leg_r=(-walk(t, 2.6, 25), 0, 0))
    ball(x + 0.55, -0.35, bz)
    dx, dz = wackel(t, 0.04)
    kamera(sc, (0.4 + dx, -3.6, 2.0 + dz), (0.2 + 0.3 * x, 0.3, 1.7), lens=36, fokus=3.8, blende=2.0)

SZ = {i: globals()[f"s{i}"] for i in range(1, 24)}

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
