"""Folge 21 – „Everybody's shadow does their chores… except mine“. 30-fps-Animation in Blender (Look A, Wintertag bis Sonnenuntergang, Marktplatz).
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


# ---------------- Folge 21: Schatten, Sonnenuntergang, Marktplatz
from mathutils import Vector

SCH = "#15151F"          # Schattenfarbe

def hexmix(a, b, k):
    a = a.lstrip("#"); b = b.lstrip("#")
    return "#" + "".join(f"{int(lerp(int(a[i:i + 2], 16), int(b[i:i + 2], 16), clamp(k))):02X}" for i in (0, 2, 4))

def abend(sc, k=1.0, sonne=True):
    """Winterabend: k=0 später Nachmittag, k=1 Sonnenuntergang (Sonne am Horizont, oranges Licht)."""
    himmel(sc, oben=hexmix("#5C8EE0", "#5A6CC0", k), unten=hexmix("#FFE6B8", "#FF9A58", k), stark=1.15)
    rx = lerp(52, 83, k); rz = 210
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(rx), 0, math.radians(rz)))
    s = bpy.context.object.data; s.energy = lerp(5.0, 4.4, k); s.angle = math.radians(3)
    s.color = (1.0, lerp(0.9, 0.62, k), lerp(0.76, 0.38, k))
    if sonne:
        a, z_ = math.radians(rx), math.radians(rz)
        d = (-math.sin(a) * math.sin(z_), math.sin(a) * math.cos(z_), -math.cos(a))   # Flugrichtung des Lichts
        p = (-d[0] * 160, -d[1] * 160, max(4.0, -d[2] * 160))
        _kugel(p, 9.0, hexmix("#FFF2C0", "#FFB050", k), emit=6.0, seg=24)

def himmel_an(sc, k):
    if k is None: tag(sc)
    else: abend(sc, k)

def winterstadt(sc, seed=3, x0=-30, x1=30, hinten=True, k=None, laternen=True):
    """Winterstraße: Häuser mit Schneedächern, Tannen, Laternen. k=None: Tag, sonst Abend."""
    himmel_an(sc, k)
    random.seed(seed)
    winterstrasse(x1 - x0 + 40)
    x = x0; i = 0
    while x < x1:
        w = random.choice((5.5, 6.0, 6.5)); h = random.choice((5.5, 6.5, 7.5))
        cx = x + w / 2
        haus2(cx, 7.5, w, h, pal=i, garage=False); schnee_dach(cx, 7.5, w, h)
        if i % 2 == 0: tanne(cx + w / 2 + 2.2, 4.8, 1.0 + random.random() * 0.3)
        x += w + (4.4 if i % 2 == 0 else 1.6); i += 1
    if laternen:
        for lx in range(int(x0), int(x1), 12): laterne2(lx + 3, -1.6)
    if hinten: box((0, 90, 6), (220, 6, 12), "#D4DCEA", bevel=2.0, rough=0.9)

def stab(a, b, r, col, verts=10):
    va, vb = Vector(a), Vector(b); d = vb - va
    if d.length < 1e-3: return
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(va + vb) / 2, vertices=verts)
    o = bpy.context.object; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); _fin(o, col, 0, rough=0.9)
    return o

def schatten(who, pos, yaw=0.0, s=1.0, dicke=0.22, auge=1.0, **kw):
    """Flacher, dunkler Schatten einer Figur, der aufrecht steht und arbeitet. Arme seitlich: arm_r=(0,-a,0), arm_l=(0,a,0)."""
    p = (pos[0], pos[1], pos[2] if len(pos) > 2 else 0.0)
    r = figur(who, p, "smile", yaw=yaw, **kw)
    m = mat(SCH, 0.95, tex="glatt")
    for o in r.children_recursive:
        if o.type == "MESH":
            o.data.materials.clear(); o.data.materials.append(m)
    head = [c for c in r.children if c.type == "EMPTY"][0]
    for sx in (-0.13, 0.13):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=(sx, -0.36, 0.38), segments=12, ring_count=8)
        e = bpy.context.object; e.scale = (auge, 0.5, 1.35 * auge if auge > 0.3 else 0.25)
        e.data.materials.append(mat("#F2F2FF", 0.5, emit=1.6)); e.parent = head
    r.scale = (s, dicke * s, s)
    return r

def shand(p, yaw, ang, seite=1, s=1.0):
    """Handpunkt eines Schattens bei seitlich gehobenem Arm (0 = unten, 90 = waagerecht, 180 = oben)."""
    a = math.radians(ang)
    z0 = p[2] if len(p) > 2 else 0.0
    return welt((p[0], p[1], z0), yaw, (seite * (0.75 + 0.66 * math.sin(a)) * s, 0, (1.76 - 0.66 * math.cos(a)) * s))

def band(a, b, w=0.5, z=0.06):
    """Dunkler Streifen am Boden von den Füßen der Person zum Schatten (er gehört zu ihr)."""
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
    if L < 0.05: return
    box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), (w, L, 0.012), SCH, bevel=0, rot=(0, 0, math.atan2(-dx, dy)), rough=0.95, tex="glatt")

def sball(p, r=0.26):
    _kugel(p, r, SCH, sc=(1, 0.4, 1), rough=0.95, seg=16)

def schneeball(p, r=0.3):
    _kugel(p, r, "#F4F7FB", rough=0.9)

def sdribbel(who, p, yaw, t, s=1.0, f=3.0, dicke=0.22, ball=True, ph=0.0, **kw):
    """Schatten dribbelt seitlich (in seiner Ebene). Gibt Ballpunkt zurück."""
    c = abs(math.cos(((t * f + ph) % 1.0) * math.pi))
    ang = 22 + 26 * c
    k = dict(arm_r=(0, -ang, 0), arm_l=(0, 14, 0), leg_l=(0, 5, 0), leg_r=(0, -5, 0))
    k.update(kw)
    schatten(who, p, yaw=yaw, s=s, dicke=dicke, **k)
    h = shand(p, yaw, ang, 1, s)
    z0 = p[2] if len(p) > 2 else 0.0
    bz = lerp(z0 + 0.27 * s, h[2] - 0.32 * s, c)
    bp = (h[0], h[1], bz)
    if ball: sball(bp, 0.26 * s)
    return bp

def sschaufel(who, p, yaw, t, s=1.0, ph=0.0, owner=None):
    """Schatten schaufelt Schnee (seitlich), Schnee fliegt nach hinten."""
    c = 0.5 + 0.5 * math.sin(t * 6.5 + ph)
    ang = 30 + 30 * c
    schatten(who, p, yaw=yaw, s=s, arm_r=(0, -ang, 0), arm_l=(0, -ang * 0.5, 0), leg_l=(0, 8, 0), leg_r=(0, -8, 0))
    h = shand(p, yaw, ang, 1, s)
    bl = welt(p, yaw, ((1.9 + 0.2 * c) * s, 0, (0.12 + 0.55 * c) * s))
    stab(h, bl, 0.045 * s, SCH)
    box(bl, (0.55 * s, 0.12 * s, 0.4 * s), SCH, bevel=0.02, rot=(0, math.radians(-20 * c), math.radians(yaw)))
    if c < 0.75: box((bl[0], bl[1] - 0.02, bl[2] + 0.12 * s), (0.45 * s, 0.14 * s, 0.14 * s), SCHNEE, bevel=0.05, rough=0.95)
    u = ((t * 6.5 + ph) / 6.283) % 1.0
    if 0.2 < u < 0.7:
        v = (u - 0.2) / 0.5
        for j in range(6):
            funke(welt(p, yaw, ((1.9 + 1.6 * v + 0.15 * j) * s, -0.2 + 0.08 * j, (0.7 + 1.4 * v * (1 - v) * 2 - 0.05 * j) * s)), 0.07, "#FFFFFF", 0)
    if owner is not None: band(owner, p)

def schneehaufen(p, r=1.0, h=0.6):
    _kugel((p[0], p[1], p[2] if len(p) > 2 else 0.0), r, SCHNEE, sc=(1.4, 1.0, h), rough=0.95)

def bank(x, y, yaw=0):
    a = math.radians(yaw)
    box((x, y, 0.55), (2.4, 0.6, 0.1), "#966440", bevel=0.03, tex="holz", rot=(0, 0, a))
    box((x - 0.3 * math.sin(a), y + 0.3 * math.cos(a), 1.0), (2.4, 0.1, 0.6), "#966440", bevel=0.03, tex="holz", rot=(0, 0, a))
    for dx in (-1.0, 1.0): box((x + dx * math.cos(a), y + dx * math.sin(a), 0.27), (0.1, 0.5, 0.55), "#3A3A44", bevel=0.02, rot=(0, 0, a))
    box((x, y, 0.64), (2.3, 0.55, 0.06), SCHNEE, bevel=0.02, rough=0.95, rot=(0, 0, a))

def goldschaufel(a, b, s=1.0):
    stab(a, b, 0.05 * s, "#E0A630")
    d = Vector(b) - Vector(a); d.normalize()
    q = Vector(b) + d * 0.3 * s
    bpy.ops.mesh.primitive_cube_add(location=q); o = bpy.context.object; o.scale = (0.32 * s, 0.05 * s, 0.4 * s)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); bpy.ops.object.transform_apply(scale=True)
    _fin(o, "#F2C230", 0.03, rough=0.2)
    o.data.materials.clear(); o.data.materials.append(mat("#F2C230", 0.18, emit=0.0))

def funkeln(p, t, n=6, r=0.6, col="#FFE65A"):
    for k in range(n):
        a = t * 2.5 + k * 6.283 / n; rr = r * (0.7 + 0.3 * math.sin(t * 7 + k))
        funke((p[0] + rr * math.cos(a), p[1] - 0.2, p[2] + rr * math.sin(a)), 0.05 + 0.03 * math.sin(t * 9 + k), col, 4)

# ---- Rathaus (wird am Ende zum Schneemann-Bauch)
RX, RY, RH = 0.0, 16.0, 8.0
def rathaus(x=RX, y=RY, kopf=0.0, stunde=4.0, aeste=False):
    box((x, y, RH / 2), (13, 7, RH), "#E8DCC8", bevel=0.08, tex="ziegel")
    box((x, y, RH + 0.25), (13.6, 7.6, 0.5), "#8A5A4A", bevel=0.06)
    box((x, y, RH + 0.6), (13.7, 7.7, 0.25), SCHNEE, bevel=0.1, rough=0.95)
    box((x, y - 4.4, 0.15), (7.2, 1.6, 0.3), "#C8C0B4", bevel=0.03, tex="stein")
    box((x, y - 3.95, 0.42), (6.4, 0.9, 0.3), "#C8C0B4", bevel=0.03, tex="stein")
    for cx in (-2.4, -0.8, 0.8, 2.4): cyl((x + cx, y - 3.85, 3.4), 0.28, 5.8, "#F4EEE2", verts=20)
    box((x, y - 3.85, 6.55), (7.4, 0.8, 0.7), "#F4EEE2", bevel=0.05)
    text3d("TOWN HALL", (x, y - 4.27, 6.55), 0.5, "#6A3A28", extrude=0.02)
    box((x, y - 3.52, 1.6), (1.8, 0.12, 2.8), "#6B4A36", bevel=0.05, tex="holz")
    for wx in (-5.0, -3.9, 3.9, 5.0):
        for wz_ in (2.2, 5.2):
            box((x + wx, y - 3.52, wz_), (0.8, 0.12, 1.6), "#FFFFFF", bevel=0.03)
            box((x + wx, y - 3.58, wz_), (0.64, 0.06, 1.36), "#8FCBF2", bevel=0.02, rough=0.08)
    # Uhr
    cyl((x, y - 3.56, 7.45), 0.55, 0.1, "#5A4632", rot=(math.radians(90), 0, 0), verts=40)
    cyl((x, y - 3.62, 7.45), 0.47, 0.06, "#FCF8EB", rot=(math.radians(90), 0, 0), verts=40)
    for (L, ang) in ((0.38, 0.0), (0.26, stunde / 12 * 360.0)):
        a = math.radians(ang)
        box((x + 0.5 * L * math.sin(a), y - 3.67, 7.45 + 0.5 * L * math.cos(a)), (0.06, 0.03, L), "#2A2420", bevel=0, rot=(0, a, 0))
    if aeste:
        for sx in (-1, 1):
            a0 = (x + sx * 6.4, y - 1.0, 5.8); a1 = (x + sx * 10.0, y - 1.6, 9.2)
            stab(a0, a1, 0.22, "#6A4A30")
            for (dx, dz) in ((0.9, 1.0), (1.2, -0.1), (0.2, 1.3)):
                stab(a1, (a1[0] + sx * dx, a1[1], a1[2] + dz), 0.12, "#6A4A30")
    if kopf > 0:
        R = 3.6 * kopf; c = (x, y - 0.4, RH + 0.45 + R * 0.92)
        _kugel(c, R, "#F4F7FB", rough=0.9, seg=40)
        for dx in (-0.36, 0.36): _kugel((c[0] + dx * R, c[1] - 0.86 * R, c[2] + 0.25 * R), 0.13 * R, "#1E1E22", seg=12)
        cone((c[0], c[1] - 1.15 * R, c[2]), 0.13 * R, 0.6 * R, "#F07A1A", rot=(math.radians(90), 0, 0))
        for k_ in range(7):
            a = math.radians(-60 + k_ * 20)
            _kugel((c[0] + 0.55 * R * math.sin(a), c[1] - 0.8 * R, c[2] - 0.42 * R + 0.12 * R * (1 - math.cos(a)) * 2.2), 0.07 * R, "#1E1E22", seg=10)
        cyl((c[0], c[1], c[2] + 1.15 * R), 0.62 * R, 0.75 * R, "#2A2A30", verts=32)
        cyl((c[0], c[1], c[2] + 0.8 * R), 0.95 * R, 0.08 * R, "#2A2A30", verts=32)
        cyl((c[0], c[1], c[2] + 0.88 * R), 0.63 * R, 0.14 * R, "#C83832", verts=32)
        bpy.ops.mesh.primitive_torus_add(location=(c[0], c[1], c[2] - 0.78 * R), major_radius=0.62 * R, minor_radius=0.16 * R)
        _fin(bpy.context.object, "#E8463C", 0, rough=0.8, tex="streifen")

def marktplatz(sc, k=None, kopf=0.0, stunde=4.0, aeste=False, tannen=True):
    """Platz vor dem Rathaus im Schnee. k=None: Tag, sonst Abend."""
    himmel_an(sc, k)
    box((0, 0, -0.1), (160, 160, 0.2), SCHNEE, bevel=0, rough=0.95)
    box((0, 2.0, -0.005), (9, 26, 0.02), "#BFB5A8", bevel=0, tex="stein")
    rathaus(kopf=kopf, stunde=stunde, aeste=aeste)
    for i, x in enumerate((-10.5, -17.0, 10.5, 17.0)):
        hh = 6.5 + (i % 2) * 1.0; haus2(x, 15.0, 6.0, hh, pal=i + 1, garage=False); schnee_dach(x, 15.0, 6.0, hh)
    if tannen:
        for x in (-7.6, 7.6): tanne(x, 9.5, 1.3, lichter=True)
    for x in (-4.8, 4.8): laterne2(x, 6.0)
    box((0, 70, 5), (240, 8, 12), "#D4DCEA", bevel=2.0, rough=0.9)
    for (cx, cy, cz, s_) in ((-30, 80, 22, 3.0), (26, 85, 26, 3.4)): wolke(cx, cy, cz, s_)

# ---- Figuren-Requisiten
def schal_stapel(p, n=12, cols=("#E8463C", "#3E6FC2", "#F2C230", "#4C9E5A", "#8A4FB8", "#F4C2D7")):
    for i in range(n):
        box((p[0] + 0.05 * math.sin(i * 1.7), p[1], p[2] + 0.11 + i * 0.2), (1.1, 0.6, 0.19), cols[i % len(cols)], bevel=0.06, tex="streifen")

def sessel(x, y, col="#8A4FB8"):
    box((x, y, 0.35), (1.4, 1.2, 0.7), col, bevel=0.12)
    box((x, y + 0.5, 1.0), (1.4, 0.3, 1.4), col, bevel=0.12)
    for sx in (-0.6, 0.6): box((x + sx, y, 0.8), (0.25, 1.2, 0.5), col, bevel=0.1)

def sandwich(p, s=1.0):
    z = p[2]
    for c, h in (("#E8C08A", 0.08), ("#4C9E5A", 0.04), ("#E8463C", 0.04), ("#F2C230", 0.04), ("#E8C08A", 0.08)):
        box((p[0], p[1], z + h * s / 2), (0.42 * s, 0.3 * s, h * s), c, bevel=0.015); z += h * s

def rednerpult(x, y):
    box((x, y, 0.6), (1.1, 0.7, 1.2), "#7E5634", bevel=0.05, tex="holz")
    box((x, y - 0.05, 1.25), (1.2, 0.8, 0.1), "#966440", bevel=0.03, tex="holz")
    stab((x, y - 0.2, 1.3), (x, y - 0.4, 1.75), 0.02, "#2A2A30")
    _kugel((x, y - 0.42, 1.8), 0.07, "#3A3A44", seg=10)

def schreibtisch(x, y):
    box((x, y, 1.0), (2.2, 1.1, 0.08), "#966440", bevel=0.03, tex="holz")
    for dx in (-1.0, 1.0):
        for dy in (-0.45, 0.45): box((x + dx, y + dy, 0.5), (0.08, 0.08, 1.0), "#7E5634", bevel=0.02)

def heft(p, n=0, s=1.0):
    box(p, (0.8 * s, 0.6 * s, 0.02), "#FAF4E2", bevel=0.005, rough=0.8)
    for i in range(n):
        box((p[0] - 0.05, p[1] + 0.22 * s - i * 0.09 * s, p[2] + 0.012), (0.62 * s, 0.05 * s, 0.006), "#15151F", bevel=0)

def plakat(x, y, z, w=2.6, h=3.0, inhalt=True):
    box((x, y, z), (w, 0.08, h), "#FAF4E2", bevel=0.03, rough=0.8)
    if inhalt:
        text3d("THE BIG", (x, y - 0.06, z + 1.15), 0.28, "#3E6FC2")
        text3d("SNOWMAN", (x, y - 0.06, z + 0.75), 0.42, "#C83832")
        text3d("CONTEST", (x, y - 0.06, z + 0.3), 0.42, "#C83832")
        text3d("SATURDAY", (x, y - 0.06, z - 0.2), 0.3, "#342830")
        text3d("SUNSET", (x, y - 0.06, z - 0.6), 0.3, "#E0702A")
        schneemann((x, y - 0.05, z - 1.45), 0.25)

def schloss(p, k=1.0):
    if k <= 0: return
    s = k
    box((p[0], p[1], 0.9 * s), (3.0 * s, 2.0 * s, 1.8 * s), "#EEF3FA", bevel=0.1, rough=0.95)
    for dx in (-1.3, 1.3): cyl((p[0] + dx * s, p[1] - 0.8 * s, 1.3 * s), 0.5 * s, 2.6 * s, "#EEF3FA", verts=16)
    for dx in (-1.3, 1.3): cone((p[0] + dx * s, p[1] - 0.8 * s, 2.95 * s), 0.6 * s, 0.8 * s, "#EEF3FA", verts=16)
    for i in range(4): box((p[0] - 0.75 * s + i * 0.5 * s, p[1] - 1.0 * s, 1.95 * s), (0.3 * s, 0.2 * s, 0.3 * s), "#EEF3FA", bevel=0.04)
    box((p[0], p[1] - 1.0 * s, 0.5 * s), (0.6 * s, 0.1 * s, 1.0 * s), "#9AB4D4", bevel=0.1)

def dino(p, k=1.0):
    if k <= 0: return
    s = k
    _kugel((p[0], p[1], 1.0 * s), 1.1 * s, "#EEF3FA", sc=(1.5, 0.9, 0.8), rough=0.95)
    for j in range(5):
        _kugel((p[0] + (1.4 + 0.25 * j) * s, p[1], (1.5 + 0.45 * j) * s), (0.42 - 0.03 * j) * s, "#EEF3FA", rough=0.95, seg=14)
    _kugel((p[0] + 2.75 * s, p[1] - 0.1 * s, 3.85 * s), 0.55 * s, "#EEF3FA", sc=(1.4, 0.9, 0.8), rough=0.95)
    funke((p[0] + 2.95 * s, p[1] - 0.55 * s, 4.0 * s), 0.07 * s, "#1E1E22", 0)
    for j in range(4):
        _kugel((p[0] - (1.5 + 0.35 * j) * s, p[1], (0.9 - 0.18 * j) * s), (0.42 - 0.08 * j) * s, "#EEF3FA", rough=0.95, seg=12)
    for dx in (-0.6, 0.6): cyl((p[0] + dx * s, p[1], 0.35 * s), 0.25 * s, 0.7 * s, "#EEF3FA", verts=12)

def schneebuergermeister(p, k=1.0):
    if k <= 0: return
    s = k * 1.5
    schneemann(p, s)
    box((p[0] + 0.1 * s, p[1] - 0.55 * s, 1.1 * s), (0.16 * s, 0.03, 1.1 * s), "#C0303A", bevel=0.02, rot=(0, math.radians(35), 0))

def schneehaufen_bild(p, k):
    """Schnee, der beim Bauen wächst (Pop)."""
    return 1.0 if k >= 1 else ease(k) * (1 + 0.15 * math.sin(k * 9))

# ---- Riesenschatten
def riese(p, s, yaw=0.0, **kw):
    schatten("eli", p, yaw=yaw, s=s, dicke=0.12, **kw)


def walk(t, f=2.2, a=22):
    s = math.sin(t * f * 6.283)
    return dict(leg_l=(a * s, 0, 0), leg_r=(-a * s, 0, 0))

def swalk(t, f=2.2, a=18):
    s = math.sin(t * f * 6.283)
    return dict(leg_l=(0, a * s, 0), leg_r=(0, a * s, 0))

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

SKULPT = ((-4.6, 7.2), (0.4, 6.4), (4.8, 7.2))
def skulpturen(k1=1.0, k2=1.0, k3=1.0):
    schloss(SKULPT[0], k1); dino(SKULPT[1], k2); schneebuergermeister(SKULPT[2] + (0,), k3)

def zuschauer(t, wer=(("granny", -3.8, 2.4), ("bo", -0.6, 2.0), ("mayor", 3.2, 2.4)), yaw=180, face="smile", hops=False):
    for i, (w, x, y) in enumerate(wer):
        z = 0.15 * abs(math.sin(t * 7 + i)) if hops else 0.0
        kw = dict(arm_l=(-160, 20, 0), arm_r=(-160, -20, 0)) if hops else {}
        fig(w, (x, y, z), face, yaw=yaw, **kw)

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Totale Straße: alle Schatten arbeiten – Elis Schatten dribbelt
    winterstadt(sc, seed=3, laternen=False)
    pg, sg = (-4.4, 3.4, 0), (-2.9, 3.9, 0)
    fig("granny", pg, "smile", yaw=15, arm_r=(-75, 0, 0)); tasse(hand(pg, 15, -75), 0.8)
    sschaufel("granny", sg, 0, t, owner=pg)
    schneehaufen((-0.6, 4.2, 0), 0.7, 0.5)
    pm, sm = (2.4, 3.4, 0), (4.0, 3.9, 0)
    fig("mailman", pm, "grin", yaw=-15, arm_r=(-110, 0, 0)); sandwich(hand(pm, -15, -110), 1.0)
    schatten("mailman", sm, arm_l=(0, 160, 0), arm_r=(0, -160, 0), **swalk(t, 1.6, 10))
    box((sm[0], sm[1], 3.05), (1.6, 0.35, 0.9), SCH, bevel=0.12)
    for j in range(4): box((sm[0] - 0.5 + 0.33 * j, sm[1] - 0.2, 3.5 + 0.04 * (j % 2)), (0.34, 0.03, 0.24), "#FAF4E2", bevel=0.01, rot=(0, math.radians(-10 + 7 * j), 0))
    band(pm, sm);
    pe, se = (-0.7, 0.4, 0), (0.8, 0.9, 0)
    tx = wz(nr, 8)
    fig("eli", pe, "worried" if t > tx else mund(nr, t, "smile"), yaw=25 if t > tx else 0, arm_l=(-30, 40, 0) if t > tx else (0, 0, 0),
        arm_r=(-30, -40, 0) if t > tx else (0, 0, 0))
    sdribbel("eli", se, 0, t, f=2.6); band(pe, se)
    k = ease(t / dauer(nr))
    kam(sc, (0.0, -7.4 + 0.8 * k, 2.4), (0, 2.4, 1.8), lens=18, fokus=9.0, blende=5)

def s2(sc, t, nr):   # Huss – Eli dribbelt, sein Schatten dribbelt mit
    winterstadt(sc, seed=5)
    box((0.6, 1.2, 0.06), (14, 9, 0.08), "#C8623A", bevel=0, rough=0.6, tex="asphalt")
    p = (t * 3.3) % 1.0; bz = 0.25 + 0.95 * abs(math.cos(p * math.pi)); ar = -40 - 30 * abs(math.cos(p * math.pi))
    pe = (-0.6, 0.4, 0.1)
    figur("eli", (pe[0], pe[1], 0.1 + 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(pe[0] + 0.55, pe[1] - 0.35, bz + 0.1)
    se = (1.1, 1.1, 0.1)
    sdribbel("eli", se, 0, t, f=3.3, ph=0.5); band(pe, se, z=0.11)
    dx, dz = wackel(t, 0.04)
    kam(sc, (0.6 + dx, -4.6, 2.2 + dz), (0.5, 0.6, 1.9), lens=28, fokus=5.0, blende=2.4, fill=200)

def s3(sc, t, nr):   # Dein Schatten macht die Arbeit. Du schaust nur zu.
    winterstadt(sc, seed=7)
    pk, sk = (-1.0, 0.9, 0), (0.6, 1.5, 0)
    tw = wz(nr, 8)
    fig("kid1", pk, "closed" if t > wz(nr, 10) else mund(nr, t, "smile"), yaw=20, arm_r=(-115 if t > tw else -80, 0, 0))
    tasse(hand(pk, 20, -115 if t > tw else -80), 0.8)
    sschaufel("kid1", sk, 0, t, owner=pk)
    schneehaufen((3.4, 2.0, 0), 1.0 * (1 - 0.3 * ease(t / dauer(nr))), 0.6)
    kam(sc, (0.4, -5.0, 2.0), (0.3, 1.4, 1.7), lens=24, fokus=5.6, blende=3)

def s4(sc, t, nr):   # Grannys Schatten strickt jeden Morgen einen Schal. 300 Schals.
    zimmer(sc, "#F2E2C8")
    sessel(-1.4, 2.0)
    fig("granny", (-1.4, 1.75, -0.25), "smile" if t < wz(nr, 9) else mund(nr, t, "smile"), yaw=15, leg_l=(-85, 5, 0), leg_r=(-85, -5, 0),
        arm_r=(-60, 0, 0), arm_l=(-60, 0, 0))
    ps = (0.6, 2.3, 0)
    w = math.sin(t * 9)
    schatten("granny", ps, arm_l=(0, -28 - 6 * w, 0), arm_r=(0, 28 - 6 * w, 0))
    hl = (ps[0] - 0.42, ps[1] - 0.1, 1.25); hr = (ps[0] + 0.42, ps[1] - 0.1, 1.25)
    stab(hl, (ps[0] + 0.25 + 0.1 * w, ps[1] - 0.15, 1.75), 0.02, "#C8CCD2")
    stab(hr, (ps[0] - 0.25 - 0.1 * w, ps[1] - 0.15, 1.75), 0.02, "#C8CCD2")
    L = 0.3 + 0.25 * t
    box((ps[0], ps[1] - 0.18, 1.2 - L / 2), (0.36, 0.05, L), "#E8463C", bevel=0.02, tex="streifen")
    _kugel((ps[0] + 0.5, ps[1] - 0.4, 0.2), 0.2, "#E8463C", seg=14)
    n = 8 + int(10 * ease((t - wz(nr, 9)) / 1.4))
    schal_stapel((2.4, 2.8, 0), n)
    if t > wz(nr, 11): text3d("300", (2.4, 2.4, 0.4 + n * 0.2 + 0.5), 0.5, "#FFD23A", extrude=0.04)
    k = ease(t / dauer(nr))
    kam(sc, (0.4, -4.4 + 0.4 * k, 1.9), (0.5, 1.8, lerp(1.5, 2.0, k)), lens=24, fokus=5.6, blende=3)

def s5(sc, t, nr):   # Der Schatten des Postboten trägt alle Briefe. Der Postbote trägt ein Sandwich.
    winterstadt(sc, seed=4)
    x = -2.4 + 0.7 * t
    pm = (x, 0.4, 0)
    tb = wz(nr, 9)
    fig("mailman", pm, ("o" if (t * 3) % 1 < 0.5 else "grin") if t > tb else mund(nr, t, "smile"), yaw=50, arm_r=(-105, 0, 0), **walk(t))
    sandwich(hand(pm, 50, -105), 1.0)
    sm = (x + 1.2, 1.4, 0)
    schatten("mailman", sm, arm_l=(0, 165, 0), arm_r=(0, -165, 0), **swalk(t, 2.2, 14))
    box((sm[0], sm[1], 3.5), (1.9, 0.4, 1.1), SCH, bevel=0.14)
    for j in range(6): box((sm[0] - 0.7 + 0.28 * j, sm[1] - 0.22, 4.05 + 0.05 * (j % 2)), (0.32, 0.03, 0.22), "#FAF4E2", bevel=0.01, rot=(0, math.radians(-12 + 6 * j), 0))
    for j in range(3):
        u = ((t * 0.8 + j * 0.33) % 1.0)
        box((sm[0] - 0.4 - 1.2 * u, sm[1] - 0.3, 4.2 + 0.8 * u - 1.5 * u * u), (0.3, 0.02, 0.2), "#FAF4E2", bevel=0.01, rot=(0, u * 4, 0))
    band(pm, sm)
    k = ease((t - wz(nr, 7) + 0.3) / 0.8)
    kam(sc, (x + lerp(0.8, 0.0, k), lerp(-6.2, -3.6, k), 2.1), (x + lerp(0.8, 0.1, k), 1.0, lerp(2.0, 2.3, k)), lens=24, fokus=lerp(6.5, 4.0, k), blende=3)

def s6(sc, t, nr):   # Der Schatten des Bürgermeisters hält alle Reden. Den echten Bürgermeister hat seit 6 Jahren keiner reden hören.
    marktplatz(sc)
    rednerpult(0.3, 8.6)
    sp = (0.3, 9.2, 0)
    w = math.sin(t * 6)
    schatten("mayor", sp, arm_r=(0, -125 - 20 * w, 0), arm_l=(0, 20, 0))
    if t < wz(nr, 7):
        for j, (dx, txt) in enumerate(((-1.4, "BLAH"), (1.6, "BLAH"))):
            if (t * 2 + j * 0.5) % 1 < 0.6: text3d(txt, (sp[0] + dx, sp[1] - 0.6, 3.1 + 0.3 * j), 0.38, "#FFD23A", extrude=0.03)
    pm = (-1.7, 9.0, 0)
    fig("mayor", pm, "smile", yaw=10, arm_l=(-70, -30, 0), arm_r=(-70, 30, 0))
    if t > wz(nr, 14): text3d("6 YEARS", (pm[0], pm[1] - 0.6, 3.2), 0.4, "#FFD23A", extrude=0.04)
    for i, (w_, x, y) in enumerate((("kid1", -3.4, 5.6), ("kid2", 3.4, 6.0), ("baker", 4.4, 7.0))):
        fig(w_, (x, y, 0), "smile", yaw=180 - 25 * (i - 0.6))
    k = ease(t / dauer(nr))
    kam(sc, (lerp(1.6, 0.8, k), lerp(-0.4, 2.0, k), 3.0), (-0.6, 9.0, 2.0), lens=24, fokus=lerp(9.6, 7.4, k), blende=4)

def s7(sc, t, nr):   # Bos Schatten macht seine Hausaufgaben. Lehrerin: „ein bisschen dunkel“.
    a = wz(nr, 5)
    zimmer(sc, "#D8E8F4")
    schreibtisch(0.6, 2.6)
    n = min(6, 1 + int(t * 2.5))
    if t < a:
        sp = (0.6, 3.3, 0)
        w = math.sin(t * 14)
        schatten("bo", sp, arm_r=(0, 40 + 8 * w, 0), arm_l=(0, -20, 0))
        heft((0.6, 2.5, 1.06), n)
        pb = (-1.9, 1.8, 0)
        bz = 2.6 + 0.6 * abs(math.sin(t * 3.5))
        fig("bo", pb, "grin", yaw=25, arm_r=(-150, 0, 0), arm_l=(-150, 0, 0))
        ball(pb[0], pb[1] - 0.3, bz + 0.6)
        kam(sc, (-0.4, -2.8, 2.0), (-0.4, 2.2, 1.6), lens=22, fokus=4.4, blende=3)
    else:
        heft((0.6, 2.5, 1.06), 6, 1.0)
        box((0.6, 2.5, 1.075), (0.66, 0.5, 0.004), "#15151F", bevel=0)
        if t > wz(nr, 9): text3d("a little dark...", (0.6, 2.1, 1.09), 0.09, "#E8463C", rot=(0, 0, 0), extrude=0.003)
        kam(sc, (0.6, 1.4, 2.25), (0.6, 2.45, 1.06), lens=30, fokus=1.45, blende=4, fill=150)

def s8(sc, t, nr):   # Bei Sonnenuntergang werden Schatten lang. Größer als ein Haus.
    d = dauer(nr); k = ease(t / d)
    winterstadt(sc, seed=8, k=lerp(0.0, 1.0, k), laternen=False)
    pk, sp = (-1.6, 0.4, 0), (0.6, 1.4, 0)
    g = ease((t - wz(nr, 3)) / (wz(nr, 9) - wz(nr, 3)))
    s = lerp(1.0, 3.6, g)
    fig("kid2", pk, "o" if g > 0.5 else mund(nr, t, "smile"), yaw=35, head_tilt=0)
    schatten("kid2", sp, s=s, arm_l=(0, 40 * g, 0), arm_r=(0, -40 * g, 0))
    band(pk, sp, w=0.5 + 0.3 * g)
    kam(sc, (0.0, -7.0, 2.0), (0.0, 2.0, lerp(2.2, 4.6, g)), lens=20, fokus=8.0, blende=6)

def s9(sc, t, nr):   # Dann bin da ich, Eli. Mein Schatten macht keine Aufgaben – nur Basketball.
    winterstadt(sc, seed=11)
    pe, se = (-1.0, 0.6, 0), (0.8, 1.2, 0)
    tw = wz(nr, 3)
    fig("eli", pe, "worried" if t > wz(nr, 6) else mund(nr, t, "grin"), yaw=15 if t > wz(nr, 6) else 0,
        arm_r=(-160 + 15 * math.sin(t * 12), -20, 0) if t < tw + 0.3 else (0, 0, 0))
    if t < wz(nr, 11):
        schatten("eli", se, arm_r=(0, -172, 0), arm_l=(0, 20, 0))
        h = shand(se, 0, 172, 1)
        sball((h[0], h[1], h[2] + 0.34)); drehlinien((h[0], h[1], h[2] + 0.34), t)
    else:
        sdribbel("eli", se, 0, t, f=3.0)
    band(pe, se)
    kam(sc, (0.0, -5.4, 2.1), (0.0, 1.0, 2.0), lens=24, fokus=6.0, blende=3)

def s10(sc, t, nr):  # „Schaufel den Schnee!“ – Es dribbelt. „Bitte!“ – Es macht einen Spin.
    winterstadt(sc, seed=12)
    schneehaufen((-0.4, 2.6, 0), 1.2, 0.7); schneehaufen((2.8, 2.9, 0), 1.0, 0.6)
    pe, se = (-1.4, 0.6, 0), (0.9, 1.2, 0)
    tb, ts = wz(nr, 9), wz(nr, 10)
    if t < tb - 0.1:
        fig("eli", pe, mund(nr, t, "smile"), yaw=-25, arm_r=(-90, 0, 0))
        hp = hand(pe, -25, -90)
        stab((hp[0], hp[1], hp[2] + 0.4), (hp[0] + 0.25, hp[1] - 0.25, hp[2] - 1.0), 0.04, "#966440")
        box((hp[0] + 0.3, hp[1] - 0.28, hp[2] - 1.15), (0.5, 0.1, 0.45), "#9AA0A8", bevel=0.02, rot=(0, 0, math.radians(-25)))
    else:
        fig("eli", pe, mund(nr, t, "worried"), yaw=-25, arm_l=(-85, -28, 0), arm_r=(-85, 28, 0))
        box((pe[0] + 0.9, pe[1] - 0.2, 0.15), (0.5, 0.1, 0.25), "#9AA0A8", bevel=0.02)
    yaw = 0.0
    if t > ts: yaw = 360 * ease((t - ts) / 0.7)
    if t < wz(nr, 6) - 0.2:
        schatten("eli", se, arm_l=(0, 10, 0), arm_r=(0, -10, 0))
    else:
        sdribbel("eli", se, yaw, t, f=3.0)
    if t > ts and (t - ts) < 0.9: drehlinien((se[0], se[1], 1.2), t, 1.1)
    band(pe, se)
    kam(sc, (-0.2, -5.4, 2.0), (-0.1, 1.2, 1.8), lens=24, fokus=6.2, blende=3)

def s11(sc, t, nr):  # „Eli! Dein Gehweg!“ ruft Granny. Jeden Morgen.
    winterstadt(sc, seed=12, laternen=False)
    schneehaufen((-0.4, 2.6, 0), 1.2, 0.7); schneehaufen((2.8, 2.9, 0), 1.0, 0.6); schneehaufen((1.0, -0.6, 0), 1.1, 0.5)
    pe, se = (0.8, 0.8, 0), (2.3, 1.4, 0)
    fig("eli", pe, "worried", yaw=-40)
    sdribbel("eli", se, 0, t, f=3.0); band(pe, se)
    s_ = math.sin(t * 14)
    pg = (-2.8, -1.2, 0)
    fig("granny", pg, mund(nr, t, "worried"), yaw=120, arm_r=(-160 + 15 * s_, -15, 0), arm_l=(-20, 10, 0))
    kam(sc, (-0.6, -7.4, 1.9), (-0.4, 0.0, 2.0), lens=22, fokus=6.4, blende=3)

def s12(sc, t, nr):  # Der Schatten des Bürgermeisters hängt ein Plakat auf. Großer Schneemann-Wettbewerb. Samstag, Sonnenuntergang.
    marktplatz(sc)
    u = ease(t / wz(nr, 7))
    for dx in (-1.2, 1.2): box((0.8 + dx, 4.06, 1.6), (0.14, 0.14, 3.2), "#7E5634", bevel=0.03, tex="holz")
    pz = lerp(0.9, 1.9, u)
    plakat(0.8, 3.95, pz)
    sp = (2.8, 4.4, 0)
    schatten("mayor", sp, arm_l=(0, lerp(60, 95, u), 0), arm_r=(0, -15, 0))
    band((-1.2, 3.4, 0), sp)
    fig("mayor", (-1.2, 3.4, 0), "smile", yaw=20)
    fig("eli", (-2.6, 1.6, 0), "o" if t > wz(nr, 9) else "smile", yaw=30)
    kam(sc, (0.2, -3.6, 2.2), (0.5, 3.6, 2.0), lens=24, fokus=7.2, blende=3)

def s13(sc, t, nr):  # „Der größte Schneemann gewinnt die goldene Schaufel!“
    marktplatz(sc)
    sp = (0.9, 3.2, 0)
    u = ease(t / 0.6)
    ang = lerp(40, 168, u)
    schatten("mayor", sp, arm_r=(0, -ang, 0), arm_l=(0, 30, 0))
    h = shand(sp, 0, ang, 1)
    goldschaufel((h[0] - 0.25, h[1] - 0.1, h[2] - 0.2), (h[0] + 0.25, h[1] - 0.1, h[2] + 1.0))
    if t > wz(nr, 5) - 0.1: funkeln((h[0] + 0.35, h[1] - 0.2, h[2] + 1.2), t, 7, 0.7)
    band((-0.9, 2.8, 0), sp)
    fig("mayor", (-0.9, 2.8, 0), "smile", yaw=15)
    kam(sc, (0.0, -3.8, 2.3), (0.3, 2.8, 2.6), lens=24, fokus=6.6, blende=3)

def s14(sc, t, nr):  # „Eine Regel. Schatten bauen. Menschen schauen zu.“
    marktplatz(sc)
    sp = (0.5, 3.2, 0)
    schatten("mayor", sp, arm_r=(0, -150, 0), arm_l=(0, 150, 0))
    zl = []
    if t > wz(nr, 2) - 0.1: zl.append(("SHADOWS BUILD.", 0.3, "#15151F"))
    if t > wz(nr, 4) - 0.1: zl.append(("PEOPLE WATCH.", 0.3, "#C83832"))
    schild(0.5, 3.0, 2.55, zl if zl else [("", 0.24, "#15151F")], w=2.6, hgt=1.2, pfosten=False)
    band((-1.3, 2.8, 0), sp)
    fig("mayor", (-1.3, 2.8, 0), "smile", yaw=15)
    kam(sc, (0.2, -2.6, 2.4), (0.3, 3.0, 2.5), lens=24, fokus=5.6, blende=3)

def s15(sc, t, nr):  # Mein Schatten hat noch nie Schnee angefasst – außer um ihn nach mir zu werfen.
    winterstadt(sc, seed=15)
    pe, se = (-1.2, 0.8, 0), (0.9, 1.3, 0)
    tw, tt = wz(nr, 9), wz(nr, 12)
    hit = t > tt
    fig("eli", pe, "schock" if hit else mund(nr, t, "smile"), yaw=25, head_tilt=-8 if hit else 0)
    if hit: spritzer(welt(pe, 25, (0, -0.4, 2.3)), 12, 0.28)
    if t < tw - 0.4:
        sdribbel("eli", se, 0, t, f=3.0)
    else:
        u = clamp((t - (tw - 0.4)) / 0.4)
        ang = lerp(30, 175, ease(u)) if t < tw else lerp(175, 60, ease((t - tw) / 0.25))
        schatten("eli", se, arm_l=(0, 30, 0), arm_r=(0, -ang, 0))
        h = shand(se, 0, ang, 1)
        if t < tw: schneeball(h, 0.2)
        elif not hit:
            p, f = flug(t, tw, tt - tw, h, welt(pe, 25, (0, -0.4, 2.3)), 0.6); schneeball(p, 0.2); spur(h, p)
    band(pe, se)
    kam(sc, (-0.4, -4.6, 2.0), (-0.2, 1.0, 2.0), lens=24, fokus=5.4, blende=3)

def s16(sc, t, nr):  # Freitag: Ich bettle. „Nur ein Schneeball?“ Er macht einen. Und wirft ihn auf Bo.
    winterstadt(sc, seed=16)
    pe, se, pb = (-1.8, 0.6, -0.4), (0.2, 1.3, 0), (2.9, 0.4, 0)
    tm, tw, tb = wz(nr, 7), wz(nr, 11), wz(nr, 14)
    fig("eli", pe, mund(nr, t, "worried"), yaw=-30, arm_l=(-85, -28, 0), arm_r=(-85, 28, 0))
    schneehaufen((pe[0], pe[1], 0), 0.75, 0.45)
    hitb = t > tb
    fig("bo", pb, "schock" if hitb else "smile", yaw=-20, head_tilt=8 if hitb else 0)
    if hitb: spritzer(welt(pb, -20, (0, -0.4, 2.3)), 12, 0.28)
    if t < tm:
        schatten("eli", se, arm_l=(0, 10, 0), arm_r=(0, -10, 0))
    elif t < tw:
        w = math.sin(t * 12)
        schatten("eli", se, arm_l=(0, -30 - 5 * w, 0), arm_r=(0, 30 - 5 * w, 0))
        schneeball((se[0], se[1] - 0.15, 1.3), 0.08 + 0.14 * ease((t - tm) / 0.6))
    else:
        ang = lerp(175, 70, ease((t - tw) / 0.25))
        schatten("eli", se, arm_l=(0, 20, 0), arm_r=(0, -ang, 0))
        if not hitb:
            a = shand(se, 0, 175, 1)
            p, f = flug(t, tw, tb - tw, a, welt(pb, -20, (0, -0.4, 2.3)), 0.8); schneeball(p, 0.22); spur(a, p)
    band((pe[0], pe[1], 0), se)
    kam(sc, (0.5, -7.6, 2.0), (0.5, 0.9, 1.6), lens=22, fokus=8.4, blende=3)

def s17(sc, t, nr):  # „Hey!“ ruft Bo. Dann kommt Lily vorbei. „Hi, Eli.“ Ihr Schatten winkt. Meiner dribbelt.
    winterstadt(sc, seed=16)
    pe, se, pb = (-2.0, 0.6, 0), (-0.4, 1.4, 0), (3.4, 0.6, 0)
    fig("bo", pb, "schock" if t < wz(nr, 3) else "worried", yaw=-40, arm_l=(-120, 30, 0) if t < wz(nr, 3) else (0, 0, 0),
        arm_r=(-120, -30, 0) if t < wz(nr, 3) else (0, 0, 0))
    spritzer(welt(pb, -40, (0, -0.4, 2.3)), 12, 0.28)
    t3, t6, t7 = wz(nr, 3), wz(nr, 6), wz(nr, 7)
    lx = lerp(6.4, 0.9, ease((t - t3) / max(0.2, t6 - t3)))
    pl = (lx, -0.9, 0)
    wink = t > t7 - 0.1
    fig("lily", pl, mund(nr, t, "smile") if wink else "smile", yaw=-70 if not wink else -40,
        arm_r=(-160 + 15 * math.sin(t * 12), -15, 0) if wink else (0, 0, 0), **({} if t > t6 else walk(t)))
    sl = (lx + 1.3, -0.1, 0)
    schatten("lily", sl, arm_r=(0, -150 - 20 * math.sin(t * 12), 0) if t > wz(nr, 10) - 0.1 else (0, -10, 0), arm_l=(0, 10, 0))
    band(pl, sl)
    fig("eli", pe, "grin" if wink else "smile", yaw=-20)
    if t > wz(nr, 8): herz((pe[0] + 0.1, pe[1] - 0.3, 2.95 + 0.06 * math.sin(t * 6)), 0.16)
    if t > wz(nr, 12) - 0.1: sdribbel("eli", se, 0, t, f=3.0)
    else: schatten("eli", se, arm_l=(0, 10, 0), arm_r=(0, -10, 0))
    band(pe, se)
    kam(sc, (0.6, -8.6, 2.1), (0.7, 0.6, 1.8), lens=22, fokus=9.0, blende=3)

def rollen(who, p, t, r, owner=None, s=1.0):
    """Schatten schiebt eine wachsende Schneekugel seitlich."""
    schatten(who, p, s=s, arm_r=(0, -80, 0), arm_l=(0, -55, 0), **swalk(t, 1.8, 12))
    schneeball((p[0] + (0.95 + r) * s, p[1] - 0.2, r), r)
    if owner is not None: band(owner, p)

def s18(sc, t, nr):  # Samstag, 16 Uhr. Jeder Schatten rollt Schnee.
    a = wz(nr, 3)
    marktplatz(sc, k=0.3, stunde=4.0)
    if t < a:
        kam(sc, (0.0, 5.0, 6.6), (0.0, 12.4, 7.4), lens=40, fokus=7.5, blende=4, fill=120)
        return
    tt = t - a
    for i, (w, x, y) in enumerate((("granny", -6.0, 7.6), ("bo", -1.4, 6.2), ("mayor", 2.6, 7.6))):
        rollen(w, (x + 0.5 * tt, y, 0), t + i, 0.35 + 0.28 * tt)
    zuschauer(t, (("granny", -5.4, 3.0), ("bo", -4.2, 2.0), ("mayor", 5.0, 2.6)), yaw=180)
    kam(sc, (0.0, -4.4, 6.4), (0.0, 7.0, 1.0), lens=22, fokus=13.0, blende=5)

def s19(sc, t, nr):  # Grannys Schatten baut ein Schloss. Bos einen Dinosaurier. Der des Bürgermeisters einen Schnee-Bürgermeister.
    marktplatz(sc, k=0.42)
    k1 = schneehaufen_bild(None, (t - wz(nr, 3)) / 0.5); k2 = schneehaufen_bild(None, (t - wz(nr, 7)) / 0.5)
    k3 = schneehaufen_bild(None, (t - wz(nr, 12)) / 0.5)
    skulpturen(k1 if t > wz(nr, 3) else 0, k2 if t > wz(nr, 7) else 0, k3 if t > wz(nr, 12) else 0)
    for (w, (x, y), kk) in (("granny", SKULPT[0], k1), ("bo", SKULPT[1], k2), ("mayor", SKULPT[2], k3)):
        up = kk >= 1 and kk > 0
        schatten(w, (x + 2.2, y - 0.6, 0), arm_l=(0, 150 if up else 20, 0), arm_r=(0, -150 if up else -20, 0))
    zuschauer(t, (("granny", -4.4, 2.0), ("bo", 0.2, 1.6), ("mayor", 4.4, 2.0)), yaw=180)
    k = ease(t / dauer(nr))
    kam(sc, (lerp(-0.8, 0.8, k), -4.0, 4.0), (0.0, 6.6, 1.8), lens=22, fokus=10.0, blende=5)

def s20(sc, t, nr):  # Mein Schatten sitzt auf der Bank und dreht den Ball auf einem Finger.
    marktplatz(sc, k=0.5)
    skulpturen()
    bank(2.4, 3.4)
    sp = (2.4, 3.3, -0.25)
    schatten("eli", sp, arm_r=(0, -172, 0), arm_l=(0, 20, 0), leg_l=(-85, 5, 0), leg_r=(-85, -5, 0))
    h = shand(sp, 0, 172, 1)
    sball((h[0], h[1], h[2] + 0.34)); drehlinien((h[0], h[1], h[2] + 0.34), t)
    pe = (-0.2, 2.2, 0)
    fig("eli", pe, "worried", yaw=-30, arm_l=(-30, 40, 0), arm_r=(-30, -40, 0))
    band(pe, (sp[0], sp[1], 0))
    kam(sc, (1.4, -3.4, 1.9), (1.7, 3.0, 2.0), lens=24, fokus=6.4, blende=2.8)

def s21(sc, t, nr):  # „Eli hat nichts!“ sagt der Schatten des Bürgermeisters. „Fünf Minuten bis Sonnenuntergang!“
    marktplatz(sc, k=0.62)
    skulpturen()
    sp = (1.8, 4.6, 0)
    w = math.sin(t * 10)
    schatten("mayor", sp, arm_l=(0, 92 + 4 * w, 0), arm_r=(0, -150 if t > wz(nr, 7) - 0.1 else -20, 0))
    if t > wz(nr, 7) - 0.1:
        text3d("5 MIN", (sp[0] - 0.9, sp[1] - 1.8, 3.3), 0.6, "#FFD23A", extrude=0.04)
    fig("mayor", (3.4, 5.4, 0), "smile", yaw=-10)
    band((3.4, 5.4, 0), sp)
    pe = (-1.6, 3.0, 0)
    fig("eli", pe, "schock" if t < wz(nr, 3) else "worried", yaw=30)
    kam(sc, (0.0, -3.6, 2.4), (0.0, 4.4, 2.2), lens=24, fokus=7.4, blende=3)

def s22(sc, t, nr):  # Dann berührt die Sonne die Hügel. Und jeder Schatten wird lang. Richtig lang.
    k = lerp(0.65, 1.0, ease(t / wz(nr, 5)))
    marktplatz(sc, k=k)
    skulpturen()
    g = ease((t - wz(nr, 6)) / (wz(nr, 12) - wz(nr, 6)))
    s = lerp(1.0, 2.6, g)
    for i, (w, x, y, ox, oy) in enumerate((("granny", -5.0, 9.4, -6.6, 6.0), ("bo", -0.8, 9.6, -1.8, 5.0), ("mayor", 2.4, 10.2, 2.0, 5.4), ("lily", 6.6, 9.8, 5.8, 5.2))):
        schatten(w, (x, y, 0), s=s, arm_l=(0, 30 * g, 0), arm_r=(0, -30 * g, 0))
        fig(w, (ox, oy, 0), "o" if g > 0.4 else "smile", yaw=180 - 10 * (i - 1.5))
        band((ox, oy, 0), (x, y, 0))
    kam(sc, (5.0, -9.0, 1.6), (-1.0, 9.0, 4.0), lens=22, fokus=15.0, blende=6, fill=120)

def s23(sc, t, nr):  # Mein Schatten steht auf. Größer als das Rathaus. Und hebt einen Schneeball auf.
    marktplatz(sc, k=1.0)
    skulpturen()
    bank(2.4, 3.4)
    t2, t5, t11, t13 = wz(nr, 2), wz(nr, 5), wz(nr, 11), wz(nr, 13)
    pe = (0.0, 0.6, 0)
    fig("eli", pe, "o" if t > t2 + 0.3 else "worried", yaw=150, head_tilt=0)
    if t < t2:
        schatten("eli", (2.4, 3.3, -0.25), leg_l=(-85, 5, 0), leg_r=(-85, -5, 0))
    else:
        g = ease((t - t2) / (t5 - t2))
        s = lerp(1.0, 5.6, g)
        sp = (lerp(2.4, 7.0, g), lerp(3.3, 9.0, g), 0)
        ang = 20
        if t > t11: ang = lerp(20, 60, ease((t - t11) / 0.4))
        schatten("eli", sp, s=s, dicke=0.12, arm_l=(0, 25, 0), arm_r=(0, -ang, 0))
        if t > t11:
            h = shand(sp, 0, ang, 1, s)
            schneeball((h[0], h[1] - 0.6, h[2] - 0.5), 0.7)
    band(pe, (2.4, 3.3, 0))
    kam(sc, (-2.4, -9.0, 1.0), (3.2, 9.0, 6.4), lens=18, fokus=12.0, blende=6, fill=120)

def strasse_riese(t, x, s, r, f, ph):
    """Riesenschatten dribbelt eine Schneekugel (Radius r) die Hauptstraße entlang."""
    p = (x, -4.0, 0)
    c = abs(math.cos(((t * f + ph) % 1.0) * math.pi))
    ang = 30 + 24 * c
    schatten("eli", p, s=s, dicke=0.12, arm_r=(0, -ang, 0), arm_l=(0, 18, 0), **swalk(t, f * 0.5, 14))
    h = shand(p, 0, ang, 1, s)
    bx = h[0] + max(0.0, r - 0.8)
    bz = lerp(r, max(r, h[2] - r), c)
    schneeball((bx, -5.8, bz), r)
    if c < 0.25: wolke_schnee((bx, -5.8, 0.2), c / 0.25 * 0.6 + 0.2, 14, r * 1.3, seed=int(t * f))
    return bx

def s24(sc, t, nr):  # Er dribbelt die Hauptstraße hinunter. Huss. Huss. Huss.
    winterstadt(sc, seed=21, x0=-40, x1=40, k=1.0)
    f, ph = bounce_ph(nr, 5, 6)
    x = -12.0 + 3.2 * t
    strasse_riese(t, x, 5.0, 0.9, f, ph)
    auto(x + 10, -8.0, "#3A7BE0")
    kam(sc, (x + 6.0, -20.0, 1.4), (x + 1.0, -5.0, 6.0), lens=20, fokus=15.0, blende=6, fill=120)

def s25(sc, t, nr):  # Mit jedem Aufprall wird die Kugel größer. Autogroß. Hausgroß.
    winterstadt(sc, seed=21, x0=-40, x1=40, k=1.0)
    f, ph = bounce_ph(nr, 2, 6)
    x = -4.8 + 3.0 * t
    t7, t9 = wz(nr, 7), wz(nr, 9)
    if t < t7: r = lerp(0.9, 1.6, ease(t / t7))
    elif t < t9: r = lerp(1.6, 2.2, ease((t - t7) / (t9 - t7)))
    else: r = lerp(2.2, 3.4, ease((t - t9) / 0.5))
    bx = strasse_riese(t, x, 5.0, r, f, ph)
    auto(3.2, -8.6, "#E2463C")
    kam(sc, (x + 7.0, -19.0, 2.6), (x + 3.2, -4.0, 5.6), lens=18, fokus=15.0, blende=6, fill=120)

def s26(sc, t, nr):  # Dann springt er. Und knallt ihn rein. Genau oben aufs Rathaus.
    t2, t4, t5 = wz(nr, 2), wz(nr, 4), wz(nr, 5)
    drin = t > t5
    marktplatz(sc, k=1.0, kopf=1.0 if drin else 0.0)
    skulpturen()
    R = 3.6
    s = 5.6
    if t < t2:
        p = (10.0, 9.0, 0); ang = 60
        schatten("eli", p, s=s, dicke=0.12, arm_r=(0, -ang, 0), arm_l=(0, 20, 0))
        h = shand(p, 0, ang, 1, s); schneeball((h[0] + R * 0.6, h[1] - 0.8, h[2] - R * 0.6), R)
    elif not drin:
        u = (t - t2) / (t5 - t2)
        p = (lerp(10.0, 4.0, u), 9.0, 7.0 * math.sin(math.pi * min(1.0, u * 1.1)))
        ang = lerp(80, 175, ease(u * 1.6)) if u < 0.75 else lerp(175, 120, (u - 0.75) / 0.25)
        schatten("eli", p, s=s, dicke=0.12, arm_r=(0, -ang, 0), arm_l=(0, -ang * 0.8, 0), leg_l=(0, 15, 0), leg_r=(0, -15, 0))
        h = shand(p, 0, ang, 1, s)
        ziel = (RX, RY - 0.4, RH + 0.45 + R * 0.92)
        q = lerp3((h[0], h[1] - 0.8, h[2] + R * 0.7), ziel, ease(max(0.0, (u - 0.55) / 0.45)))
        schneeball(q, R)
    else:
        u = clamp((t - t5) / 0.6)
        p = (lerp(4.0, 9.0, u), 9.0, 0)
        schatten("eli", p, s=s, dicke=0.12, arm_r=(0, -150, 0), arm_l=(0, 150, 0))
        wolke_schnee((RX, RY - 2.0, RH + 1.0), clamp((t - t5) / 0.8), 30, 6.0, seed=5)
        if t - t5 < 0.7: text3d("SLAM!", (RX - 6.5, RY - 5.0, RH + 5.0), 1.6, "#FFE65A", extrude=0.1)
    zuschauer(t, (("granny", -3.0, 0.8), ("bo", -1.0, 0.4), ("mayor", 1.0, 0.6), ("eli", 2.8, 0.2)), yaw=180)
    kam(sc, (0.0, -22.0, 3.0), (0.6, 12.0, 8.6), lens=22, fokus=26.0, blende=8, fill=120)

def s27(sc, t, nr):  # Der größte Schneemann der Geschichte. Das Rathaus ist sein Bauch.
    marktplatz(sc, k=1.0, kopf=1.0, aeste=True)
    skulpturen()
    zuschauer(t, (("granny", -3.4, 1.6), ("bo", -1.4, 1.0), ("lily", 0.6, 1.2), ("mayor", 2.4, 1.4), ("mailman", 4.2, 1.8)), yaw=180, hops=True)
    schatten("eli", (11.0, 10.0, 0), s=5.6, dicke=0.12, arm_r=(0, -150, 0), arm_l=(0, 150, 0))
    k = ease(t / dauer(nr))
    kam(sc, (lerp(-6.0, -2.0, k), lerp(-16.0, -26.0, k), lerp(2.0, 6.0, k)), (0.0, 12.0, lerp(9.0, 8.0, k)), lens=20, fokus=28.0, blende=8, fill=120)

def s28(sc, t, nr):  # „Eli gewinnt!“ ruft der Bürgermeister. Seine echte Stimme. Zum ersten Mal seit sechs Jahren.
    marktplatz(sc, k=1.0, kopf=1.0, aeste=True)
    skulpturen()
    pm, pe = (0.6, 2.0, 0), (-1.4, 1.5, 0)
    fig("mayor", pm, "o" if t < wz(nr, 2) else mund(nr, t, "grin"), yaw=-20, arm_r=(-80, 0, 0), arm_l=(-30, 0, 0))
    h = hand(pm, -20, -80)
    goldschaufel((h[0] + 0.2, h[1] + 0.05, h[2] - 0.05), (h[0] - 0.7, h[1] - 0.15, h[2] + 0.1))
    funkeln((h[0] - 1.1, h[1] - 0.3, h[2] + 0.15), t, 6, 0.4)
    fig("eli", pe, lach(t) if t > 0.4 else "o", yaw=25, arm_r=(-100, 0, 0), arm_l=(-100, 0, 0))
    sp = (2.2, 3.2, 0)
    schatten("mayor", sp, auge=1.7, arm_l=(0, 130, 0), arm_r=(0, -130, 0))
    band(pm, sp)
    if t > wz(nr, 5): text3d("REAL VOICE!", (pm[0] + 0.4, pm[1] - 0.5, 3.4), 0.3, "#FFD23A", extrude=0.03)
    kam(sc, (0.2, -4.2, 2.1), (0.3, 2.0, 2.3), lens=24, fokus=6.0, blende=2.8, fill=250)

def s29(sc, t, nr):  # „Eli! Dein Gehweg!“ ruft Granny. Mein Schatten räumt ihn. Mit einem Aufprall.
    winterstadt(sc, seed=12, k=1.0, laternen=False)
    t9, t11 = wz(nr, 9), wz(nr, 11)
    tb = (t9 + t11) / 2
    weg = clamp((t - tb) / 0.35)
    for (x, y, r, h_) in ((-0.4, 2.6, 1.2, 0.7), (2.8, 2.9, 1.0, 0.6), (1.0, -0.6, 1.1, 0.5)):
        if weg < 1: schneehaufen((x, y, 0), r * (1 - weg), h_ * (1 - weg))
    wolke_schnee((1.2, 1.0, 0.3), clamp((t - tb) / 0.9), 30, 3.5, seed=9)
    pg = (-1.9, 1.4, 0)
    s_ = math.sin(t * 14)
    fig("granny", pg, mund(nr, t, "worried") if t < tb else "o", yaw=60 if t < wz(nr, 5) else 80, arm_r=(-160 + 15 * s_, -15, 0) if t < tb else (0, 0, 0))
    pe = (0.8, -0.6, 0)
    fig("eli", pe, "grin", yaw=-30)
    # Riesenschatten: Ball fällt einmal auf den Gehweg
    sp = (7.5, 4.0, 0); s = 5.0
    if t < t9 - 0.2:
        schatten("eli", sp, s=s, dicke=0.12, arm_r=(0, -20, 0), arm_l=(0, 20, 0))
    else:
        u = clamp((t - (t9 - 0.2)) / (t11 - t9 + 0.6))
        ang = lerp(110, 60, ease(min(1, u * 2))) if u < 0.5 else lerp(60, 110, ease((u - 0.5) * 2))
        schatten("eli", sp, s=s, dicke=0.12, arm_r=(0, 20, 0), arm_l=(0, ang, 0))
        h = shand(sp, 0, ang, -1, s)
        c = abs(math.cos(math.pi * u))
        bz = lerp(1.2, h[2] - 1.2, c)
        sball((lerp(h[0], 1.2, 1 - c), 1.2, bz), 1.2)
    kam(sc, (-2.4, -6.2, 2.2), (0.2, 1.2, 3.2), lens=18, fokus=6.5, blende=4)

def s30(sc, t, nr):  # Jetzt: Jeder Schatten macht die Aufgaben. Außer meiner.
    marktplatz(sc, kopf=1.0, aeste=True)
    skulpturen()
    sschaufel("granny", (-3.2, 4.0, 0), 0, t, owner=(-4.8, 3.4, 0))
    fig("granny", (-4.8, 3.4, 0), "smile", yaw=15)
    pm, sm = (2.6, 3.4, 0), (4.2, 4.0, 0)
    fig("mailman", pm, "grin", yaw=-15, arm_r=(-110, 0, 0)); sandwich(hand(pm, -15, -110), 1.0)
    schatten("mailman", sm, arm_l=(0, 160, 0), arm_r=(0, -160, 0), **swalk(t, 1.6, 10))
    box((sm[0], sm[1], 3.05), (1.6, 0.35, 0.9), SCH, bevel=0.12); band(pm, sm)
    pe, se = (-0.8, 0.8, 0), (0.7, 1.4, 0)
    fig("eli", pe, "grin" if t > wz(nr, 9) else mund(nr, t, "smile"), yaw=10, arm_r=(-60, 0, 0))
    h = hand(pe, 10, -60)
    goldschaufel((h[0], h[1], h[2] - 0.6), (h[0] + 0.2, h[1] + 0.1, h[2] + 0.9))
    sdribbel("eli", se, 0, t, f=3.0); band(pe, se)
    k = ease(t / dauer(nr))
    kam(sc, (0.0, -8.6 + 1.0 * k, 2.6), (0.0, 6.0, lerp(4.6, 3.4, k)), lens=22, fokus=9.5, blende=5)

def s31(sc, t, nr):  # Meiner spielt Basketball. Aber an Schneetagen ist er unbesiegt. Huss. Huss. Huss.
    winterstadt(sc, seed=5)
    box((0.6, 1.2, 0.06), (14, 9, 0.08), "#C8623A", bevel=0, rough=0.6, tex="asphalt")
    f, ph = bounce_ph(nr, 9, 10)
    tt = t
    c = abs(math.cos(((tt * f + ph) % 1.0) * math.pi))
    bz = 0.25 + 0.95 * c; ar = -40 - 30 * c
    pe = (-0.7, 0.4, 0.1)
    figur("eli", (pe[0], pe[1], 0.1), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0))
    ball(pe[0] + 0.55, pe[1] - 0.35, bz + 0.1)
    se = (1.0, 1.1, 0.1)
    sdribbel("eli", se, 0, t, f=f, ph=ph); band(pe, se, z=0.11)
    goldschaufel((2.9, 2.2, 0.1), (3.0, 2.2, 1.6))
    funkeln((3.0, 2.0, 2.0), t, 5, 0.4)
    if t > wz(nr, 7): text3d("UNDEFEATED", (0.3, 1.0, 3.6 + 0.05 * math.sin(t * 6)), 0.42, "#FFD23A", extrude=0.04)
    k = ease(t / (dauer(nr) + 0.75))
    kam(sc, (0.6, -5.2 + 0.8 * k, 2.3), (0.5, 0.8, lerp(1.9, 2.3, k)), lens=26, fokus=5.4, blende=2.6, fill=200)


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
