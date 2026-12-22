"""Folge 12 – „Everybody leaves glowing footprints… except me“. 30-fps-Animation in Blender (Look A, Stadt 2.0).
python3 anim3d.py <teil> <anzahl_teile>   |   python3 anim3d.py probe <szene> <t> [scale]"""
import sys, os, math, json, time, random
import numpy as np, soundfile as sf
H_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H_, "../../werkzeuge3d"))
from blockwelt import *
from blockwelt import _fin
import bmesh
from stadt2 import *
from wetter import wolkchen, RB
FPS = 30
Z = json.load(open(os.path.join(H_, "_stimme/zeiten.json")))
def dauer(nr): return Z[nr - 1][2] - Z[nr - 1][1]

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
def hops(t, f=1.8, h=0.05): return h * abs(math.sin(t * f * math.pi * 2))

# ---------------- Spuren (das Konzept-Bild)
FARBE = {"mailman": "#2F7BFF", "granny": "#A65CFF", "bo": "#2BE05A", "lily": "#FF3FB4", "baker": "#FF9A2A",
         "kid1": "#FFE02E", "kid2": "#2FE6E6", "doc": "#FF4A4A", "mayor": "#FFFFFF"}

def _laengen(pfad):
    L = [0.0]
    for (x0, y0), (x1, y1) in zip(pfad, pfad[1:]): L.append(L[-1] + math.hypot(x1 - x0, y1 - y0))
    return L

def laenge(pfad): return _laengen(pfad)[-1]

def punkt(pfad, s):
    """(x, y, yaw_grad) bei Bogenlänge s. yaw so, dass figur() in Laufrichtung schaut."""
    L = _laengen(pfad); s = max(0.0, min(L[-1], s))
    for i in range(len(pfad) - 1):
        if s <= L[i + 1] or i == len(pfad) - 2:
            (x0, y0), (x1, y1) = pfad[i], pfad[i + 1]; seg = max(1e-6, L[i + 1] - L[i]); f = (s - L[i]) / seg
            return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, math.degrees(math.atan2(x1 - x0, -(y1 - y0)))

def kurve(pkte, n=12):
    """Catmull-Rom-Glättung einer Punktliste."""
    P = [pkte[0]] + list(pkte) + [pkte[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            u = k / n
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u * u
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * u ** 3) for j in (0, 1)))
    out.append(pkte[-1]); return out

BZ = [0.03]
def spuren(pfad, col, emit=1.3, s0=0.0, s1=None, schritt=0.85, gross=1.5, z=None, weg=None, neu=0.0):
    """Leuchtende Fußabdrücke entlang pfad (ein Mesh). s0..s1 = sichtbarer Bereich (Bogenlänge).
    weg(s) -> True: Abdruck fehlt (gefressen). neu: die letzten 'neu' Meter leuchten heller (frisch)."""
    L = laenge(pfad); s1 = L if s1 is None else min(L, s1); z = BZ[0] if z is None else z
    if s1 - s0 < 0.05: return None
    bm = bmesh.new(); bm2 = bmesh.new() if neu else None
    i = int(math.ceil(s0 / schritt)); n = 0
    while i * schritt <= s1:
        s = i * schritt
        if weg is None or not weg(s):
            x, y, h = punkt(pfad, s); a = math.radians(h)
            fx, fy = math.sin(a), -math.cos(a)          # vorwärts
            sx, sy = -fy, fx                             # seitlich
            side = 0.17 * gross * (1 if i % 2 else -1)
            cx, cy = x + sx * side, y + sy * side
            ziel = bm2 if (neu and s > s1 - neu) else bm
            for (off, rx, ry) in ((0.07, 0.115, 0.19), (-0.16, 0.095, 0.1)):
                vs = []
                for k in range(12):
                    w = k / 12 * 2 * math.pi; lx, ly = rx * math.cos(w) * gross, ry * math.sin(w) * gross + off * gross
                    vs.append(ziel.verts.new((cx + sx * lx + fx * ly, cy + sy * lx + fy * ly, z)))
                ziel.faces.new(vs)
            n += 1
        i += 1
    obs = []
    for b, e in ((bm, emit), (bm2, emit * 1.6)):
        if b is None: continue
        me = bpy.data.meshes.new("spur"); b.to_mesh(me); b.free()
        o = bpy.data.objects.new("spur", me); bpy.context.collection.objects.link(o)
        o.data.materials.append(mat(col, 0.5, emit=e)); obs.append(o)
    return obs

def linie(pfad, col, emit=3.0, s1=None, breite=0.16, z=None):
    """Durchgehender Leuchtstreifen (Rollschuhe)."""
    z = BZ[0] if z is None else z
    L = laenge(pfad); s1 = L if s1 is None else min(L, s1)
    bm = bmesh.new(); prev = None; s = 0.0
    while s <= s1:
        x, y, h = punkt(pfad, s); a = math.radians(h); sx, sy = math.cos(a), math.sin(a)
        for side in (-0.2, 0.2):
            pass
        cur = [bm.verts.new((x + sx * (o * 0.3 + breite / 2), y + sy * (o * 0.3 + breite / 2), z)) for o in (-1, 1)] + \
              [bm.verts.new((x + sx * (o * 0.3 - breite / 2), y + sy * (o * 0.3 - breite / 2), z)) for o in (-1, 1)]
        if prev:
            for k in (0, 1): bm.faces.new((prev[k], prev[k + 2], cur[k + 2], cur[k]))
        prev = cur; s += 0.2
    me = bpy.data.meshes.new("linie"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("linie", me); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat(col, 0.5, emit=emit)); return o

def geher(who, pfad, s, t, gesicht="smile", f=1.8, a=32, yaw_off=0.0, rueck=False, spur=True, emit=1.3, s_start=0.0, **kw):
    """Figur läuft entlang pfad bis s; ihre Spur leuchtet dahinter (außer bei Eli)."""
    x, y, h = punkt(pfad, s)
    yaw = h + yaw_off + (180 if rueck else 0)
    figur(who, (x, y, hops(t, f)), gesicht, yaw=yaw, **{**lauf(t, f, a), **kw})
    if spur and who != "eli": spuren(pfad, FARBE[who], emit, s0=s_start, s1=s - 0.25, neu=0.9)
    return x, y

def zufallsweg(seed, x0, x1, y0, y1, n=7):
    random.seed(seed)
    return kurve([(random.uniform(x0, x1), random.uniform(y0, y1)) for _ in range(n)], 10)

# ---------------- Kulissen
def nachtstadt(sc, hell=1.0):
    stadt(nacht_an=True); nacht(sc); BZ[0] = 0.03
    nt = sc.world.node_tree; nt.nodes["Background"].inputs[1].default_value = 0.35 * hell
    bpy.ops.mesh.primitive_uv_sphere_add(radius=3.0, location=(-22, 70, 34), segments=32, ring_count=16)
    bpy.context.object.data.materials.append(mat("#FFF4D0", 0.5, emit=4.0))
    lampe((0, -6, 9), 600 * hell, color=(0.55, 0.65, 1.0), size=6)

def platz_szene(sc, seed=5):
    platz(seed); himmel2(sc); BZ[0] = 0.125

def markt(sc):
    stadt(); himmel2(sc)

def zimmer(sc, wand="#F2E6C8", boden_col="#B88A5A", tex="holz", nacht_an=False):
    himmel2(sc); BZ[0] = 0.03
    box((0, 2.0, -0.1), (14, 12, 0.2), boden_col, bevel=0, tex=tex)
    box((0, 5.3, 3.0), (14, 0.3, 6.2), wand, bevel=0.02)
    box((-4.6, 0, 3.0), (0.3, 12, 6.2), wand, bevel=0.02)
    if nacht_an:
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.data.type == "SUN": o.data.energy = 0.6; o.data.color = (0.6, 0.7, 1.0)
        sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.25

def brunnen(x, y):
    cyl((x, y, 0.45), 1.7, 0.9, "#BDB4A6", verts=48, tex="stein")
    cyl((x, y, 0.86), 1.5, 0.1, "#5AA8E0", verts=48, tex="glatt").data.materials[0] = mat("#5AA8E0", 0.05, tex="glatt")
    cyl((x, y, 1.6), 0.32, 2.2, "#BDB4A6", verts=24, tex="stein")
    cyl((x, y, 2.7), 0.9, 0.25, "#BDB4A6", verts=32, tex="stein")
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(x, y, 3.1)); _fin(bpy.context.object, "#BDB4A6", 0, tex="stein")

def baeckerei(x, y, licht=False):
    box((x, y, 3.0), (7, 5, 6.0), "#F4D7B0", bevel=0.08, tex="ziegel")
    box((x, y, 6.2), (7.6, 5.6, 0.4), "#C65A3A", bevel=0.08)
    for i in range(7):
        box((x - 3.0 + i, y - 2.9, 3.4), (1.0, 0.9, 0.12), "#E8463C" if i % 2 else "#FFFFFF", bevel=0.02, rot=(math.radians(-25), 0, 0))
    box((x, y - 2.55, 4.6), (3.6, 0.12, 0.9), "#5A3A22", bevel=0.04, tex="holz")
    text3d("BAKERY", (x, y - 2.63, 4.6), 0.55, "#FFE9A8", extrude=0.02)
    box((x, y - 2.52, 1.25), (1.4, 0.14, 2.5), "#6B4A36", bevel=0.05, tex="holz")
    for dx in (-2.3, 2.3):
        w = box((x + dx, y - 2.53, 1.9), (1.8, 0.1, 1.6), "#FFE7B0", bevel=0.03, rough=0.15)
        if licht: w.data.materials[0] = mat("#FFD98A", 0.3, emit=2.0)
    if licht: lampe((x, y - 3.5, 2.0), 250, size=1.0)

def kuehlschrank(x, y):
    box((x, y, 1.6), (1.4, 1.2, 3.2), "#E8ECF0", bevel=0.08, rough=0.25)
    box((x + 0.5, y - 0.62, 2.0), (0.08, 0.06, 0.8), "#9AA0AC", bevel=0.02)

def keksglas(x, y, z, offen=False):
    o = cyl((x, y, z + 0.35), 0.32, 0.7, "#CFEFFF", verts=24); o.data.materials[0] = mat("#D6F2FF", 0.05, tex="glatt")
    for i in range(4): cyl((x, y, z + 0.1 + i * 0.12), 0.26, 0.08, "#B87A3A", verts=20)
    cyl((x + (0.35 if offen else 0), y, z + 0.74 + (0.2 if offen else 0)), 0.34, 0.08, "#E8463C", verts=24)

def keks(loc): return cyl(loc, 0.18, 0.06, "#B87A3A", rot=(math.radians(90), 0, 0), verts=20)

def theke(x, y, w=3.0):
    box((x, y, 0.55), (w, 1.2, 1.1), "#9A6A44", bevel=0.03, tex="holz")
    box((x, y, 1.13), (w + 0.1, 1.3, 0.08), "#E8E0D0", bevel=0.02, tex="stein")

def katze(x, y, yaw=0, col="#8A8A92"):
    bpy.ops.object.empty_add(location=(x, y, 0)); r = bpy.context.object; r.rotation_euler = (0, 0, math.radians(yaw))
    ps = [box((0, 0, 0.35), (0.35, 0.6, 0.32), col, bevel=0.07), box((0, -0.32, 0.65), (0.34, 0.3, 0.3), col, bevel=0.07),
          cone((-0.1, -0.32, 0.86), 0.07, 0.16, col, verts=4), cone((0.1, -0.32, 0.86), 0.07, 0.16, col, verts=4),
          box((-0.07, -0.48, 0.68), (0.05, 0.02, 0.07), "#1A1414", bevel=0.01), box((0.07, -0.48, 0.68), (0.05, 0.02, 0.07), "#1A1414", bevel=0.01),
          hang((0, 0.3, 0.45), (0.07, 0.07, 0.5), col, (-150, 0, 0))]
    for lx in (-0.1, 0.1):
        for ly in (-0.2, 0.2): ps.append(box((lx, ly, 0.1), (0.08, 0.08, 0.2), col, bevel=0.02))
    for p in ps: p.parent = r
    return r

def bus(x, y):
    box((x, y, 1.7), (8.0, 2.5, 2.6), "#F2B620", bevel=0.15)
    box((x, y - 1.26, 0.85), (8.0, 0.05, 0.25), "#2A2420", bevel=0.01)
    for i in range(6): box((x - 3.0 + i * 1.15, y - 1.27, 2.3), (0.9, 0.05, 0.8), "#9FD3F5", bevel=0.03, rough=0.1)
    text3d("SCHOOL BUS", (x - 0.4, y - 1.3, 1.45), 0.42, "#2A2420", extrude=0.01)
    for wx in (-2.6, 2.6):
        for wy in (-1.2, 1.2): cyl((x + wx, y + wy, 0.45), 0.45, 0.35, "#24242C", rot=(math.radians(90), 0, 0), verts=20)

def eiswagen(x, y):
    box((x, y, 1.6), (5.0, 2.4, 2.4), "#FFFFFF", bevel=0.15)
    box((x, y, 2.9), (5.0, 2.4, 0.2), "#FF8AC8", bevel=0.05, tex="streifen")
    box((x + 0.4, y - 1.21, 1.9), (2.0, 0.05, 1.0), "#2A2420", bevel=0.03)
    text3d("ICE CREAM", (x - 0.6, y - 1.25, 1.0), 0.32, "#FF3FB4", extrude=0.01)
    cone((x - 1.5, y, 3.6), 0.35, 1.0, "#E8B060", rot=(math.radians(180), 0, 0), verts=16)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, location=(x - 1.5, y, 4.2)); _fin(bpy.context.object, "#FFB0D8", 0)
    for wx in (-1.6, 1.6):
        for wy in (-1.2, 1.2): cyl((x + wx, y + wy, 0.4), 0.4, 0.3, "#24242C", rot=(math.radians(90), 0, 0), verts=20)

def goldstiefel(loc, s=1.0, glanz=0.4):
    x, y, z = loc; g = mat("#FFC23A", 0.22, emit=glanz)
    for o in (box((x, y, z + 0.08 * s), (0.7 * s, 0.5 * s, 0.16 * s), "#5A3A22", bevel=0.03, tex="holz"),
              box((x - 0.05 * s, y, z + 0.6 * s), (0.32 * s, 0.32 * s, 0.75 * s), "#FFC23A", bevel=0.06),
              box((x + 0.1 * s, y, z + 0.3 * s), (0.6 * s, 0.34 * s, 0.24 * s), "#FFC23A", bevel=0.08),
              box((x - 0.05 * s, y, z + 1.0 * s), (0.38 * s, 0.38 * s, 0.08 * s), "#FFC23A", bevel=0.03)):
        if o.data.materials[0].name.startswith("#FFC23A"): o.data.materials[0] = g

def taschenlampe(hand, ziel, energy=1500, angle=24):
    d = Vector(ziel) - Vector(hand); d.normalize()
    o = cyl(tuple(Vector(hand) + d * 0.2), 0.08, 0.45, "#2A2A30", verts=12); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    cyl(tuple(Vector(hand) + d * 0.44), 0.1, 0.04, "#FFF6C8", verts=12).rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    spot(tuple(Vector(hand) + d * 0.5), ziel, energy=energy, angle=angle, color=(1.0, 0.96, 0.8))

def megafon(loc, yaw=0):
    o = cone(loc, 0.3, 0.7, "#E8463C", rot=(math.radians(90), 0, math.radians(yaw)), verts=16)

def plakat(x, y, z=2.6):
    for dx in (-1.1, 1.1): box((x + dx, y, z / 2), (0.14, 0.14, z), "#7E5634", bevel=0.03, tex="holz")
    box((x, y, z + 0.4), (2.6, 0.12, 2.2), "#1E2A58", bevel=0.05)
    text3d("THE GREAT", (x, y - 0.08, z + 1.1), 0.36, "#FFFFFF", extrude=0.01)
    text3d("HIDE", (x, y - 0.08, z + 0.55), 0.62, "#FFC23A", extrude=0.01)
    text3d("FRIDAY  ·  MIDNIGHT", (x, y - 0.08, z - 0.1), 0.2, "#FF3FB4", extrude=0.01)

def rollschuhe(x, y, yaw):
    for sx in (-0.25, 0.25):
        a = math.radians(yaw); px, py = x + math.cos(a) * sx, y + math.sin(a) * sx
        box((px, py, 0.12), (0.4, 0.62, 0.12), "#FF3FB4", bevel=0.03, rot=(0, 0, a))
        for k in (-0.2, 0.2): cyl((px - math.sin(a) * k, py + math.cos(a) * k, 0.06), 0.07, 0.36, "#FFFFFF", rot=(0, math.radians(90), a), verts=12)

def mehl(x, y, w=4.0, d=3.0):
    box((x, y, 0.02), (w, d, 0.03), "#FBFAF5", bevel=0.01, rough=1.0, tex="fein")

def sterne():
    random.seed(77)
    for i in range(40):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.12, subdivisions=1, location=(random.uniform(-60, 60), 80, random.uniform(14, 45)))
        bpy.context.object.data.materials.append(mat("#FFFFFF", 0.5, emit=6.0))

# Wege (feste Pfade auf dem Basketballplatz / der Straße)
W_MAIL = kurve([(-9, -1), (-6, 3.5), (-4.5, 0.5), (-1.5, 3.5), (0, 0.5), (2.5, 3.5), (4, 0.5), (6, 3.5), (9, 0.8)], 8)
W_LILY = kurve([(9.0, -4.0), (6.0, -2.0), (4.0, 1.5), (1.6, 0.6), (0.9, 0.4)], 10)

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Totale: alle mit leuchtender Spur, Eli in der Mitte ohne
    platz_szene(sc)
    figur("eli", (0, 0.4, 0), "worried", yaw=0, head_tilt=8 * math.sin(t * 2), arm_l=(0, 20, 0), arm_r=(0, -20, 0))
    stand = (("mailman", -3.4, 2.0, (-7, -6)), ("granny", -1.8, 3.4, (-3.5, -7)), ("baker", 2.0, 3.2, (3.5, -7)),
             ("bo", 3.5, 1.8, (7, -6)), ("kid2", -5.0, 4.0, (-9, -3)))
    for i, (w, x, y, (sx, sy)) in enumerate(stand):
        figur(w, (x, y, 0), "smile", yaw=(-1 if x > 0 else 1) * 15, head_tilt=4 * math.sin(t * 2 + i))
        spuren(kurve([(sx, sy), ((sx + x) / 2 + 1.5 * math.sin(i * 2), (sy + y) / 2 + 1.5 * math.cos(i)), (x, y - 0.3)], 10), FARBE[w])
    # Lily läuft gerade rein (Bewegung)
    p = kurve([(9, 6), (7, 4.5), (5.4, 4.4)], 10)
    geher("lily", p, min(laenge(p), 0.8 + 2.0 * t), t, "smile")
    k = ease(t / 2.4)
    kamera(sc, (0, -13 + 4.5 * k, 5.6 - 0.8 * k), (0, 1.5, 1.2), lens=32, fokus=12.6 - 4.5 * k, blende=4)

def s2(sc, t, nr):   # Huss – Eli dribbelt nah, unter ihm nichts, hinter ihm eine pinke Spur
    platz_szene(sc)
    bz, ar = dribbel(t, 2.6)
    figur("eli", (0, 0.4, 0.04 * abs(math.sin(t * 8))), mund(nr, t, "worried"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(0.55, -0.35, bz)
    spuren(kurve([(-5, 3.0), (-1.5, 2.2), (2, 3.4), (5, 2.0)], 10), FARBE["kid1"])
    dx, dz = wackel(t, 0.04)
    kamera(sc, (0.4 + dx, -3.6, 1.6 + dz), (0.2, 0.3, 1.5), lens=36, fokus=3.8, blende=2.0)

def dribbel(t, f=2.2):
    p = (t * f) % 1.0; z = 0.25 + 0.95 * abs(math.cos(p * math.pi)); return z, -40 - 30 * abs(math.cos(p * math.pi))

def s3(sc, t, nr):   # Kid2 läuft auf die Kamera zu, jeder Schritt leuchtet auf; Kid1 kreuzt in Gelb
    platz_szene(sc, 11)
    p = [(0.8, 7.0), (0.2, 0.0)]
    geher("kid2", p, min(laenge(p), 1.2 + 1.6 * t), t, "grin")
    q = [(-7, 2.5), (7, 3.5)]
    geher("kid1", q, 3.0 + 2.2 * t, t, "smile", f=2.2)
    kamera(sc, (4.6, -2.8, 4.6), (0.3, 3.0, 0.3), lens=26, fokus=8.0, blende=4)

def s4(sc, t, nr):   # Postbote: blaue Spur von Haus zu Haus, zweimal
    platz_szene(sc, 3)
    spuren([(x - 0.3, y + 0.25) for x, y in W_MAIL], FARBE["mailman"])          # erste Runde, schon da
    s = 1.0 + 3.2 * t
    x, y = geher("mailman", W_MAIL, s, t, "grin", f=2.4, a=45)
    box((x + 0.3, y, 1.3), (0.3, 0.7, 0.6), "#8A5A3A", bevel=0.05)
    kamera(sc, (x + 1.5, -8.5, 6.0), (x, 1.8, 0.8), lens=26, fokus=10, blende=4)

def s5(sc, t, nr):   # Granny: sieben lila Spuren zur Bäckerei
    platz_szene(sc, 4)
    baeckerei(2.5, 7.0)
    for i in range(6):
        spuren(kurve([(-8 + i * 0.25, -1 + i * 0.3), (-2, 1.5 + 0.3 * math.sin(i)), (2.5 + 0.1 * i, 4.3)], 10), FARBE["granny"], s0=0)
    p = kurve([(2.4, 4.2), (-2.5, 1.6), (-7.0, 0.0)], 10)
    sp = 0.4 + 1.4 * t
    x, y = geher("granny", p, sp, t, "smile" if t < dauer(nr) * 0.65 else mund(nr, t, "grin"), f=1.6, a=25)
    brot((x + 0.55, y - 0.1, 1.6))
    kamera(sc, (x - 4.6, y - 3.6, 2.8), (x + 0.4, y + 0.4, 1.4), lens=28, fokus=6.0, blende=3)

def brot(loc):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=loc, segments=24, ring_count=12)
    o = bpy.context.object; o.scale = (0.7, 0.7, 1.5); o.data.materials.append(mat("#D9A055", 0.6)); return o

def s6(sc, t, nr):   # Küche, Nacht: grüne Spur zum Keksglas, Bo mit Keks, zeigt auf die Katze
    zimmer(sc, "#DCEAD8", "#E8E0D0", "stein", nacht_an=True)
    kuehlschrank(-3.6, 4.4); theke(0.6, 4.4, 4.0); keksglas(0.4, 4.4, 1.17, offen=True)
    spuren(kurve([(-5.5, -3.0), (-2.5, -1.0), (-1.0, 1.6), (0.2, 3.2)], 10), FARBE["bo"], emit=3.5)
    zeigt = t > dauer(nr) * 0.62
    figur("bo", (0.2, 3.3, 0), mund(nr, t, "grin"), yaw=-15 if not zeigt else 20, arm_r=(-70, 0, 0), arm_l=(-80, -30, 0) if zeigt else (0, 0, 0))
    keks((0.95, 2.75, 2.0))
    katze(-1.6, 2.6, yaw=30)
    lampe((0.2, 2.2, 4.5), 300, color=(1.0, 0.85, 0.6), size=0.8)
    kamera(sc, (1.6, -3.6, 2.5), (-0.3, 3.0, 1.4), lens=28, fokus=6.5, blende=2.8)

def s7(sc, t, nr):   # Verstecken: gelbe Spur führt direkt zum Busch, Sucher zeigt hin
    platz_szene(sc, 9)
    busch(2.2, 2.6, 0.9); figur("kid1", (2.2, 3.4, -0.55), "worried", yaw=0)
    spuren(kurve([(-6, -0.5), (-2, 0.5), (1.0, 1.8), (2.2, 3.2)], 10), FARBE["kid1"], emit=1.6)
    auf = t > 1.0
    figur("kid2", (-2.2, -0.6, 0), "grin" if auf else "closed", yaw=40 if auf else 0,
          arm_r=(-95, 0, 0) if auf else (-150, 25, 0), arm_l=(0, 0, 0) if auf else (-150, -25, 0))
    spuren([(-6, -2.5), (-2.2, -0.9)], FARBE["kid2"])
    if auf: text3d("0:11", (-0.6, 3.8, 5.2), 2.0, "#FFFFFF", extrude=0.1)
    kamera(sc, (0.0, -9.0, 4.0), (0.2, 1.6, 1.6), lens=24, fokus=9.5, blende=4)

def s8(sc, t, nr):   # Eli läuft – hinter ihm NICHTS. Bodenkamera.
    platz_szene(sc)
    p = [(-4.0, 0.6), (4.0, 0.6)]
    geher("eli", p, 2.2 + 1.3 * t, t, mund(nr, t, "worried"), f=1.7, yaw_off=-25)
    spuren(kurve([(-6, 3.5), (0, 2.6), (6, 3.8)], 10), FARBE["granny"])
    spuren(kurve([(-6, -1.6), (0, -2.2), (6, -1.4)], 10), FARBE["bo"])
    x = punkt(p, 2.2 + 1.3 * t)[0]
    kamera(sc, (x + 1.0, -5.6, 1.6), (x - 1.2, 0.6, 1.2), lens=24, fokus=5.8, blende=2.8)

def s9(sc, t, nr):   # Arzt: Mehl auf dem Boden, Eli läuft drüber – nichts. Arztspuren rot im Mehl.
    zimmer(sc, "#CFE8D8", "#9A7050", "holz")
    mehl(0, 1.0, 5.0, 3.2)
    spuren([(-2.6, 2.4), (-1.0, 1.9)], FARBE["doc"], emit=1.5)
    figur("doc", (-1.0, 1.9, 0), mund(nr, t, "o"), yaw=-35, arm_r=(-60, 0, 0))
    p = [(-2.6, 0.5), (2.8, 0.5)]
    geher("eli", p, 0.6 + 1.5 * t, t, "worried" if t < 2 else "smile", f=1.6, yaw_off=-20)
    box((3.6, 4.9, 3.0), (1.6, 0.1, 2.2), "#FFFFFF", bevel=0.03); text3d("+", (3.6, 4.83, 3.0), 1.2, "#E8463C", extrude=0.02)
    kamera(sc, (1.2, -6.4, 4.2), (0.2, 1.2, 1.0), lens=26, fokus=7.5, blende=4)

def s10(sc, t, nr):  # Schulbus fährt ab, Eli rennt winkend hinterher
    platz_szene(sc, 6)
    bx = 2.0 + 4.0 * ease((t - 0.3) / 2.0) + 2.0 * max(0, t - 2.3)
    bus(bx, -5.0)
    spuren(kurve([(-4, 2.5), (-1, -1.0), (1.0, -3.2)], 10), FARBE["kid1"])
    spuren(kurve([(-3, 3.0), (0.4, -0.8), (1.6, -3.3)], 10), FARBE["kid2"])
    p = [(-6.0, -2.6), (2.0, -3.2)]
    geher("eli", p, 1.0 + 1.8 * t, t, "schock" if t > 1.0 else "worried", f=2.6, a=50, arm_r=(0, -160 + 20 * math.sin(t * 12), 0))
    ex = punkt(p, 1.0 + 1.8 * t)[0]
    kamera(sc, ((ex + bx) / 2 - 2.0, -15.0, 3.2), ((ex + bx) / 2, -3.8, 1.6), lens=24, fokus=11.0, blende=4)

def s11(sc, t, nr):  # Alle Spuren laufen zum Eiswagen; Lily folgt; Eli abseits ohne Spur
    platz_szene(sc, 13)
    eiswagen(3.5, 4.5)
    for i, w in enumerate(("mailman", "granny", "bo", "kid1", "kid2", "baker")):
        a = -2.4 + i * 0.6
        spuren(kurve([(-9 + i * 1.5, -3 - (i % 2)), (a * 2, 0.5 + 0.3 * i), (2.0 + 0.3 * i, 3.1)], 10), FARBE[w])
    p = kurve([(-7, -1.5), (-2.0, 1.0), (2.2, 3.0)], 10)
    geher("lily", p, 1.0 + 1.6 * t, t, "smile")
    figur("eli", (-3.6, -2.2, 0), "smile" if t < dauer(nr) * 0.6 else "worried", yaw=30, head_tilt=-8 if t > dauer(nr) * 0.6 else 0)
    kamera(sc, (-1.0, -11.0, 4.0), (0.0, 1.0, 1.2), lens=24, fokus=10.0, blende=4)

def s12(sc, t, nr):  # Bürgermeister mit Megafon auf der Straße, Plakat „THE GREAT HIDE“
    platz_szene(sc, 2)
    plakat(2.0, 2.5)
    up = ease(t / 0.5)
    figur("mayor", (-0.8, 0.8, 0), mund(nr, t), yaw=-10, arm_r=(-80 * up, 0, 0), arm_l=(0, 120 * up if t > 1.2 else 10, 0))
    megafon((-0.45, 0.1, 2.25), 0)
    spuren(kurve([(-6, -2.5), (-3, -0.5), (-0.8, 0.5)], 10), FARBE["mayor"], emit=0.6)
    leute = (("granny", -3.8, -2.8), ("kid1", -2.0, -3.4), ("baker", 1.8, -3.4), ("bo", 3.6, -2.8))
    for i, (w, x, y) in enumerate(leute):
        figur(w, (x, y, 0), "o" if t > 1.8 else "smile", yaw=180 + 15 * (1 if x < 0 else -1), head_tilt=3 * math.sin(t * 3 + i))
        spuren(kurve([(x * 1.8, -8), (x * 1.3, -5), (x, y - 0.3)], 8), FARBE[w])
    kamera(sc, (-0.6, -10.0 + 1.2 * ease(t / 4), 5.0), (0.2, 1.0, 1.8), lens=28, fokus=10.0, blende=4)

def s13(sc, t, nr):  # Goldener Stiefel nah, Bürgermeister hält ihn hoch
    platz_szene(sc, 2)
    plakat(2.6, 3.4)
    figur("mayor", (0, 0.8, 0), mund(nr, t, "smile"), yaw=0, arm_r=(0, -172, 0), arm_l=(-30, 0, 0))
    goldstiefel((0.85, 0.8, 2.6), 0.9, glanz=0.5 + 0.3 * math.sin(t * 6))
    for i in range(6):   # Glitzer
        a = t * 2 + i; bpy.ops.mesh.primitive_ico_sphere_add(radius=0.05, subdivisions=1, location=(0.85 + 0.7 * math.cos(a), 0.5, 3.3 + 0.5 * math.sin(a * 1.3)))
        bpy.context.object.data.materials.append(mat("#FFF6C8", 0.5, emit=8.0))
    kamera(sc, (0.6, -4.4, 2.6), (0.4, 0.8, 2.5), lens=32, fokus=5.2, blende=2.2)

def s14(sc, t, nr):  # Blick auf Elis Füße – rundherum Spuren, unter ihm nichts
    platz_szene(sc)
    figur("eli", (0, 0.4, 0), "grin" if t > dauer(nr) * 0.5 else "o", yaw=0, head_tilt=0)
    for i, w in enumerate(("granny", "bo", "kid1", "mailman", "kid2", "baker")):
        a = i / 6 * math.pi * 2 + 0.4
        spuren(kurve([(6 * math.cos(a), 6 * math.sin(a)), (2.3 * math.cos(a + 1.3), 2.3 * math.sin(a + 1.3) + 0.4), (6 * math.cos(a + 2.4), 6 * math.sin(a + 2.4))], 10), FARBE[w])
    k = ease(t / 2.4)
    kamera(sc, (0.3, -1.4 - 1.2 * k, 5.8 - 1.6 * k), (0, 0.4, 0.2 + 1.8 * k), lens=26, fokus=5.4, blende=2.8)

def s15(sc, t, nr):  # Lily kommt rüber: „Want to be on my team?“
    platz_szene(sc, 13)
    p = W_LILY
    s = min(laenge(p), laenge(p) - 1.6 + 1.6 * ease(t / 1.0))
    x, y = geher("lily", p, s, t if t < 1.0 else 0.0, mund(nr, t, "smile") if t > 0.9 else "smile", f=1.6, a=25, yaw_off=0 if t < 1.0 else 0)
    figur("eli", (-1.1, 0.3, 0), "o" if t < dauer(nr) * 0.6 else "grin", yaw=40)
    kamera(sc, (0.4, -5.2, 2.6), (0.0, 0.5, 2.0), lens=30, fokus=5.5, blende=2.2)

def s16(sc, t, nr):  # „Vom Mond aus sichtbar“: extreme Vogelperspektive, eine knallpinke Spur
    platz_szene(sc, 13)
    p = kurve([(-12, -6), (-6, 2), (0, -2), (5, 3), (10, -4)], 10)
    spuren(p, FARBE["lily"], emit=8.0, gross=4.0, schritt=2.2)
    for i, w in enumerate(("bo", "granny", "kid1")):
        spuren(zufallsweg(i + 4, -12, 12, -6, 4), FARBE[w], emit=1.4, s1=12)
    for (cx, cy, cz, s) in ((-16, -8, 22, 2.4), (15, 10, 26, 3.0)):
        wolke(cx + 3 * t, cy, cz, s)
    box((0, 0, -0.4), (600, 600, 0.2), "#6BB85A", bevel=0, rough=0.9, tex="gras")
    h = 30 + 20 * ease(t / 2.5)
    kamera(sc, (0.0, -3.0, h), (0, 0, 0), lens=26, fokus=h, blende=16)

def s17(sc, t, nr):  # Rückwärts laufen – Bo folgt der Spur rückwärts und findet sie
    platz_szene(sc, 7)
    busch(4.6, 2.8, 1.1)
    p = kurve([(-5.0, 0.0), (-1.0, 1.2), (3.6, 2.4)], 10)
    L = laenge(p)
    d = dauer(nr)
    s_l = min(L, 1.0 + (L - 1.0) * ease(t / (d * 0.45)))
    x, y = geher("lily", p, s_l, t if s_l < L else 0.0, "grin", rueck=True, f=1.4, a=20)
    figur("eli", (x - 0.2, y + 0.9, hops(t, 1.4) if s_l < L else 0), "grin", yaw=punkt(p, s_l)[2] + 180, **(lauf(t, 1.4, 20) if s_l < L else {}))
    s_b = max(0.3, (t - d * 0.4) / (d * 0.5)) * L
    if t > d * 0.4:
        geher("bo", p, min(L - 0.8, s_b), t, "grin" if s_b < L - 0.8 else "grin", rueck=True, f=1.4, a=20, spur=False)
    kamera(sc, (-1.0, -8.0, 3.0), (0.6, 1.4, 1.2), lens=28, fokus=8.0, blende=3)

def s18(sc, t, nr):  # Rollschuhe: eine lange pinke Linie bis zu ihnen
    platz_szene(sc, 10)
    p = kurve([(-12, -1.0), (-6, 1.2), (-1, -0.6), (4, 1.0)], 12)
    s = 6.0 + 3.0 * t
    x, y, h = punkt(p, s)
    figur("lily", (x, y, 0.22), "grin", yaw=h, arm_l=(0, 40 + 15 * math.sin(t * 6), 0), arm_r=(0, -40 - 15 * math.sin(t * 6), 0),
          leg_l=(15 * math.sin(t * 4), 0, 0), leg_r=(-15 * math.sin(t * 4), 0, 0))
    rollschuhe(x, y, h)
    linie(p, FARBE["lily"], emit=4.0, s1=s - 0.3)
    ex, ey, eh = punkt(p, s - 1.6)
    figur("eli", (ex, ey + 1.1, hops(t, 2.6)), "worried", yaw=eh, **lauf(t, 2.6, 45))
    kamera(sc, (x + 3.5, -7.0, 2.8), (x - 1.5, 0.3, 1.0), lens=26, fokus=7.5, blende=3)

def s19(sc, t, nr):  # Freitagnacht: Bürgermeister zählt, alle rennen los, Spuren wachsen
    nachtstadt(sc)
    figur("mayor", (0, 6.0, 0), "closed", yaw=180, arm_l=(-150, 20, 0), arm_r=(-150, -20, 0))
    for i, w in enumerate(("granny", "bo", "mailman", "kid1", "kid2", "baker", "lily")):
        a = -2.6 + i * 0.85
        p = [(0.4 * math.cos(a), 3.6 + 0.4 * math.sin(a)), (9 * math.cos(a + 0.3), 3.6 + 9 * math.sin(a + 0.3) * 0.7)]
        geher(w, p, 0.6 + 2.8 * max(0.0, t - 0.6 - 0.08 * i), t + i * 0.2, "grin", f=2.6, a=50, emit=4.0)
    figur("eli", (-1.2, 2.8, 0), "grin", yaw=200)
    kamera(sc, (0.0, -9.0, 9.5), (0.0, 3.2, 0.4), lens=26, fokus=14.0, blende=5)

def s20(sc, t, nr):  # Vom Hügel: die Stadt ist ein riesiges Gekritzel aus Licht
    stadt2(4); nacht(sc); sterne(); BZ[0] = 0.08
    box((0, 0, -0.3), (400, 400, 0.2), "#3E6A3A", bevel=0, rough=0.9, tex="gras")
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.3
    lampe((0, -6, 20), 1500, color=(0.5, 0.6, 1.0), size=20)
    farben = list(FARBE.values())[:8]
    for i in range(16):
        spuren(zufallsweg(100 + i, -24, 24, -10, 4, n=9), farben[i % 8], emit=5.0, gross=2.2, schritt=1.2)
    a = 0.15 * t
    kamera(sc, (-6 + 3 * t, -34, 22), (0 + 2 * t, -2, 0), lens=30, fokus=36, blende=16)

def gefunden(who, art, t):
    """Kleine Nachtszene: Taschenlampe trifft who."""
    if art == "baeckerei":
        nachtstadt(sc_glob[0], 0.6); baeckerei(0, 6.0, licht=True)
        spuren(kurve([(-6, -3), (-2, 0.5), (0, 3.2)], 10), FARBE[who], emit=4.0)
        figur(who, (0, 3.4, 0), "schock", yaw=-10, arm_l=(0, 60, 0), arm_r=(0, -60, 0)); brot((0.6, 3.0, 1.6))
        ziel = (0, 3.4, 2.0)
    elif art == "keksglas":
        zimmer(sc_glob[0], "#DCEAD8", "#E8E0D0", "stein", nacht_an=True)
        theke(0.6, 4.4, 4.0); keksglas(0.4, 4.4, 1.17, offen=True)
        spuren(kurve([(-5.5, -3.0), (-1.0, 1.6), (0.2, 3.2)], 10), FARBE[who], emit=3.5)
        figur(who, (0.2, 3.3, 0), "schock", yaw=-10, arm_r=(-70, 0, 0)); keks((0.95, 2.75, 2.0))
        ziel = (0.2, 3.3, 2.0)
    else:
        nachtstadt(sc_glob[0], 0.6); haus2(0, 7.5, 6.0, 6.5, pal=2, garage=False)
        spuren([(x - 0.3, y + 0.25) for x, y in kurve([(-6, -1), (-2, 3.5), (0, 0.5), (0.3, 4.2)], 8)], FARBE[who], emit=4.0)
        spuren(kurve([(-6, -1.4), (-2.3, 3.3), (0.2, 0.3), (0.6, 4.0)], 8), FARBE[who], emit=4.0)
        figur(who, (0.3, 4.2, 0), "schock", yaw=-10, arm_l=(0, 60, 0), arm_r=(0, -60, 0))
        ziel = (0.3, 4.2, 2.0)
    taschenlampe((ziel[0] + 1.2, ziel[1] - 3.2, 2.2), ziel, energy=2500, angle=18)
    return ziel

sc_glob = [None]
def s21(sc, t, nr):  # Drei Treffer: Granny, Bo, Postbote (zweimal)
    sc_glob[0] = sc; d = dauer(nr)
    if t < d * 0.36: who, art = "granny", "baeckerei"
    elif t < d * 0.68: who, art = "bo", "keksglas"
    else: who, art = "mailman", "haus"
    z = gefunden(who, art, t)
    dx, dz = wackel(t, 0.03)
    kamera(sc, (z[0] + 0.8 + dx, z[1] - 4.6, 2.4 + dz), (z[0], z[1], 2.0), lens=32, fokus=4.8, blende=2.4)

W_PINK = kurve([(-9.0, -7.0), (-6.0, -2.5), (-2.8, -3.5), (-2.4, 1.0), (-1.4, 4.0), (-0.2, 4.2)], 10)
def versteck(t, lily_g="worried", eli_g="worried", sitz=True):
    brunnen(0, 2.0)
    for w, x in (("lily", 0.8), ("eli", -0.8)):
        figur(w, (x, 4.5, -0.55 if sitz else 0), lily_g if w == "lily" else eli_g, yaw=0,
              leg_l=(-90, 0, 0) if sitz else (0, 0, 0), leg_r=(-90, 0, 0) if sitz else (0, 0, 0), head_tilt=4 * math.sin(t * 3 + x))

def s22(sc, t, nr):  # Nur noch Lily und Eli hinter dem Brunnen; die pinke Spur zeigt genau hin
    nachtstadt(sc)
    versteck(t)
    spuren(W_PINK, FARBE["lily"], emit=5.0, s1=laenge(W_PINK) - 0.6)
    k = ease(t / 3.0)
    kamera(sc, (-2.0 + 1.0 * k, -8.5 + 1.0 * k, 5.2 - 0.5 * k), (-0.4, 2.6, 1.0), lens=26, fokus=9.5, blende=5)

def s23(sc, t, nr):  # Taschenlampe biegt um die Ecke: „I see pink!“
    nachtstadt(sc, 0.7)
    k = ease(t / 1.2)
    mx, my = -7.5 + 2.5 * k, -5.5
    figur("mayor", (mx, my, hops(t, 1.4) * (1 - k)), mund(nr, t, "grin"), yaw=60, arm_l=(-85, 0, 0), **({} if k >= 1 else dict(leg_l=(-walk(t, 1.4, 25), 0, 0), leg_r=(walk(t, 1.4, 25), 0, 0))))
    hand = (mx + 0.2, my - 0.9, 1.8)
    taschenlampe(hand, (mx + 3.5, my + 0.2, 0.0), energy=3000, angle=24)
    spuren(W_PINK, FARBE["lily"], emit=5.0, s1=laenge(W_PINK) - 0.6)
    kamera(sc, (mx + 3.8, my - 4.2, 2.0), (mx + 0.8, my + 0.4, 1.2), lens=28, fokus=5.4, blende=2.4)

def s24(sc, t, nr):  # Eli springt auf die Spur – wo er tritt, geht das Pink aus
    nachtstadt(sc, 0.7)
    brunnen(0, 2.0)
    L = laenge(W_PINK); d = dauer(nr)
    s_e = L - 0.6 - 3.0 * ease((t - d * 0.35) / (d * 0.65))
    sprung = t < d * 0.35
    ex, ey, eh = punkt(W_PINK, max(0, s_e))
    figur("lily", (0.8, 4.5, -0.55), "o", yaw=-20, leg_l=(-90, 0, 0), leg_r=(-90, 0, 0))
    if sprung:
        z = 1.2 * math.sin(ease(t / (d * 0.35)) * math.pi)
        figur("eli", (ex, ey, z), "schock", yaw=eh + 180, arm_l=(0, 150, 0), arm_r=(0, -150, 0), leg_l=(-30, 0, 0), leg_r=(30, 0, 0))
        spuren(W_PINK, FARBE["lily"], emit=5.0, s1=L - 0.6)
    else:
        figur("eli", (ex, ey, hops(t, 1.6)), "o", yaw=eh + 180, **lauf(t, 1.6, 30))
        spuren(W_PINK, FARBE["lily"], emit=5.0, s1=s_e - 0.1)
    kamera(sc, (ex - 3.0, ey - 4.0, 2.6), (ex, ey, 0.8), lens=26, fokus=5.0, blende=2.4)

def s25(sc, t, nr):  # Nah am Boden: Schuh tritt auf pinken Abdruck – der schrumpft und erlischt
    nachtstadt(sc, 0.6)
    d = dauer(nr); k = ease((t - 0.2) / (d * 0.45))
    p = [(-3.0, 0.0), (6.0, 0.0)]
    figur("eli", (-0.6 + 0.6 * k, 0.2, 0), "grin" if t > d * 0.55 else "o", yaw=70, leg_r=(-35 * math.sin(k * math.pi), 0, 0))
    spuren(p, FARBE["lily"], emit=5.0, s0=4.2, s1=9.0)
    sh = max(0.0, 1.0 - max(0.0, k - 0.5) * 2.2)   # der Abdruck unter dem Schuh schrumpft
    if sh > 0.03: spuren([(0.0, 0.0), (1.0, 0.0)], FARBE["lily"], emit=5.0 + 6 * (1 - sh), gross=1.5 * sh, s0=0.8, s1=0.9)
    u = ease((t - d * 0.5) / (d * 0.4))
    kamera(sc, (3.2, -2.6, 0.9 + 1.0 * u), (0.4, 0.3, 0.4 + 1.6 * u), lens=30, fokus=4.2, blende=1.8)

def s26(sc, t, nr):  # Eli rennt die ganze Spur zurück: Schritt – weg. Schritt – weg.
    nachtstadt(sc, 0.8)
    brunnen(0, 2.0)
    L = laenge(W_PINK)
    s_e = L - 4.0 - 4.2 * t
    ex, ey, eh = punkt(W_PINK, max(0, s_e))
    figur("eli", (ex, ey, hops(t, 2.6, 0.07)), mund(nr, t, "grin"), yaw=eh + 180, **lauf(t, 2.6, 50))
    if s_e > 0.4: spuren(W_PINK, FARBE["lily"], emit=5.0, s1=s_e - 0.3)
    kamera(sc, (ex - 1.5, ey - 6.0, 3.6), (ex, ey, 1.0), lens=28, fokus=6.5, blende=2.8)

def s27(sc, t, nr):  # Bürgermeister am Brunnen: die Spur endet im Nichts
    nachtstadt(sc, 0.8)
    versteck(t, "worried", "grin")
    d = dauer(nr)
    figur("mayor", (-1.0, -0.6, 0), "worried", yaw=-20 + 40 * math.sin(t * 1.5), arm_r=(-85, 0, 0) if t < d * 0.5 else (-150, 0, 0),
          head_tilt=8 * math.sin(t * 2))
    taschenlampe((-0.25, -1.0, 1.85), (-1.5 + 3 * math.sin(t * 1.5), -4.0, 0.0), energy=1800, angle=20)
    kamera(sc, (9.0, 1.4, 3.4), (-0.3, 2.0, 1.2), lens=22, fokus=9.3, blende=4)

def s28(sc, t, nr):  # Die Turmuhr schlägt zwölf (Untersicht, Mond)
    nachtstadt(sc)
    for o in list(bpy.data.objects):   # Stundenzeiger auf 12 stellen
        if o.type == "MESH" and len(o.data.vertices) and (o.location + sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices) - Vector((0.6, 11.2, 9.2))).length < 0.06: bpy.data.objects.remove(o)
    box((0.3, 11.18, 9.45), (0.16, 0.05, 0.55), "#2A2420", bevel=0.01)
    k = (t % 0.9) / 0.9
    lampe((0.3, 10.4, 9.2), 250 * (1 - k), color=(1.0, 0.9, 0.6), size=1.5)
    for i in range(3):   # Klang-Ringe
        r = 1.4 + ((t * 1.2 + i * 0.33) % 1.0) * 3.0
        bpy.ops.mesh.primitive_torus_add(location=(0.3, 11.0, 9.2), major_radius=r, minor_radius=0.04, rotation=(math.radians(90), 0, 0))
        bpy.context.object.data.materials.append(mat("#FFE9A8", 0.5, emit=1.5 * (1 - ((t * 1.2 + i * 0.33) % 1.0))))
    kamera(sc, (0.6, 2.5 - 1.5 * ease(t / 2.5), 1.2), (0.3, 11.3, 9.0), lens=30, fokus=9.5, blende=4)

def s29(sc, t, nr):  # Sie kommen raus, alle staunen, Lily hält den goldenen Stiefel hoch
    nachtstadt(sc, 1.2)
    brunnen(0, 2.0)
    d = dauer(nr)
    k = ease(t / 0.8)
    for w, x in (("lily", 1.0), ("eli", -1.0)):
        g = ("schock" if t < d * 0.3 else lach(t)) if w != "lily" else (mund(nr, t, "grin") if t > d * 0.6 else "grin")
        figur(w, (x, 0.0 - 0.5 * k, 0), g, yaw=0, arm_r=(0, -160, 0) if (w == "lily" and t > d * 0.45) else (0, -20, 0),
              arm_l=(0, 150 * (t > d * 0.75), 0) if w == "eli" else (0, 20, 0))
    if t > d * 0.45: goldstiefel((2.05, -0.5 * k, 2.68), 0.8, glanz=0.9)
    for i, (w, x, y) in enumerate((("granny", -4.2, -3.6), ("bo", -2.6, -4.4), ("mailman", 2.6, -4.4), ("baker", 4.2, -3.6), ("kid2", -5.6, -2.0), ("mayor", 5.4, -2.0))):
        figur(w, (x, y, 0), "schock" if t < d * 0.6 else lach(t + i * 0.1), yaw=180 + (20 if x < 0 else -20))
        spuren(zufallsweg(i + 30, x - 6, x + 3, y - 6, y), FARBE[w], emit=4.0, s1=12)
    lampe((0, -2.5, 3.0), 600, color=(1.0, 0.9, 0.7), size=2)
    kamera(sc, (0.4, -9.5, 2.6), (0.0, -0.8, 2.5), lens=30, fokus=9.0, blende=3)

def s30(sc, t, nr):  # wie Szene 1 – Tag, alle Spuren, Eli ohne
    platz_szene(sc)
    figur("eli", (0, 0.4, 0), mund(nr, t, "grin"), yaw=0, arm_l=(0, 20, 0), arm_r=(0, -20, 0))
    stand = (("mailman", -3.4, 2.0, (-7, -6)), ("granny", -1.8, 3.4, (-3.5, -7)), ("baker", 2.0, 3.2, (3.5, -7)),
             ("bo", 3.5, 1.8, (7, -6)), ("lily", 5.2, 4.2, (9, -3)))
    for i, (w, x, y, (sx, sy)) in enumerate(stand):
        figur(w, (x, y, 0), "grin", yaw=(-1 if x > 0 else 1) * 15, head_tilt=4 * math.sin(t * 2 + i))
        spuren(kurve([(sx, sy), ((sx + x) / 2 + 1.5 * math.sin(i * 2), (sy + y) / 2 + 1.5 * math.cos(i)), (x, y - 0.3)], 10), FARBE[w])
    k = ease(t / 2.6)
    kamera(sc, (0, -12 + 5.0 * k, 5.4 - 0.8 * k), (0, 1.2, 1.3), lens=32, fokus=12.0 - 5.0 * k, blende=3)

def s31(sc, t, nr):  # Eli frisst Bos grüne Spur weg, Bo gibt ihm einen Keks
    platz_szene(sc)
    p = kurve([(6.0, 1.0), (2.0, 2.2), (-2.0, 0.6), (-6.0, 1.6)], 10)
    L = laenge(p); d = dauer(nr)
    s_e = 1.2 + 1.3 * min(t, d * 0.55)
    ex, ey, eh = punkt(p, s_e)
    geht = t < d * 0.55
    figur("eli", (ex, ey, hops(t, 1.8) if geht else 0), mund(nr, t, "grin"), yaw=(eh if geht else -10), **(lauf(t, 1.8, 30) if geht else dict(arm_r=(-70, 0, 0))))
    spuren(p, FARBE["bo"], s0=s_e + 0.35)
    figur("bo", (ex + 1.4, ey - 0.5, 0), lach(t) if not geht else "grin", yaw=-50, arm_r=(-70, 0, 0) if not geht else (0, 0, 0))
    if not geht: keks((ex + 0.7, ey - 0.95, 1.9))
    dx, dz = wackel(t, 0.02)
    kamera(sc, (ex + 0.2 + dx, ey - 6.5, 3.4 + dz), (ex + 0.1, ey, 1.2), lens=26, fokus=6.8, blende=2.8)

SZ = {i: globals()[f"s{i}"] for i in range(1, 32)}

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
