"""Folge 19 – „Everybody jumps one meter when they hiccup… except me“. 30-fps-Animation in Blender (Look A, Wintertag).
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

# ---------------- Hicks-Physik
def hop_dauer(h): return 0.42 + 0.2 * math.sqrt(max(0.0, h))

def hop(t, t0, h):
    u = (t - t0) / hop_dauer(h)
    return h * 4 * u * (1 - u) if 0 <= u <= 1 else 0.0

def hops(t, liste): return sum(hop(t, t0, h) for (t0, h) in liste)

def in_luft(t, liste): return any(0 <= (t - t0) / hop_dauer(h) <= 1 for (t0, h) in liste)

def gelandet(t, liste):
    """Zeit seit der letzten Landung (oder None)."""
    best = None
    for (t0, h) in liste:
        tl = t0 + hop_dauer(h)
        if t >= tl and (best is None or t - tl < best): best = t - tl
    return best

def hic_text(p, t, t0, s=0.32, txt="HIC!"):
    if 0 <= t - t0 < 0.45:
        k = ease((t - t0) / 0.12)
        text3d(txt, (p[0], p[1] - 0.05, p[2] + 0.25 * (t - t0)), s * (0.5 + 0.5 * k), "#FFD23A", extrude=0.03)

def plop(p, t, tl, n=10, seed=1):
    """Schnee-Puff bei der Landung."""
    if tl is None or tl > 0.45: return
    rr = random.Random(seed)
    for _ in range(n):
        a = rr.uniform(0, 6.283); L = 0.3 + 1.6 * tl
        funke((p[0] + L * math.cos(a), p[1] + L * math.sin(a) * 0.6, 0.12 + 0.5 * tl * rr.uniform(0.5, 1.2) - 1.2 * tl * tl),
              0.09 * (1 - tl / 0.45) + 0.02, "#FFFFFF", 0)

def fig_hic(who, pos, yaw, t, liste, ruhe="smile", luft="schock", hic=True, txt_s=0.3, seed=1, **kw):
    """Figur hickst: springt bei jedem t0 um h nach oben, landet immer auf den Füßen (Plop)."""
    z = hops(t, liste)
    oben = in_luft(t, liste)
    fc = ruhe
    for (t0, h) in liste:
        if t0 - 0.12 <= t < t0 + 0.12: fc = "closed"
    if oben and fc != "closed": fc = luft
    k = dict(kw)
    if oben:
        k.setdefault("arm_l", (-150, 30, 0)); k.setdefault("arm_r", (-150, -30, 0))
        k.setdefault("leg_l", (-20, 0, 0)); k.setdefault("leg_r", (20, 0, 0))
    figur(who, (pos[0], pos[1], pos[2] + z), fc, yaw=yaw, **k)
    if hic:
        for (t0, h) in liste: hic_text((pos[0] + 0.6, pos[1] - 0.3, pos[2] + 2.9 + hop(t0 + 0.1, t0, h)), t, t0, txt_s)
    plop(pos, t, gelandet(t, liste), seed=seed)
    return z

def eli_hic(pos, yaw, t, t0, ruhe="smile", nach=None, **kw):
    """Eli hickst – er selbst bleibt unten (nur ein kleiner Ruck)."""
    ruck = 0.06 * math.exp(-max(0, t - t0) * 12) if t >= t0 else 0.0
    if t0 - 0.12 <= t < t0 + 0.18: fc = "closed"
    elif t >= t0 + 0.18 and nach: fc = nach
    else: fc = ruhe
    figur("eli", (pos[0], pos[1], pos[2] + ruck), fc, yaw=yaw, **kw)
    hic_text((pos[0] - 0.6, pos[1] - 0.3, pos[2] + 2.9), t, t0, 0.26, "hic")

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
BX, BY, BDACH = -9.0, 23.0, 6.7      # Bäckerei am Platz (Dachhöhe)

TX, TY, TH = 0.0, 22.0, 16.0      # Uhrturm am Platz, Katze oben auf dem Balkon
KATZE_P = (TX - 0.5, TY - 2.75, TH - 0.2)
GLOCKE_P = (TX + 0.9, TY - 2.75, TH + 0.55)
FENSTER_Z = 6.5
def uhr_zeiger(x, y, z, h, m, r=1.3):
    for wink, L, d in ((h * 30 + m * 0.5, r * 0.55, 0.16), (m * 6, r * 0.85, 0.1)):
        a = math.radians(wink)
        box((x + math.sin(a) * L / 2, y - 0.1, z + math.cos(a) * L / 2), (d, 0.06, L), "#2A2420", bevel=0.01, rot=(0, a, 0))

def glocke(p, schwing=0.0):
    box((p[0], p[1], p[2] + 0.75), (0.1, 0.1, 0.5), "#5A4632", bevel=0.02)
    a = math.radians(schwing)
    q = (p[0] + 0.45 * math.sin(a), p[1], p[2] + 0.5 - 0.45 * math.cos(a))
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.42, radius2=0.18, depth=0.7, location=(q[0], q[1], q[2] + 0.05), rotation=(0, -a, 0))
    _fin(bpy.context.object, "#E0A630", 0, rough=0.25)
    _kugel((q[0] - 0.33 * math.sin(a), q[1], q[2] - 0.35), 0.1, "#8A6420", seg=10)

def katze(p, yaw=0.0, zitter=0.0, t=0.0, schreck=False):
    """Kleine orange Blockkatze (eigene Figur)."""
    dx = zitter * math.sin(t * 60)
    bpy.ops.object.empty_add(location=(p[0] + dx, p[1], p[2])); r = bpy.context.object; r.rotation_euler = (0, 0, math.radians(yaw))
    T = [box((0, 0.1, 0.22), (0.34, 0.62, 0.3), "#F09A3A", bevel=0.08),
         box((0, -0.28, 0.46), (0.36, 0.3, 0.3), "#F09A3A", bevel=0.08),
         box((0, -0.44, 0.42), (0.16, 0.04, 0.1), "#FFF0DC", bevel=0.02)]
    for sx in (-1, 1):
        T.append(cone((sx * 0.11, -0.28, 0.68), 0.07, 0.14, "#F09A3A", verts=4))
        T.append(_kugel((sx * 0.08, -0.435, 0.5), 0.045 if not schreck else 0.06, "#1E1E22", seg=8))
        for fy in (-0.12, 0.3): T.append(box((sx * 0.1, fy, 0.05), (0.08, 0.08, 0.12), "#F09A3A", bevel=0.02))
    T.append(cyl((0, 0.48, 0.5 + (0.12 if schreck else 0)), 0.04, 0.55, "#F09A3A", verts=8, rot=(math.radians(-20), 0, 0)))
    for o in T: o.parent = r
    return r

def turm(uhr=(11, 50), katze_an=True, schwing=0.0, t=0.0, zitter=0.0):
    x, y, h = TX, TY, TH
    box((x, y, h / 2), (4.0, 4.0, h), "#D8C29A", bevel=0.06, tex="ziegel")
    for zz in (4.0, 9.0, h - 0.2): box((x, y, zz), (4.4, 4.4, 0.35), "#BFA77E", bevel=0.05)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=3.1, depth=4.2, location=(x, y, h + 2.1), rotation=(0, 0, math.radians(45)))
    bpy.context.object.data.materials.append(mat("#C65A5A"))
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.0, depth=2.6, location=(x, y, h + 2.9), rotation=(0, 0, math.radians(45)))
    bpy.context.object.data.materials.append(mat(SCHNEE, 0.9))
    box((x, y - 2.03, FENSTER_Z), (1.1, 0.12, 1.5), "#FFFFFF", bevel=0.04)          # erstes Fenster
    box((x, y - 2.08, FENSTER_Z), (0.9, 0.06, 1.3), "#4E7AA8", bevel=0.03, rough=0.08)
    box((x, y - 2.3, FENSTER_Z - 0.8), (1.5, 0.6, 0.15), "#BFA77E", bevel=0.03)
    uz = h - 3.0
    cyl((x, y - 2.06, uz), 1.5, 0.12, "#5A4632", rot=(math.radians(90), 0, 0), verts=48)
    cyl((x, y - 2.12, uz), 1.35, 0.06, "#FCF8EB", rot=(math.radians(90), 0, 0), verts=48)
    for k in range(12):
        a = math.radians(k * 30); box((x + math.sin(a) * 1.15, y - 2.16, uz + math.cos(a) * 1.15), (0.08, 0.02, 0.22), "#2A2420", bevel=0, rot=(0, a, 0))
    uhr_zeiger(x, y - 2.12, uz, *uhr)
    box((x, y - 2.75, h - 0.4), (3.2, 1.4, 0.3), "#BFA77E", bevel=0.05)               # Balkon oben
    for sx in (-1.5, 1.5): box((x + sx, y - 3.35, h - 0.05), (0.1, 0.1, 0.5), "#7E5634", bevel=0.02)
    box((x, y - 3.35, h + 0.2), (3.1, 0.08, 0.08), "#7E5634", bevel=0.02)
    box((GLOCKE_P[0], GLOCKE_P[1], GLOCKE_P[2] + 1.0), (1.3, 0.12, 0.12), "#5A4632", bevel=0.02)
    box((GLOCKE_P[0] + 0.6, GLOCKE_P[1], GLOCKE_P[2] + 0.3), (0.12, 0.12, 1.5), "#5A4632", bevel=0.02)
    glocke(GLOCKE_P, schwing)
    if katze_an: katze(KATZE_P, 0, zitter, t)

def markt(sc, uhr=(11, 50), turm_an=True, katze_an=True, schwing=0.0, t=0.0, zitter=0.0, baum_an=True):
    """Verschneiter Stadtplatz am Tag: Uhrturm, Bäckerei links, großer Weihnachtsbaum rechts, Häuser hinten."""
    tag(sc)
    box((0, 0, -0.1), (160, 160, 0.2), SCHNEE, bevel=0, rough=0.95)
    for i, x in enumerate((-24, -17, 9, 16, 23)):
        hh = 6.0 + (i % 3) * 0.8; haus2(x, 30, 6.0, hh, pal=i, garage=False); schnee_dach(x, 30, 6.0, hh)
    baeckerei(BX, BY)
    if baum_an: tanne(8.5, 17.0, 1.7)
    for x, y, s in ((-15, 12, 1.1), (15, 12, 1.0), (-19, 18, 1.2)):
        tanne(x, y, s)
    for lx in (-5, 5): laterne2(lx, 6.0)
    box((0, 100, 6), (240, 6, 14), "#D4DCEA", bevel=2.0, rough=0.9)
    if turm_an: turm(uhr, katze_an, schwing, t, zitter)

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

def flasche(p, col="#7FD8F0", s=1.0, kipp=0.0, leer=False):
    """Sprudelflasche (Limonade / Wasser)."""
    rot = (math.radians(kipp), 0, 0)
    o = cyl((p[0], p[1], p[2]), 0.09 * s, 0.36 * s, col, verts=14, rot=rot); o.data.materials[0] = mat(col, 0.1)
    if not leer:
        for j in range(3): funke((p[0] + 0.03 * (j - 1), p[1] - 0.05, p[2] + 0.1 * s * (j - 1)), 0.015 * s, "#FFFFFF", 0)
    ka = math.radians(kipp)
    cyl((p[0], p[1] - math.sin(ka) * 0.22 * s, p[2] + math.cos(ka) * 0.22 * s), 0.04 * s, 0.1 * s, "#E8463C", verts=10, rot=rot)

def helm(pos, yaw, z=0.0):
    """Gelber Helm auf dem Kopf des Bürgermeisters."""
    p = welt(pos, yaw, (0, 0, 2.62 + z))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.44, location=p, segments=24, ring_count=12)
    o = bpy.context.object; o.scale = (1, 1, 0.72); _fin(o, "#FFC21A", 0, rough=0.25)
    cyl(welt(pos, yaw, (0, 0, 2.5 + z)), 0.5, 0.06, "#FFC21A", verts=32)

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

def foto_rahmen(p, w=2.2, h=1.6):
    for dz in (-h / 2, h / 2): box((p[0], p[1], p[2] + dz), (w, 0.05, 0.08), "#FFFFFF", bevel=0)
    for dx in (-w / 2, w / 2): box((p[0] + dx, p[1], p[2]), (0.08, 0.05, h), "#FFFFFF", bevel=0)

def leiter(x, y, laenge=4.2, neig=12):
    a = math.radians(neig)
    for sx in (-0.3, 0.3):
        box((x + sx, y + math.sin(a) * laenge / 2, math.cos(a) * laenge / 2), (0.08, 0.08, laenge), "#B8823A", bevel=0.02, rot=(-a, 0, 0))
    for k in range(1, int(laenge / 0.4)):
        d = k * 0.4
        box((x, y + math.sin(a) * d, math.cos(a) * d), (0.6, 0.06, 0.06), "#B8823A", bevel=0.01)

def feuerwehr(x, y, yaw=0):
    """Feuerwehrauto, halb im Schnee steckend."""
    bpy.ops.object.empty_add(location=(x, y, -0.5)); r = bpy.context.object; r.rotation_euler = (0, math.radians(-6), math.radians(yaw))
    T = [box((0, 0, 1.2), (5.0, 2.1, 1.7), "#D8322A", bevel=0.12), box((2.0, 0, 1.9), (1.2, 2.0, 0.9), "#9FD3F5", bevel=0.06, rough=0.1),
         box((-0.6, 0, 2.2), (3.6, 0.5, 0.2), "#C8C8D0", bevel=0.03), box((0.6, 0, 2.3), (0.5, 0.4, 0.25), "#3A7BE0", bevel=0.05)]
    for o in T: o.parent = r
    for dx in (-2.2, 0.0, 2.2):
        _kugel((x + dx, y - 1.4, 0.5), 1.3, SCHNEE, sc=(1.2, 0.8, 0.6), rough=0.95)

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

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Totale Straße: alle hicksen und springen – Eli hickst, und das Kind NEBEN ihm springt
    winterstadt(sc, seed=3)
    for w, x, y, yaw, L, sd in (("granny", -4.2, 2.0, 15, [(0.3, 1.0), (1.5, 1.0)], 1), ("mayor", -2.3, 3.0, 8, [(0.8, 1.1), (2.1, 1.1)], 2),
                                ("mailman", 3.8, 2.4, -15, [(0.55, 1.0), (1.8, 1.0)], 3)):
        fig_hic(w, (x, y, 0), yaw, t, L, seed=sd)
    te = wz(nr, 12) - 0.1
    p0 = (0, 0.4, 0)
    eli_hic(p0, 0, t, te, ruhe="smile", nach="worried")
    fig_hic("kid1", (1.3, 0.6, 0), -20, t, [(te + 0.05, 1.4)], ruhe="smile", hic=False, seed=4)
    k = ease(t / 3.4)
    kam(sc, (0.0, -9.0 + 1.6 * k, 2.4), (0, 2.6, 2.8 + 0.4 * k), lens=22, fokus=9.0, blende=5)

def s2(sc, t, nr):   # Huss – Eli dribbelt auf dem freigeschaufelten Platz
    winterstadt(sc, seed=5)
    box((0, 1.2, 0.06), (14, 9, 0.08), "#C8623A", bevel=0, rough=0.6, tex="asphalt")
    p = (t * 3.3) % 1.0; bz = 0.25 + 0.95 * abs(math.cos(p * math.pi)); ar = -40 - 30 * abs(math.cos(p * math.pi))
    figur("eli", (0, 0.4, 0.1 + 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(0.55, -0.35, bz + 0.1)
    dx, dz = wackel(t, 0.04)
    kam(sc, (0.4 + dx, -3.8, 2.2 + dz), (0.2, 0.3, 2.1), lens=32, fokus=4.0, blende=2.0, fill=200)

def s3(sc, t, nr):   # Nah: ein Kind hickst – BOING, einen Meter hoch – landet auf den Füßen. Plop.
    winterstadt(sc, seed=7)
    t0 = wz(nr, 5) - 0.1
    L = [(t0, 1.0)]
    tl = wz(nr, 16)
    fig_hic("kid2", (0.0, 1.0, 0), -15, t, L, ruhe="grin", txt_s=0.4, seed=5)
    if t > t0 + hop_dauer(1.0): text3d("PLOP", (1.1, 0.6, 0.6), 0.32, "#FFFFFF", extrude=0.03) if t > tl - 0.2 else None
    box((-1.2, 1.0, 0.5), (0.1, 0.1, 1.0), "#7E5634", bevel=0.02); text3d("1 m", (-1.2, 0.9, 1.15), 0.22, "#342830")
    box((-1.2, 0.95, 1.0), (0.4, 0.05, 0.04), "#C83832", bevel=0)
    kam(sc, (1.0, -4.4, 1.7), (0.0, 1.0, 1.9), lens=24, fokus=5.0, blende=3)

def s4(sc, t, nr):   # Granny trinkt jeden Morgen Sprudel-Limonade – so putzt sie die Dachrinne
    tag(sc)
    box((0, 0, -0.1), (60, 60, 0.2), SCHNEE, bevel=0, rough=0.95)
    haus2(0.5, 4.5, 6.0, 3.6, pal=1, garage=False); schnee_dach(0.5, 4.5, 6.0, 3.6)
    box((0.5, 1.75, 3.85), (6.6, 0.3, 0.2), "#8A8E98", bevel=0.05)          # Dachrinne
    pg = (-1.0, 0.6, 0)
    d = dauer(nr); L = [(0.5 + i * 0.75, 2.6) for i in range(4)]
    z = fig_hic("granny", pg, -10, t, L, ruhe="grin", luft="grin", arm_r=(-160, 0, 0), arm_l=(-40, 20, 0), seed=6)
    hp = hand((pg[0], pg[1], z), -10, -160)
    box((hp[0], hp[1], hp[2] + 0.35), (0.08, 0.08, 0.7), "#7E5634", bevel=0.02); box((hp[0], hp[1], hp[2] + 0.75), (0.35, 0.18, 0.12), "#E8463C", bevel=0.03)
    if in_luft(t, L) and hops(t, L) > 2.0:
        rr = random.Random(int(t * 10))
        for _ in range(8): funke((hp[0] + rr.uniform(-0.6, 0.6), 1.6, 3.6 - rr.uniform(0, 1.5)), 0.06, "#FFFFFF", 0)
    flasche(welt(pg, -10, (-0.75, -0.3, 1.0 + z)), "#F2E25A", 1.0)
    kam(sc, (2.6, -5.6, 2.0), (-0.2, 1.4, 2.6), lens=22, fokus=6.4, blende=3)

def s5(sc, t, nr):   # Die Hickser des Bürgermeisters sind so groß – er trägt einen Helm. Drinnen.
    zimmer(sc, "#DCE6D6")
    pm = (0.0, 1.2, 0)
    L = [(0.45, 0.85), (1.55, 0.85)]
    z = fig_hic("mayor", pm, -10, t, L, ruhe="worried", luft="schock", seed=7)
    helm(pm, -10, z)
    for (t0, h) in L:
        tt = t0 + hop_dauer(h) / 2
        if abs(t - tt) < 0.35: sterne_kreis((pm[0], pm[1] - 0.3, 3.5), t)
        if abs(t - tt) < 0.12: text3d("BONK", (1.3, 0.6, 3.3), 0.3, "#FFE65A", extrude=0.03)
    box((-2.2, 1.6, 0.4), (1.4, 0.8, 0.8), "#6A4A30", bevel=0.05, tex="holz")
    kam(sc, (1.2, -4.6, 1.6), (0.0, 1.2, 2.3), lens=20, fokus=5.6, blende=3)

def s6(sc, t, nr):   # Der Postbote liefert in den ersten Stock. Hic. Hic. Keine Treppe.
    winterstadt(sc, seed=6, x0=-20, x1=20)
    pm = (-2.2, 4.3, 0)
    L = [(wz(nr, 7) - 0.1, 2.0), (wz(nr, 8) - 0.05, 2.6)]
    z = fig_hic("mailman", pm, 0, t, L, ruhe="smile", luft="grin", arm_r=(-170, 0, 0), seed=8)
    hp = hand((pm[0], pm[1], z), 0, -170)
    if t < L[1][0] + hop_dauer(2.6) * 0.5:
        box((hp[0], hp[1] - 0.1, hp[2] + 0.12), (0.4, 0.04, 0.26), "#FAF4E2", bevel=0.01)
    else:
        box((-0.96, 4.88, 4.4), (0.4, 0.04, 0.26), "#FAF4E2", bevel=0.01)
    box((-3.2, 4.0, 0.6), (0.6, 0.4, 1.2), "#3E6FC2", bevel=0.05)
    kam(sc, (1.2, -7.4, 2.6), (-1.6, 4.0, 3.2), lens=20, fokus=10.0, blende=4)

def s7(sc, t, nr):   # Bo hat einmal 40-mal hintereinander gehickst – er hat das Meer gesehen
    winterstadt(sc, seed=8, x0=-40, x1=40)
    box((0, 170, 0.2), (800, 160, 0.2), "#1A4E8A", bevel=0, rough=0.45, tex="glatt")
    text3d("OCEAN", (0, 95, 8), 4.0, "#FFFFFF", extrude=0.2)
    d = dauer(nr); k = ease(t / (d * 0.7))
    z = lerp(3.0, 26.0, k) + 0.6 * math.sin(t * 14)
    fc = "closed" if (t * 5) % 1.0 < 0.2 else "schock" if t < d * 0.55 else "grin"
    figur("bo", (0, 2.0, z), fc, yaw=150 if t > d * 0.5 else 0, arm_l=(-150, 30, 0), arm_r=(-150, -30, 0), leg_l=(-20, 0, 0), leg_r=(20, 0, 0))
    n = int(clamp(t / d) * 40)
    text3d(f"HIC x{max(1, n)}", (1.6, 1.6, z + 2.9), 0.45, "#FFD23A", extrude=0.04)
    kam(sc, (1.2, -4.8, z + 2.2), (0.0, 40.0, z - 5.0), lens=18, fokus=7.0, blende=6, fill=300)

def s8(sc, t, nr):   # Wenn man nervös ist, werden die Hickser größer. Viel größer.
    winterstadt(sc, seed=9)
    schild(2.2, 2.4, 1.0, [("MATH TEST", 0.3, "#C83832"), ("TODAY", 0.24, "#342830")], w=2.6, hgt=1.2)
    pk = (-0.6, 1.0, 0)
    t1, t2 = wz(nr, 5) - 0.1, wz(nr, 7)
    L = [(t1, 1.0), (t2, 4.5)]
    fig_hic("kid1", pk, -15, t, L, ruhe="worried", seed=9)
    if t < t2: schweiss((pk[0], pk[1], 2.3), t)
    k = ease((t - t2) / 0.5)
    kam(sc, (0.6, -6.0, 2.0), (0.0, 1.0, lerp(2.2, 4.0, k)), lens=lerp(26, 20, k), fokus=7.0, blende=4)

def s9(sc, t, nr):   # Dann bin da ich, Eli: Ich springe nicht. Die Person neben mir.
    winterstadt(sc, seed=11)
    p0 = (-0.4, 0.6, 0); te = wz(nr, 6)
    eli_hic(p0, -15, t, te, ruhe=mund(nr, t, "smile"), nach="worried")
    fig_hic("mailman", (1.0, 0.9, 0), -25, t, [(te + 0.05, 1.6)], ruhe="smile", hic=False, seed=10)
    if t > wz(nr, 12):
        box((0.3, 0.3, 0.05), (0.06, 0.6, 0.02), "#FFD23A", bevel=0)
    kam(sc, (0.3, -4.6, 2.2), (0.3, 0.6, 2.4), lens=26, fokus=5.2, blende=3, fill=200)

def s10(sc, t, nr):  # Auf jedem Klassenfoto stehe ich allein. Zwei Meter weiter.
    winterstadt(sc, seed=12)
    for i, w in enumerate(("kid1", "lily", "bo", "kid2")):
        figur(w, (-3.0 + i * 1.1, 1.6, 0), "grin", yaw=0, arm_l=(0, 10, 0))
    figur("eli", (3.2, 1.6, 0), "smile", yaw=0)
    box((1.05, 1.0, 0.04), (2.3, 0.06, 0.02), "#C83832", bevel=0)
    for sx in (-0.1, 2.2): box((sx, 1.0, 0.04), (0.06, 0.3, 0.02), "#C83832", bevel=0)
    text3d("2 m", (1.05, 0.9, 0.25), 0.3, "#C83832", rot=(90, 0, 0))
    text3d("CLASS PHOTO", (0, 1.6, 3.3), 0.36, "#FFFFFF", extrude=0.03)
    if wz(nr, 4) < t < wz(nr, 4) + 0.25:
        lampe((0, -4.5, 2.2), 6000, color=(1, 1, 1), size=0.5)
    kam(sc, (0.0, -7.0, 2.0), (0.0, 1.6, 1.8), lens=26, fokus=8.6, blende=5)

def s11(sc, t, nr):  # „Not again, Eli!“ ruft Granny. Oben vom Kühlschrank.
    zimmer(sc, "#F2E2C8", decke=5.6)
    kuehlschrank(-1.3, 2.6)
    figur("granny", (-1.3, 2.75, 1.25), mund(nr, t, "worried"), yaw=-10, arm_l=(-120, 20, 0), leg_l=(-70, 0, 0), leg_r=(-70, 0, 0))
    figur("eli", (1.0, 1.4, 0), "worried", yaw=-40, head_tilt=-6)
    kam(sc, (1.8, -4.4, 1.8), (-0.4, 1.8, 2.9), lens=20, fokus=5.6, blende=3)

def s12(sc, t, nr):  # Samstag: Lily rennt auf den Platz: „My cat! She's on the clock tower!“
    d = dauer(nr); a = wz(nr, 9)
    markt(sc, uhr=(11, 45), t=t, zitter=0.01)
    k = clamp(t / (a - 0.2))
    pl = (lerp(-7.0, -0.8, ease(k)), lerp(2.0, 1.4, ease(k)), 0)
    if k < 1:
        s_ = math.sin(t * 12)
        figur("lily", (pl[0], pl[1], 0.08 * abs(s_)), "schock", yaw=-70, arm_l=(30 * s_, 0, 0), arm_r=(-30 * s_, 0, 0), leg_l=(-30 * s_, 0, 0), leg_r=(30 * s_, 0, 0))
    else:
        figur("lily", pl, mund(nr, t, "schock"), yaw=-10, arm_r=(-165, -10, 0))
    figur("eli", (1.2, 0.4, 0), "smile" if k < 1 else "schock", yaw=-30 if k < 1 else 150)
    figur("bo", (2.4, 0.9, 0), "smile" if k < 1 else "schock", yaw=-40 if k < 1 else 160)
    kk = ease((t - a) / 0.8)
    kam(sc, (1.0, -7.5, lerp(2.2, 1.4, kk)), (0.0, lerp(1.0, 14.0, kk), lerp(2.2, 13.0, kk)), lens=lerp(24, 20, kk), fokus=lerp(8.0, 20.0, kk), blende=4)

def s13(sc, t, nr):  # 16 Meter hoch. Um 12 läutet die große Glocke. Direkt neben der Katze.
    markt(sc, uhr=(11, 50), t=t, zitter=0.015)
    d = dauer(nr); a = wz(nr, 3)
    text3d("16 m", (TX + 3.6, TY - 2.6, TH * 0.5), 1.4, "#FFD23A", extrude=0.08)
    for zz in (0.3, TH - 0.3): box((TX + 3.0, TY - 2.4, zz), (1.4, 0.15, 0.2), "#FFD23A", bevel=0)
    box((TX + 3.0, TY - 2.4, TH / 2), (0.15, 0.15, TH - 0.6), "#FFD23A", bevel=0)
    if t < a:
        kam(sc, (4.5, TY - 13.0, 1.4), (0.8, TY, 8.5), lens=16, fokus=14.0, blende=8)
    else:
        k = ease((t - a) / 0.9)
        kam(sc, (lerp(2.6, 1.6, k), TY - 7.0, TH + 0.2), (TX + 0.3, TY - 2.75, TH + 0.2), lens=lerp(28, 36, k), fokus=4.5, blende=3, fill=250)

def s14(sc, t, nr):  # Keine Leiter war lang genug. Das Feuerwehrauto steckte im Schnee fest.
    d = dauer(nr); a, b = wz(nr, 6), wz(nr, 14)
    if t < a:
        markt(sc, uhr=(11, 52), t=t, zitter=0.015)
        leiter(TX - 0.5, TY - 3.4, 4.2, 8)
        figur("mayor", (TX + 1.4, TY - 5.0, 0), "worried", yaw=200, head_tilt=-10)
        kam(sc, (3.0, TY - 13.0, 1.8), (0.0, TY, 5.0), lens=20, fokus=10.0, blende=5)
    elif t < b:
        winterstadt(sc, seed=14)
        feuerwehr(0.0, 1.2, 0)
        figur("doc", (-3.2, 0.0, 0), "worried", yaw=20, arm_r=(-60, 0, 0))
        kam(sc, (1.5, -7.5, 2.2), (0.0, 1.5, 1.6), lens=22, fokus=8.0, blende=4)
    else:
        markt(sc, uhr=(11, 52), t=t)
        for i, (w, x) in enumerate((("granny", -3.0), ("mayor", -1.5), ("baker", 0.0), ("mailman", 1.5), ("kid1", 3.0))):
            fig_hic(w, (x, 2.0, 0), 180, t, [(b + 0.1 + 0.12 * i, 1.0)], ruhe="worried", hic=(i % 2 == 0), seed=20 + i)
        kam(sc, (0.0, -6.0, 2.4), (0.0, 6.0, 3.6), lens=18, fokus=8.0, blende=5)

def s15(sc, t, nr):  # Granny trinkt drei Limonaden. Hic. Hic. Hic. Vier Meter. Nicht mal nah dran.
    markt(sc, uhr=(11, 54), t=t, zitter=0.015)
    pg = (TX - 1.2, TY - 4.0, 0)
    L = [(wz(nr, 4), 1.2), (wz(nr, 5), 2.4), (wz(nr, 6), 4.0)]
    z = fig_hic("granny", pg, 180, t, L, ruhe="smile", luft="schock", seed=21)
    for j in range(3):
        if t < L[0][0] - 0.2 or j > 0: flasche((pg[0] + 0.8 + j * 0.25, pg[1] - 0.5, 0.18), "#F2E25A", 1.0, leer=True)
    if t > L[2][0] + 0.3:
        text3d("4 m", (pg[0] - 1.4, pg[1] - 0.2, 4.0), 0.5, "#FFFFFF", extrude=0.04)
        box((pg[0] - 0.4, pg[1] - 0.2, 4.0), (1.0, 0.05, 0.06), "#FFFFFF", bevel=0)
    k = ease(t / dauer(nr))
    kam(sc, (2.0, TY - 13.0, 1.6), (TX - 0.5, TY - 3.0, lerp(3.0, 8.0, k)), lens=lerp(22, 17, k), fokus=10.0, blende=5)

def s16(sc, t, nr):  # Der Bürgermeister kommt bis zum ersten Fenster. Bonk mit dem Helm. Und winkt.
    markt(sc, uhr=(11, 55), t=t)
    pm = (TX, TY - 3.0, 0)
    d = dauer(nr); t0 = 0.2; H = FENSTER_Z - 1.9
    u = clamp((t - t0) / 0.6)
    if u < 1:
        z = H * (1 - (1 - u) ** 2)
    else:
        z = H + 0.02 * math.sin(t * 3)
    pm2 = (pm[0], pm[1], z)
    fc = "closed" if t < t0 + 0.15 else ("schock" if t < wz(nr, 8) + 0.3 else "grin")
    wink = t > wz(nr, 11)
    figur("mayor", (pm[0], pm[1] - 0.4, z), fc, yaw=180 if not wink else 160, arm_r=(-160 + 25 * math.sin(t * 12), -20, 0) if wink else (-120, -10, 0), arm_l=(-120, 10, 0))
    helm((pm[0], pm[1] - 0.4, 0), 180, z)
    tb = wz(nr, 8)
    if abs(t - tb) < 0.45: sterne_kreis((pm[0], pm[1] - 0.4, z + 2.9), t)
    if abs(t - tb) < 0.2: text3d("BONK", (pm[0] + 1.3, pm[1] - 1.0, z + 2.6), 0.4, "#FFE65A", extrude=0.03)
    box((pm[0], pm[1] - 0.4, FENSTER_Z - 1.9 - 0.06), (1.5, 0.9, 0.1), "#BFA77E", bevel=0.03)
    hic_text((pm[0] - 0.8, pm[1] - 0.9, 2.6), t, t0, 0.4)
    kam(sc, (1.6, TY - 9.0, 3.4), (TX, TY - 3.0, 5.6), lens=22, fokus=6.5, blende=3)

def s17(sc, t, nr):  # „Eli“, sagt Bo. „Hiccup next to me.“
    markt(sc, uhr=(11, 56), t=t)
    pe, pb = (-0.7, 1.0, 0), (0.7, 1.0, 0)
    figur("bo", pb, mund(nr, t, "grin"), yaw=-60, arm_l=(-80, 0, 0))
    figur("eli", pe, "smile", yaw=50)
    box((0.0, 1.0, 0.04), (0.06, 0.06, 0.02), "#FFD23A", bevel=0)
    kam(sc, (0.0, -3.4, 2.0), (0.0, 1.0, 2.4), lens=26, fokus=4.3, blende=2.6, fill=200)

def s18(sc, t, nr):  # Ich trinke eine ganze Flasche Sprudel. Hic – Bo geht hoch. Hic – höher. HIC!
    markt(sc, uhr=(11, 56), t=t)
    pe, pb = (-0.7, 1.0, 0), (0.7, 1.0, 0)
    t1, t2, t3 = wz(nr, 8), wz(nr, 12), wz(nr, 14)
    for t0 in (t1, t2): eli_hic(pe, 40, t, t0, ruhe="smile", nach="o") if abs(t - t0) < 0.4 else None
    if not any(abs(t - t0) < 0.4 for t0 in (t1, t2)):
        if t < t1 - 0.4:
            kk = clamp(t / (t1 - 0.4))
            figur("eli", pe, "closed", yaw=40, arm_r=(-150, 0, 0), head_tilt=0)
            flasche(welt(pe, 40, (0.75, -0.25, 2.55)), "#9FE0F5", 1.3, kipp=150, leer=kk > 0.8)
        elif t >= t3 - 0.1:
            eli_hic(pe, 40, t, t3, ruhe="o", nach="schock")
        else:
            figur("eli", pe, "o", yaw=40)
    L = [(t1 + 0.05, 1.2), (t2 + 0.05, 2.4)]
    if t < t3:
        fig_hic("bo", pb, -50, t, L, ruhe="schock", hic=False, seed=30)
        zz = 0.0
    else:
        p, fertig = flug(t, t3 + 0.05, 1.3, pb, (BX + 1.5, BY - 0.5, BDACH), 6.0)
        figur("bo", p, "schock", yaw=-90, arm_l=(-160, 30, 0), arm_r=(-160, -30, 0), leg_l=(-30, 0, 0), leg_r=(30, 0, 0))
    k = ease((t - t3) / 1.0)
    kam(sc, (lerp(0.2, 3.0, k), lerp(-4.0, -9.0, k), lerp(2.0, 2.6, k)), (lerp(0.0, -4.0, k), lerp(1.0, 12.0, k), lerp(2.4, 4.5, k)),
        lens=lerp(26, 20, k), fokus=lerp(5.0, 14.0, k), blende=3)

def s19(sc, t, nr):  # Bo landet auf dem Dach der Bäckerei: „Wrong building!“
    markt(sc, uhr=(11, 57), t=t)
    pb = (BX + 1.5, BY - 0.5, BDACH)
    tl = 0.1
    figur("bo", pb, mund(nr, t, "schock") if t > 0.5 else "schock", yaw=40, arm_r=(-150 + 20 * math.sin(t * 10), -20, 0) if t > 0.5 else (0, 0, 0))
    plop(pb, t, t - tl if t > tl else None, n=12, seed=31)
    kam(sc, (BX + 4.5, BY - 9.0, BDACH + 0.8), (BX + 1.0, BY - 0.5, BDACH + 1.6), lens=30, fokus=9.5, blende=3, fill=300)

def s20(sc, t, nr):  # 11:58. Die Katze zittert. Und meine Hickser waren weg.
    d = dauer(nr); a = wz(nr, 6)
    markt(sc, uhr=(11, 58), t=t, zitter=0.03)
    if t < a:
        k = ease(t / a)
        kam(sc, (1.4, TY - 6.5, TH - 1.0), (TX + 0.0, TY - 2.5, lerp(TH - 3.0, TH, k)), lens=30, fokus=5.0, blende=3, fill=250)
    else:
        pe = (0.0, 1.0, 0)
        figur("eli", pe, "worried", yaw=-10, arm_l=(-20, 30, 0), arm_r=(-20, -30, 0), head_tilt=8)
        flasche((0.6, 0.6, 0.18), "#9FE0F5", 1.3, kipp=90, leer=True)
        text3d("...", (0.7, 0.8, 2.9), 0.5, "#FFFFFF", extrude=0.03)
        kam(sc, (0.4, -2.8, 2.2), (0.0, 1.0, 2.2), lens=28, fokus=3.8, blende=2.4, fill=200)

def s21(sc, t, nr):  # Dann stellt sich Lily direkt neben mich. Ganz nah. „Eli, please.“
    markt(sc, uhr=(11, 59), t=t, zitter=0.03)
    pe = (-0.65, 1.0, 0)
    k = ease(t / 1.2)
    pl = (lerp(1.6, 0.6, k), 1.0, 0)
    figur("lily", pl, mund(nr, t, "worried") if t > wz(nr, 9) - 0.2 else "worried", yaw=-70)
    figur("eli", pe, "o" if t > 1.2 else "smile", yaw=60)
    kam(sc, (0.0, -3.3, 2.2), (0.0, 1.0, 2.3), lens=28, fokus=4.3, blende=2.4, fill=200)

def s22(sc, t, nr):  # Ich werde nervös. Sehr nervös.
    markt(sc, uhr=(11, 59), t=t, zitter=0.03)
    pe = (0.0, 1.0, 0)
    dx = 0.02 * math.sin(t * 50)
    figur("eli", (dx, pe[1], 0), "worried" if t < 0.8 else "schock", yaw=0)
    schweiss((dx, pe[1], 2.3), t, 6, 3)
    for j in range(3):
        u = (t * 0.9 + j / 3) % 1.0
        herz((0.9 - 0.2 * j, 0.6, 2.6 + 1.4 * u), 0.18 * (1 - u * 0.5))
    kam(sc, (0.0, -1.9, 2.3), (0.0, 1.0, 2.3), lens=34, fokus=2.8, blende=2.0, fill=200)

def s23(sc, t, nr):  # HIC. Lily fliegt an der Bäckerei vorbei. An den Fenstern. An der Uhr. (Konzept-Bild Höhe)
    markt(sc, uhr=(11, 59), t=t, zitter=0.03)
    pe = (0.0, 1.0, 0); pl0 = (0.8, 1.0, 0)
    eli_hic(pe, 60, t, 0.05, ruhe="schock", nach="schock")
    figur("granny", (-2.4, -0.2, 0), "schock", yaw=200, arm_l=(-150, 20, 0))
    figur("bo", (2.6, -0.4, 0), "schock", yaw=160)
    d = dauer(nr)
    u = clamp((t - 0.1) / (d - 0.1))
    z = (TH - 0.2) * u ** 0.9
    p = (lerp(pl0[0], KATZE_P[0] + 0.5, ease(u)), lerp(pl0[1], KATZE_P[1] - 0.6, ease(u)), z)
    figur("lily", p, "schock", yaw=0, arm_l=(-170, 15, 0), arm_r=(-170, -15, 0), leg_l=(-10, 0, 0), leg_r=(10, 0, 0))
    for j in range(8):
        funke((p[0] + 0.3 * math.sin(j), p[1], p[2] - 0.6 - j * 0.8), 0.08 - j * 0.007, "#FFFFFF", 0)
    hic_text((pe[0] - 1.0, pe[1] - 0.5, 2.8), t, 0.0, 0.7, "HIC!!!")
    ku = ease(clamp(u * 1.1))
    cl = (lerp(3.0, p[0] + 2.4, ku), lerp(-6.0, p[1] - 5.5, ku), lerp(1.2, 0.6 + 0.8 * p[2], ku))
    kam(sc, cl, (p[0], p[1], p[2] + lerp(0.5, 1.3, ku)), lens=20, fokus=6.5, blende=6)

def s24(sc, t, nr):  # Sie schnappt sich die Katze. BONG! Mittag.
    tb = wz(nr, 4) - 0.05
    sw = 0 if t < tb else 28 * math.sin((t - tb) * 9) * math.exp(-(t - tb) * 1.5)
    markt(sc, uhr=(12, 0) if t > tb else (11, 59), katze_an=False, schwing=sw, t=t)
    pl = (KATZE_P[0] + 0.3, KATZE_P[1] - 0.1, TH - 0.25)
    figur("lily", pl, "grin" if t > 0.6 else "schock", yaw=0, arm_l=(-70, 20, 0), arm_r=(-70, -20, 0))
    if t < 0.4: katze(KATZE_P, 0, 0.03, t)
    else: katze(welt(pl, 0, (0.0, -0.75, 1.15)), 0, 0, t, schreck=t > tb)
    if t > tb and t < tb + 0.8:
        text3d("BONG!", (GLOCKE_P[0] + 1.4, GLOCKE_P[1] - 0.3, GLOCKE_P[2] + 0.8), 0.6, "#FFE65A", extrude=0.04)
        for k in range(3):
            r_ = 0.6 + (t - tb) * 3 + k * 0.4
            bpy.ops.mesh.primitive_torus_add(location=GLOCKE_P, major_radius=r_, minor_radius=0.03, rotation=(math.radians(90), 0, 0))
            o = bpy.context.object; o.data.materials.append(mat("#FFF4C0", 0.5, emit=2.0))
    kam(sc, (1.2, TY - 8.0, TH + 1.0), (TX + 0.3, TY - 2.8, TH + 0.6), lens=28, fokus=5.4, blende=3, fill=350)

def s25(sc, t, nr):  # Sie landet auf den Füßen. Plop. Mit der Katze.
    markt(sc, uhr=(12, 0), katze_an=False, t=t)
    pl = (0.8, 1.0, 0)
    tl = wz(nr, 5) - 0.1
    if t < tl:
        u = clamp(t / tl)
        z = 6.0 * (1 - u * u)
    else:
        z = 0.0
    figur("lily", (pl[0], pl[1], z), "grin" if t > tl else "o", yaw=-10, arm_l=(-70, 20, 0), arm_r=(-70, -20, 0),
          leg_l=(-10 if t < tl else 0, 0, 0), leg_r=(10 if t < tl else 0, 0, 0))
    katze(welt((pl[0], pl[1], z), -10, (0.0, -0.75, 1.15)), -10, 0, t)
    plop(pl, t, t - tl if t >= tl else None, 14, 40)
    if t > tl + 0.05: text3d("PLOP", (pl[0] + 1.4, pl[1] - 0.6, 0.6), 0.35, "#FFFFFF", extrude=0.03)
    for i, (w, x) in enumerate((("granny", -3.0), ("mayor", -1.8), ("eli", -0.8), ("baker", 3.0))):
        figur(w, (x, 2.4 if w != "eli" else 0.6, 0), "grin" if t > tl else "schock", yaw=160 if x < 0 else 200,
              arm_l=(-150, 20, 0) if t > tl and i % 2 == 0 else (0, 0, 0))
    kam(sc, (0.4, -5.8, 2.0), (0.2, 1.0, 2.4), lens=22, fokus=6.5, blende=3)

def s26(sc, t, nr):  # „Eli, that was the biggest hiccup ever!“ Dann lächelt sie mich an. Hic.
    markt(sc, uhr=(12, 1), katze_an=False, t=t)
    pe, pl, pb = (-0.6, 1.0, 0), (0.75, 1.0, 0), (-1.9, 1.4, 0)
    a = wz(nr, 7); th = wz(nr, 12)
    figur("lily", pl, mund(nr, t, "grin") if t < a else "smile", yaw=-70)
    katze(welt(pl, -70, (0.0, -0.75, 1.15)), -70, 0, t)
    if t < th - 0.15: figur("eli", pe, "grin" if t < a else "o", yaw=60)
    else: eli_hic(pe, 60, t, th, ruhe="o", nach="schock")
    if a < t < th: herz((pe[0] + 0.1, pe[1] - 0.2, 3.0 + 0.2 * (t - a)), 0.16)
    fig_hic("bo", pb, 40, t, [(th + 0.05, 3.0)], ruhe="smile", hic=False, seed=50)
    kam(sc, (0.0, -3.5, 2.2), (0.0, 1.0, 2.5), lens=26, fokus=4.4, blende=2.6, fill=200)

def s27(sc, t, nr):  # Bo fliegt wieder hoch. Wieder das falsche Gebäude.
    markt(sc, uhr=(12, 1), katze_an=False, t=t)
    p0 = (-1.9, 1.4, 3.0); ziel = (BX + 2.3, BY - 1.0, BDACH)
    p, fertig = flug(t, 0.0, 1.0, p0, ziel, 5.0)
    if not fertig:
        figur("bo", p, "schock", yaw=-90, arm_l=(-160, 30, 0), arm_r=(-160, -30, 0))
    else:
        figur("bo", ziel, "worried", yaw=20, arm_l=(-30, 40, 0), arm_r=(-30, -40, 0), head_tilt=10)
        plop(ziel, t, t - 1.0, 12, 51)
        if t > 1.2: text3d("AGAIN.", (ziel[0] + 1.4, ziel[1] - 0.6, ziel[2] + 2.8), 0.4, "#FFFFFF", extrude=0.03)
    figur("bo", (BX - 1.5, BY - 0.6, BDACH), "worried", yaw=10) if False else None
    k = ease(t / dauer(nr))
    kam(sc, (5.0, 9.0, 3.5), (lerp(-3.0, BX + 2.0, k), lerp(6.0, BY - 1.0, k), lerp(5.0, 7.5, k)), lens=20, fokus=lerp(9.0, 18.0, k), blende=6)

def s28(sc, t, nr):  # Nächster Hickser: Granny. Oben auf dem Weihnachtsbaum. „Not again, Eli!“
    markt(sc, uhr=(12, 2), katze_an=False, t=t)
    spitze = (8.5, 17.0, 3.85 * 1.7)
    p0 = (6.6, 14.2, 0.0)
    t0 = wz(nr, 1)
    if t < t0:
        figur("granny", p0, "smile", yaw=200)
        eli_hic((5.6, 14.0, 0), 160, t, t0 - 0.05)
    else:
        eli_hic((5.6, 14.0, 0), 160, t, t0 - 0.05, ruhe="worried", nach="worried")
        p, fertig = flug(t, t0, 0.8, p0, (spitze[0], spitze[1], spitze[2] - 0.15), 2.0)
        figur("granny", p, mund(nr, t, "worried") if fertig else "schock", yaw=200 if not fertig else 190,
              arm_l=(-150, 20, 0) if fertig else (-160, 20, 0), arm_r=(-60, -20, 0))
    kam(sc, (6.2, 5.0, 2.2), (7.6, 16.5, 4.2), lens=22, fokus=11.0, blende=4)

def s29(sc, t, nr):  # Jetzt hickst sich in dieser Stadt jeder selbst hoch. Außer mir.
    winterstadt(sc, seed=3)
    for i, (w, x, y) in enumerate((("granny", -4.2, 2.0), ("mayor", -2.5, 3.0), ("lily", 2.5, 3.0), ("mailman", 4.2, 2.0), ("kid2", -5.8, 3.2), ("baker", 5.8, 3.2))):
        L = [(0.2 + 0.37 * i + 1.1 * j, 1.0 + 0.3 * (i % 2)) for j in range(2)]
        fig_hic(w, (x, y, 0), 0, t, L, ruhe="grin", luft="grin", hic=(i % 2 == 0), seed=60 + i)
    if True:
        katze((2.5 + 0.9, 3.0 - 0.4, 0), -20, 0, t)
    figur("eli", (0, 0.4, 0), mund(nr, t, "smile"), yaw=0)
    kam(sc, (0.0, -8.6, 2.4), (0, 2.6, 3.0), lens=22, fokus=8.8, blende=5)

def s30(sc, t, nr):  # Ich hickse die Person neben mir. Also – wer will neben mir stehen? Huss. Huss. Huss.
    markt(sc, uhr=(12, 5), katze_an=False, t=t)
    d = dauer(nr); a = wz(nr, 8)
    p0 = (-0.5, 0.6, 0)
    figur("eli", p0, mund(nr, t, "grin"), yaw=-10, arm_l=(-60, 40, 0) if t > a else (0, 0, 0))
    box((0.9, 0.4, 0.04), (1.0, 1.0, 0.02), "#FFD23A", bevel=0.02)
    text3d("YOUR SPOT", (0.9, 0.4, 0.07), 0.2, "#342830", rot=(0, 0, 0))
    if t > a: text3d("?", (0.9, 0.4, 2.0 + 0.1 * math.sin(t * 5)), 0.9, "#FFD23A", extrude=0.05)
    figur("bo", (BX + 1.5, BY - 0.5, BDACH), "worried", yaw=20)
    figur("granny", (8.5, 17.0, 3.85 * 1.7 - 0.15), "worried", yaw=190)
    k = ease(t / d)
    kam(sc, (0.2, -3.6 - 3.0 * k, 2.0 + 0.8 * k), (0.2, 1.0 + 4 * k, 2.0 + 1.8 * k), lens=24, fokus=4.4 + 3 * k, blende=3)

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
