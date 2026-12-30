"""Folge 20 – „Whistle, and the nearest thing flies to you… except me“. 30-fps-Animation in Blender (Look A, Wintertag, zugefrorener See).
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


# ---------------- Folge 20: Pfeifen, Flug, See
def fig(who, pos, face="smile", yaw=0.0, kipp=0.0, **kw):
    """figur() mit Kippen nach vorn (kipp=90: liegt auf dem Gesicht)."""
    r = figur(who, pos, face, yaw=yaw, **kw)
    if kipp: r.rotation_euler = (math.radians(kipp), 0, math.radians(yaw))
    return r

PFEIF_R = (-135, -48, 0)     # rechter Arm: zwei Finger im Mund

def pfiff(p, t, t0, s=0.34, txt="FWEET!"):
    """Pfiff-Schrift + kleine Schallbögen, 0.5 s lang ab t0."""
    if 0 <= t - t0 < 0.5:
        k = ease((t - t0) / 0.1)
        text3d(txt, (p[0] + 0.3, p[1] - 0.05, p[2] + 0.3 * (t - t0)), s * (0.5 + 0.5 * k), "#FFD23A", extrude=0.03)
        for j in range(3):
            r_ = (0.1 + (t - t0) * 0.7 + j * 0.09) * s / 0.34
            bpy.ops.mesh.primitive_torus_add(location=(p[0] - 0.35, p[1], p[2] - 0.45), major_radius=r_, minor_radius=0.018,
                                             rotation=(math.radians(90), 0, 0))
            bpy.context.object.data.materials.append(mat("#FFFFFF", 0.5, emit=1.5))

def spur(a, p, n=7, col="#FFFFFF"):
    """Speed-Linie hinter einem fliegenden Ding (Punkte von a Richtung p)."""
    for j in range(1, n + 1):
        q = lerp3(p, a, j * 0.06)
        funke(q, 0.07 * (1 - j / (n + 2)), col, 0)

def holen(t, t0, dur, a, b, hoch=0.8):
    """Ding fliegt beim Pfiff von a nach b. Gibt Punkt (oder a vor t0)."""
    if t < t0: return a, False
    p, f = flug(t, t0, dur, a, b, hoch)
    if not f: spur(a, p)
    return p, f

# ---- Requisiten
def toaster(p):
    box((p[0], p[1], p[2] + 0.22), (0.62, 0.36, 0.44), "#C8CCD2", bevel=0.08, rough=0.2)
    for dx in (-0.12, 0.12): box((p[0] + dx, p[1], p[2] + 0.5), (0.08, 0.26, 0.2), "#E2A85A", bevel=0.03)
    box((p[0] + 0.33, p[1], p[2] + 0.3), (0.04, 0.08, 0.08), "#2A2420", bevel=0.01)

def brille(p):
    for dx in (-0.12, 0.12):
        bpy.ops.mesh.primitive_torus_add(location=(p[0] + dx, p[1], p[2]), major_radius=0.09, minor_radius=0.02, rotation=(math.radians(90), 0, 0))
        _fin(bpy.context.object, "#2A2420", 0)
    box((p[0], p[1], p[2]), (0.08, 0.02, 0.02), "#2A2420", bevel=0)

def pizza(p):
    box((p[0], p[1], p[2]), (0.8, 0.8, 0.1), "#E8D6B0", bevel=0.02)
    cyl((p[0], p[1], p[2] + 0.06), 0.36, 0.04, "#F2B33A", verts=24)
    for k in range(6):
        a = k * 1.05; funke((p[0] + 0.2 * math.cos(a), p[1] + 0.2 * math.sin(a), p[2] + 0.09), 0.05, "#C83832", 0)

def tasse(p, s=1.0):
    cyl((p[0], p[1], p[2] + 0.2 * s), 0.18 * s, 0.4 * s, "#E8463C", verts=20)
    cyl((p[0], p[1], p[2] + 0.41 * s), 0.16 * s, 0.03 * s, "#6A3A20", verts=20)
    for j in range(3): funke((p[0] - 0.06 + 0.06 * j, p[1], p[2] + 0.45 * s + 0.04 * j), 0.06 * s, "#FFFFFF", 0)
    bpy.ops.mesh.primitive_torus_add(location=(p[0] + 0.2 * s, p[1], p[2] + 0.22 * s), major_radius=0.09 * s, minor_radius=0.025 * s,
                                     rotation=(math.radians(90), 0, 0))
    _fin(bpy.context.object, "#E8463C", 0)

def tuer(p, rot=0.0):
    box(p, (1.2, 0.14, 2.2), "#6B4A36", bevel=0.05, tex="holz", rot=(0, math.radians(rot), 0))
    box((p[0] + 0.4, p[1] - 0.1, p[2]), (0.1, 0.06, 0.1), "#E0A630", bevel=0.02)

def schneemann(p, s=1.0):
    _kugel((p[0], p[1], p[2] + 0.6 * s), 0.6 * s, "#F4F7FB", rough=0.9)
    _kugel((p[0], p[1], p[2] + 1.45 * s), 0.42 * s, "#F4F7FB", rough=0.9)
    _kugel((p[0], p[1], p[2] + 2.05 * s), 0.3 * s, "#F4F7FB", rough=0.9)
    cone((p[0], p[1] - 0.38 * s, p[2] + 2.05 * s), 0.06 * s, 0.3 * s, "#F07A1A", rot=(math.radians(90), 0, 0))
    for dx in (-0.1, 0.1): funke((p[0] + dx * s, p[1] - 0.27 * s, p[2] + 2.14 * s), 0.04 * s, "#1E1E22", 0)
    cyl((p[0], p[1], p[2] + 2.42 * s), 0.22 * s, 0.3 * s, "#2A2A30", verts=16)
    cyl((p[0], p[1], p[2] + 2.28 * s), 0.32 * s, 0.04 * s, "#2A2A30", verts=16)

def bushalt(x, y):
    cyl((x, y, 1.3), 0.06, 2.6, "#5A6070", verts=10)
    cyl((x, y - 0.05, 2.6), 0.3, 0.06, "#3E6FC2", rot=(math.radians(90), 0, 0), verts=24)
    text3d("BUS", (x, y - 0.1, 2.53), 0.18, "#FFFFFF")
    box((x + 1.6, y + 0.3, 0.45), (2.0, 0.5, 0.12), "#7E5634", bevel=0.03, tex="holz")
    for dx in (0.8, 2.4): box((x + dx, y + 0.3, 0.2), (0.1, 0.4, 0.4), "#3A3A44", bevel=0.02)

def oben_laterne(x, y):
    """Sitzplatz oben auf laterne2(x, y)."""
    return (x, y - 1.0, 3.95)

def sitzt_oben(who, p, face, yaw=0, **kw):
    fig(who, (p[0], p[1] + 0.15, p[2] - 0.95), face, yaw=yaw, leg_l=(-85, 5, 0), leg_r=(-85, -5, 0), **kw)

# ---- See
IY = 40.0          # Insel
IZ = 0.5           # Inselhöhe
GLOCKE_P = (0.0, IY - 0.2, 2.6)
LAT_I = (2.9, IY + 0.4)                 # Laterne auf der Insel
TISCH_P = (-2.2, IY - 1.2, IZ)          # Kakao-Tisch auf der Insel

def insel(schwing=0.0, tisch=True):
    cyl((0, IY, 0.0), 4.2, 1.0, SCHNEE, verts=48)
    _kugel((-2.2, IY + 2.2, 0.4), 1.1, SCHNEE, sc=(1.4, 1, 0.6), rough=0.95)
    for sx in (-1.25, 1.25):
        box((sx, IY - 0.2, IZ + 1.6), (0.26, 0.26, 3.2), "#7E5634", bevel=0.03, tex="holz")
        for bz in (IZ + 0.4, 3.75):
            cyl((sx, IY - 0.36, bz), 0.1, 0.08, "#9AA0A8", rot=(math.radians(90), 0, 0), verts=6)
    box((0, IY - 0.2, 3.75), (2.9, 0.3, 0.3), "#7E5634", bevel=0.03, tex="holz")
    glocke(GLOCKE_P, schwing)
    a = math.radians(schwing)
    cyl((0.45 * math.sin(a), IY - 0.2, 1.75), 0.03, 1.1, "#D8C29A", verts=8)
    laterne2(*LAT_I)
    if tisch:
        box((TISCH_P[0], TISCH_P[1], IZ + 0.45), (1.3, 0.7, 0.08), "#966440", bevel=0.03, tex="holz")
        for dx in (-0.5, 0.5): box((TISCH_P[0] + dx, TISCH_P[1], IZ + 0.22), (0.08, 0.5, 0.44), "#7E5634", bevel=0.02)
        for dx in (-0.35, 0.0, 0.35): tasse((TISCH_P[0] + dx, TISCH_P[1], IZ + 0.5), 0.8)

def see(sc, schwing=0.0, start=True, tisch=True, seed=4):
    """Zugefrorener See am Tag: glattes, spiegelndes Eis, Insel mit Glocke, Ufer mit Häusern und Tannen."""
    tag(sc)
    box((0, 30, -0.1), (220, 150, 0.2), "#7FB9DE", bevel=0, rough=0.03, tex="glatt")
    rr = random.Random(seed)
    for _ in range(26):
        x, y, a = rr.uniform(-14, 14), rr.uniform(-3, 60), rr.uniform(-0.5, 0.5)
        box((x, y, 0.004), (0.04, rr.uniform(3, 9), 0.008), "#DDEFFA", bevel=0, rot=(0, 0, a))
    for _ in range(8):
        _kugel((rr.uniform(-16, 16), rr.uniform(4, 60), -0.05), rr.uniform(0.6, 1.4), SCHNEE, sc=(1.6, 1.0, 0.18), rough=0.95)
    box((0, -32, 0.0), (220, 40, 0.3), SCHNEE, bevel=0.1, rough=0.95)                 # Ufer vorn
    box((0, 82, 0.2), (220, 20, 0.6), SCHNEE, bevel=0.2, rough=0.95)                  # Ufer hinten
    for i, x in enumerate((-30, -21, -12, 12, 21, 30)):
        hh = 6.0 + (i % 3) * 0.8; haus2(x, 88, 6.0, hh, pal=i, garage=False); schnee_dach(x, 88, 6.0, hh)
    for x in (-26, -17, -6, 0, 6, 17, 26):
        tanne(x, 78 + (x % 3), 1.6, lichter=False)
    box((0, 110, 8), (260, 6, 18), "#D4DCEA", bevel=2.0, rough=0.9)
    insel(schwing, tisch)
    if start:
        box((0, 0, 0.01), (12, 0.3, 0.02), "#E8463C", bevel=0)
        for sx in (-5.2, 5.2): cyl((sx, 0, 1.8), 0.1, 3.6, "#7E5634", verts=10)
        box((0, 0, 3.3), (10.4, 0.1, 0.9), "#E8463C", bevel=0.03)
        text3d("BIG ICE RACE", (0, -0.07, 3.3), 0.5, "#FFFFFF", extrude=0.02)

def laeufer(who, p, t, yaw=180, face="smile", ph=0.0, **kw):
    """Eisläufer: Beine und Arme schwingen, leichtes Pendeln."""
    s = math.sin(t * 5.0 + ph)
    k = dict(leg_l=(22 * s, 0, 0), leg_r=(-22 * s, 0, 0), arm_l=(-30 * s, 12, 0), arm_r=(30 * s, -12, 0))
    k.update(kw)
    fig(who, (p[0] + 0.12 * s, p[1], p[2] if len(p) > 2 else 0), face, yaw=yaw, **k)

def huckepack(host_p, yaw, face="grin", **kw):
    """Eli auf dem Rücken einer Figur."""
    q = welt(host_p, yaw, (0, 0.45, 0.95))
    fig("eli", q, face, yaw=yaw, leg_l=(-70, 12, 0), leg_r=(-70, -12, 0), arm_l=(-115, -25, 0), arm_r=(-115, 25, 0), **kw)

RENNEN = {"bo": (1.2, 12.0), "mayor": (-1.6, 16.0), "granny": (1.5, 20.0), "mailman": (-1.2, 24.0), "lily": (1.0, 27.5)}
def renner(name, t, v=0.6):
    x, y = RENNEN[name]; return (x, y + v * t, 0.0)

def eli_flug(t, t0, dur, a, b, hoch, vor="smile"):
    """Eli fliegt von a nach b (Arme nach vorn, Superheld). Gibt (Punkt, fertig?)."""
    if t < t0: return a, False
    p, f = flug(t, t0, dur, a, b, hoch)
    if not f:
        dx, dy = b[0] - a[0], b[1] - a[1]
        yaw = math.degrees(math.atan2(dx, -dy))
        fig("eli", (p[0], p[1], p[2] + 0.9), "schock" if (t - t0) < dur * 0.5 else "grin", yaw=yaw, kipp=65 * math.sin(math.pi * clamp((t - t0) / dur)), arm_l=(-170, 10, 0), arm_r=(-170, -10, 0), leg_l=(15, 0, 0), leg_r=(25, 0, 0))
        spur(a, (p[0], p[1], p[2] + 1.2))
    return p, f

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Totale Straße: alle pfeifen, Dinge fliegen in die Hände – Eli pfeift und fliegt selbst auf die Laterne
    winterstadt(sc, seed=3)
    tg, tm = 0.35, 1.25
    pg, pm = (-4.2, 2.0, 0), (3.8, 2.4, 0)
    fig("granny", pg, "o" if 0 <= t - tg < 0.4 else "grin", yaw=15, arm_r=PFEIF_R if 0 <= t - tg < 0.5 else (-70, 0, 0))
    pfiff((pg[0] + 0.7, pg[1] - 0.3, 3.0), t, tg, 0.28)
    b, f = holen(t, tg, 0.6, (-7.5, 4.5, 0.3), hand(pg, 15, -70), 1.2)
    _kugel(b, 0.24, "#E8463C", seg=16)
    fig("mailman", pm, "o" if 0 <= t - tm < 0.4 else "grin", yaw=-15, arm_l=(-70, 0, 0), arm_r=PFEIF_R if 0 <= t - tm < 0.5 else (0, 0, 0))
    pfiff((pm[0] + 0.7, pm[1] - 0.3, 3.0), t, tm, 0.28)
    b, f = holen(t, tm, 0.6, (6.5, 4.2, 1.0), hand(pm, -15, -70, -1), 1.0)
    box(b, (0.4, 0.06, 0.28), "#FAF4E2", bevel=0.01)
    te = wz(nr, 14)
    pe = (0, 0.4, 0); laterne2(2.2, 2.6); ziel = oben_laterne(2.2, 2.6)
    te = min(te, dauer(nr) - 0.6)
    if t < te:
        fig("eli", pe, "o" if t > te - 0.35 else mund(nr, t, "smile"), yaw=0, arm_r=PFEIF_R if t > te - 0.45 else (0, 0, 0))
        pfiff((0.7, 0.1, 3.0), t, te - 0.35, 0.3)
    else:
        p, f = eli_flug(t, te, 0.4, pe, (ziel[0], ziel[1] + 0.15, ziel[2] - 0.95), 1.2)
        if f: sitzt_oben("eli", ziel, "schock", yaw=20)
    k = ease(t / 3.4)
    kam(sc, (0.0, -9.5 + 1.0 * k, 2.6), (0, 2.6, 2.8 + 0.3 * k), lens=22, fokus=9.0, blende=5)

def s2(sc, t, nr):   # Huss – Eli dribbelt auf dem freigeschaufelten Platz
    winterstadt(sc, seed=5)
    box((0, 1.2, 0.06), (14, 9, 0.08), "#C8623A", bevel=0, rough=0.6, tex="asphalt")
    p = (t * 3.3) % 1.0; bz = 0.25 + 0.95 * abs(math.cos(p * math.pi)); ar = -40 - 30 * abs(math.cos(p * math.pi))
    figur("eli", (0, 0.4, 0.1 + 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(0.55, -0.35, bz + 0.1)
    dx, dz = wackel(t, 0.04)
    kam(sc, (0.4 + dx, -3.8, 2.2 + dz), (0.2, 0.3, 2.1), lens=32, fokus=4.0, blende=2.0, fill=200)

def s3(sc, t, nr):   # Nah: Kind pfeift – fweet – whoosh, der Ball kommt geflogen
    winterstadt(sc, seed=7)
    t0 = wz(nr, 4) - 0.05
    pk = (0.3, 1.0, 0)
    fig("kid2", pk, "o" if 0 <= t - t0 < 0.45 else mund(nr, t, "grin"), yaw=-15, arm_r=PFEIF_R if t0 - 0.3 < t < t0 + 0.5 else (0, 0, 0),
        arm_l=(-75, 0, 0))
    pfiff((pk[0] + 0.9, pk[1] - 0.4, 3.0), t, t0, 0.42)
    b, f = holen(t, t0 + 0.2, 0.6, (-4.5, 3.5, 0.3), hand(pk, -15, -75, -1), 1.4)
    ball(*b)
    kam(sc, (1.0, -4.4, 1.9), (-0.3, 1.0, 2.0), lens=22, fokus=5.0, blende=3)

def s4(sc, t, nr):   # Granny pfeift nach der Brille – sie bekommt den Toaster
    zimmer(sc, "#F2E2C8")
    box((-1.6, 2.6, 0.5), (2.4, 0.9, 1.0), "#FFFFFF", bevel=0.04)     # Küchenzeile
    box((-1.6, 2.6, 1.02), (2.5, 1.0, 0.06), "#8A6A4A", bevel=0.02, tex="holz")
    box((3.0, 4.6, 2.0), (1.6, 0.6, 0.08), "#966440", bevel=0.02, tex="holz")   # Regal weit weg
    brille((3.0, 4.5, 2.12))
    pg = (0.1, 1.4, 0)
    t0 = wz(nr, 2)
    tz = wz(nr, 11)
    hp = hand(pg, -20, -70, -1)
    fig("granny", pg, "o" if 0 <= t - t0 < 0.4 else ("schock" if t > tz else mund(nr, t, "smile")), yaw=-20,
        arm_r=PFEIF_R if t0 - 0.3 < t < t0 + 0.5 else (0, 0, 0), arm_l=(-70, 0, 0))
    pfiff((pg[0] + 0.8, pg[1] - 0.3, 3.0), t, t0, 0.3)
    b, f = holen(t, t0 + 0.25, 0.5, (-1.1, 2.6, 1.05), (hp[0], hp[1] - 0.1, hp[2] - 0.2), 0.6)
    toaster(b)
    if t > tz: text3d("?", (pg[0] + 0.9, pg[1] - 0.3, 3.2), 0.6, "#FFD23A", extrude=0.04)
    kam(sc, (1.3, -3.4, 1.7), (0.0, 1.8, 1.75), lens=24, fokus=4.8, blende=3)

def s5(sc, t, nr):   # Der Bürgermeister kocht nie – steht neben der Pizzeria und pfeift
    winterstadt(sc, seed=13)
    box((2.6, 3.4, 1.6), (4.0, 1.2, 3.2), "#E8463C", bevel=0.06, tex="ziegel")
    box((2.6, 2.75, 1.4), (2.6, 0.1, 1.2), "#FFE9A8", bevel=0.03, rough=0.2)
    box((2.6, 2.6, 0.95), (3.2, 0.5, 0.12), "#7E5634", bevel=0.03, tex="holz")
    text3d("PIZZA", (2.6, 2.7, 2.6), 0.55, "#FFFFFF", extrude=0.03)
    for i in range(5): box((0.9 + i * 0.85, 2.5, 3.1), (0.85, 0.8, 0.1), "#FFFFFF" if i % 2 else "#4C9E5A", bevel=0.02, rot=(math.radians(-25), 0, 0))
    pm = (-0.4, 1.4, 0)
    t0 = wz(nr, 13)
    hp = hand(pm, -30, -75, 1)
    pf = t0 - 0.3 < t < t0 + 0.5
    fig("mayor", pm, "o" if 0 <= t - t0 < 0.4 else ("grin" if t > t0 + 0.6 else mund(nr, t, "smile")), yaw=-30,
        arm_r=PFEIF_R if pf else (-20, -10, 0), arm_l=(-75, 0, 0))
    pfiff((pm[0] + 0.8, pm[1] - 0.3, 3.0), t, t0, 0.3)
    b, f = holen(t, t0 + 0.08, 0.32, (2.6, 2.6, 1.1), (hp[0], hp[1], hp[2] + 0.05), 0.5)
    pizza(b)
    kam(sc, (0.9, -5.2, 1.9), (0.9, 2.0, 2.0), lens=22, fokus=6.5, blende=3)

def s6(sc, t, nr):   # Postbote pfeift – die Haustür fliegt zu ihm. Die meisten Häuser haben keine Tür mehr.
    winterstadt(sc, seed=6, x0=-20, x1=20)
    d0 = (-8 + 0.3, 7.5 - 2.62, 1.1)
    for x in range(-20, 20):
        pass
    t0 = wz(nr, 5)
    pm = (0.8, -1.0, 0)
    pf = t0 - 0.3 < t < t0 + 0.5
    # alle Türen: dunkle Löcher (aufgemalt vor jeder Tür der Straße)
    random.seed(6); x = -20; i = 0; tueren = []
    while x < 20:
        w = random.choice((5.5, 6.0, 6.5)); random.choice((5.5, 6.5, 7.5)); cx = x + w / 2
        tueren.append((cx + w * 0.05, 7.5 - 2.62, 1.1))
        if i % 2 == 0: random.random()
        x += w + (4.4 if i % 2 == 0 else 1.6); i += 1
    tz = min(tueren, key=lambda q: abs(q[0] - pm[0]))
    for q in tueren:
        box((q[0], q[1] - 0.02, q[2]), (1.22, 0.06, 2.22), "#2A2228", bevel=0.02)
    b, f = holen(t, t0 + 0.15, 0.55, tz, (pm[0] - 0.2, pm[1] - 1.0, 1.15), 1.0)
    if t > t0 + 0.15: tuer(b, 10 * math.sin(t * 8) if not f else 0)
    else: tuer((tz[0], tz[1] - 0.06, tz[2]))
    fig("mailman", pm, "o" if 0 <= t - t0 < 0.4 else ("grin" if f else mund(nr, t, "smile")), yaw=-20 if not f else 160,
        arm_r=PFEIF_R if pf else (0, 0, 0))
    pfiff((pm[0] + 0.8, pm[1] - 0.3, 3.0), t, t0, 0.3)
    k = ease(t / dauer(nr))
    kam(sc, (2.6 - 1.0 * k, -9.0, 2.6), (0.2, 4.0, 2.4 + 0.4 * k), lens=20, fokus=9.0, blende=4)

def s7(sc, t, nr):   # Bo pfeift neben einem Schneemann – der Schneemann gewinnt
    winterstadt(sc, seed=8)
    t0 = wz(nr, 2)
    pb = (0.2, 1.0, 0); sm = (-1.6, 1.4, 0)
    if t < t0 + 0.25:
        fig("bo", pb, "o" if 0 <= t - t0 < 0.4 else mund(nr, t, "grin"), yaw=-20, arm_r=PFEIF_R if t > t0 - 0.3 else (0, 0, 0))
        pfiff((pb[0] + 0.8, pb[1] - 0.3, 3.0), t, t0, 0.32)
        schneemann(sm)
    else:
        u = clamp((t - t0 - 0.25) / 0.35)
        if u < 1:
            fig("bo", pb, "schock", yaw=-20, arm_l=(-120, 30, 0), arm_r=(-120, -30, 0))
            q = lerp3(sm, (pb[0], pb[1], 0.6), ease(u)); schneemann(q)
            spur(sm, (q[0], q[1], q[2] + 1.2))
        else:
            fig("bo", (pb[0], pb[1], -0.9), "schock", yaw=-10)
            for (dx, dz, r) in ((-0.5, 0.4, 0.9), (0.5, 0.35, 0.85), (0.0, 0.9, 0.8), (-0.3, 1.2, 0.5), (0.45, 1.25, 0.45)):
                _kugel((pb[0] + dx, pb[1] + 0.1, dz), r, "#F4F7FB", rough=0.9)
            cone((pb[0] + 0.7, pb[1] - 0.5, 1.4), 0.06, 0.3, "#F07A1A", rot=(math.radians(60), 0, 0))
            cyl((pb[0] - 0.2, pb[1], 2.5), 0.22, 0.3, "#2A2A30", verts=16); cyl((pb[0] - 0.2, pb[1], 2.36), 0.32, 0.04, "#2A2A30", verts=16)
            if t > wz(nr, 8): text3d("SNOWMAN 1 : BO 0", (-0.4, -0.6, 3.3), 0.3, "#FFD23A", extrude=0.03)
    kam(sc, (0.6, -5.2, 2.0), (-0.4, 1.0, 2.0), lens=22, fokus=6.0, blende=3)

def s8(sc, t, nr):   # Immer das NÄCHSTE Ding. Auch wenn es groß ist. Auch wenn es eine Person ist.
    winterstadt(sc, seed=9)
    pk = (0.6, 1.0, 0)
    t1, t2 = wz(nr, 6), wz(nr, 10)
    pf = (t1 - 0.3 < t < t1 + 0.4) or (t2 - 0.3 < t < t2 + 0.4)
    fig("kid1", pk, "o" if pf else ("schock" if t > t1 + 0.5 else mund(nr, t, "smile")), yaw=-20, arm_r=PFEIF_R if pf else (0, 0, 0))
    pfiff((pk[0] + 0.8, pk[1] - 0.3, 3.0), t, t1, 0.3); pfiff((pk[0] + 0.8, pk[1] - 0.3, 3.0), t, t2, 0.3)
    b, f = holen(t, t1 + 0.1, 0.45, (-4.5, 3.0, 1.2), (-0.9, 1.0, 1.25), 0.6)
    _kugel(b, 1.25, "#F4F7FB", rough=0.9)                                  # großer Schneeball
    if t < t2 + 0.1:
        fig("mailman", (4.6, 2.6, 0), "smile", yaw=-60)
    else:
        u = clamp((t - t2 - 0.1) / 0.45)
        q = lerp3((4.6, 2.6, 0), (1.7, 1.2, 0), ease(u)); q = (q[0], q[1], 1.2 * 4 * u * (1 - u))
        fig("mailman", q, "schock", yaw=-80, arm_l=(-150, 30, 0), arm_r=(-150, -30, 0))
        if u < 1: spur((4.6, 2.6, 1.2), (q[0], q[1], q[2] + 1.2))
    kam(sc, (0.8, -6.6, 2.2), (0.4, 1.0, 1.9), lens=22, fokus=7.5, blende=4)

def s9(sc, t, nr):   # Dann bin da ich, Eli: Pfeife – nichts kommt. Ich fliege zum nächsten Ding (Autodach).
    winterstadt(sc, seed=11)
    auto(2.4, -0.6, "#3A7BE0")
    pe = (-1.0, 0.8, 0)
    tw, tf = wz(nr, 6), wz(nr, 11)
    ziel = (2.2, -0.6, 1.55)
    if t < tf:
        pf = tw - 0.3 < t < tw + 0.5
        fig("eli", pe, "o" if pf else ("worried" if t > tw + 0.5 else mund(nr, t, "smile")), yaw=-10, arm_r=PFEIF_R if pf else (0, 0, 0))
        pfiff((pe[0] + 0.8, pe[1] - 0.3, 3.0), t, tw, 0.3)
        if tw + 0.5 < t: text3d("...", (pe[0] + 0.9, pe[1] - 0.2, 3.0), 0.5, "#FFFFFF", extrude=0.03)
    else:
        p, f = eli_flug(t, tf, 0.5, pe, ziel, 1.0)
        if f: fig("eli", ziel, "schock", yaw=-20, arm_l=(-120, 30, 0), arm_r=(-120, -30, 0))
    kam(sc, (0.4, -6.8, 2.2), (0.6, 0.4, 2.2), lens=22, fokus=7.0, blende=4)

def s10(sc, t, nr):  # An der Bushaltestelle gepfiffen – eine Stunde oben auf der Laterne
    winterstadt(sc, seed=12)
    bushalt(-2.4, 0.9)
    lx, ly = 1.6, 0.4
    laterne2(lx, ly)
    ziel = oben_laterne(lx, ly)
    pe = (-0.6, -0.2, 0)
    tw = wz(nr, 3)
    if t < tw + 0.2:
        fig("eli", pe, "o" if t > tw - 0.3 else mund(nr, t, "smile"), yaw=10, arm_r=PFEIF_R if t > tw - 0.3 else (0, 0, 0))
        pfiff((pe[0] + 0.8, pe[1] - 0.3, 3.0), t, tw - 0.1, 0.3)
    else:
        p, f = eli_flug(t, tw + 0.2, 0.5, pe, (ziel[0], ziel[1] + 0.15, ziel[2] - 0.95), 1.2)
        if f:
            sitzt_oben("eli", ziel, "worried", yaw=-10, arm_l=(-30, 40, 0), arm_r=(-30, -40, 0))
            if t > wz(nr, 9):
                text3d("1 HOUR", (ziel[0] - 1.7, ziel[1] - 0.6, 2.6), 0.4, "#FFD23A", extrude=0.03)
    k = ease(t / dauer(nr))
    kam(sc, (0.2, -7.2 + 1.0 * k, 1.8), (0.0, 0.6, lerp(2.0, 3.4, k)), lens=20, fokus=7.0, blende=4)

def s11(sc, t, nr):  # „Eli! Get down from there!“ ruft Granny. Jeden Tag.
    winterstadt(sc, seed=12)
    bushalt(-2.4, 0.9)
    lx, ly = 1.6, 0.4
    laterne2(lx, ly); ziel = oben_laterne(lx, ly)
    sitzt_oben("eli", ziel, "worried", yaw=200 - 180)
    s_ = math.sin(t * 14)
    fig("granny", (-1.3, -2.0, 0), mund(nr, t, "worried"), yaw=116, arm_r=(-160 + 15 * s_, -15, 0), arm_l=(-20, 10, 0))
    kam(sc, (3.6, -6.8, 1.3), (0.0, -1.0, 2.7), lens=20, fokus=6.5, blende=3)

def s12(sc, t, nr):  # Der Bäcker hängt ein Plakat auf: Das große Eisrennen. Auf dem zugefrorenen See. Sonntag 15 Uhr.
    a = wz(nr, 11)
    if t < a:
        winterstadt(sc, seed=14)
        box((0.4, 2.0, 1.9), (2.6, 0.12, 2.3), "#FAF4E2", bevel=0.03)
        text3d("THE BIG", (0.4, 1.92, 2.75), 0.3, "#3E6FC2"); text3d("ICE RACE", (0.4, 1.92, 2.3), 0.42, "#C83832")
        text3d("SUNDAY 3:00", (0.4, 1.92, 1.6), 0.26, "#342830"); tasse((0.4, 1.9, 0.85), 0.9)
        fig("baker", (-1.6, 1.2, 0), mund(nr, t, "grin"), yaw=-40, arm_r=(-90, 0, 0))
        fig("eli", (2.6, 0.2, 0), "o", yaw=20)
        kam(sc, (0.2, -4.8, 2.0), (0.4, 1.6, 2.0), lens=22, fokus=6.0, blende=3)
    else:
        see(sc, start=False)
        k = ease((t - a) / (dauer(nr) - a))
        kam(sc, (lerp(-5.0, -3.0, k), -9.0, lerp(7.0, 5.0, k)), (0.0, IY - 2, 1.5), lens=lerp(32, 38, k), fokus=40.0, blende=8, fill=0)

def s13(sc, t, nr):  # Bäcker: „Wer zuerst die Glocke auf der Insel läutet, kriegt ein Jahr Kakao!“
    see(sc)
    pb = (0.6, -2.0, 0.1)
    fig("baker", pb, mund(nr, t, "grin"), yaw=-15, arm_r=(-160, -10, 0), arm_l=(-60, 30, 0))
    tasse(welt(pb, -15, (0.75, -0.2, 3.25)), 1.5)
    if t > wz(nr, 13): text3d("1 YEAR!", (pb[0] - 1.1, pb[1] - 0.5, 3.9), 0.4, "#FFD23A", extrude=0.04)
    kam(sc, (1.4, -6.6, 1.8), (0.4, 0.0, 2.6), lens=24, fokus=4.8, blende=3)

def s14(sc, t, nr):  # „Und pfeift nicht nach der Glocke – sie ist festgeschraubt.“
    see(sc, start=False)
    tb = wz(nr, 9)
    if t > tb:
        for sx in (-1.25, 1.25):
            for bz in (IZ + 0.4, 3.75):
                sterne_kreis((sx, IY - 0.5, bz), t, 4, 0.3, "#FFE65A")
        text3d("BOLTED", (0, IY - 1.0, 4.4), 0.55, "#C83832", extrude=0.04)
    fig("baker", (-1.0, IY - 3.4, IZ), mund(nr, t, "smile"), yaw=-30, arm_r=(-100, 30, 0))
    kam(sc, (1.2, IY - 9.0, 2.6), (0.0, IY, 2.4), lens=26, fokus=8.0, blende=4)

def s15(sc, t, nr):  # Ich kann nicht Eis laufen. Bester Versuch: zwei Meter. Auf dem Gesicht.
    see(sc, start=False)
    tf = wz(nr, 5)
    if t < tf:
        s_ = math.sin(t * 9)
        fig("eli", (0.0, 1.0, 0), "worried", yaw=-70, arm_l=(-90 + 40 * s_, 40, 0), arm_r=(-90 - 40 * s_, -40, 0),
            leg_l=(25 * s_, 0, 0), leg_r=(-25 * s_, 0, 0), head_tilt=10 * s_)
    else:
        u = clamp((t - tf) / 0.8)
        x = lerp(0.0, -2.0, ease(u))
        fig("eli", (x, 1.0, 0.3 * u), "schock", yaw=-90, kipp=90 * ease(min(1, u * 1.6)), arm_l=(-170, 0, 0), arm_r=(-170, 0, 0))
        if u >= 1:
            box((-1.0, 0.2, 0.02), (2.0, 0.06, 0.02), "#C83832", bevel=0)
            for sx in (0.0, -2.0): box((sx, 0.2, 0.02), (0.06, 0.3, 0.02), "#C83832", bevel=0)
            text3d("2 m", (-1.0, 0.1, 0.35), 0.3, "#C83832")
            sterne_kreis((-2.6, 1.0, 0.6), t, 5, 0.4)
    kam(sc, (-0.6, -4.6, 1.4), (-0.8, 1.0, 0.9), lens=22, fokus=4.8, blende=3)

def s16(sc, t, nr):  # Samstag: Bo trainiert mich. Ich falle 40-mal. Lily zählt: „Forty-one.“
    see(sc, start=False)
    d = dauer(nr); a = wz(nr, 9)
    zyk = 0.55; ph = (t % zyk) / zyk
    n = min(41, 1 + int(t / d * 42))
    kp = 90 * ease(clamp((ph - 0.35) / 0.3)) if t < d - 0.3 else 90
    fig("eli", (0.0, 1.0, 0.3 * kp / 90), "schock" if kp > 20 else "worried", yaw=-80, kipp=kp, arm_l=(-120, 30, 0), arm_r=(-120, -30, 0))
    fig("bo", (1.6, 1.3, 0), "worried" if t < a else "smile", yaw=-110, arm_l=(-70, 0, 0), arm_r=(-70, 0, 0))
    pl = (-2.6, 2.2, 0)
    fig("lily", pl, mund(nr, t, "smile") if t > a else "smile", yaw=30, arm_r=(-120, -10, 0))
    box(welt(pl, 30, (0.75, -0.5, 2.7)), (0.8, 0.06, 0.55), "#FAF4E2", bevel=0.02)
    text3d(str(n), welt(pl, 30, (0.75, -0.55, 2.62)), 0.36, "#C83832")
    kam(sc, (-0.6, -5.4, 1.8), (-0.4, 1.4, 1.5), lens=22, fokus=5.8, blende=3)

def s17(sc, t, nr):  # Sonntag 15 Uhr. Bong. Alle laufen los. Und ich falle. Schon wieder.
    see(sc)
    tb, tf = wz(nr, 3), wz(nr, 7)
    reihe = (("bo", -3.6), ("mayor", -2.2), ("granny", -0.8), ("mailman", 2.0), ("lily", 3.4), ("kid1", 4.8), ("kid2", -5.0))
    for i, (w, x) in enumerate(reihe):
        if t < tb: fig(w, (x, 0.6, 0), "smile", yaw=180)
        else:
            tt = t - tb; y = 0.6 + 1.6 * tt + 0.25 * tt * tt * (1 + 0.15 * i)
            laeufer(w, (x, y, 0), t, 180, "grin", ph=i)
    pe = (0.6, 0.6, 0)
    if t < tf: fig("eli", pe, "smile" if t < tb else "worried", yaw=180)
    else:
        u = clamp((t - tf) / 0.35)
        fig("eli", (pe[0], pe[1] - 0.4 * u, 0.3 * u), "schock", yaw=0, kipp=-90 * ease(u) * 0 + 90 * ease(u), arm_l=(-170, 0, 0), arm_r=(-170, 0, 0))
    if 0 <= t - tb < 0.7: text3d("BONG!", (-1.5, 0.0, 4.4), 0.6, "#FFE65A", extrude=0.04)
    kam(sc, (1.4, -6.4, 2.6), (0.0, 6.0, 1.6), lens=22, fokus=7.0, blende=4)

def s18(sc, t, nr):  # „Bye, Eli!“ ruft Bo. Er ist schon auf halbem Weg zur Insel.
    see(sc, start=False)
    fig("eli", (0.5, -1.2, 0.3), "worried", yaw=170, kipp=90, arm_l=(-170, 0, 0), arm_r=(-170, 0, 0))
    by = 20.0 + 1.0 * t
    laeufer("bo", (1.0, by, 0), t, 160, mund(nr, t, "grin"), arm_r=(-160 + 20 * math.sin(t * 12), -20, 0))
    for i, (w, x, y) in enumerate((("mayor", -2.0, 24), ("granny", 2.2, 27), ("mailman", -1.0, 30), ("lily", 1.2, 33))):
        laeufer(w, (x, y + t, 0), t, 180, "grin", ph=i)
    if t > wz(nr, 7): text3d("HALFWAY", (1.0, by, 4.6), 1.3, "#FFD23A", extrude=0.08)
    kam(sc, (-0.4, -5.6, 2.4), (0.6, 20.0, 1.6), lens=32, fokus=20.0, blende=6)

def s19(sc, t, nr):  # Dann hatte ich eine Idee. Zwei Finger in den Mund. Fweet.
    see(sc, start=False)
    pe = (0.0, 1.0, 0)
    ti, tf = wz(nr, 4), wz(nr, 12)
    if t < wz(nr, 5):
        fig("eli", pe, "smile" if t > ti else "worried", yaw=0)
        if t > ti: text3d("!", (0.7, 0.8, 2.9), 0.7, "#FFD23A", extrude=0.04)
    else:
        fig("eli", pe, "o" if t > tf - 0.1 else "grin", yaw=0, arm_r=PFEIF_R)
    pfiff((-0.3, 0.5, 3.2), t, tf - 0.05, 0.36)
    kam(sc, (0.2, -2.9, 2.3), (0.0, 1.0, 2.3), lens=30, fokus=3.9, blende=2.4, fill=200)

def s20(sc, t, nr):  # Das nächste Ding war Bo. Whoosh. Ich lande auf seinem Rücken.
    see(sc, start=False)
    tw = wz(nr, 5) - 0.05
    pb = renner("bo", t)
    pe = (0.0, 1.0, 0)
    laeufer("bo", pb, t, 180, "smile" if t < tw + 0.8 else "schock")
    ziel = welt(pb, 180, (0, 0.45, 0.95))
    for i, w in enumerate(("mayor", "granny")): laeufer(w, renner(w, t), t, 180, "grin", ph=i)
    if t < tw:
        fig("eli", pe, "o", yaw=160, arm_r=PFEIF_R)
        kam(sc, (2.2, -4.2, 2.4), (0.4, 8.0, 1.8), lens=26, fokus=5.0, blende=4)
    else:
        u = ease(clamp((t - tw) / 0.8))
        p, f = eli_flug(t, tw, 0.8, pe, ziel, 2.5)
        if f: huckepack(pb, 180, mund(nr, t, "grin"))
        if not f: kam(sc, (13.0, 5.0, 4.0), (1.0, 7.5, 2.2), lens=24, fokus=12.0, blende=6)
        else: kam(sc, (pb[0] + 6.5, pb[1] + 4.0, 3.0), (pb[0], pb[1], 2.4), lens=26, fokus=7.6, blende=5)

def s21(sc, t, nr):  # „Eli?!“ Fweet. Das nächste Ding war der Bürgermeister. Whoosh.
    see(sc, start=False)
    T = t + 2.8
    pb, pm = renner("bo", T), renner("mayor", T)
    tf, tw = wz(nr, 1), wz(nr, 9) - 0.1
    laeufer("bo", pb, T, 180 if t > tw else 150, mund(nr, t, "schock") if t < tf else "schock")
    laeufer("mayor", pm, T, 180, "smile" if t < tw + 0.6 else "schock", ph=1)
    ziel = welt(pm, 180, (0, 0.45, 0.95))
    if t < tw:
        huckepack(pb, 180, "o" if tf - 0.1 < t < tf + 0.5 else "grin", head_tilt=0)
        pfiff((pb[0] + 0.9, pb[1] - 0.6, 4.0), t, tf, 0.36)
        c = (pb[0], pb[1], 2.6)
    else:
        u = clamp((t - tw) / 0.6)
        a = welt(pb, 180, (0, 0.45, 0.95))
        p, f = eli_flug(t, tw, 0.6, a, ziel, 1.6)
        if f: huckepack(pm, 180, "grin")
        c = lerp3((pb[0], pb[1], 2.6), (pm[0], pm[1], 2.6), ease(u))
    kam(sc, (c[0] + 9.0, c[1] + 5.0, 4.0), (c[0], c[1], 2.8), lens=24, fokus=10.0, blende=5)

def s22(sc, t, nr):  # Kette von oben: Fweet, Granny. Fweet, Postbote. Fweet, Lily. „Hi, Eli.“ „Hi, Lily.“ (Konzept-Bild)
    see(sc, start=False)
    T = t + 5.2
    namen = ("mayor", "granny", "mailman", "lily")
    pos = {w: renner(w, T) for w in namen}
    for w in ("kid1", "kid2"): pass
    laeufer("kid1", (-4.0, 10 + 0.6 * T, 0), T, 180, "grin"); laeufer("kid2", (4.2, 13 + 0.6 * T, 0), T, 180, "grin", ph=2)
    laeufer("bo", renner("bo", T), T, 180, "schock")
    ts = [wz(nr, 0), wz(nr, 2), wz(nr, 5)]
    seg = 0
    for i, ti in enumerate(ts):
        if t >= ti: seg = i + 1
    for i, w in enumerate(namen):
        laeufer(w, pos[w], T, 180, ("schock" if i < seg else "grin") if w != "lily" else (mund(nr, t, "smile") if t > wz(nr, 7) else "smile"), ph=i)
    wirt = namen[seg]
    if seg == 0 or t > ts[seg - 1] + 0.45:
        huckepack(pos[wirt], 180, "grin" if wirt != "lily" else ("o" if t > wz(nr, 9) - 0.1 else "grin"))
        p_eli = welt(pos[wirt], 180, (0, 0.45, 0.95))
    else:
        a = welt(pos[namen[seg - 1]], 180, (0, 0.45, 0.95)); b = welt(pos[wirt], 180, (0, 0.45, 0.95))
        p_eli, f = eli_flug(t, ts[seg - 1], 0.45, a, b, 1.6)
    for i, ti in enumerate(ts):
        q = welt(pos[namen[i]], 180, (0.9, 0.0, 3.9)); pfiff(q, t, ti, 0.5)
    if t > wz(nr, 7) - 0.2:
        text3d("Hi, Eli.", (pos["lily"][0] + 1.8, pos["lily"][1], 3.4), 0.6, "#FFFFFF", rot=(50, 0, 0), extrude=0.04)
    if t > wz(nr, 9) - 0.1:
        text3d("Hi, Lily.", (pos["lily"][0] - 1.8, pos["lily"][1], 4.6), 0.6, "#FFD23A", rot=(50, 0, 0), extrude=0.04)
    cy = lerp(pos["mayor"][1], pos["lily"][1], ease(t / dauer(nr)))
    kam(sc, (5.0, cy - 7.0, 9.0), (0.0, cy + 1.0, 1.2), lens=26, fokus=11.5, blende=8)

def s23(sc, t, nr):  # Noch zehn Meter. Nur der Bäcker vor mir – Hand am Glockenseil.
    see(sc, start=False)
    T = t + 9.4
    pl = (0.6, IY - 11.0 + 0.6 * t, 0)
    laeufer("lily", pl, T, 180, "smile")
    huckepack(pl, 180, "worried")
    tb = wz(nr, 12)
    pb = (0.55, IY - 1.0, IZ)
    fig("baker", pb, "grin", yaw=200 if t < tb else 180, arm_r=(-150 if t > tb else -40, 15, 0))
    for sx in (-1, 1): pass
    if t < wz(nr, 4):
        box((3.5, IY - 6.0, 0.02), (0.06, 10.0, 0.02), "#FFD23A", bevel=0)
        text3d("10 m", (3.8, IY - 6.0, 1.0), 1.0, "#FFD23A", extrude=0.05)
    kam(sc, (6.5, IY - 16.0, 3.6), (0.4, IY - 4.0, 2.4), lens=26, fokus=13.0, blende=5)

def s24(sc, t, nr):  # Ich pfeife ein letztes Mal. Und das nächste Ding war … die Glocke.
    see(sc, start=False)
    a = wz(nr, 5)
    if t < a:
        pl = (0.6, IY - 9.0, 0)
        laeufer("lily", pl, t, 180, "smile")
        q = welt(pl, 180, (0, 0.45, 0.95))
        fig("eli", q, "o" if t > wz(nr, 1) - 0.1 else "grin", yaw=0, leg_l=(-70, 12, 0), leg_r=(-70, -12, 0), arm_r=PFEIF_R, arm_l=(-60, 20, 0))
        pfiff((q[0] + 0.9, q[1] - 0.5, q[2] + 3.0), t, wz(nr, 1), 0.4)
        kam(sc, (q[0] + 0.4, q[1] - 3.6, q[2] + 2.6), (q[0], q[1], q[2] + 2.3), lens=28, fokus=3.8, blende=2.6, fill=200)
    else:
        fig("baker", (1.5, IY - 0.9, IZ), "smile", yaw=230, arm_r=(-150, 30, 0))
        if t > wz(nr, 11) - 0.2:
            for k in range(6):
                a_ = t * 3 + k * 1.05
                funke((GLOCKE_P[0] + 0.75 * math.cos(a_), GLOCKE_P[1] - 0.5, GLOCKE_P[2] + 0.1 + 0.75 * math.sin(a_)), 0.07, "#FFE65A", 4)
        k = ease((t - a) / (dauer(nr) - a))
        kam(sc, (-1.4, IY - 6.5, 2.6), (0.2, IY - 0.2, lerp(2.0, 2.6, k)), lens=lerp(28, 40, k), fokus=6.4, blende=3, fill=250)

def s25(sc, t, nr):  # Whoosh. BONG! Ich läute sie. Mit dem Gesicht.
    tb = wz(nr, 1) - 0.1
    sw = 0 if t < tb else 26 * math.sin((t - tb) * 9) * math.exp(-(t - tb) * 1.5)
    see(sc, schwing=sw, start=False)
    a = (0.6, IY - 7.0, 0.95)
    ziel = (0.0, IY - 0.95, 0.4)
    if t < tb:
        p, f = eli_flug(t, 0.0, tb, a, ziel, 1.0)
        laeufer("lily", (-1.8, IY - 8.0 + 0.6 * t, 0), t, 180, "schock")
    else:
        a_ = math.radians(sw)
        fig("eli", (0.45 * math.sin(a_), ziel[1] - 0.1, ziel[2]), "schock" if t < wz(nr, 5) else "grin", yaw=180, arm_l=(-150, 30, 0), arm_r=(-150, -30, 0),
            leg_l=(20, 0, 0), leg_r=(-10, 0, 0))
        fig("lily", (-2.4, IY - 5.6, 0), "schock", yaw=160)
    fig("baker", (2.0, IY - 0.6, IZ), "schock" if t > tb else "smile", yaw=210, arm_r=(-30, 0, 0))
    if 0 <= t - tb < 0.9:
        text3d("BONG!", (GLOCKE_P[0] - 1.6, GLOCKE_P[1] - 0.6, GLOCKE_P[2] + 1.6), 0.6, "#FFE65A", extrude=0.04)
        for k in range(3):
            r_ = 0.7 + (t - tb) * 3 + k * 0.4
            bpy.ops.mesh.primitive_torus_add(location=(0, GLOCKE_P[1] - 0.4, GLOCKE_P[2]), major_radius=r_, minor_radius=0.03, rotation=(math.radians(90), 0, 0))
            bpy.context.object.data.materials.append(mat("#FFF4C0", 0.5, emit=2.0))
    if t > wz(nr, 6): sterne_kreis((0.0, IY - 1.5, 3.4), t, 5, 0.45)
    kam(sc, (3.2, IY - 7.5, 2.4), (0.2, IY - 0.6, 2.4), lens=26, fokus=7.5, blende=3, fill=300)

def s26(sc, t, nr):  # „Eli gewinnt!“ ruft der Bäcker. „Ein Jahr Kakao!“
    see(sc, start=False)
    pe, pb = (-0.4, IY - 2.4, IZ), (0.9, IY - 2.2, IZ)
    fig("baker", pb, mund(nr, t, "grin"), yaw=-30, arm_l=(-170, -10, 0), arm_r=(-60, 0, 0))
    fig("eli", pe, lach(t) if t > 0.5 else "grin", yaw=20, arm_r=(-175, 0, 0))
    tasse(welt(pb, -30, (0.75, -0.3, 1.0)), 1.1)
    for i, (w, x, y) in enumerate((("lily", -2.6, IY - 4.4), ("bo", 2.8, IY - 4.8), ("granny", -3.6, IY - 6.2), ("mayor", 3.8, IY - 6.6), ("mailman", -4.8, IY - 7.6))):
        fig(w, (x, y, 0.15 * abs(math.sin(t * 7 + i))), "grin", yaw=0, arm_l=(-160, 20, 0), arm_r=(-160, -20, 0))
    if t > wz(nr, 5): text3d("1 YEAR!", (0.3, IY - 2.8, 3.8), 0.5, "#FFD23A", extrude=0.04)
    kam(sc, (0.6, IY - 13.0, 2.8), (0.2, IY - 3.0, 2.0), lens=26, fokus=10.0, blende=4)

def s27(sc, t, nr):  # Also pfeife ich nach meiner ersten Tasse. Fweet. Whoosh. Laterne.
    see(sc, start=False)
    pe = (-0.8, IY - 2.6, IZ)
    tf = wz(nr, 7); tw = wz(nr, 8)
    ziel = oben_laterne(*LAT_I)
    if t < tw:
        fig("eli", pe, "o" if t > tf - 0.2 else mund(nr, t, "grin"), yaw=30, arm_r=PFEIF_R if t > tf - 0.4 else (0, 0, 0))
        pfiff((pe[0] - 0.9, pe[1] - 0.4, pe[2] + 2.9), t, tf - 0.1, 0.35)
    else:
        p, f = eli_flug(t, tw, 0.5, pe, (ziel[0], ziel[1] + 0.15, ziel[2] - 0.95), 1.5)
        if f:
            sitzt_oben("eli", ziel, "worried", yaw=0, arm_l=(-30, 40, 0), arm_r=(-30, -40, 0))
            text3d("LAMP POST.", (ziel[0] - 1.2, ziel[1] - 0.3, 5.6), 0.36, "#FFFFFF", extrude=0.03)
    fig("baker", (0.9, IY - 2.2, IZ), "smile" if t < tw else "schock", yaw=-30)
    kam(sc, (-0.6, IY - 11.0, 3.0), (0.8, IY - 1.2, 2.8), lens=24, fokus=10.0, blende=4)

def s28(sc, t, nr):  # „Eli! Get down from there!“ ruft Granny. Vom Eis aus.
    see(sc, start=False)
    ziel = oben_laterne(*LAT_I)
    sitzt_oben("eli", ziel, "worried", yaw=0)
    s_ = math.sin(t * 14)
    pg = (4.4, IY - 6.0, 0)
    fig("granny", pg, mund(nr, t, "worried"), yaw=-150 if t < wz(nr, 5) else -165, arm_r=(-160 + 15 * s_, -15, 0))
    if t < wz(nr, 5):
        kam(sc, (3.7, IY - 3.4, 2.0), (pg[0], pg[1], 2.4), lens=30, fokus=2.8, blende=2.6, fill=250)
    else:
        kam(sc, (8.4, IY - 11.0, 1.0), (3.4, IY - 2.0, 3.4), lens=22, fokus=8.0, blende=3)

def s29(sc, t, nr):  # Jetzt: alle pfeifen, die Tassen fliegen zu ihnen. Außer zu mir (oben auf der Laterne).
    see(sc, start=False)
    ziel = oben_laterne(*LAT_I)
    sitzt_oben("eli", ziel, mund(nr, t, "smile"), yaw=0)
    for i, (w, x, y) in enumerate((("granny", -3.4, IY - 6.0), ("mayor", -1.4, IY - 7.0), ("lily", 0.8, IY - 6.4), ("bo", 2.6, IY - 7.4), ("mailman", 4.2, IY - 6.2))):
        p = (x, y, 0)
        ti = 0.3 + 0.35 * i
        fig(w, p, "o" if 0 <= t - ti < 0.4 else "grin", yaw=10, arm_r=PFEIF_R if 0 <= t - ti < 0.5 else (-70, 0, 0))
        b, f = holen(t, ti + 0.15, 0.6, (TISCH_P[0] + 0.2 * i - 0.4, TISCH_P[1], IZ + 0.5), hand(p, 10, -70), 1.5)
        tasse(b, 0.8 if not f else 0.8)
    kam(sc, (0.8, IY - 16.0, 3.4), (0.4, IY - 3.0, 2.8), lens=24, fokus=12.0, blende=5)

def s30(sc, t, nr):  # Wenn ich pfeife, fliege ich. Also: Hörst du einen Pfiff – duck dich! Huss. Huss. Huss.
    see(sc, start=False)
    pe = (0.0, IY - 6.0, 0)
    tw, tf, td = wz(nr, 2), wz(nr, 3), wz(nr, 11)
    ziel = oben_laterne(*LAT_I)
    if t < tf:
        fig("eli", pe, "o" if t > tw - 0.2 else mund(nr, t, "grin"), yaw=-10, arm_r=PFEIF_R if t > tw - 0.4 else (0, 0, 0))
        pfiff((pe[0] + 0.9, pe[1] - 0.4, 3.0), t, tw - 0.1, 0.35)
        kam(sc, (0.4, pe[1] - 4.0, 2.0), (0.0, pe[1], 2.3), lens=26, fokus=4.0, blende=2.6, fill=200)
    else:
        u = ease(clamp((t - tf) / 1.2))
        p, f = eli_flug(t, tf, 0.6, pe, (ziel[0], ziel[1] + 0.15, ziel[2] - 0.95), 2.0)
        if f:
            sitzt_oben("eli", ziel, mund(nr, t, "grin"), yaw=0, arm_l=(-60, 40, 0) if t > td else (0, 0, 0))
        if t > td - 0.1: text3d("DUCK!", (ziel[0] + 0.2, ziel[1] - 0.8, 5.6 + 0.1 * math.sin(t * 6)), 0.6, "#FFD23A", extrude=0.05)
        kam(sc, (lerp(0.4, 3.4, u), lerp(pe[1] - 4.0, IY - 6.5, u), lerp(2.0, 4.4, u)), (lerp(0.0, ziel[0], u), lerp(pe[1], ziel[1], u), lerp(2.3, 4.5, u)),
            lens=26, fokus=lerp(4.0, 6.0, u), blende=3, fill=200)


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
