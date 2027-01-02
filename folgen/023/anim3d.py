"""Folge 23 – „Everybody's house follows them… except mine“. 30-fps-Animation in Blender (Look A, sonniger Wintervormittag, Marktplatz mit Stadtbaum, Snow Hill).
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
def walk(t, f=2.2, a=22):
    s_ = math.sin(t * f * 6.283)
    return dict(arm_l=(a * s_, 0, 0), arm_r=(-a * s_, 0, 0), leg_l=(-a * s_, 0, 0), leg_r=(a * s_, 0, 0))



# ---------------- Folge 23: Häuser auf Beinen, sonniger Wintervormittag
GOLD = "#E8B430"
MATTE = "#8A5A3A"

def _kind(o, root):
    o.parent = root; return o

def laufhaus(pos, yaw=0.0, pal=0, s=1.0, t=0.0, gang=0.0, f=2.0, hop=0.0, sitz=0.0, roll=0.0, tuer=0.0, zunge=False,
             augen=False, blick=(0.0, 0.0), traegt=None, ohr=0.0, stock=False, pitch=0.0, beine=None):
    """Haus auf vier Beinen. pos = Boden unter der Hausmitte, vorne = -y (gedreht um yaw).
    gang: Beinschwung (Grad), sitz 0..1, roll 0..1 (auf dem Rücken), tuer: Tür auf (Grad), zunge: Fußmatte hängt raus,
    augen: obere Fenster mit Pupillen (Elis Haus), traegt: None | 'stock' | 'laterne' | 'gold' (im Türmaul)."""
    W, D, Hb, L = 3.0, 2.6, 2.6, 1.0
    wand, dach = PAL_HAUS[pal % len(PAL_HAUS)]
    bpy.ops.object.empty_add(location=(0, 0, 0)); root = bpy.context.object
    ph = t * f * 6.283
    sw = gang * math.sin(ph)
    # Beine (Holzklötze mit heller Pfote)
    for (lx, ly, sg) in ((-1, -1, 1), (1, 1, 1), (1, -1, -1), (-1, 1, -1)):
        a = sw * sg
        if beine is not None: a = beine * (1 if ly < 0 else -1)
        if sitz and ly > 0: a = lerp(a, -75, sitz)
        if roll > 0.5: a = 25 * math.sin(t * 14 + lx + ly)
        top = (lx * W * 0.34, ly * D * 0.32, L + 0.1)
        o = hang(top, (0.5, 0.5, L + 0.1), "#7E5634", ang=(a, 0, 0), bevel=0.05); _kind(o, root)
    z0 = L
    b = box((0, 0, z0 + Hb / 2), (W, D, Hb), wand, bevel=0.08, tex="ziegel" if pal % 2 else "fein"); _kind(b, root)
    _kind(box((0, 0, z0 + Hb + 0.15), (W + 0.4, D + 0.4, 0.3), dach, bevel=0.06), root)
    _kind(box((0, 0, z0 + Hb + 0.36), (W + 0.42, D + 0.42, 0.14), SCHNEE, bevel=0.06, rough=0.95), root)
    _kind(box((W * 0.28, D * 0.15, z0 + Hb + 0.75), (0.5, 0.5, 0.8), "#A8553A", bevel=0.03, tex="ziegel"), root)
    for sx in (-1, 1):
        wx = sx * W * 0.25; wzp = z0 + Hb * 0.66
        _kind(box((wx, -D / 2 - 0.02, wzp), (0.86, 0.1, 0.8), "#FFFFFF", bevel=0.03), root)
        _kind(box((wx, -D / 2 - 0.06, wzp), (0.7, 0.06, 0.64), "#8FCBF2", bevel=0.02, rough=0.08), root)
        if augen:
            px, pz = clamp(blick[0], -1, 1) * 0.16, clamp(blick[1], -1, 1) * 0.14
            _kind(box((wx + px, -D / 2 - 0.1, wzp + pz), (0.3, 0.04, 0.34), "#1E1E26", bevel=0.05), root)
            _kind(box((wx + px + 0.07, -D / 2 - 0.125, wzp + pz + 0.08), (0.08, 0.02, 0.08), "#FFFFFF", bevel=0.01), root)
        if ohr is not None and augen:
            e = hang((sx * (W / 2 + 0.05), -0.35, z0 + Hb + 0.25), (0.14, 0.9, 1.0), dach, ang=(0, -sx * (12 + ohr), 0), bevel=0.04)
            _kind(e, root)
    # Tür (Maul) mit Scharnier links
    bpy.ops.object.empty_add(location=(-0.45, -D / 2 - 0.05, z0 + 0.62)); hinge = bpy.context.object; hinge.parent = root
    hinge.rotation_euler = (0, 0, math.radians(-abs(tuer)))
    d = box((0.45, 0, 0), (0.9, 0.12, 1.2), "#6B4A36", bevel=0.04, tex="holz"); d.parent = hinge
    _kind(box((0, -D / 2 + 0.02, z0 + 0.62), (0.86, 0.05, 1.16), "#2A1E18", bevel=0), root)   # dunkles Inneres
    kn = box((0.75, -0.08, 0.0), (0.1, 0.06, 0.1), "#E0A630", bevel=0.02); kn.parent = hinge
    if zunge:
        _kind(hang((0, -D / 2 - 0.1, z0 + 0.08), (0.9, 0.1, 0.75), MATTE, ang=(-30, 0, 0), bevel=0.03), root)
    if traegt == "gold":
        _kind(box((0, -D / 2 - 0.55, z0 + 0.45), (1.5, 1.0, 0.08), GOLD, bevel=0.03, rough=0.25), root)
        tx = text3d("WELCOME", (0, -D / 2 - 0.72, z0 + 0.5), 0.2, "#7A4A10", rot=(0, 0, 0)); _kind(tx, root)
    elif traegt == "stock":
        _kind(box((0, -D / 2 - 0.25, z0 + 0.4), (2.2, 0.16, 0.16), "#8A6038", bevel=0.05, tex="holz"), root)
    elif traegt == "laterne":
        _kind(box((0, -D / 2 - 0.25, z0 + 0.4), (5.0, 0.18, 0.18), "#2F3440", bevel=0.04), root)
        _kind(box((2.6, -D / 2 - 0.25, z0 + 0.55), (0.5, 0.5, 0.5), "#FFF3C4", bevel=0.05, rough=0.2), root)
    if stock:   # Spazierstock
        _kind(box((-W * 0.5 - 0.35, -D * 0.3, 0.9), (0.1, 0.1, 1.8), "#5A3A22", bevel=0.03, tex="holz"), root)
        _kind(box((-W * 0.5 - 0.2, -D * 0.3, 1.8), (0.4, 0.1, 0.1), "#5A3A22", bevel=0.03), root)
    # Pose
    bob = (0.08 * abs(math.sin(ph)) if gang else 0.0) + hop
    zex = bob - 0.35 * sitz + ((W / 2 + 0.2) * math.sin(math.pi * clamp(roll)) + (L + Hb + 0.5) * ease(roll)) if roll else bob - 0.35 * sitz
    root.location = (pos[0], pos[1], (pos[2] if len(pos) > 2 else 0.0) + zex * s)
    root.rotation_euler = (math.radians(pitch - 6 * sitz), math.radians(180 * clamp(roll)), math.radians(yaw))
    root.scale = (s, s, s)
    return root

def maul(pos, yaw, s=1.0, hop=0.0):
    return welt(pos, yaw, (0, -1.6 * s, (1.5 + hop) * s))

def hinter(p, yaw, d):
    """Punkt d Meter hinter einer Figur."""
    v = vorne(yaw); return (p[0] - v[0] * d, p[1] - v[1] * d, 0)

def fussmatte(p, yaw=0.0, gold=True, s=1.0, kipp=0.0):
    box(p, (1.5 * s, 1.0 * s, 0.08 * s), GOLD if gold else MATTE, bevel=0.03, rough=0.25, rot=(math.radians(kipp), 0, math.radians(yaw)))
    text3d("WELCOME", (p[0], p[1], p[2] + 0.05 * s), 0.2 * s, "#7A4A10" if gold else "#F4E2C0", rot=(kipp, 0, yaw))

def wind(t, c, n=10, seed=1, b=6.0):
    rr = random.Random(seed)
    for _ in range(n):
        y, z, ph = c[1] + rr.uniform(-2, 2), c[2] + rr.uniform(-2, 3), rr.random()
        x = c[0] - b + ((t * 1.6 + ph) % 1.0) * 2 * b
        for j in range(8): funke((x - j * 0.18, y, z + 0.15 * math.sin(x + j * 0.3)), 0.035, "#FFFFFF", 1.5)

def staub(p, u, n=8, seed=1):
    wolke_schnee(p, u, n=n, r=0.7, seed=seed)

def glitzer(t, c, n=14, b=8.0, seed=3):
    rr = random.Random(seed)
    for _ in range(n):
        p = (c[0] + rr.uniform(-b, b), c[1] + rr.uniform(-b * 0.4, b * 0.6), 0.05)
        if math.sin(t * 5 + rr.random() * 6) > 0.6: funke(p, 0.04, "#FFFFFF", 6)

# ---- Marktplatz mit Stadtbaum + Snow Hill
BAUM = (0.0, 12.0)
HUEGEL = (0.0, 72.0, -30.0, 52.0)   # Kugel-Mitte + Radius
def huegel_z(x, y):
    cx, cy, cz, r = HUEGEL; dx = (x - cx) / 1.6; dd = r * r - dx * dx - (y - cy) ** 2
    return max(0.0, cz + math.sqrt(dd)) if dd > 0 else 0.0

def tanne_h(x, y, s=1.0):
    z = huegel_z(x, y) - 0.3
    cyl((x, y, z + 0.5 * s), 0.16 * s, 1.0 * s, "#6A4A30", verts=10)
    for (zz, r) in ((1.4, 1.2), (2.3, 0.95), (3.1, 0.68)):
        cone((x, y, z + zz * s), r * s, 1.3 * s, "#2E7A50", verts=12)
        cone((x, y, z + (zz + 0.32) * s), r * 0.62 * s, 0.7 * s, SCHNEE, verts=12)

def snowhill():
    cx, cy, cz, r = HUEGEL
    _kugel((cx, cy, cz), r, SCHNEE, sc=(1.6, 1, 1), rough=0.95, seg=48)
    for (x, y, s_) in ((-14, 44, 2.0), (-9, 54, 2.2), (-24, 50, 2.4), (-7, 38, 1.6), (-16, 62, 2.4), (-6, 66, 2.2),
                       (34, 44, 2.4), (30, 56, 2.4), (9, 34, 1.6)):
        tanne_h(x, y, s_)
    box((8.0, 28.0, 1.2), (0.2, 0.2, 2.4), "#7E5634", bevel=0.03, tex="holz")
    box((8.0, 27.9, 2.4), (4.2, 0.14, 1.1), "#FAF4E2", bevel=0.04)
    text3d("SNOW HILL", (8.0, 27.8, 2.4), 0.6, "#2E5D9E", extrude=0.02)

def platz(sc, baum=True, huegel=True, rathaus=True):
    tag(sc)
    box((0, 0, -0.1), (160, 160, 0.2), SCHNEE, bevel=0, rough=0.95)
    box((0, 4.0, -0.005), (22, 22, 0.02), "#BFB5A8", bevel=0, tex="stein")
    if baum: tanne(BAUM[0], BAUM[1], 3.2, lichter=False)
    for i, x in enumerate((-12.5, -19.0, 12.5, 19.0)):
        hh = 6.5 + (i % 2) * 1.0; haus2(x, 17.0, 6.0, hh, pal=i + 1, garage=False); schnee_dach(x, 17.0, 6.0, hh)
    if rathaus:
        box((0, 21.5, 4.5), (12, 6, 9), "#E8DCC8", bevel=0.08, tex="ziegel")
        box((0, 21.5, 9.2), (12.6, 6.6, 0.4), "#8A5A4A", bevel=0.06); box((0, 21.5, 9.5), (12.7, 6.7, 0.25), SCHNEE, bevel=0.1, rough=0.95)
        text3d("TOWN HALL", (0, 18.42, 7.6), 0.6, "#6A3A28", extrude=0.02)
    for x in (-7.2, 7.2): laterne2(x, 5.0)
    if huegel: snowhill()

def buehne(x, y):
    box((x, y, 0.35), (5.0, 2.6, 0.7), "#966440", bevel=0.05, tex="holz")
    for i in range(6): box((x - 2.1 + i * 0.84, y - 1.32, 0.55), (0.84, 0.06, 0.3), "#E8463C" if i % 2 else "#FFFFFF", bevel=0.01)

def plakat(x, y, z, w=2.8, h=3.2):
    box((x, y, z), (w, 0.08, h), "#FAF4E2", bevel=0.03, rough=0.8)
    text3d("THE BIG", (x, y - 0.06, z + 1.15), 0.3, "#3E6FC2")
    text3d("HOUSE", (x, y - 0.06, z + 0.68), 0.55, "#C83832")
    text3d("SHOW", (x, y - 0.06, z + 0.15), 0.55, "#C83832")
    text3d("SUNDAY NOON", (x, y - 0.06, z - 0.45), 0.26, "#342830")
    text3d("ON THE SQUARE", (x, y - 0.06, z - 0.8), 0.2, "#2E7A50")
    box((x, y - 0.05, z - 1.25), (0.9, 0.04, 0.35), GOLD, bevel=0.02)

def schule(x, y):
    box((x, y, 3.5), (12, 6, 7), "#F2D6A8", bevel=0.08, tex="ziegel")
    box((x, y, 7.2), (12.6, 6.6, 0.4), "#3F7FD6", bevel=0.06); box((x, y, 7.5), (12.7, 6.7, 0.25), SCHNEE, bevel=0.1, rough=0.95)
    text3d("SCHOOL", (x, y - 3.08, 6.1), 0.7, "#2E4A7A", extrude=0.02)
    for i in range(3):
        box((x - 4 + 4 * i, y - 3.02, 3.2), (2.6, 0.12, 1.8), "#FFFFFF", bevel=0.04)
        box((x - 4 + 4 * i, y - 3.08, 3.2), (2.3, 0.06, 1.55), "#8FCBF2", bevel=0.03, rough=0.08)

def garten(x, y):
    """Grannys Vorgarten: Zaun, Schneemann, Vogelhaus."""
    for i in range(11):
        box((x - 5 + i, y - 3.5, 0.5), (0.16, 0.12, 1.0), "#FFFFFF", bevel=0.03)
    box((x, y - 3.5, 0.75), (10.2, 0.08, 0.12), "#FFFFFF", bevel=0.02)
    box((x, y - 3.5, 0.35), (10.2, 0.08, 0.12), "#FFFFFF", bevel=0.02)
    schneemann((x - 3.5, y - 1.0, 0), 0.8)
    for dx in (2.8, 3.6, 4.2): busch(x + dx, y - 2.6, 0.45, "#3F8A4D")

def briefkasten(x, y):
    box((x, y, 0.55), (0.12, 0.12, 1.1), "#5A3A22", bevel=0.02, tex="holz")
    box((x, y, 1.2), (0.45, 0.7, 0.4), "#3E6FC2", bevel=0.08)

def leere_strasse(sc, seed=3, x0=-24, x1=24):
    """Straße ohne Häuser: nur Fundamente, Briefkästen, Tannen – die Häuser sind mit ihren Leuten unterwegs."""
    tag(sc)
    random.seed(seed)
    winterstrasse(x1 - x0 + 40)
    x = x0; i = 0
    while x < x1:
        w = random.choice((5.5, 6.0, 6.5)); cx = x + w / 2
        box((cx, 7.5, 0.06), (w, 5, 0.14), "#A8A29A", bevel=0.04, tex="stein")
        box((cx, 7.5, 0.16), (w - 0.3, 4.7, 0.06), SCHNEE, bevel=0.03, rough=0.95)
        briefkasten(cx - w * 0.35, 3.4)
        if i % 2 == 0: tanne(cx + w / 2 + 2.2, 6.0, 1.2 + random.random() * 0.4, lichter=False)
        else: busch(cx + w / 2 + 1.0, 8.0, 0.7, "#3F8A4D")
        for k in range(int(w)): box((x + 0.5 + k, 10.2, 0.45), (0.14, 0.1, 0.9), "#FFFFFF", bevel=0.02)
        x += w + 3.0; i += 1
    for lx in (-14, 12, -28, 26): laterne2(lx, -1.6)
    for (hx, hs) in ((-30, 14), (-6, 18), (22, 15)):
        _kugel((hx, 60, -hs * 0.6), hs * 1.6, "#E2E8F2", sc=(1.6, 1, 0.55), rough=0.95, seg=32)
    for (cx, cy, cz, s_) in ((-26, 80, 30, 3.0), (8, 90, 38, 3.6), (30, 80, 26, 2.6)):
        wolke(cx, cy, cz, s_)

def garten_szene(sc):
    tag(sc)
    winterstrasse(80)
    garten(0.0, 7.0)
    laufhaus((-3.6, 10.5, 0), 0, pal=4, sitz=1.0)
    tanne(-9.0, 8.0, 1.5, lichter=False); tanne(9.5, 9.0, 1.7, lichter=False)
    for (hx, hs) in ((-30, 14), (-6, 18), (22, 15)):
        _kugel((hx, 60, -hs * 0.6), hs * 1.6, "#E2E8F2", sc=(1.6, 1, 0.55), rough=0.95, seg=32)
    for (cx, cy, cz, s_) in ((-26, 80, 30, 3.0), (8, 90, 38, 3.6), (30, 80, 26, 2.6)):
        wolke(cx, cy, cz, s_)

def menge(t, wer, yaw=0.0, face="o", hops=True, arme=True):
    for i, (w, x, y) in enumerate(wer):
        z = 0.12 * abs(math.sin(t * 6 + i)) if hops else 0.0
        kw = dict(arm_l=(-160, 20, 0), arm_r=(-160, -20, 0)) if arme else {}
        fig(w, (x, y, z), face, yaw=yaw, **kw)

def bogen(t, c, r, w=1.0, ph=0.0):
    """Kreisbahn: Punkt + Blickrichtung (yaw) beim Laufen gegen den Uhrzeigersinn."""
    a = t * w + ph; p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a), 0)
    return p, math.degrees(a)   # vorne = Tangente

ELI_PAL = 1   # Elis Haus: Pfirsich + rotes Dach
# Reihe auf dem Platz: (wer, x, pal)
REIHE = (("granny", -8.4, 4), ("bo", -4.2, 3), ("mailman", 4.2, 2), ("baker", 8.4, 5))

# ---------------- Szenen: f(sc, t, nr)
def geh(t, t0, x0, v, y, yaw=90):
    x = x0 + v * max(0.0, t - t0); return (x, y, 0)

def s1(sc, t, nr):   # Straße: alle Häuser laufen hinter ihren Leuten her. Außer meins.
    leere_strasse(sc, seed=3)
    pg = geh(t, 0, -3.4, 0.9, 0.6)
    fig("granny", pg, "smile", yaw=90, **walk(t, 1.2, 18))
    laufhaus(hinter(pg, 90, 2.9), 90, pal=4, t=t, gang=20, f=1.2)
    pm = geh(t, 0, -4.0, 0.9, 3.6)
    fig("mailman", pm, "smile", yaw=90, **walk(t, 1.2, 18))
    laufhaus(hinter(pm, 90, 2.9), 90, pal=2, t=t + 0.3, gang=20, f=1.2)
    pe = (1.9, -0.8, 0)
    te = wz(nr, 10)
    fig("eli", pe, "worried" if t > te + 0.4 else "smile", yaw=-15)
    if t > te:
        u = clamp((t - te) / 0.5)
        q, _ = flug(t, te, 0.5, (7.0, 3.0, 0), (2.4, 2.4, 0), 2.5)
        laufhaus(q, -40 + 20 * math.sin(t * 6), pal=ELI_PAL, t=t, hop=0.5 * abs(math.sin(t * 7)) if u >= 1 else 0, tuer=30 * abs(math.sin(t * 9)),
                 zunge=True, augen=True, blick=(-1, 0), ohr=20 * abs(math.sin(t * 7)), beine=30 if u < 1 else None)
    k = ease(t / dauer(nr))
    kam(sc, (0.0, -8.6 + 0.8 * k, 2.3), (0.0, 1.5, 2.4), lens=22, fokus=9.0, blende=5)


def court():
    box((0.6, 1.2, 0.06), (14, 9, 0.08), "#C8623A", bevel=0, rough=0.6, tex="asphalt")

def dribbel(t, f=3.3):
    c = abs(math.cos(((t * f) % 1.0) * math.pi)); return c

def s2(sc, t, nr):   # Huss. Huss. Huss. – Eli dribbelt, sein Haus hüpft im Takt
    leere_strasse(sc, seed=5)
    court()
    c = dribbel(t); bz = 0.25 + 0.95 * c; ar = -40 - 30 * c
    pe = (-0.9, 0.4, 0.1)
    figur("eli", (pe[0], pe[1], 0.1 + 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(pe[0] + 0.55, pe[1] - 0.35, bz + 0.1)
    laufhaus((2.2, 3.0, 0.1), -25, pal=ELI_PAL, t=t, hop=0.7 * c, tuer=25 * c, zunge=True, augen=True, blick=(-1, -0.6 + c),
             ohr=25 * c, beine=-20 * c)
    dx, dz = wackel(t, 0.04)
    kam(sc, (0.6 + dx, -6.6, 2.5 + dz), (0.6, 1.2, 2.6), lens=22, fokus=6.6, blende=3, fill=200)

def s3(sc, t, nr):   # Dein Haus läuft direkt hinter dir. Auf vier kleinen Beinen. Stampf, stampf, stampf.
    leere_strasse(sc, seed=7)
    pb = geh(t, 0, -1.2, 0.7, 0.6)
    fig("bo", pb, mund(nr, t, "smile"), yaw=90, **walk(t, 1.3, 18))
    ph_ = hinter(pb, 90, 2.8)
    laufhaus(ph_, 90, pal=3, t=t, gang=24, f=1.3)
    nah = t > wz(nr, 8)
    for k in (12, 13, 14):
        u = (t - wz(nr, k)) / 0.5
        if 0 <= u < 1: staub((ph_[0] + (0.9 if k % 2 else -0.9), ph_[1] - 0.9, 0.1), u, seed=k)
    if not nah:
        kam(sc, (pb[0] - 1.5, -8.4, 2.4), (pb[0] - 1.6, 1.2, 2.2), lens=22, fokus=9.0, blende=4)
    else:
        kam(sc, (ph_[0] + 0.6, -3.2, 0.7), (ph_[0], 0.6, 1.0), lens=22, fokus=3.6, blende=2.4, fill=200)

def s4(sc, t, nr):   # Granny Rue läuft zur Bäckerei. Ihr Haus hinter ihr. Ganz langsam. Kaputte Knie.
    leere_strasse(sc, seed=9)
    baeckerei(4.5, 7.0)
    pg = geh(t, 0, -1.8, 0.55, 1.2)
    fig("granny", pg, mund(nr, t, "smile") if t < wz(nr, 6) else "smile", yaw=90, **walk(t, 1.0, 14))
    knie = t > wz(nr, 13)
    ph_ = hinter(pg, 90, 3.0 + 0.35 * t)
    laufhaus(ph_, 90, pal=4, t=t, gang=10, f=0.6, stock=True, beine=(8 * math.sin(t * 40)) if knie else None)
    if knie: schweiss((ph_[0] + 1.6, ph_[1] - 0.5, 4.4), t, 4)
    kam(sc, (-1.6, -8.8, 2.4), (-1.8, 2.0, 2.6), lens=22, fokus=10.0, blende=4)

def brief(p): box(p, (0.5, 0.06, 0.34), "#FAF4E2", bevel=0.02)

def s5(sc, t, nr):   # Der Postbote läuft nie. Er steht still. Die Häuser kommen zu ihm.
    leere_strasse(sc, seed=11)
    pm = (1.9, 0.6, 0)
    fig("mailman", pm, mund(nr, t, "smile"), yaw=-90, arm_r=(-80, 0, 0))
    box(welt(pm, -90, (0.55, 0.1, 1.1)), (0.3, 0.7, 0.6), "#7A5A3A", bevel=0.04)
    tk = wz(nr, 9)
    for i in range(3):
        x_ziel = 0.0 - 3.6 * i
        u = ease((t - 0.3 * i) / 2.4)
        x = lerp(x_ziel - 7.0, x_ziel, u)
        laufhaus((x, 0.9, 0), 90, pal=(2, 4, 5)[i], t=t + i * 0.4, gang=22 * (1 - u) + 2, f=1.3, tuer=40 if (i == 0 and u > 0.9) else 0)
    if t > tk + 1.0:
        q, fertig = flug(t, tk + 1.0, 0.4, welt(pm, -90, (0.3, -0.4, 1.5)), (1.0, 0.5, 1.9), 0.4)
        if not fertig: brief(q)
    kam(sc, (0.0, -8.6, 2.6), (0.2, 1.2, 2.2), lens=20, fokus=9.5, blende=4)

def s6(sc, t, nr):   # Der Bürgermeister joggt. Sein Haus ist so groß, dass keiner zur Arbeit fahren kann.
    leere_strasse(sc, seed=13, x0=-40, x1=40)
    pm = geh(t, 0, -4.0, 1.6, -5.2)
    fig("mayor", (pm[0], pm[1], 0.08 * abs(math.sin(t * 12))), "worried", yaw=90, **walk(t, 2.4, 35))
    schweiss(nase(pm, 90), t, 3)
    ph_ = hinter(pm, 90, 6.6)
    laufhaus((ph_[0], -6.0, 0), 90, pal=0, s=2.6, t=t, gang=16, f=1.2)
    for i, dx in enumerate((-7.5, -13.0)):
        x = ph_[0] + dx
        auto(x, -6.0, ("#E2463C", "#3A7BE0")[i])
        if t > wz(nr, 9) and (t * 3 + i) % 1.0 < 0.6: zahl("HONK!", (x, -6.0, 3.0), 0.6, "#E8463C")
    kam(sc, (pm[0] + 5.0, -17.0, 1.6), (pm[0] - 4.0, -5.5, 5.0), lens=20, fokus=14.0, blende=8)

def s7(sc, t, nr):   # Bos Haus folgt ihm zur Schule. Es wartet vor dem Fenster. Die Lehrerin hasst es.
    leere_strasse(sc, seed=15)
    schule(0.0, 8.0)
    td = wz(nr, 6)
    if t < td:
        u = ease(t / td); pb = (lerp(-5.0, -0.3, u), lerp(0.6, 4.6, u), 0)
        fig("bo", pb, "smile", yaw=lerp(60, 0, u) + 180 * 0, **walk(t, 1.4, 18))
        laufhaus(hinter(pb, 40, 3.0), 40, pal=3, t=t, gang=20, f=1.4)
    else:
        laufhaus((-4.0, 3.0, 0), 165, pal=3, t=t, sitz=1.0)
    if t > wz(nr, 11):
        k = ease((t - wz(nr, 11)) / 0.3)
        box((1.6, 4.9, 1.6), (3.4 * k + 0.01, 0.1, 1.2 * k + 0.01), "#FFFFFF", bevel=0.04)
        if k > 0.9:
            text3d("NO HOUSES!", (1.6, 4.82, 1.6), 0.42, "#C83832", extrude=0.02)
    kam(sc, (0.0, -8.0, 2.8), (-1.4, 4.0, 2.6), lens=20, fokus=10.5, blende=5)

def s8(sc, t, nr):   # Häuser sind höflich. In einer Reihe. Sie sitzen bei „Sitz“. Und sie rennen nie.
    leere_strasse(sc, seed=17)
    ts = wz(nr, 15)
    for i, (w, pal) in enumerate((("baker", 5), ("kid1", 2), ("kid2", 0))):
        x0 = -1.2 + 6.2 * i - 12.0
        stopp = min(t, ts)
        p = (x0 + 1.0 * stopp, 0.8, 0)
        geht = t < ts
        fig(w, p, "o" if abs(t - ts) < 0.5 else "smile", yaw=90 if geht else 0, **(walk(t, 1.3, 18) if geht else {}))
        laufhaus(hinter(p, 90, 2.8), 90, pal=pal, t=t, gang=18 if geht else 0, f=1.3, sitz=ease((t - ts) / 0.4) if t > ts else 0)
    if t > wz(nr, 18): text3d("NEVER RUN.", (-6.0, 0.8, 5.4), 0.8, "#2E5D9E", rot=(90, 0, 50), extrude=0.04)
    kam(sc, (4.0, -7.5, 3.2), (-7.0, 1.0, 2.0), lens=20, fokus=12.0, blende=6)

def s9(sc, t, nr):   # Dann bin da ich, Eli. Mein Haus folgt mir nicht. Es benimmt sich wie ein Welpe.
    leere_strasse(sc, seed=19)
    pe = (0.0, 0.6, 0)
    fig("eli", pe, mund(nr, t, "smile") if t < wz(nr, 6) else "worried", yaw=0)
    q, y_ = bogen(t, (0.0, 3.2), 3.0, w=2.2, ph=-0.6)
    laufhaus(q, y_ + 180, pal=ELI_PAL, t=t, gang=30, f=2.6, hop=0.25 * abs(math.sin(t * 9)), tuer=30 * abs(math.sin(t * 11)),
             zunge=True, augen=True, blick=(0, 0.3), ohr=25 * abs(math.sin(t * 9)))
    if t > wz(nr, 13): herz((0.0, 3.0, 5.4 + 0.1 * math.sin(t * 6)), 0.3)
    kam(sc, (0.0, -7.4, 2.6), (0.0, 2.2, 2.6), lens=22, fokus=8.0, blende=4)

def s10(sc, t, nr):  # Es springt. Es wedelt mit der Haustür. Und es apportiert.
    leere_strasse(sc, seed=21)
    pe = (-1.4, 0.2, 0)
    t1, t2 = wz(nr, 2), wz(nr, 7)
    if t < t1:
        fig("eli", pe, "o", yaw=20)
        laufhaus((0.8, 2.2, 0), -20, pal=ELI_PAL, t=t, hop=1.6 * math.sin(math.pi * clamp(t / t1)), zunge=True, augen=True, blick=(-1, 0.5),
                 ohr=40, beine=-30)
    elif t < t2:
        fig("eli", pe, "smile", yaw=20)
        laufhaus((0.8, 2.2, 0), -20, pal=ELI_PAL, t=t, tuer=55 * abs(math.sin(t * 12)), zunge=True, augen=True, blick=(-1, 0), ohr=10)
    else:
        fig("eli", pe, "grin", yaw=20)
        u = clamp((t - t2) / 0.8)
        laufhaus((lerp(6.0, 1.4, u), 2.4, 0), -70, pal=ELI_PAL, t=t, gang=30 * (1 - u) + 4, f=2.6, augen=True, blick=(-1, 0), traegt="stock", ohr=15)
    kam(sc, (0.0, -6.8, 2.4), (-0.1, 1.6, 2.5), lens=22, fokus=7.0, blende=3.5, fill=200)

def s11(sc, t, nr):  # Letzte Woche warf ich einen Stock. Es brachte eine Laterne zurück.
    leere_strasse(sc, seed=23)
    pe = (-1.8, 0.4, 0)
    tw, tb = wz(nr, 3), wz(nr, 7)
    fig("eli", pe, "schock" if t > wz(nr, 10) else ("grin" if t < tb else "smile"), yaw=30,
        arm_r=(-150, 0, 0) if tw < t < tw + 0.35 else (0, 0, 0))
    if tw < t < tb:
        q, fertig = flug(t, tw + 0.1, 0.8, (-1.2, 0.2, 2.6), (9.0, 4.0, 0.2), 3.0)
        if not fertig: box(q, (1.0, 0.12, 0.12), "#8A6038", bevel=0.04, rot=(0, t * 10, 0), tex="holz")
    if t > tb:
        u = clamp((t - tb) / 0.9)
        laufhaus((lerp(8.0, 1.4, u), 2.2, 0), -60 + 30 * u, pal=ELI_PAL, t=t, gang=30 * (1 - u) + 3, f=2.6, augen=True, blick=(-1, 0), traegt="laterne",
                 ohr=15, tuer=10)
    kam(sc, (0.4, -7.2, 2.4), (0.3, 1.6, 2.6), lens=20, fokus=7.6, blende=4)

def s12(sc, t, nr):  # „Eli! Dein Haus ist schon wieder in meinem Garten!“ ruft Granny. Jeden Morgen.
    garten_szene(sc)
    laufhaus((1.4, 5.6, 0.15), -15, pal=ELI_PAL, t=t, sitz=1.0, zunge=True, augen=True, blick=(-1, -0.2), tuer=15 * abs(math.sin(t * 8)), ohr=10)
    pg, pe = (-1.8, 2.2, 0), (2.6, 1.2, 0)
    fig("granny", pg, mund(nr, t, "worried"), yaw=30, arm_r=(-160 + 15 * math.sin(t * 14), -15, 0))
    fig("eli", pe, "worried", yaw=-30, arm_r=(-100, 0, 0))
    kam(sc, (0.6, -6.8, 2.6), (0.4, 3.4, 2.8), lens=20, fokus=8.0, blende=4)

def s13(sc, t, nr):  # Der Bürgermeister hängt ein Plakat auf. Die große Haus-Show. Sonntag, 12 Uhr, auf dem Platz.
    platz(sc)
    pm = (-1.6, 2.6, 0)
    u = ease(t / max(0.3, wz(nr, 6)))
    fig("mayor", pm, mund(nr, t, "grin"), yaw=20, arm_r=(-110 + 10 * (1 - u), 0, 0))
    laufhaus((-3.6, 6.4, 0), 10, pal=0, s=1.5, t=t, sitz=1.0)
    plakat(0.6, 3.0, lerp(0.8, 2.3, u))
    for x in (-0.8, 2.0): box((x, 3.05, 1.0), (0.12, 0.12, 2.0), "#7E5634", bevel=0.03, tex="holz")
    kam(sc, (0.2, -4.0, 2.2), (0.2, 3.0, 2.4), lens=24, fokus=6.8, blende=3, fill=200)

def s14(sc, t, nr):  # „Das bravste Haus gewinnt die goldene Fußmatte!“
    platz(sc)
    pm = (0.0, 3.0, 0)
    fig("mayor", pm, mund(nr, t, "grin"), yaw=0, arm_l=(-165, 18, 0), arm_r=(-165, -18, 0))
    hp = (0.0, 2.75, 4.35 + 0.05 * math.sin(t * 5))
    fussmatte(hp, 0, gold=True, kipp=80)
    if t > wz(nr, 5): funkeln((hp[0], hp[1] - 0.2, hp[2]), t, 8, 1.0)
    laufhaus((-0.2, 7.2, 0), 0, pal=0, s=1.5, t=t, sitz=1.0)
    menge(t, (("granny", -2.6, -0.2), ("bo", -1.5, -0.8), ("kid1", 1.6, -0.8), ("baker", 2.8, -0.2)), yaw=180, face="smile", hops=False, arme=False)
    kam(sc, (0.0, -7.4, 3.0), (0.0, 3.0, 3.2), lens=20, fokus=10.0, blende=5)

def s15(sc, t, nr):  # Problem ist: Mein Haus hat sich noch nie benommen. Nicht ein Mal.
    leere_strasse(sc, seed=27)
    pe = (-1.2, 0.2, 0)
    fig("eli", pe, "worried", yaw=-10, arm_l=(-140, 30, 0) if t > wz(nr, 7) else (0, 0, 0), arm_r=(-140, -30, 0) if t > wz(nr, 7) else (0, 0, 0))
    laufhaus((1.8, 3.4, 0), 20, pal=ELI_PAL, t=t, roll=1.0, zunge=True, augen=True, blick=(0, 1), ohr=0)
    for k in range(3): staub((1.8 + 2 * math.sin(k * 2.1), 3.0, 0.2), ((t * 1.5 + k / 3) % 1.0), seed=k)
    kam(sc, (0.0, -6.6, 2.4), (0.2, 1.8, 2.3), lens=22, fokus=7.0, blende=3.5, fill=200)

def bett(p, rot=0.0):
    box(p, (1.0, 2.0, 0.35), "#C8A070", bevel=0.05, rot=(rot, 0, 0), tex="holz")
    box((p[0], p[1], p[2] + 0.22), (0.9, 1.9, 0.15), "#7FB6E0", bevel=0.05, rot=(rot, 0, 0))

def s16(sc, t, nr):  # Samstag hat Bo geholfen, es zu trainieren. „Sitz!“ Es rollte sich um. Mein Bett fiel aus dem Fenster.
    leere_strasse(sc, seed=29)
    pe, pb = (-1.6, 0.0, 0), (-3.2, 1.0, 0)
    ts, tr, tf = wz(nr, 7), wz(nr, 11), wz(nr, 14)
    fig("eli", pe, "o" if ts < t < ts + 0.6 else ("schock" if t > tr + 0.4 else "smile"), yaw=30, arm_r=(-95, 0, 0) if ts < t < ts + 0.8 else (0, 0, 0))
    fig("bo", pb, lach(t) if t > tf else "smile", yaw=30)
    roll = ease((t - tr) / 0.7) if t > tr else 0.0
    laufhaus((1.6, 2.6, 0), -20, pal=ELI_PAL, t=t, roll=roll, zunge=True, augen=True, blick=(-1, 0), ohr=20, tuer=20 * abs(math.sin(t * 8)) if roll < 0.1 else 0)
    if t > tf:
        q, fertig = flug(t, tf, 0.6, (1.8, 2.4, 3.0), (3.2, 0.8, 0.2), 1.5)
        bett(q, rot=0 if fertig else (t - tf) * 6)
        if fertig: staub((3.2, 0.6, 0.2), (t - tf - 0.6) / 0.5, seed=3)
    kam(sc, (0.0, -7.4, 2.5), (0.2, 1.6, 2.4), lens=20, fokus=7.8, blende=4)

def s17(sc, t, nr):  # Dann kam Lily vorbei. „Süßes Haus.“ Mein Haus leckte sie ab. Mit der Fußmatte.
    leere_strasse(sc, seed=31)
    pe = (-2.0, 0.4, 0)
    tl = wz(nr, 10)
    u = ease(t / max(0.5, wz(nr, 3)))
    pl = (lerp(-5.0, 0.2, u), 0.6, 0)
    fig("lily", pl, lach(t) if t > tl else (mund(nr, t, "smile") if t > wz(nr, 4) else "smile"), yaw=lerp(90, 20, u), **(walk(t, 1.6, 20) if u < 1 else {}))
    fig("eli", pe, "o" if t > tl else "smile", yaw=30)
    lk = abs(math.sin(clamp((t - tl) * 5, 0, 3 * math.pi))) if t > tl else 0.0
    laufhaus((1.9, 2.0, 0), -55, pal=ELI_PAL, t=t, zunge=True, augen=True, blick=(-1, 0), ohr=20 + 20 * lk, pitch=22 * lk, tuer=20 * lk)
    if t > wz(nr, 5): herz((1.9, 1.9, 5.4 + 0.1 * math.sin(t * 6)), 0.25)
    kam(sc, (-0.6, -6.4, 2.4), (-0.2, 1.4, 2.3), lens=22, fokus=6.8, blende=3, fill=200)

def reihe_sitzt(t, face="smile", owner_yaw=0.0, zeige=False, y=4.0):
    for i, (w, x, pal) in enumerate(REIHE):
        laufhaus((x, y, 0), 0, pal=pal, t=t, sitz=1.0)
        fig(w, (x + 1.9, y - 2.0, 0), face, yaw=owner_yaw, **(dict(arm_r=(-120, -10, 0)) if zeige else {}))

def s18(sc, t, nr):  # Sonntag, 12 Uhr. Jedes Haus der Stadt saß auf dem Platz. In einer perfekten Reihe.
    platz(sc)
    reihe_sitzt(t)
    buehne(0.0, 9.5)
    if t < wz(nr, 2): zahl("12:00", (0.0, 9.0, 6.0), 0.9)
    if t > wz(nr, 12): glitzer(t, (0, 4.0), 20, 10)
    k = ease(t / dauer(nr))
    kam(sc, (0.0, -21.0 + 2.0 * k, 7.0), (0.0, 4.0, 2.4), lens=20, fokus=22.0, blende=8)

def s19(sc, t, nr):  # Meins jagte eine Taube um den Stadtbaum.
    platz(sc)
    q, y_ = bogen(t, (0.0, 8.0), 4.6, w=1.8, ph=-2.0)
    laufhaus(q, y_ + 180, pal=ELI_PAL, t=t, gang=34, f=2.8, hop=0.2 * abs(math.sin(t * 10)), zunge=True, augen=True, blick=(-1, 0.4), ohr=30)
    tp, tyaw = bogen(t, (0.0, 8.0), 4.6, w=1.8, ph=-1.3)
    taube((tp[0], tp[1], 2.6 + 0.4 * math.sin(t * 8)), yaw=tyaw + 180, flap=abs(math.sin(t * 22)))
    kam(sc, (0.0, -6.5, 3.4), (0.0, 8.0, 2.6), lens=20, fokus=12.0, blende=6)

def s20(sc, t, nr):  # „Eli! Bring dein Haus unter Kontrolle!“ rief der Bürgermeister. Er hielt die goldene Fußmatte hoch.
    platz(sc)
    buehne(0.0, 5.0)
    pm = (0.0, 5.0, 0.7)
    th = wz(nr, 8)
    hoch = t > th
    fig("mayor", pm, mund(nr, t, "worried"), yaw=0, arm_l=(-165, 18, 0) if hoch else (0, 0, 0), arm_r=(-165, -18, 0) if hoch else (-90, 0, 0))
    hp = (0.0, 4.75, 5.05) if hoch else welt(pm, 0, (0.75, -0.6, 1.1))
    fussmatte(hp, 0, gold=True, kipp=80 if hoch else 0, s=1.0 if hoch else 0.7)
    if hoch: funkeln((hp[0], hp[1] - 0.2, hp[2]), t, 8, 1.0)
    kam(sc, (0.0, -1.2, 2.6), (0.0, 5.0, 3.6), lens=22, fokus=6.0, blende=3, fill=200)

def s21(sc, t, nr):  # Dann kam der Wind. Whoosh! Die goldene Fußmatte flog ihm aus den Händen.
    platz(sc)
    buehne(0.0, 5.0)
    pm = (0.0, 5.0, 0.7)
    tw = wz(nr, 4); tf = wz(nr, 8)
    fig("mayor", pm, "schock" if t > tf else "worried", yaw=0, arm_l=(-165, 18, 0), arm_r=(-165, -18, 0))
    if t > tw: wind(t, (0.0, 4.0, 4.0), 12, b=7.0)
    if t < tf:
        hp = (0.0 + 0.15 * math.sin(t * 20) * (t > tw), 4.75, 5.05)
        fussmatte(hp, 0, gold=True, kipp=80)
    else:
        u = t - tf
        hp = (2.5 * u, 4.75 + 3.0 * u, 5.05 + 3.5 * u)
        fussmatte(hp, u * 400, gold=True, kipp=80 + u * 300)
        funkeln((hp[0], hp[1] - 0.2, hp[2]), t, 6, 0.8)
    kam(sc, (0.0, -1.6, 2.6), (0.0, 5.0, 4.4), lens=20, fokus=6.5, blende=3, fill=200)

TOP = (0.0, 72.0, 22.0)
def leuchtpunkt(t, g=1.0):
    """Goldenes Funkeln auf dem Gipfel (auch von weit weg sichtbar)."""
    funke((TOP[0], TOP[1], TOP[2] + 0.5 * g), (0.45 + 0.12 * math.sin(t * 8)) * g, GOLD, 5)
    for k in range(6):
        a = t * 2 + k * 1.047
        funke((TOP[0] + 1.6 * g * math.cos(a), TOP[1], TOP[2] + 0.5 * g + 1.6 * g * math.sin(a)), 0.18 * g, "#FFE65A", 5)
def s22(sc, t, nr):  # Sie flog über die Dächer. Bis ganz nach oben auf den Snow Hill.
    platz(sc, baum=False, rathaus=False)
    reihe_sitzt(t, face="o", owner_yaw=180, y=-1.0)
    tl = wz(nr, 12)
    q, fertig = flug(t, 0.0, tl, (2.0, 6.0, 8.0), (TOP[0], TOP[1], TOP[2] + 0.1), 12.0)
    fussmatte(q, 0 if fertig else t * 300, gold=True, s=2.2, kipp=0 if fertig else t * 250)
    funkeln((q[0], q[1] - 0.5, q[2] + 0.4), t, 10, 2.6)
    if not fertig: spur(lerp3(q, (2.0, 6.0, 8.0), 0.08), q, 7, GOLD)
    u = ease(t / max(0.5, tl))
    if t < wz(nr, 5):
        kam(sc, (0.0, -16.0, 5.0), lerp3((0.0, 12.0, 8.0), (0.0, 40.0, 14.0), u), lens=22, fokus=40.0, blende=11)
    else:
        kam(sc, (3.0, 62.0, 25.0), (TOP[0], TOP[1], TOP[2] + 1.2), lens=26, fokus=10.5, blende=5, fill=400)

def s23(sc, t, nr):  # „Holt sie!“ rief der Bürgermeister. Aber Häuser rennen nie. Sie saßen einfach da. Höflich.
    platz(sc)
    reihe_sitzt(t, face="o", owner_yaw=-10, zeige=True)
    fig("mayor", (-0.4, 0.6, 0), mund(nr, t, "o"), yaw=-15, arm_r=(-150, -10, 0))
    k = ease(t / dauer(nr))
    kam(sc, (0.0, -9.0 + 1.5 * k, 3.4), (0.0, 4.0, 2.6), lens=20, fokus=10.0, blende=5)

def s24(sc, t, nr):  # Jedes Haus außer meinem. Also rief ich: „Fetch!“
    platz(sc, baum=False, rathaus=False)
    pe = (-0.8, 1.0, 0)
    tf = wz(nr, 7)
    fig("eli", pe, "o" if t > tf else "smile", yaw=180, arm_r=(-160, 10, 0) if t > tf else (0, 0, 0))
    fussmatte((TOP[0], TOP[1], TOP[2] + 0.05), 0, gold=True, s=2.2)
    leuchtpunkt(t, 2.5)
    laufhaus((2.4, 2.4, 0), 150, pal=ELI_PAL, t=t, augen=True, zunge=True, blick=(0, 1), ohr=-10 if t < tf else 45,
             hop=0.3 * abs(math.sin(t * 10)) if t > tf else 0, tuer=10)
    kam(sc, (-2.2, -5.0, 3.0), (0.6, 40.0, 11.0), lens=20, fokus=7.0, blende=5)

def s25(sc, t, nr):  # Mein Haus rannte. Stampf, stampf, stampf. Den Hügel hoch. Und es sprang.
    platz(sc)
    tj = wz(nr, 11)
    u = clamp(t / tj)
    y = lerp(30.0, 66.0, u); x = 0.0
    z = huegel_z(x, y)
    hop = 0.0
    if t > tj:
        v = t - tj; hop = 6.0 * v - 4.0 * v * v; y += 3.0 * v; z = huegel_z(x, y)
    laufhaus((x, y, z), 180, pal=ELI_PAL, t=t, gang=36 if t < tj else 0, f=3.0, pitch=-18 if t < tj else 10, hop=max(0.0, hop),
             augen=True, zunge=True, ohr=40, beine=-40 if t > tj else None)
    fussmatte((TOP[0], TOP[1], TOP[2] + 0.05), 0, gold=True, s=1.6)
    leuchtpunkt(t)
    for k in (3, 4, 5):
        uu = (t - wz(nr, k)) / 0.5
        yy = lerp(30.0, 66.0, clamp(wz(nr, k) / tj))
        if 0 <= uu < 1: staub((x, yy, huegel_z(x, yy) + 0.2), uu, seed=k)
    ku = ease(t / dauer(nr))
    kam(sc, (16.0, lerp(30.0, 50.0, ku), lerp(10.0, 24.0, ku)), (0.0, lerp(40.0, 66.0, ku), lerp(8.0, 22.0, ku)), lens=24, fokus=22.0, blende=11)

def s26(sc, t, nr):  # Es fing die Fußmatte mit der Haustür. Schnapp.
    tag(sc)
    box((0, 0, -30), (300, 300, 0.2), SCHNEE, bevel=0)
    tc = wz(nr, 8)
    p = (0.0, 0.0, 8.0 + 0.4 * math.sin(t * 2))
    offen = t < tc
    laufhaus(p, 0, pal=ELI_PAL, t=t, augen=True, blick=(0, -1) if offen else (0, 0.5), ohr=60, beine=-45, tuer=80 if offen else 0,
             traegt=None if offen else "gold", pitch=8)
    if offen:
        u = clamp(t / tc)
        q = lerp3((0.4, -4.0, 15.0), (0.0, -1.9, 9.45), u)
        fussmatte(q, 20 * (1 - u), gold=True, kipp=30 * (1 - u))
        funkeln((q[0], q[1], q[2]), t, 6, 0.8)
    else:
        funkeln((0.0, -1.8, 9.5), t, 10, 1.4)
        zahl("CHOMP!", (0.0, -2.5, 12.2), 0.8, "#FFFFFF")
    kam(sc, (1.4, -8.0, 5.6), (0.0, 0.0, 9.6), lens=24, fokus=8.4, blende=4, fill=300)

def s27(sc, t, nr):  # Es rannte zurück, setzte sich vor den Bürgermeister und ließ sie fallen. Wedelnd.
    platz(sc)
    buehne(0.0, 6.0)
    fig("mayor", (0.0, 6.0, 0.7), "o" if t < wz(nr, 10) else "grin", yaw=0)
    ts, td = wz(nr, 3), wz(nr, 10)
    u = clamp(t / ts)
    p = (lerp(-9.0, 0.0, ease(u)), lerp(-2.0, 2.2, ease(u)), 0)
    laufhaus(p, lerp(-120, 180, ease(u)) if u < 1 else 180, pal=ELI_PAL, t=t, gang=32 * (1 - u), f=2.8, sitz=ease((t - ts) / 0.4) if t > ts else 0,
             augen=True, blick=(0, 1), ohr=25, traegt="gold" if t < td else None, tuer=50 * abs(math.sin(t * 12)) if t > td else 0)
    if t > td:
        q, fertig = flug(t, td, 0.3, (0.0, 4.0, 1.45), (0.0, 4.2, 0.08), 0.1)
        fussmatte(q, 180, gold=True)
        funkeln((q[0], q[1] - 0.2, q[2] + 0.3), t, 6, 0.9)
    kam(sc, (8.0, -0.5, 3.2), (-0.5, 4.0, 2.2), lens=20, fokus=9.0, blende=5)

def s28(sc, t, nr):  # „Braves Haus!“ sagte der Bürgermeister. „Die goldene Fußmatte geht an Eli!“
    platz(sc)
    pm, pe, pl = (-1.4, 1.4, 0), (1.2, 0.6, 0), (3.0, 2.2, 0)
    tg = wz(nr, 5)
    fig("mayor", pm, mund(nr, t, "grin"), yaw=30, arm_r=(-100, 0, 0))
    fig("eli", pe, "grin" if t > wz(nr, 10) else "o", yaw=-20, arm_l=(-70, 0, 0), arm_r=(-70, 0, 0))
    if t > tg:
        fussmatte(welt(pe, -20, (0, -0.7, 1.2)), -20, gold=True, kipp=70, s=0.8)
        funkeln(welt(pe, -20, (0, -0.9, 1.2)), t, 6, 0.8)
    fig("lily", pl, "grin", yaw=-10, arm_r=(-120 + 15 * math.sin(t * 10), 0, 0))
    laufhaus((1.6, 4.6, 0), -20, pal=ELI_PAL, t=t, sitz=1.0, zunge=True, augen=True, blick=(0.5, 0), ohr=30, tuer=40 * abs(math.sin(t * 12)))
    menge(t, (("granny", -3.6, 5.2), ("bo", -2.4, 6.0), ("baker", 4.4, 6.4)), yaw=200, face="grin", hops=True, arme=True)
    kam(sc, (0.0, -5.6, 2.6), (0.2, 2.6, 2.6), lens=20, fokus=7.0, blende=3.5, fill=200)

def s29(sc, t, nr):  # „Eli! Dein Haus ist in meinem Garten!“ – Es war. Es saß. Ganz brav.
    garten_szene(sc)
    fussmatte((1.4, 3.6, 0.12), 0, gold=True)
    laufhaus((1.4, 5.6, 0.15), -10, pal=ELI_PAL, t=t, sitz=1.0, augen=True, blick=(-1, 0), tuer=25 * abs(math.sin(t * 10)), ohr=10)
    pg, pe = (-1.8, 2.2, 0), (2.8, 1.2, 0)
    ts = wz(nr, 11)
    fig("granny", pg, mund(nr, t, "worried") if t < wz(nr, 7) else ("grin" if t > ts else "o"), yaw=30,
        arm_r=(-160 + 15 * math.sin(t * 14), -15, 0) if t < wz(nr, 7) else (0, 0, 0))
    fig("eli", pe, "grin", yaw=-30)
    if t > ts: herz((1.4, 5.4, 5.4 + 0.1 * math.sin(t * 6)), 0.3)
    kam(sc, (0.8, -4.8, 2.4), (0.6, 3.6, 2.6), lens=20, fokus=7.0, blende=4)

def s30(sc, t, nr):  # Jetzt: In dieser Stadt folgt jedem sein Haus. Außer meins.
    leere_strasse(sc, seed=33)
    for i, (w, pal, y) in enumerate((("granny", 4, 0.6), ("bo", 3, 3.6))):
        p = geh(t, 0, -3.0 - 1.5 * i, 0.9, y)
        fig(w, p, "smile", yaw=90, **walk(t, 1.2, 18))
        laufhaus(hinter(p, 90, 2.9), 90, pal=pal, t=t + i * 0.3, gang=20, f=1.2)
    pe = (1.3, -0.8, 0)
    fig("eli", pe, "grin", yaw=-15)
    laufhaus((3.0, 2.8, 0), -30, pal=ELI_PAL, t=t, hop=0.5 * abs(math.sin(t * 7)), zunge=True, augen=True, blick=(-1, 0),
             ohr=20 * abs(math.sin(t * 7)), tuer=30 * abs(math.sin(t * 9)))
    k = ease(t / dauer(nr))
    kam(sc, (0.0, -8.6 + 0.8 * k, 2.3), (0.2, 1.5, 2.4), lens=22, fokus=9.0, blende=5)

def s31(sc, t, nr):  # Meins spielt Apportieren. Huss. Huss. Huss.
    leere_strasse(sc, seed=5)
    court()
    f, ph = bounce_ph(nr, 4, 5)
    c = abs(math.cos(((t * f + ph) % 1.0) * math.pi))
    pe = (-0.9, 0.4, 0.1)
    if t < wz(nr, 3):
        figur("eli", (pe[0], pe[1], 0.1), mund(nr, t, "grin"), yaw=-15, arm_r=(-150, 0, 0) if t > wz(nr, 1) else (-40, 0, 0), arm_l=(20, 15, 0))
        q, fertig = flug(t, wz(nr, 1), 0.5, (pe[0] + 0.5, pe[1] - 0.3, 2.6), (2.1, 1.3, 2.6), 0.8)
        if t > wz(nr, 1): ball(*q)
        else: ball(pe[0] + 0.55, pe[1] - 0.35, 2.0)
        laufhaus((2.2, 3.0, 0.1), -25, pal=ELI_PAL, t=t, augen=True, blick=(-1, 0), ohr=40, tuer=60 if t > wz(nr, 1) else 0)
    else:
        figur("eli", (pe[0], pe[1], 0.1 + 0.15 * c), mund(nr, t, "grin"), yaw=-15, arm_l=(-160, 20, 0), arm_r=(-160, -20, 0))
        laufhaus((2.2, 3.0, 0.1), -25, pal=ELI_PAL, t=t, hop=0.7 * c, augen=True, blick=(-1, 0.5), ohr=30 * c, beine=-20 * c)
        ball(*welt((2.2, 3.0, 0.1), -25, (0, -1.55, 1.45 + 0.7 * c)))
    k = ease(t / (dauer(nr) + 0.75))
    kam(sc, (0.6, -6.6 + 0.5 * k, 2.5), (0.6, 1.2, 2.6), lens=22, fokus=6.6, blende=3, fill=200)

SZ = {i: globals()[f"s{i}"] for i in range(1, len(Z) + 1) if f"s{i}" in globals()}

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
