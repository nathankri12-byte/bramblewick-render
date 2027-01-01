"""Folge 22 – „Everybody's words pop after three seconds… except mine“. 30-fps-Animation in Blender (Look A, Wintermittag mit Schneefall, Marktplatz mit Stadtbaum, Rodelhügel).
python3 anim3d.py <teil> <anzahl_teile>   |   python3 anim3d.py probe <szene> <t> [scale]"""
import sys, os, math, json, time, random
import numpy as np, soundfile as sf
H_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H_, "../../werkzeuge3d"))
from blockwelt import *
from blockwelt import _fin
import blockwelt
from stadt2 import *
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
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def wackel(t, s=0.03, f=7.0): return (s * math.sin(t * f * 6.283), s * 0.7 * math.cos(t * f * 5.1))
def lerp(a, b, k): return a + (b - a) * k
def lerp3(a, b, k): return tuple(lerp(a[i], b[i], k) for i in range(3))

def welt(pos, yaw, lokal):
    """Lokaler Punkt einer Figur (vorne = -y) -> Weltkoordinaten."""
    a = math.radians(yaw); x, y, z = lokal
    return (pos[0] + x * math.cos(a) - y * math.sin(a), pos[1] + x * math.sin(a) + y * math.cos(a), pos[2] + z)

def vorne(yaw):
    a = math.radians(yaw); return (math.sin(a), -math.cos(a), 0.0)

def hand(pos, yaw, ang, seite=1):
    a = math.radians(ang); L = 0.66
    return welt(pos, yaw, (0.75 * seite, L * math.sin(a), 1.76 - L * math.cos(a)))

def nase(pos, yaw): return welt(pos, yaw, (0, -0.42, 2.28))
def _kugel(loc, r, col, sc=(1, 1, 1), rough=0.6, tex="fein", emit=0.0, seg=20):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=max(8, seg // 2))
    o = bpy.context.object; o.scale = sc
    if emit: o.data.materials.append(mat(col, 0.5, emit=emit))
    else: _fin(o, col, 0, rough=rough, tex=tex)
    for p in o.data.polygons: p.use_smooth = True
    return o

FUNKEN = {}
_T = 0.5257311121191336; _P = 0.8506508083520399
ICO_V = [(-_T, _P, 0), (_T, _P, 0), (-_T, -_P, 0), (_T, -_P, 0), (0, -_T, _P), (0, _T, _P), (0, -_T, -_P), (0, _T, -_P),
         (_P, 0, -_T), (_P, 0, _T), (-_P, 0, -_T), (-_P, 0, _T)]
ICO_F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
def funke(p, r, col, e=10.0):
    """Kleine Kugel (z. B. Schnee, Schweiß, Lichter) – gesammelt und am Ende als ein Mesh pro Farbe gebaut (schnell). e=0: matt."""
    FUNKEN.setdefault((col, round(e * 2) / 2), []).append((p, r))

def funken_bauen():
    for (col, e), L in FUNKEN.items():
        V, F = [], []
        for (p, r) in L:
            b = len(V)
            V += [(p[0] + x * r, p[1] + y * r, p[2] + z * r) for (x, y, z) in ICO_V]
            F += [(a + b, c + b, d + b) for (a, c, d) in ICO_F]
        me = bpy.data.meshes.new("funken"); me.from_pydata(V, [], F); me.update()
        for pg in me.polygons: pg.use_smooth = True
        o = bpy.data.objects.new("funken", me); bpy.context.scene.collection.objects.link(o)
        me.materials.append(mat(col, 0.5, emit=e) if e > 0 else mat(col, 0.9))
    FUNKEN.clear()

SCHNEE = "#D6DEEA"

# ---------------- Wintertag + Stadt
def tag(sc):
    himmel2(sc)
    for (cx, cy, cz, s) in ((-26, 80, 30, 3.0), (8, 90, 38, 3.6), (30, 80, 26, 2.6)):
        wolke(cx, cy, cz, s)

def schnee_dach(x, y, w, h):
    box((x, y, h + 0.5), (w + 0.75, 5.75, 0.24), SCHNEE, bevel=0.1, rough=0.95)

def tanne(x, y, s=1.0, lichter=True):
    cyl((x, y, 0.5 * s), 0.16 * s, 1.0 * s, "#6A4A30", verts=10)
    for i, (z, r) in enumerate(((1.4, 1.2), (2.3, 0.95), (3.1, 0.68))):
        cone((x, y, z * s), r * s, 1.3 * s, "#2E7A50", verts=12)
        cone((x, y, (z + 0.32) * s), r * 0.62 * s, 0.7 * s, SCHNEE, verts=12)
    if lichter:
        for k in range(10):
            a = k * 2.1; zz = (1.0 + k * 0.24) * s; rr = (1.15 - k * 0.07) * s
            funke((x + rr * math.cos(a), y + rr * math.sin(a), zz), 0.06 * s, ("#FFD36A", "#FF6A6A", "#6AB8FF")[k % 3], 4)
    funke((x, y, 3.85 * s), 0.16 * s, "#FFD23A", 3)   # Stern
    return (x, y, 3.85 * s)

def winterstrasse(length=100):
    box((0, -6.0, -0.12), (length, 7.0, 0.2), "#4A4E5A", bevel=0, rough=0.7, tex="asphalt")
    for x in range(-length // 2, length // 2, 4):
        box((x, -6.0, -0.01), (2.0, 0.18, 0.02), "#E6E2D0", bevel=0)
    for yy in (-9.9, -2.1):
        box((0, yy, 0.05), (length, 0.9, 0.35), SCHNEE, bevel=0.15, rough=0.95)
    box((0, 0.6, -0.05), (length, 6.0, 0.2), SCHNEE, bevel=0, rough=0.95)
    box((0, 14, -0.1), (length, 18, 0.2), SCHNEE, bevel=0, rough=0.95)
    box((0, -40, -0.22), (length + 140, 60, 0.2), SCHNEE, bevel=0, rough=0.95)

def winterstadt(sc, seed=3, x0=-30, x1=30, hinten=True):
    """Winterstraße am Tag: Häuser mit Schneedächern, Tannen, Laternen."""
    tag(sc)
    random.seed(seed)
    winterstrasse(x1 - x0 + 40)
    x = x0; i = 0
    while x < x1:
        w = random.choice((5.5, 6.0, 6.5)); h = random.choice((5.5, 6.5, 7.5))
        cx = x + w / 2
        haus2(cx, 7.5, w, h, pal=i, garage=False); schnee_dach(cx, 7.5, w, h)
        if i % 2 == 0: tanne(cx + w / 2 + 2.2, 4.8, 1.0 + random.random() * 0.3)
        x += w + (4.4 if i % 2 == 0 else 1.6); i += 1
    for lx in range(int(x0), int(x1), 12): laterne2(lx + 3, -1.6)
    if hinten: box((0, 90, 6), (220, 6, 12), "#D4DCEA", bevel=2.0, rough=0.9)

def baeckerei(x, y):
    box((x, y, 3.0), (7, 5, 6.0), "#F4D7B0", bevel=0.08, tex="ziegel")
    box((x, y, 6.2), (7.6, 5.6, 0.4), "#C65A3A", bevel=0.08)
    box((x, y, 6.55), (7.7, 5.7, 0.25), SCHNEE, bevel=0.08, rough=0.95)
    for i in range(7):
        box((x - 3.0 + i, y - 2.9, 3.4), (1.0, 0.9, 0.12), "#E8463C" if i % 2 else "#FFFFFF", bevel=0.02, rot=(math.radians(-25), 0, 0))
    box((x, y - 2.55, 4.6), (3.6, 0.12, 0.9), "#5A3A22", bevel=0.04, tex="holz")
    text3d("BAKERY", (x, y - 2.63, 4.6), 0.55, "#FFE9A8", extrude=0.02)
    box((x, y - 2.52, 1.25), (1.4, 0.14, 2.5), "#6B4A36", bevel=0.05, tex="holz")
    for dx in (-2.3, 2.3): box((x + dx, y - 2.53, 1.9), (1.8, 0.1, 1.6), "#8FCBF2", bevel=0.03, rough=0.08)

def glocke(p, schwing=0.0):
    box((p[0], p[1], p[2] + 0.75), (0.1, 0.1, 0.5), "#5A4632", bevel=0.02)
    a = math.radians(schwing)
    q = (p[0] + 0.45 * math.sin(a), p[1], p[2] + 0.5 - 0.45 * math.cos(a))
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.42, radius2=0.18, depth=0.7, location=(q[0], q[1], q[2] + 0.05), rotation=(0, -a, 0))
    _fin(bpy.context.object, "#E0A630", 0, rough=0.25)
    _kugel((q[0] - 0.33 * math.sin(a), q[1], q[2] - 0.35), 0.1, "#8A6420", seg=10)

def kam(sc, loc, ziel, lens=24, fokus=None, blende=3, fill=150):
    kamera(sc, loc, ziel, lens=lens, fokus=fokus, blende=blende)
    if fill: lampe((loc[0], loc[1], loc[2] + 1.0), fill, color=(1.0, 0.95, 0.9), size=3.0)

def flocken(t, n=30, seed=3, x0=-8, x1=8, y0=-6, y1=6, oben=7.0):
    r = random.Random(seed)
    for _ in range(n):
        x, y, ph, v = r.uniform(x0, x1), r.uniform(y0, y1), r.random(), r.uniform(0.5, 0.9)
        z = oben - ((t * v / oben + ph) % 1.0) * oben
        funke((x + 0.2 * math.sin(t * 2 + ph * 6), y, z), 0.035, "#FFFFFF", 0)

# ---------------- Requisiten
def schild(x, y, z, zeilen, w=2.4, hgt=1.4, pfosten=True):
    if pfosten:
        for dx in (-w * 0.4, w * 0.4): box((x + dx, y + 0.05, z / 2), (0.12, 0.12, z), "#7E5634", bevel=0.03, tex="holz")
    box((x, y, z + hgt / 2 - 0.2), (w, 0.12, hgt), "#966440", bevel=0.05, tex="holz")
    box((x, y - 0.07, z + hgt / 2 - 0.2), (w - 0.2, 0.02, hgt - 0.18), "#FAF4E2", bevel=0.01, rough=0.8)
    n = len(zeilen)
    for i, (txt, sz, col) in enumerate(zeilen):
        zz = z + hgt / 2 - 0.2 + (n - 1) * 0.5 * (sz * 1.5) - i * sz * 1.5
        text3d(txt, (x, y - 0.09, zz), sz, col)

def sterne_kreis(p, t, n=5, r=0.55, col="#FFE65A"):
    for k in range(n):
        a = t * 6 + k * 6.283 / n
        funke((p[0] + r * math.cos(a), p[1] + r * 0.4 * math.sin(a), p[2] + 0.1 * math.sin(a * 2)), 0.08, col, 3)

def schweiss(p, t, n=4, seed=2):
    rr = random.Random(seed)
    for k in range(n):
        ph = (t * 1.4 + k / n) % 1.0; sx = rr.choice((-1, 1)) * rr.uniform(0.3, 0.42)
        funke((p[0] + sx, p[1] - 0.25, p[2] + 0.35 - 0.6 * ph), 0.05, "#7FC8FF", 1.0)

def zimmer(sc, wand="#E8D6E0", decke=3.85):
    tag(sc)
    box((0, 2.0, -0.1), (14, 12, 0.2), "#9A6A44", bevel=0, tex="holz")
    box((0, 5.3, 2.6), (14, 0.3, 5.4), wand, bevel=0.02)
    box((-4.6, 0, 2.6), (0.3, 12, 5.4), wand, bevel=0.02)
    box((0, 1.0, decke + 0.1), (14, 10, 0.2), "#F2E6EC", bevel=0.02)
    box((2.6, 5.1, 2.2), (1.6, 0.1, 1.2), "#2E4A7A", bevel=0.03)
    box((2.6, 5.05, 2.2), (1.4, 0.05, 1.0), "#F4C2D7", bevel=0.01)
    lampe((0.6, -1.0, decke - 0.45), 220, color=(1.0, 0.86, 0.66), size=1.2)
    lampe((0.0, -4.0, 2.4), 300, color=(1.0, 0.95, 0.9), size=2.0)

def kuehlschrank(x, y):
    box((x, y, 1.0), (1.2, 1.0, 2.0), "#F4F6F8", bevel=0.08, rough=0.3)
    box((x - 0.4, y - 0.52, 1.2), (0.06, 0.06, 0.5), "#9AA0A8", bevel=0.02)
    box((x, y - 0.51, 1.45), (1.18, 0.02, 0.02), "#C8CCD2", bevel=0)

def herz(p, s=0.25, col="#FF5A8A"):
    for sx in (-1, 1): _kugel((p[0] + sx * 0.55 * s, p[1], p[2] + 0.3 * s), 0.6 * s, col, seg=12)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.85 * s, depth=1.1 * s, location=(p[0], p[1], p[2] - 0.35 * s), rotation=(math.radians(180), 0, math.radians(45)))
    o = bpy.context.object; o.scale = (1, 0.6, 1); _fin(o, col, 0)

def flug(t, t0, dur, a, b, hoch):
    """Parabel von a nach b, Scheitel hoch über der Linie. Gibt (Punkt, fertig?)"""
    u = clamp((t - t0) / dur)
    p = lerp3(a, b, u)
    return (p[0], p[1], p[2] + hoch * 4 * u * (1 - u)), u >= 1.0

def wz(nr, k):
    """Geschätzter Zeitpunkt (s) des k-ten Worts (ab 0) in Zeile nr – proportional zu den Buchstaben."""
    w = Z[nr - 1][3].split(); d = dauer(nr) - 0.15
    vor = sum(len(x) + 1 for x in w[:k]); ges = sum(len(x) + 1 for x in w)
    return 0.05 + d * vor / ges



def fig(who, pos, face="smile", yaw=0.0, kipp=0.0, **kw):
    """figur() mit Kippen nach vorn (kipp=90: liegt auf dem Gesicht)."""
    r = figur(who, pos, face, yaw=yaw, **kw)
    if kipp: r.rotation_euler = (math.radians(kipp), 0, math.radians(yaw))
    return r

def spur(a, p, n=7, col="#FFFFFF"):
    """Speed-Linie hinter einem fliegenden Ding (Punkte von a Richtung p)."""
    for j in range(1, n + 1):
        q = lerp3(p, a, j * 0.06)
        funke(q, 0.07 * (1 - j / (n + 2)), col, 0)

def tasse(p, s=1.0):
    cyl((p[0], p[1], p[2] + 0.2 * s), 0.18 * s, 0.4 * s, "#E8463C", verts=20)
    cyl((p[0], p[1], p[2] + 0.41 * s), 0.16 * s, 0.03 * s, "#6A3A20", verts=20)
    for j in range(3): funke((p[0] - 0.06 + 0.06 * j, p[1], p[2] + 0.45 * s + 0.04 * j), 0.06 * s, "#FFFFFF", 0)
    bpy.ops.mesh.primitive_torus_add(location=(p[0] + 0.2 * s, p[1], p[2] + 0.22 * s), major_radius=0.09 * s, minor_radius=0.025 * s,
                                     rotation=(math.radians(90), 0, 0))
    _fin(bpy.context.object, "#E8463C", 0)

def schneemann(p, s=1.0):
    _kugel((p[0], p[1], p[2] + 0.6 * s), 0.6 * s, "#F4F7FB", rough=0.9)
    _kugel((p[0], p[1], p[2] + 1.45 * s), 0.42 * s, "#F4F7FB", rough=0.9)
    _kugel((p[0], p[1], p[2] + 2.05 * s), 0.3 * s, "#F4F7FB", rough=0.9)
    cone((p[0], p[1] - 0.38 * s, p[2] + 2.05 * s), 0.06 * s, 0.3 * s, "#F07A1A", rot=(math.radians(90), 0, 0))
    for dx in (-0.1, 0.1): funke((p[0] + dx * s, p[1] - 0.27 * s, p[2] + 2.14 * s), 0.04 * s, "#1E1E22", 0)
    cyl((p[0], p[1], p[2] + 2.42 * s), 0.22 * s, 0.3 * s, "#2A2A30", verts=16)
    cyl((p[0], p[1], p[2] + 2.28 * s), 0.32 * s, 0.04 * s, "#2A2A30", verts=16)



from mathutils import Vector
def stab(a, b, r, col, verts=10):
    va, vb = Vector(a), Vector(b); d = vb - va
    if d.length < 1e-3: return
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(va + vb) / 2, vertices=verts)
    o = bpy.context.object; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); _fin(o, col, 0, rough=0.9)
    return o

def schneehaufen(p, r=1.0, h=0.6):
    _kugel((p[0], p[1], p[2] if len(p) > 2 else 0.0), r, SCHNEE, sc=(1.4, 1.0, h), rough=0.95)

def bank(x, y, yaw=0):
    a = math.radians(yaw)
    box((x, y, 0.55), (2.4, 0.6, 0.1), "#966440", bevel=0.03, tex="holz", rot=(0, 0, a))
    box((x - 0.3 * math.sin(a), y + 0.3 * math.cos(a), 1.0), (2.4, 0.1, 0.6), "#966440", bevel=0.03, tex="holz", rot=(0, 0, a))
    for dx in (-1.0, 1.0): box((x + dx * math.cos(a), y + dx * math.sin(a), 0.27), (0.1, 0.5, 0.55), "#3A3A44", bevel=0.02, rot=(0, 0, a))
    box((x, y, 0.64), (2.3, 0.55, 0.06), SCHNEE, bevel=0.02, rough=0.95, rot=(0, 0, a))

def spritzer(p, n=9, r=0.35, seed=1):
    """Schnee im Gesicht."""
    rr = random.Random(seed)
    for _ in range(n):
        funke((p[0] + rr.uniform(-r, r), p[1] - 0.05, p[2] + rr.uniform(-r, r) * 0.8), rr.uniform(0.07, 0.13), "#FFFFFF", 0)

def wolke_schnee(p, u, n=16, r=1.0, seed=2):
    """Schneewolke beim Aufprall, u = 0..1."""
    if not 0 <= u < 1: return
    rr = random.Random(seed)
    for _ in range(n):
        a = rr.uniform(0, 6.283); v = rr.uniform(0.5, 1.0)
        funke((p[0] + math.cos(a) * r * v * (0.3 + u), p[1] + math.sin(a) * r * 0.5 * v * (0.3 + u), p[2] + r * 0.6 * v * u * (1.4 - u)),
              r * 0.12 * (1 - u * 0.6), "#FFFFFF", 0)

def drehlinien(p, t, r=0.4):
    for k in range(8):
        a = t * 14 + k * 0.785
        funke((p[0] + r * math.cos(a), p[1] - 0.1, p[2] + 0.12 * r * math.sin(a)), 0.03, "#FFFFFF", 2)

def bounce_ph(nr, k0, k1):
    """Dribbel-Frequenz/Phase so, dass der Ball bei Wort k0 und k1 den Boden trifft."""
    a, b = wz(nr, k0), wz(nr, k1); f = 1.0 / max(0.15, b - a)
    return f, (0.5 - a * f) % 1.0

def boden_beruehrt(t, f, ph, tol=0.12):
    return abs(((t * f + ph) % 1.0) - 0.5) < tol


# ---------------- Folge 22: Wörter in der Luft, Wintermittag mit Schneefall
ELI_O = "#F07A1A"      # Elis Wörter (Hoodie-Farbe)
WORT_W = "#FFFFFF"     # Wörter aller anderen
WORT_T = "#2A2A36"
POP = 1.4              # Sekunden bis zum Platzen (im Bild gerafft)

def mittag(sc):
    """Bewölkter Wintermittag: heller, weicher Himmel, weiches Licht (Schneefall kommt pro Szene dazu)."""
    himmel(sc, oben="#8EA9D2", unten="#EEF2F8", stark=1.05)
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(-15), math.radians(-35)))
    s = bpy.context.object.data; s.energy = 3.8; s.angle = math.radians(12); s.color = (1.0, 0.97, 0.92)
    for (cx, cy, cz, s_) in ((-26, 80, 30, 3.0), (8, 90, 38, 3.6), (30, 80, 26, 2.6)):
        wolke(cx, cy, cz, s_)

tag = mittag   # winterstadt() und zimmer() rufen tag() auf

def schnee(t, c=(0, 0), n=45, b=9.0, oben=9.0, seed=4):
    flocken(t, n=n, seed=seed, x0=c[0] - b, x1=c[0] + b, y0=c[1] - b * 0.6, y1=c[1] + b * 0.6, oben=oben)

def mundpos(pos, yaw, z=2.2): return welt(pos, yaw, (0, -0.55, z))

def wort(txt, p, s=0.4, eli=False, yaw=0.0, k=1.0, kipp=0.0):
    """Ein gesprochenes Wort als Block mit Buchstaben vorne. Elis Wörter orange mit weißer Schrift."""
    if k <= 0.02: return
    s *= k
    w = max(1, len(txt)) * s * 0.66 + s * 0.55; h = s * 1.15; d = s * 0.4
    box(p, (w, d, h), ELI_O if eli else WORT_W, bevel=min(0.1, s * 0.18), rot=(math.radians(kipp), 0, math.radians(yaw)), rough=0.5)
    f = welt(p, yaw, (0, -d / 2 - 0.004, -s * 0.02))
    text3d(txt, f, s * 0.92, "#FFFFFF" if eli else WORT_T, rot=(90 + kipp, 0, yaw), extrude=0.01)

def plopp(p, u, s=0.4, seed=1):
    """Platzen: kleiner Sternenkranz, u = 0..1."""
    if not 0 <= u < 1: return
    rr = random.Random(seed)
    for k in range(12):
        a = k * 6.283 / 12 + rr.uniform(-0.2, 0.2); r = s * (0.6 + 2.2 * u)
        funke((p[0] + r * math.cos(a), p[1] - 0.1, p[2] + r * math.sin(a)), s * 0.12 * (1 - u), ("#FFFFFF", "#FFE65A")[k % 2], 3)

def wl(txt, p0, t, t0, s=0.4, eli=False, pop=POP, drift=(0.0, 0.0, 0.7), steig=0.12, yaw=0.0, seed=1):
    """Wort-Leben: erscheint bei t0 am Mund p0, schwebt hoch, platzt nach 'pop' Sekunden (pop=None: nie). Gibt Position zurück."""
    a = t - t0
    if a < 0: return None
    e = ease(a / 0.45)
    p = (p0[0] + drift[0] * e + 0.04 * math.sin(a * 3 + seed), p0[1] + drift[1] * e, p0[2] + drift[2] * e + steig * a)
    if pop is not None and a > pop:
        plopp(p, (a - pop) / 0.35, s, seed); return None
    wort(txt, p, s, eli, yaw, k=ease(a / 0.18) * (1 + (0.12 * math.sin((a - pop + 0.3) * 30) if pop is not None and a > pop - 0.3 else 0)))
    return p

def schwebt(txt, p, t, s=0.5, seed=0, yaw=0.0, eli=True, k=1.0):
    """Altes Wort von Eli, das einfach in der Luft hängt (leicht wippend)."""
    wort(txt, (p[0] + 0.05 * math.sin(t * 1.3 + seed), p[1], p[2] + 0.12 * math.sin(t * 1.7 + seed * 2)), s, eli, yaw, k)

ALT = ("OOPS", "MY BAD", "HUSS", "SORRY", "UH-OH", "COOL", "PIZZA?", "YES", "WHAT?", "HUSS", "HI", "NOPE")

def alte_woerter(t, n=10, x0=-8, x1=8, y0=2, y1=14, z0=3.5, z1=9, seed=7, s=(0.35, 0.7)):
    rr = random.Random(seed)
    for i in range(n):
        schwebt(ALT[(i + seed) % len(ALT)], (rr.uniform(x0, x1), rr.uniform(y0, y1), rr.uniform(z0, z1)), t, rr.uniform(*s), seed=i,
                yaw=rr.uniform(-20, 20))

def kamin(x, y, h, w=6.0):
    """Schornstein auf dem Flachdach von haus2."""
    cx, cy = x + w * 0.28, y + 0.6
    box((cx, cy, h + 1.2), (0.9, 0.9, 1.9), "#A8553A", bevel=0.04, tex="ziegel")
    box((cx, cy, h + 2.2), (1.1, 1.1, 0.2), "#7A3A28", bevel=0.03)
    box((cx, cy, h + 2.36), (1.1, 1.1, 0.14), SCHNEE, bevel=0.05, rough=0.95)
    return (cx, cy, h + 2.3)

def rauch_stau(p, t, n=5):
    """Rauch quillt seitlich heraus, weil der Kamin verstopft ist."""
    for k in range(n):
        u = (t * 0.8 + k / n) % 1.0; sx = (-1, 1)[k % 2]
        funke((p[0] + sx * (0.5 + 0.8 * u), p[1] - 0.2, p[2] - 0.2 + 0.6 * u), 0.12 + 0.25 * u, "#B8BCC6", 0)

def tuer(x, y, z=1.1, klopf=0.0, col="#6B4A36"):
    box((x + 0.03 * math.sin(klopf * 40) * (klopf > 0), y, z), (1.2, 0.14, 2.2), col, bevel=0.05, tex="holz")
    funke((x + 0.4, y - 0.1, z), 0.06, "#E0A630", 0)

def taube(p, yaw=0.0, flap=0.0):
    a = math.radians(yaw)
    _kugel(p, 0.26, "#8A8E9C", sc=(0.75, 1.15, 0.75), seg=12)
    hk = welt(p, yaw, (0, -0.26, 0.2)); _kugel(hk, 0.13, "#6A7080", seg=10)
    cone(welt(p, yaw, (0, -0.42, 0.18)), 0.04, 0.12, "#F0A030", rot=(math.radians(90), 0, a))
    for sx in (-1, 1):
        box(welt(p, yaw, (sx * 0.24, 0.05, 0.08 + 0.12 * flap)), (0.34, 0.36, 0.05), "#7A7E8C", bevel=0.02,
            rot=(0, math.radians(sx * (10 + 60 * flap)), a))
    for sx in (-0.05, 0.05): funke(welt(p, yaw, (sx * 2, -0.36, 0.25)), 0.025, "#1E1E22", 0)

def schlitten(p, yaw=0.0, nick=0.0):
    a, b = math.radians(yaw), math.radians(nick)
    box((p[0], p[1], p[2] + 0.32), (0.9, 2.0, 0.12), "#D8403A", bevel=0.04, rot=(b, 0, a), tex="holz")
    for sx in (-0.4, 0.4):
        q = welt((p[0], p[1], p[2]), yaw, (sx, 0, 0.1))
        box(q, (0.08, 2.1, 0.08), "#3A3A44", bevel=0.02, rot=(b, 0, a))

def brille(pos, yaw):
    for sx in (-0.13, 0.13):
        q = welt(pos, yaw, (sx, -0.4, 2.36))
        bpy.ops.mesh.primitive_torus_add(location=q, major_radius=0.1, minor_radius=0.018, rotation=(math.radians(90), 0, math.radians(yaw)))
        _fin(bpy.context.object, "#2A2420", 0)
    box(welt(pos, yaw, (0, -0.4, 2.36)), (0.08, 0.02, 0.02), "#2A2420", bevel=0)

def funkeln(p, t, n=6, r=0.6, col="#FFE65A"):
    for k in range(n):
        a = t * 2.5 + k * 6.283 / n; rr = r * (0.7 + 0.3 * math.sin(t * 7 + k))
        funke((p[0] + rr * math.cos(a), p[1] - 0.2, p[2] + rr * math.sin(a)), 0.05 + 0.03 * math.sin(t * 9 + k), col, 4)

def zahl(txt, p, s=0.5, col="#FFD23A"):
    text3d(txt, p, s, col, extrude=0.04)

# ---- Marktplatz mit Stadtbaum
BAUM = (0.0, 12.0)
def platz(sc, baum=True):
    mittag(sc)
    box((0, 0, -0.1), (160, 160, 0.2), SCHNEE, bevel=0, rough=0.95)
    box((0, 4.0, -0.005), (16, 22, 0.02), "#BFB5A8", bevel=0, tex="stein")
    if baum: tanne(BAUM[0], BAUM[1], 3.2, lichter=True)
    for i, x in enumerate((-9.5, -16.0, 9.5, 16.0)):
        hh = 6.5 + (i % 2) * 1.0; haus2(x, 17.0, 6.0, hh, pal=i + 1, garage=False); schnee_dach(x, 17.0, 6.0, hh)
    box((0, 21.5, 4.5), (12, 6, 9), "#E8DCC8", bevel=0.08, tex="ziegel")
    box((0, 21.5, 9.2), (12.6, 6.6, 0.4), "#8A5A4A", bevel=0.06); box((0, 21.5, 9.5), (12.7, 6.7, 0.25), SCHNEE, bevel=0.1, rough=0.95)
    text3d("TOWN HALL", (0, 18.42, 7.6), 0.6, "#6A3A28", extrude=0.02)
    for x in (-5.2, 5.2): laterne2(x, 5.0)
    box((0, 70, 5), (240, 8, 12), "#D4DCEA", bevel=2.0, rough=0.9)

def plakat(x, y, z, w=2.8, h=3.2):
    box((x, y, z), (w, 0.08, h), "#FAF4E2", bevel=0.03, rough=0.8)
    text3d("THE BIG", (x, y - 0.06, z + 1.15), 0.3, "#3E6FC2")
    text3d("WISH", (x, y - 0.06, z + 0.68), 0.55, "#C83832")
    text3d("SHOUT", (x, y - 0.06, z + 0.15), 0.55, "#C83832")
    text3d("SATURDAY NOON", (x, y - 0.06, z - 0.45), 0.24, "#342830")
    text3d("AT THE TOWN TREE", (x, y - 0.06, z - 0.8), 0.2, "#2E7A50")
    tanne(x, y - 0.1, 0.16, lichter=False)

def menge(t, wer, yaw=0.0, face="o", hops=True, arme=True):
    for i, (w, x, y) in enumerate(wer):
        z = 0.12 * abs(math.sin(t * 6 + i)) if hops else 0.0
        kw = dict(arm_l=(-160, 20, 0), arm_r=(-160, -20, 0)) if arme else {}
        fig(w, (x, y, z), face, yaw=yaw, **kw)

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Straße: Granny und Postbote reden, Wörter platzen. Elis Wörter bleiben.
    winterstadt(sc, seed=3)
    pg, pm, pe = (-2.6, 1.6, 0), (-0.6, 2.0, 0), (1.9, 0.6, 0)
    fig("granny", pg, mund(nr, t, "smile") if t < wz(nr, 13) else "smile", yaw=30)
    fig("mailman", pm, "smile", yaw=-30)
    wl("GOOD", mundpos(pg, 30), t, 0.15, 0.32, seed=1); wl("MORNING!", mundpos(pg, 30), t, 0.6, 0.32, drift=(-0.2, 0, 0.9), seed=2)
    wl("HELLO!", mundpos(pm, -30), t, wz(nr, 6), 0.34, seed=3)
    wl("NICE HAT", mundpos(pg, 30), t, wz(nr, 10), 0.3, drift=(0.1, 0, 0.8), pop=wz(nr, 16) - wz(nr, 10), seed=4)
    fig("eli", pe, "grin" if t > wz(nr, 18) else "smile", yaw=-15)
    schwebt("HI", (2.6, 1.4, 3.6), t, 0.38, seed=1); schwebt("OOPS", (3.4, 2.6, 4.6), t, 0.4, seed=2)
    wl("MINE.", mundpos(pe, -15), t, wz(nr, 17) + 0.1, 0.42, eli=True, pop=None, drift=(-0.3, 0, 0.6))
    schnee(t, (0, 2))
    k = ease(t / dauer(nr))
    kam(sc, (0.2, -7.6 + 1.0 * k, 2.6), (0.0, 2.0, 2.9), lens=22, fokus=8.0, blende=4)

def s2(sc, t, nr):   # Huss. Huss. Huss. – Eli dribbelt, drei orange HUSS bleiben in der Luft
    winterstadt(sc, seed=5)
    box((0.6, 1.2, 0.06), (14, 9, 0.08), "#C8623A", bevel=0, rough=0.6, tex="asphalt")
    p = (t * 3.3) % 1.0; bz = 0.25 + 0.95 * abs(math.cos(p * math.pi)); ar = -40 - 30 * abs(math.cos(p * math.pi))
    pe = (-0.2, 0.4, 0.1)
    figur("eli", (pe[0], pe[1], 0.1 + 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(pe[0] + 0.55, pe[1] - 0.35, bz + 0.1)
    for i in range(3):
        wl("HUSS.", mundpos(pe, -15), t, wz(nr, i), 0.4, eli=True, pop=None, drift=(-0.3 + 0.9 * i, 0.2, 0.9 + 0.55 * i), seed=i)
    schnee(t, (0, 1), n=30, b=6)
    dx, dz = wackel(t, 0.04)
    kam(sc, (0.6 + dx, -5.6, 2.5 + dz), (0.5, 0.6, 2.9), lens=24, fokus=5.6, blende=2.6, fill=200)

def s3(sc, t, nr):   # Jedes Wort ist ein Block. „hi“ schwebt hoch. Eins, zwei, drei. Pop.
    winterstadt(sc, seed=7)
    pb = (-0.6, 1.0, 0)
    fig("bo", pb, mund(nr, t, "smile") if t < wz(nr, 17) else "smile", yaw=-10)
    t0 = wz(nr, 12)
    wl("HI", mundpos(pb, -10), t, t0, 0.5, drift=(0.7, 0, 0.6), pop=wz(nr, 20) - t0)
    for i, w in enumerate(("1", "2", "3")):
        if wz(nr, 17 + i) < t < wz(nr, 20): zahl(w, (1.6 + 0.6 * i, 0.9, 3.9 + 0.08 * math.sin(t * 8)), 0.42)
    if t > wz(nr, 20): fig("eli", (1.9, 1.6, 0), "grin", yaw=-30)
    schnee(t, (0, 1), n=30, b=5)
    kam(sc, (0.4, -4.4, 2.5), (0.3, 1.0, 2.8), lens=28, fokus=5.3, blende=2.4, fill=200)

GRANNY_W = ("TEA", "SOCKS", "KNEES", "WEATHER", "CATS", "SOUP", "BINGO", "SNOW", "YARN", "COOKIES", "PIE", "MY BACK", "NEWS", "OH MY")
def s4(sc, t, nr):   # Granny redet so schnell, ihre Küche füllt sich mit Wörtern. Für drei Sekunden.
    zimmer(sc, wand="#F2E2C8")
    kuehlschrank(-3.2, 4.2)
    box((1.6, 4.5, 0.5), (3.0, 1.0, 1.0), "#C8A070", bevel=0.04, tex="holz")
    pg = (0.2, 1.4, 0)
    ende = wz(nr, 11)
    fig("granny", pg, mund(nr, t, "grin") if t < ende else "smile", yaw=-5, arm_r=(-40 + 30 * math.sin(t * 9), 0, 0))
    rr = random.Random(5)
    n = len(GRANNY_W)
    for i in range(n):
        t0 = 0.1 + i * (ende - 0.3) / n
        d = (rr.uniform(-2.6, 2.6), rr.uniform(-0.4, 1.5), rr.uniform(0.0, 1.5))
        wl(GRANNY_W[i], mundpos(pg, -5), t, t0, rr.uniform(0.22, 0.32), drift=d, pop=wz(nr, 13) + 0.04 * i - t0, steig=0.05, seed=i)
    kam(sc, (0.2, -4.6, 2.2), (0.2, 1.6, 2.5), lens=22, fokus=6.0, blende=3, fill=200)

def s5(sc, t, nr):   # Der Postbote ruft „MAIL!“ an deiner Tür. Das Wort klopft für ihn.
    mittag(sc); winterstrasse(80)
    haus2(0.0, 7.5, 6.0, 6.5, pal=3, garage=False); schnee_dach(0.0, 7.5, 6.0, 6.5)
    tanne(4.6, 4.8, 1.1)
    pm = (-3.2, 2.4, 0)
    fig("mailman", pm, mund(nr, t, "grin") if t < wz(nr, 6) else "grin", yaw=-70, arm_r=(-80, 0, 0))
    box(welt(pm, -70, (0.8, -0.2, 1.0)), (0.5, 0.2, 0.35), "#FAF4E2", bevel=0.02)
    t0, t1 = wz(nr, 3), wz(nr, 7)
    dx = (0.35 * abs(math.sin((t - wz(nr, 9)) * 9)) if t > wz(nr, 9) else 0)
    tp = 0.0
    if t > t0:
        u = ease((t - t0) / max(0.3, t1 - t0))
        p = lerp3(mundpos(pm, -70), (0.3 - dx, 4.35, 1.7), u)
        wort("MAIL!", p, 0.55)
        tp = 1.0 if t > wz(nr, 9) else 0.0
    # Haus mit Tür direkt hinter dem Wort: haus2 steht bei y=7.5, Tür bei y≈5
    tuer(0.3, 4.88, klopf=tp * t)
    if t > wz(nr, 9):
        for j in range(3): funke((1.4 + 0.2 * j, 4.6, 2.3 + 0.2 * math.sin(t * 12 + j)), 0.05, "#FFE65A", 3)
    schnee(t, (0, 2), n=30, b=6)
    kam(sc, (-2.0, -4.2, 2.0), (-1.4, 3.6, 2.2), lens=20, fokus=6.5, blende=3)

def s6(sc, t, nr):   # Der Bürgermeister kommt immer zu spät. Die Wörter platzen, bevor er da ist.
    platz(sc)
    pb, pg = (1.2, 4.0, 0), (2.8, 4.6, 0)
    fig("bo", pb, "smile", yaw=-30); fig("granny", pg, "smile", yaw=-40)
    wl("WELCOME,", mundpos(pb, -30), t, 0.2, 0.36, pop=wz(nr, 12) - 0.2, drift=(0, 0, 0.9), seed=1)
    wl("MR. MAYOR!", mundpos(pg, -40), t, 0.5, 0.36, pop=wz(nr, 13) - 0.5, drift=(0, 0, 1.6), seed=2)
    xm = lerp(-6.0, -1.2, ease(t / (dauer(nr) + 0.3)))
    w = walk(t, 3.0, 35)
    fig("mayor", (xm, 3.0, 0.08 * abs(math.sin(t * 12))), "worried" if t < wz(nr, 14) else "o", yaw=-90, **w)
    schweiss(nase((xm, 3.0, 0), -90), t, 3)
    if t > wz(nr, 3): zahl("LATE!", (xm, 3.0, 3.5), 0.38, "#E8463C")
    schnee(t, (0, 4), n=40)
    kam(sc, (-0.6, -4.6, 2.4), (0.0, 3.6, 2.6), lens=20, fokus=7.0, blende=4)

def walk(t, f=2.2, a=22):
    s_ = math.sin(t * f * 6.283)
    return dict(arm_l=(a * s_, 0, 0), arm_r=(-a * s_, 0, 0), leg_l=(-a * s_, 0, 0), leg_r=(a * s_, 0, 0))

def s7(sc, t, nr):   # Bo hat einmal so laut gerufen, dass drei Tauben auf seinem Wort saßen. Dann platzte es.
    winterstadt(sc, seed=11)
    pb = (-1.6, 1.0, 0)
    fig("bo", pb, "o" if wz(nr, 2) < t < wz(nr, 5) else ("schock" if t > wz(nr, 13) else "smile"), yaw=-20,
        arm_l=(-150, 20, 0) if t < wz(nr, 5) else (0, 0, 0), arm_r=(-150, -20, 0) if t < wz(nr, 5) else (0, 0, 0))
    t0 = wz(nr, 2); tp = wz(nr, 13)
    p = wl("HEY!", mundpos(pb, -20), t, t0, 1.0, pop=tp - t0, drift=(1.8, 0.4, 1.1), steig=0.0)
    top = p[2] + 0.58 if p else None
    for i in range(3):
        ta = wz(nr, 5) + i * 0.25
        ziel = ((p[0] if p else 1.0) - 0.8 + 0.8 * i, (p[1] if p else 1.4), top if top else 3.4)
        if t < ta: continue
        if p:
            q, fertig = flug(t, ta, 0.5, (ziel[0] + 4 - i, ziel[1] + 3, ziel[2] + 3), (ziel[0], ziel[1], ziel[2] + 0.2), 0.5)
            taube(q, yaw=-30 + 20 * i, flap=0.0 if fertig else abs(math.sin(t * 20)))
        else:   # nach dem Platzen: Tauben flattern hoch
            u = t - tp
            taube((ziel[0] + 0.5 * u * (i - 1), ziel[1], 3.5 + 2.0 * u), yaw=-30 + 20 * i, flap=abs(math.sin(t * 22)))
    schnee(t, (0, 2), n=30, b=7)
    kam(sc, (0.0, -6.2, 2.4), (0.0, 1.5, 3.0), lens=22, fokus=7.0, blende=4)

def s8(sc, t, nr):   # Je lauter, desto größer das Wort. Rufen – größer als ein Haus.
    winterstadt(sc, seed=13)
    pb = (-0.8, -0.6, 0)
    laut = t > wz(nr, 9)
    fig("bo", pb, "o" if laut else mund(nr, t, "smile"), yaw=-10,
        arm_l=(-160, 25, 0) if laut else (0, 0, 0), arm_r=(-160, -25, 0) if laut else (0, 0, 0))
    wl("hi", mundpos(pb, -10), t, wz(nr, 1), 0.15, drift=(-0.5, 0, 0.3), pop=1.6, seed=1)
    wl("HI!", mundpos(pb, -10), t, wz(nr, 5), 0.5, drift=(-1.6, 0.5, 0.9), pop=wz(nr, 10) - wz(nr, 5), seed=2)
    t0 = wz(nr, 9)
    if t > t0:
        k = ease((t - t0) / 0.6)
        wort("HEY!", (1.0, 3.0, lerp(2.5, 6.6, k)), 3.0 * k + 0.2)
    kam(sc, (0.4, -9.0, 2.2), (0.6, 4.0, 5.0), lens=18, fokus=9.0, blende=5)

def s9(sc, t, nr):   # Dann bin da ich, Eli. Meine Wörter platzen nicht. Niemals.
    winterstadt(sc, seed=15)
    pe, pb = (-0.2, 0.8, 0), (1.8, 1.6, 0)
    fig("eli", pe, mund(nr, t, "smile") if t < wz(nr, 4) else "worried", yaw=10)
    fig("bo", pb, "smile", yaw=-35)
    wl("ELI.", mundpos(pe, 10), t, wz(nr, 3), 0.42, eli=True, pop=None, drift=(-0.9, 0, 1.5))
    wl("BYE!", mundpos(pb, -35), t, wz(nr, 4) - 0.7, 0.34, pop=wz(nr, 7) - wz(nr, 4) + 0.7, drift=(0.3, 0, 0.8), seed=3)
    wl("EVER.", mundpos(pe, 10), t, wz(nr, 8), 0.42, eli=True, pop=None, drift=(0.1, 0, 1.0))
    schwebt("UM", (1.2, 2.6, 4.6), t, 0.32, seed=4)
    schnee(t, (0, 1), n=30, b=5)
    kam(sc, (0.4, -4.2, 2.4), (0.2, 1.0, 2.9), lens=26, fokus=5.0, blende=2.6, fill=200)

def s10(sc, t, nr):  # Alles, was ich je gesagt habe, schwebt noch über der Stadt. „Oops.“ „My bad.“ „Huss.“
    winterstadt(sc, seed=17, x0=-40, x1=40)
    alte_woerter(t, n=22, x0=-22, x1=22, y0=0, y1=22, z0=5, z1=13, seed=3, s=(0.6, 1.2))
    for i, (w, k) in enumerate((("OOPS.", 10), ("MY BAD.", 11), ("HUSS.", 13))):
        if t > wz(nr, k): schwebt(w, (-3.2 + 3.2 * i, -1.0 + 0.5 * i, 6.2 + 0.5 * (i % 2)), t, 0.6 * ease((t - wz(nr, k)) / 0.2) + 0.05, seed=i)
    pe = (0.0, -3.0, 0)
    fig("eli", pe, "worried", yaw=0)
    schnee(t, (0, 0), n=50, b=12, oben=14)
    k = ease(t / dauer(nr))
    kam(sc, (0.0, lerp(-16.0, -13.0, k), lerp(5.0, 7.0, k)), (0.0, 4.0, lerp(5.0, 6.5, k)), lens=18, fokus=14.0, blende=8)

def s11(sc, t, nr):  # Mein erstes Wort klebt noch an der Krankenhausdecke: „ball.“
    zimmer(sc, wand="#DDEEF2")
    text3d("HOSPITAL", (0.0, 5.12, 3.0), 0.45, "#3E8AA8", extrude=0.02)
    box((2.6, 3.4, 0.5), (2.0, 3.2, 0.6), "#FFFFFF", bevel=0.08)   # Bett
    box((2.6, 4.7, 0.9), (2.0, 0.5, 0.5), "#BFE0F0", bevel=0.1)
    wort("BALL", (0.2, 2.0, 3.55 + 0.02 * math.sin(t * 2)), 0.36, eli=True)
    if t > wz(nr, 9): funkeln((0.2, 1.8, 3.4), t, 6, 0.9)
    fig("doc", (-1.2, 1.2, 0), "smile", yaw=20, arm_r=(-150, 0, 0), head_tilt=0)
    k = ease(t / dauer(nr))
    kam(sc, (-0.6, -3.4, 1.6), (0.2, 2.0, lerp(2.9, 3.3, k)), lens=22, fokus=4.2, blende=3, fill=200)

def s12(sc, t, nr):  # „Eli! Deine Wörter sind schon wieder in meinem Kamin!“ ruft Granny. Jeden Morgen.
    mittag(sc); winterstrasse(80)
    hx, hy, hh = 0.0, 7.5, 6.5
    haus2(hx, hy, 6.0, hh, pal=1, garage=False); schnee_dach(hx, hy, 6.0, hh)
    k = kamin(hx, hy, hh)
    wort("OOPS", (k[0], k[1] - 0.1, k[2] + 0.3), 0.7, eli=True, kipp=-15)
    rauch_stau(k, t)
    pg, pe = (-1.6, 3.6, 0), (1.4, 1.2, 0)
    fig("granny", pg, mund(nr, t, "worried"), yaw=40, arm_r=(-160 + 15 * math.sin(t * 14), -15, 0))
    wl("ELI!", mundpos(pg, 40), t, 0.1, 0.5, pop=1.5, drift=(0.3, 0, 0.9))
    fig("eli", pe, "worried", yaw=-30, arm_r=(-100, 0, 0))
    schnee(t, (0, 4), n=35, b=7)
    kam(sc, (1.4, -7.0, 2.4), (0.4, 4.0, 5.4), lens=20, fokus=9.0, blende=5)

def s13(sc, t, nr):  # Der Bürgermeister hängt ein Plakat auf. Das große Wunsch-Rufen. Samstag, 12 Uhr, am Stadtbaum.
    platz(sc)
    pm = (-1.6, 2.6, 0)
    u = ease(t / max(0.3, wz(nr, 6)))
    fig("mayor", pm, mund(nr, t, "grin"), yaw=20, arm_r=(-110 + 10 * (1 - u), 0, 0))
    plakat(0.6, 3.0, lerp(0.8, 2.3, u))
    for x in (-0.8, 2.0): box((x, 3.05, 1.0), (0.12, 0.12, 2.0), "#7E5634", bevel=0.03, tex="holz")
    schnee(t, (0, 3), n=35, b=6)
    kam(sc, (0.2, -3.8, 2.2), (0.2, 3.0, 2.4), lens=24, fokus=6.6, blende=3, fill=200)

def s14(sc, t, nr):  # „Ruft euren Wunsch! Der beste wird wahr!“ – Seine Wörter platzten.
    platz(sc)
    pm = (0.0, 2.6, 0)
    fig("mayor", pm, mund(nr, t, "grin") if t < wz(nr, 8) else "smile", yaw=0, arm_l=(-150, 20, 0), arm_r=(-150, -20, 0))
    tp = wz(nr, 13)
    for i, (w, k, d) in enumerate((("SHOUT", 0, (-1.6, 0, 1.0)), ("YOUR WISH!", 1, (1.4, 0, 1.2)), ("THE BEST ONE", 3, (-1.2, 0, 2.1)),
                                  ("COMES TRUE!", 6, (1.3, 0, 2.3)))):
        wl(w, mundpos(pm, 0), t, wz(nr, k), 0.4, pop=tp - wz(nr, k) + i * 0.08, drift=d, steig=0.05, seed=i)
    menge(t, (("granny", -3.0, 0.2), ("bo", -1.8, -0.4), ("kid1", 2.0, -0.4), ("baker", 3.2, 0.2)), yaw=180, face="smile", hops=False, arme=False)
    schnee(t, (0, 2), n=35, b=6)
    kam(sc, (0.0, -5.6, 2.6), (0.0, 2.6, 3.6), lens=20, fokus=8.2, blende=4)

def s15(sc, t, nr):  # Problem ist: Mein Wunsch handelte von Lily. Und meine Wörter platzen nie.
    winterstadt(sc, seed=21)
    pe = (-0.8, 0.4, 0)
    zu = t > wz(nr, 7)
    fig("eli", pe, "worried", yaw=-15, arm_l=(-140, 30, 0) if zu else (0, 0, 0), arm_r=(-140, -30, 0) if zu else (0, 0, 0))
    fig("lily", (2.4, 5.0, 0), "smile", yaw=-20)
    if t > wz(nr, 6): herz((-0.4, 0.2, 3.2 + 0.06 * math.sin(t * 6)), 0.16)
    schwebt("OOPS", (-2.2, 1.0, 3.9), t, 0.34, seed=1); schwebt("UH-OH", (0.9, 1.6, 4.3), t, 0.3, seed=2)
    schnee(t, (0, 2), n=35, b=6)
    kam(sc, (-0.6, -4.4, 2.3), (0.4, 2.0, 2.7), lens=24, fokus=4.9, blende=2.4, fill=200)

def s16(sc, t, nr):  # „Flüster ihn einfach“, sagt Bo. „Winzige Wörter kann man kaum lesen.“
    winterstadt(sc, seed=23)
    pb, pe = (-1.1, 0.8, 0), (1.0, 0.8, 0)
    fig("bo", pb, mund(nr, t, "smile"), yaw=30, arm_r=(-90, -20, 0))
    fig("eli", pe, "smile" if t > wz(nr, 6) else "worried", yaw=-30)
    wl("psst", mundpos(pb, 30), t, wz(nr, 1), 0.12, drift=(0.3, 0, 0.35), pop=1.4, seed=1)
    wl("TINY WORDS", mundpos(pb, 30), t, wz(nr, 5), 0.18, drift=(0.2, 0, 0.6), pop=None, seed=2)
    schnee(t, (0, 1), n=30, b=5)
    kam(sc, (0.0, -3.8, 2.3), (0.0, 1.0, 2.5), lens=28, fokus=4.8, blende=2.2, fill=200)

CROWD = (("granny", -3.4, 4.0), ("bo", -1.9, 3.4), ("mailman", -0.4, 4.2), ("baker", 1.2, 3.6), ("kid1", 2.6, 4.2), ("kid2", 3.9, 3.5),
         ("doc", -4.6, 5.0), ("lily", 4.9, 4.8))
def s17(sc, t, nr):  # Samstag, 12 Uhr. Die ganze Stadt rief. „A PONY!“ „SUMMER!“ „MORE SOUP!“
    platz(sc)
    menge(t, CROWD, yaw=0, face="o")
    for i, (w, k, x) in enumerate((("A PONY!", 6, -2.6), ("SUMMER!", 8, 2.0), ("MORE SOUP!", 9, -0.2))):
        wl(w, (x, 4.4, 2.6), t, wz(nr, k), 0.9, pop=None, drift=(0.2 * i, 2.0, 2.2 + 1.2 * i), seed=i)
    if t < wz(nr, 6):
        zahl("12:00", (0.0, 8.0, 7.4), 0.9)
    schnee(t, (0, 5), n=45, b=10, oben=12)
    kam(sc, (0.0, -3.4, 2.8), (0.0, 8.0, 4.6), lens=18, fokus=8.0, blende=5)

WUENSCHE = ("A PONY!", "SUMMER!", "MORE SOUP!", "A DRAGON!", "NO HOMEWORK!", "PIZZA!", "SNOW DAY!", "A BIKE!", "NEW SOCKS!", "A ROBOT!")
def s18(sc, t, nr):  # Der Himmel war voller Wünsche. Eins, zwei, drei. Pop, pop, pop.
    platz(sc)
    rr = random.Random(9)
    for i, w in enumerate(WUENSCHE):
        p = (rr.uniform(-6, 6), rr.uniform(9, 14), rr.uniform(6, 14))
        tp = wz(nr, 9 + (i % 3)) + 0.06 * (i // 3)
        if t < tp: schwebt(w, p, t, rr.uniform(0.6, 0.9), seed=i, eli=False)
        else: plopp(p, (t - tp) / 0.35, 0.8, i)
    for i, w in enumerate(("1", "2", "3")):
        if wz(nr, 6 + i) < t < wz(nr, 9): zahl(w, (-1.0 + 1.0 * i, 2.0, 3.0), 0.5)
    schnee(t, (0, 8), n=40, b=10, oben=15)
    kam(sc, (0.0, -3.0, 1.4), (0.0, 12.0, 9.0), lens=18, fokus=14.0, blende=8)

WISH = "I WISH LILY WOULD GO SLEDDING WITH ME"
def winzig(p, t, s=0.05, k=1.0):
    wort(WISH, p, s, eli=True, k=k)

def s19(sc, t, nr):  # Ich flüsterte meinen. Winzige Buchstaben. Niemand sah es.
    platz(sc)
    pe = (0.0, 2.0, 0)
    fig("eli", pe, mund(nr, t, "closed") if t < wz(nr, 3) else "worried", yaw=0, arm_l=(-120, 35, 0), arm_r=(-120, -35, 0))
    t0 = wz(nr, 1)
    if t > t0:
        u = ease((t - t0) / 1.2)
        winzig((pe[0] + 0.3 * u, pe[1] - 0.6, 2.25 + 0.9 * u), t, 0.045, k=ease((t - t0) / 0.3))
    menge(t, (("granny", -2.4, 4.6), ("bo", 2.2, 4.4)), yaw=0, face="smile", hops=False, arme=False)
    schnee(t, (0, 2), n=30, b=4)
    kam(sc, (0.5, -1.4, 2.6), (0.15, 2.0, 2.8), lens=30, fokus=3.5, blende=2.0, fill=200)

def s20(sc, t, nr):  # 12:15. Der Bürgermeister kam an. Natürlich zu spät. Der Himmel war leer.
    platz(sc)
    if t < wz(nr, 4): wort("12:15", (0.0, 3.5, 5.4), 0.9)
    xm = lerp(-7.0, -1.0, ease(t / max(0.5, wz(nr, 4))))
    w = walk(t, 3.0, 35) if t < wz(nr, 4) else {}
    fig("mayor", (xm, 1.0, 0), "worried" if t < wz(nr, 8) else "o", yaw=-90 if t < wz(nr, 4) else 0, **w)
    schweiss(nase((xm, 1.0, 0), -90 if t < wz(nr, 4) else 0), t, 3)
    menge(t, CROWD[:5], yaw=200, face="smile", hops=False, arme=False)
    if t > wz(nr, 8): zahl("?", (xm, 0.8, 3.5), 0.6, "#FFFFFF")
    schnee(t, (0, 5), n=40, b=9, oben=12)
    kam(sc, (0.0, -7.4, 2.8), (0.0, 6.0, 5.0), lens=18, fokus=9.0, blende=5)

def s21(sc, t, nr):  # Leer… außer meinen Wörtern. „Oops.“ „My bad.“ „Huss.“ Und ein winziger Wunsch.
    platz(sc)
    for i, (w, k) in enumerate((("OOPS", 5), ("MY BAD", 6), ("HUSS", 8))):
        pul = 1.0 + (0.25 * max(0, 1 - (t - wz(nr, k)) / 0.4) if t > wz(nr, k) else 0)
        schwebt(w, (-3.0 + 3.0 * i, 6.0 + 0.8 * i, 7.2 + 0.6 * (i % 2)), t, 0.6 * pul, seed=i)
    winzig((1.6, 4.0, 3.2 + 0.05 * math.sin(t * 2)), t, 0.045)
    if t > wz(nr, 11): funkeln((1.6, 3.9, 3.2), t, 6, 0.6)
    fig("mayor", (-1.0, 2.6, 0), "o", yaw=180, head_tilt=0)
    k = ease(t / dauer(nr))
    kam(sc, (lerp(-1.6, 0.6, k), lerp(-6.5, -1.0, k), lerp(4.0, 3.4, k)), (lerp(-0.5, 1.6, k), lerp(6.0, 4.0, k), lerp(7.0, 3.2, k)),
        lens=22, fokus=lerp(12.0, 5.0, k), blende=4)

def s22(sc, t, nr):  # Der Bürgermeister setzt die Brille auf. „I wish Lily would go sledding with me.“
    platz(sc)
    pm = (0.0, 2.0, 0)
    tb = wz(nr, 5)
    fig("mayor", pm, mund(nr, t, "o") if t > wz(nr, 6) else "smile", yaw=0, arm_r=(-120, -20, 0) if t < tb else (0, 0, 0))
    if t > wz(nr, 2): brille(pm, 0)
    winzig((0.1, 1.1, 2.45 + 0.03 * math.sin(t * 2)), t, 0.07)
    kam(sc, (0.5, -0.9, 2.5), (0.0, 2.0, 2.4), lens=32, fokus=2.0, blende=2.4, fill=250)

def s23(sc, t, nr):  # Er las ihn laut vor. Die Wörter waren größer als der Baum.
    platz(sc)
    pm = (0.0, 3.0, 0)
    fig("mayor", pm, mund(nr, t, "o"), yaw=0, arm_l=(-150, 20, 0), arm_r=(-150, -20, 0)); brille(pm, 0)
    zeilen = (("I WISH LILY", 2), ("WOULD GO", 4), ("SLEDDING", 5), ("WITH ME", 6))
    for i, (w, k) in enumerate(zeilen):
        t0 = wz(nr, k)
        if t > t0:
            kk = ease((t - t0) / 0.4)
            wort(w, (0.0, 16.0, lerp(3.0, 24.0 - 3.3 * i, kk)), 2.4 * kk + 0.1)
    menge(t, CROWD, yaw=0, face="schock", hops=False, arme=False)
    k = ease(t / dauer(nr))
    kam(sc, (0.0, lerp(-9.0, -14.0, k), lerp(3.0, 4.0, k)), (0.0, 10.0, lerp(9.0, 13.0, k)), lens=18, fokus=18.0, blende=8)

def s24(sc, t, nr):  # Alle drehten sich um. Auch Lily.
    platz(sc)
    pe = (-2.0, 0.6, 0)
    fig("eli", pe, "schock", yaw=-150)
    tp = 0.3
    for i, (w, x, y) in enumerate(CROWD):
        tt = wz(nr, 3) if w == "lily" else 0.15 + 0.12 * i
        u = ease((t - tt) / 0.4)
        q = (x * 0.8 + 0.6, y - 0.5, 0)
        ziel = math.degrees(math.atan2(pe[0] - q[0], -(pe[1] - q[1])))
        if ziel > 0: ziel -= 360
        fig(w, q, "o" if u > 0.5 else "smile", yaw=lerp(-180, ziel, u))
    if t > wz(nr, 3): herz((CROWD[-1][1] * 0.8, CROWD[-1][2] - 0.5, 3.2 + 0.06 * math.sin(t * 6)), 0.16)
    for i in range(4): plopp((0.0, 16.0, 24.0 - 3.3 * i), (t - tp - 0.05 * i) / 0.35, 2.0, i)
    kam(sc, (2.2, -5.4, 2.8), (-0.6, 2.8, 2.0), lens=20, fokus=7.0, blende=4)

def s25(sc, t, nr):  # „Bester Wunsch des Jahres!“ – „Er ist der einzige, der übrig ist.“
    platz(sc)
    pm, pe = (0.8, 2.4, 0), (-1.2, 2.0, 0)
    fig("mayor", pm, mund(nr, t, "grin"), yaw=-25, arm_l=(-160, 20, 0) if t < wz(nr, 5) else (0, 0, 0),
        arm_r=(-160, -20, 0) if t < wz(nr, 5) else (-60, 0, 0)); brille(pm, -25)
    fig("eli", pe, "o" if t < wz(nr, 8) else "grin", yaw=25)
    wl("BEST WISH", mundpos(pm, -25), t, wz(nr, 0), 0.34, pop=1.6, drift=(0.2, 0, 0.9), seed=1)
    wl("ONLY ONE LEFT", mundpos(pm, -25), t, wz(nr, 8), 0.3, pop=None, drift=(0.6, 0, 0.9), seed=2)
    if t > wz(nr, 0): funkeln((pm[0] + 0.2, pm[1] - 0.4, 3.4), t, 6, 0.7)
    kam(sc, (0.0, -3.8, 2.3), (-0.1, 2.2, 2.6), lens=26, fokus=5.6, blende=2.6, fill=220)

def s26(sc, t, nr):  # Lily kommt rüber. Und flüstert: „Okay.“ Pop.
    platz(sc)
    pe = (-0.9, 1.6, 0)
    fig("eli", pe, "grin" if t > wz(nr, 7) else ("o" if t > wz(nr, 5) else "worried"), yaw=30)
    t2 = wz(nr, 2)
    u = ease(t / max(0.4, t2))
    pl = (lerp(3.4, 0.6, u), lerp(3.0, 1.8, u), 0)
    fig("lily", pl, "smile" if t < wz(nr, 5) else mund(nr, t, "smile"), yaw=lerp(-70, -40, u), **(walk(t, 2.2, 22) if u < 1 else {}))
    wl("okay", mundpos(pl, -40), t, wz(nr, 6), 0.12, pop=wz(nr, 7) - wz(nr, 6), drift=(-0.4, 0, 0.2))
    if t > wz(nr, 7): herz((pe[0] + 0.1, pe[1] - 0.3, 3.15 + 0.06 * math.sin(t * 6)), 0.16)
    schnee(t, (0, 2), n=30, b=5)
    kam(sc, (0.0, -3.2, 2.2), (-0.1, 1.6, 2.4), lens=28, fokus=4.6, blende=2.2, fill=220)

def s27(sc, t, nr):  # „Eli! Dein Wunsch ist in meinem Kamin!“ – Er war es. Für immer.
    mittag(sc); winterstrasse(80)
    hx, hy, hh = 0.0, 7.5, 6.5
    haus2(hx, hy, 6.0, hh, pal=1, garage=False); schnee_dach(hx, hy, 6.0, hh)
    k = kamin(hx, hy, hh)
    wort("OOPS", (k[0] - 0.4, k[1] - 0.1, k[2] + 0.2), 0.5, eli=True, kipp=-15)
    winzig((k[0] + 0.9, k[1] - 0.7, k[2] + 0.05), t, 0.05)
    rauch_stau(k, t)
    if t > wz(nr, 9): funkeln((k[0] + 0.55, k[1] - 0.7, k[2] + 0.05), t, 6, 0.4)
    pg = (-1.4, 3.6, 0)
    fig("granny", pg, mund(nr, t, "worried") if t < wz(nr, 7) else "smile", yaw=30, arm_r=(-160 + 15 * math.sin(t * 14), -15, 0))
    wl("ELI!", mundpos(pg, 30), t, 0.1, 0.5, pop=1.5, drift=(0.2, 0, 0.9))
    pe, pl = (1.0, 1.4, 0), (2.2, 1.8, 0)
    fig("eli", pe, "grin", yaw=-20); fig("lily", pl, "smile", yaw=-30)
    schnee(t, (0, 4), n=35, b=7)
    kk = ease(t / dauer(nr))
    kam(sc, (1.2, lerp(-8.0, -6.8, kk), 2.4), (0.6, 4.0, lerp(5.0, 5.8, kk)), lens=20, fokus=9.0, blende=5)

def s28(sc, t, nr):  # Wir gingen rodeln. Von meinem größten Wort. HUSS!
    mittag(sc)
    box((0, 0, -0.1), (200, 200, 0.2), SCHNEE, bevel=0, rough=0.95)
    a = math.radians(16)
    box((-8, 0, 3.0), (26, 10, 0.4), SCHNEE, bevel=0.2, rot=(0, a, 0), rough=0.95)    # Hang fällt nach +x ab
    for (x, y, s_) in ((-14, 5, 1.3), (-6, 6, 1.0), (-11, -4.5, 1.1), (4, 6, 1.2)): tanne(x, y, s_, lichter=False)
    # Riesiges HUSS als Schanze am Fuß des Hangs (Schneekeil davor)
    wort("HUSS", (7.5, 0.0, 0.92), 1.6, eli=True)
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0)); o = bpy.context.object
    me = o.data
    for v in me.vertices:
        x_ = 3.2 if v.co.x < 0 else 5.0; z_ = 0.0 if (v.co.z < 0 or v.co.x < 0) else 1.9
        v.co.x, v.co.y, v.co.z = x_, v.co.y * 0.8, z_
    _fin(o, SCHNEE, 0, rough=0.95)
    tB = wz(nr, 7)
    def hz(x):
        if x < 3.2: return 3.2 - (x + 8) * math.tan(a)
        if x < 5.0: return 1.9 * (x - 3.2) / 1.8
        return 1.9
    if t < tB:
        u = clamp(t / max(0.5, tB)); x = lerp(-3.0, 10.0, u * u * 0.5 + u * 0.5)
        z = hz(x); nick = 16 if x < 3.2 else (-45 if x < 5.0 else 0)
    else:
        q, fertig = flug(t, tB, 1.6, (10.0, 0, 1.9), (17.0, 0, 0.0), 3.5)
        x, z = q[0], q[2]; nick = lerp(-20, 15, clamp((t - tB) / 1.6))
    p = (x, 0.0, z)
    schlitten(p, yaw=90, nick=nick)
    fig("eli", (x + 0.45, -0.1, z - 0.55), "o" if t > tB else "grin", yaw=90, arm_l=(-160, 20, 0), arm_r=(-160, -20, 0),
        leg_l=(-85, 0, 0), leg_r=(-85, 0, 0))
    fig("lily", (x - 0.45, 0.1, z - 0.55), "grin", yaw=90, arm_l=(-160, 20, 0), arm_r=(-90, 0, 0), leg_l=(-85, 0, 0), leg_r=(-85, 0, 0))
    wl("HUSS!", (x, -0.4, z + 2.6), t, wz(nr, 11), 0.9, eli=True, pop=None, drift=(0, 0, 0.8), steig=0.0)
    schnee(t, (x, 0), n=45, b=10, oben=10)
    kk = clamp(t / dauer(nr))
    kam(sc, (lerp(4.0, 8.5, kk), -10.5, 2.8), (lerp(4.5, 9.5, kk), 0.0, 3.4), lens=18, fokus=10.5, blende=8)

def s29(sc, t, nr):  # Jetzt: In dieser Stadt platzen alle Wörter. Außer meinen.
    platz(sc)
    pg, pb, pl, pe = (-3.0, 3.6, 0), (-1.2, 3.0, 0), (2.6, 3.4, 0), (0.8, 2.6, 0)
    fig("granny", pg, "grin", yaw=25); fig("bo", pb, "smile", yaw=15); fig("lily", pl, "smile", yaw=-30)
    wl("HELLO!", mundpos(pg, 25), t, 0.1, 0.34, pop=1.1, drift=(0, 0, 0.8), seed=1)
    wl("NICE!", mundpos(pb, 15), t, 0.5, 0.34, pop=1.0, drift=(0, 0, 0.9), seed=2)
    wl("HEHE", mundpos(pl, -30), t, 0.9, 0.3, pop=1.0, drift=(0, 0, 0.8), seed=3)
    fig("eli", pe, "grin", yaw=-5)
    wl("MINE.", mundpos(pe, -5), t, wz(nr, 8), 0.42, eli=True, pop=None, drift=(0.3, 0, 0.7))
    schwebt("OOPS", (-1.8, 5.0, 5.4), t, 0.5, seed=1); schwebt("HUSS", (2.6, 5.8, 5.9), t, 0.55, seed=2)
    winzig((0.5, 5.0, 4.6), t, 0.05)
    schnee(t, (0, 4), n=40, b=8)
    k = ease(t / dauer(nr))
    kam(sc, (0.0, -6.8 + 0.8 * k, 2.6), (0.0, 4.0, 3.6), lens=20, fokus=9.0, blende=4)

def s30(sc, t, nr):  # Meine bleiben für immer. Also sage ich nur noch Gutes. Huss. Huss. Huss.
    winterstadt(sc, seed=5)
    box((0.6, 1.2, 0.06), (14, 9, 0.08), "#C8623A", bevel=0, rough=0.6, tex="asphalt")
    f, ph = bounce_ph(nr, 10, 11)
    c = abs(math.cos(((t * f + ph) % 1.0) * math.pi))
    bz = 0.25 + 0.95 * c; ar = -40 - 30 * c
    pe = (-0.4, 0.4, 0.1)
    figur("eli", (pe[0], pe[1], 0.1), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0), leg_l=(-15, 0, 0), leg_r=(15, 0, 0))
    ball(pe[0] + 0.55, pe[1] - 0.35, bz + 0.1)
    fig("lily", (2.2, 2.0, 0.1), "smile", yaw=-30)
    wl("THANKS!", mundpos(pe, -15), t, wz(nr, 5), 0.34, eli=True, pop=None, drift=(1.5, 0.3, 0.3), seed=1)
    wl("GOOD JOB!", mundpos(pe, -15), t, wz(nr, 8), 0.34, eli=True, pop=None, drift=(1.7, 0.3, 1.3), seed=2)
    for i in range(3):
        wl("HUSS.", mundpos(pe, -15), t, wz(nr, 10 + i), 0.4, eli=True, pop=None, drift=(-0.3 + 0.9 * i, 0.2, 2.2 + 0.5 * i), seed=i + 3)
    schnee(t, (0, 1), n=30, b=6)
    k = ease(t / (dauer(nr) + 0.75))
    kam(sc, (0.5, -6.2 + 0.6 * k, 2.5), (0.3, 0.8, lerp(3.0, 3.4, k)), lens=22, fokus=5.8, blende=2.6, fill=200)


SZ = {i: globals()[f"s{i}"] for i in range(1, len(Z) + 1)}

def jobs():
    J = []
    for nr, a, b, _ in Z:
        dur = (b - a) + (0.75 if nr == Z[-1][0] else 0.05)
        J += [(nr, k) for k in range(int(math.ceil(dur * FPS)) + 1)]
    return J

if __name__ == "__main__":
    if sys.argv[1] == "probe":
        nr, t = int(sys.argv[2]), float(sys.argv[3]); sc_ = int(sys.argv[4]) if len(sys.argv) > 4 else 25
        sc = reset(); FUNKEN.clear(); SZ[nr](sc, t, nr); funken_bauen(); sc.cycles.use_adaptive_sampling = True
        render(sc, os.path.join(H_, "_probe", f"{nr:02d}_{t:.1f}.png"), 4, sc_); sys.exit()
    teil, teile = int(sys.argv[1]), int(sys.argv[2])
    J = jobs()
    if teil == -1: print(len(J)); sys.exit()
    for idx, (nr, k) in enumerate(J):
        if idx % teile != teil: continue
        out = os.path.join(H_, "render3d", f"{nr:02d}", f"{k:04d}.png")
        if os.path.exists(out): continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        t0 = time.time(); sc = reset(); FUNKEN.clear(); SZ[nr](sc, k / FPS, nr); funken_bauen()
        sc.cycles.use_adaptive_sampling = True
        render(sc, out, 4, 50)
        print("F", nr, k, round(time.time() - t0, 1), flush=True)
