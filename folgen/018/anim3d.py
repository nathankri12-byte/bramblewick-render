"""Folge 18 – „Every time you sneeze, a firework shoots out… except mine“. 30-fps-Animation in Blender (Look A, Winternacht).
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
    """Leuchtender Funke – wird gesammelt und am Ende als ein Mesh pro Farbe gebaut (schnell)."""
    FUNKEN.setdefault((col, round(e * 2) / 2), []).append((p, r))

def funken_bauen():
    for (col, e), L in FUNKEN.items():
        V, F = [], []
        for (p, r) in L:
            b = len(V)
            V += [(p[0] + x * r, p[1] + y * r, p[2] + z * r) for (x, y, z) in ICO_V]
            F += [(a + b, c + b, d + b) for (a, c, d) in ICO_F]
        me = bpy.data.meshes.new("funken"); me.from_pydata(V, [], F); me.update()
        o = bpy.data.objects.new("funken", me); bpy.context.scene.collection.objects.link(o)
        me.materials.append(mat(col, 0.5, emit=max(0.5, e)))
    FUNKEN.clear()

def leucht_box(loc, size, col, e=3.0, rot=(0, 0, 0)):
    o = box(loc, size, col, bevel=0.02, rot=rot); o.data.materials[0] = mat(col, 0.5, emit=e); return o

def licht(p, col, energy, size=0.5):
    c = lin(col); lampe(p, energy, color=(c[0], c[1], c[2]), size=size)

SCHNEE = "#EEF3F9"
FW = dict(pink="#FF5FB4", gold="#FF9A00", weiss="#F2F4FF", gruen="#3CFF7A", blau="#5AA8FF", rot="#FF4A3A", orange="#FF8A2A",
          lila="#B070FF")

# ---------------- Feuerwerk
def _richt(n, seed):
    r = random.Random(seed); D = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n; rr = math.sqrt(max(0, 1 - z * z)); a = i * 2.39996 + r.random() * 0.3
        D.append((rr * math.cos(a), rr * math.sin(a), z))
    return D

def rakete(start, t, t0, col, steig=6.0, flug=0.55, richtung=(0, 0, 1), gr=1.8, n=26, seed=0, lebens=1.7, lichtstark=1.0):
    """Rakete vom Startpunkt (Nase) entlang richtung, dann Explosion (Kugel aus Funken)."""
    u = t - t0
    if u < 0: return None
    L = math.sqrt(sum(c * c for c in richtung)) + 1e-9; d = tuple(c / L for c in richtung)
    if u < flug:
        k = u / flug; s = steig * (1 - (1 - k) ** 2)
        for j in range(6):
            sj = max(0.0, s - j * 0.22)
            funke(tuple(start[i] + d[i] * sj for i in range(3)), 0.1 - j * 0.013, col if j else "#FFF6D8", 9 - j)
        p = tuple(start[i] + d[i] * s for i in range(3))
        licht(p, col, 120 * lichtstark, 0.3)
        return p
    v = u - flug
    if v > lebens: return None
    c = tuple(start[i] + d[i] * steig for i in range(3))
    R = gr * (1 - math.exp(-v * 4.5)); fade = 1 - v / lebens
    for j, (dx, dy, dz) in enumerate(_richt(n, seed)):
        g = 0.5 * v * v
        for m, f in enumerate((1.0, 0.72, 0.46)):
            p = (c[0] + dx * R * f, c[1] + dy * R * f, c[2] + dz * R * f - g * f)
            funke(p, (0.1 - m * 0.024) * (0.4 + 0.6 * fade) * (gr / 1.8) ** 0.5, col if m else "#FFF6E0" if v < 0.12 else col, 3.2 * fade + 0.8)
    if v < 0.9: licht(c, col, 2500 * (1 - v / 0.9) * gr * lichtstark, 1.5)
    return c

def niesen(who, pos, yaw, t, t0, col, seite=False, steig=6.0, gr=1.8, seed=0, flug=0.55, nach="grin", vor="smile", lichtstark=1.0, **kw):
    """Figur niest: kurz davor Mund auf (Ah-), beim Niesen Augen zu + Ruck, Rakete schießt aus der Nase."""
    if t < t0 - 0.45: fc = vor
    elif t < t0: fc = "o"
    elif t < t0 + 0.3: fc = "closed"
    else: fc = nach
    ruck = 0.12 * math.exp(-max(0, t - t0) * 8) if t >= t0 else 0.0
    vv = vorne(yaw)
    p = (pos[0] + vv[0] * ruck, pos[1] + vv[1] * ruck, pos[2])
    figur(who, p, fc, yaw=yaw, **kw)
    if seite:
        rk = (vv[0], vv[1], 0.08)
    else:
        rk = (vv[0] * 0.15, vv[1] * 0.15, 1.0)
    return rakete(nase(pos, yaw), t, t0, col, steig=steig, flug=flug, richtung=rk, gr=gr, seed=seed, lichtstark=lichtstark)

def wunderkerze(p, t, s=1.0, seed=0, stab=True, hell=1.0):
    """Elis Niesen: eine winzige Wunderkerze, die knistert."""
    if stab and s < 0:
        cyl((p[0], p[1], p[2] - 0.17 * s), 0.012 * s, 0.34 * s, "#6A6A70", verts=6)
    funke(p, 0.06 * s, "#FFF2B0", 12 * hell)
    r = random.Random(seed * 1000 + int(t * 30))
    for _ in range(22):
        a, b = r.uniform(0, 6.283), r.uniform(-1, 1); L = r.uniform(0.06, 0.36) * s
        q = (p[0] + L * math.cos(a) * math.sqrt(1 - b * b), p[1] + L * math.sin(a) * math.sqrt(1 - b * b), p[2] + L * b)
        funke(q, 0.016 * s, "#FFD040", 6 * hell)
    licht(p, "#FFD07A", 60 * s * hell, 0.1)

def pff(pos, yaw, t, t0, schweb=0.7, s=1.0):
    """Wunderkerze kommt aus Elis Nase und schwebt vor dem Gesicht."""
    if t < t0: return None
    k = ease((t - t0) / 0.35)
    n = nase(pos, yaw); v = vorne(yaw)
    sx = (math.cos(math.radians(yaw)) * 0.22 * k, math.sin(math.radians(yaw)) * 0.22 * k)
    p = (n[0] + v[0] * schweb * k + sx[0], n[1] + v[1] * schweb * k + sx[1], n[2] - 0.05 * k + 0.04 * math.sin(t * 6))
    wunderkerze(p, t, s)
    return p

# ---------------- Nacht + Winterstadt
def sterne(n=50, y=80):
    r = random.Random(77)
    for i in range(n):
        funke((r.uniform(-70, 70), y, r.uniform(12, 50)), 0.13, "#FFFFFF", 6)

def nachthimmel(sc, hell=1.0, mond=True):
    himmel(sc, oben="#0E1440", unten="#3C3A7A", stark=0.6 * hell)
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(52), math.radians(18), math.radians(28)))
    s = bpy.context.object.data; s.energy = 1.6 * hell; s.color = (0.62, 0.72, 1.0); s.angle = math.radians(4)
    sterne()
    if mond: _kugel((-24, 78, 34), 2.6, "#FFF4D0", emit=4.0, seg=24)

def schnee_dach(x, y, w, h):
    box((x, y, h + 0.5), (w + 0.75, 5.75, 0.24), SCHNEE, bevel=0.1, rough=0.9)

def tanne(x, y, s=1.0, lichter=False):
    cyl((x, y, 0.5 * s), 0.16 * s, 1.0 * s, "#6A4A30", verts=10)
    for i, (z, r) in enumerate(((1.4, 1.2), (2.3, 0.95), (3.1, 0.68))):
        cone((x, y, z * s), r * s, 1.3 * s, "#2E7A50", verts=12)
        cone((x, y, (z + 0.32) * s), r * 0.62 * s, 0.7 * s, SCHNEE, verts=12)
    if lichter:
        for k in range(10):
            a = k * 2.1; zz = (1.0 + k * 0.24) * s; rr = (1.15 - k * 0.07) * s
            funke((x + rr * math.cos(a), y + rr * math.sin(a), zz), 0.06 * s, ("#FFD36A", "#FF6A6A", "#6AB8FF")[k % 3], 8)

def schneemann(x, y, s=1.0, yaw=0):
    _kugel((x, y, 0.55 * s), 0.6 * s, SCHNEE, rough=0.95)
    _kugel((x, y, 1.35 * s), 0.42 * s, SCHNEE, rough=0.95)
    _kugel((x, y, 1.95 * s), 0.3 * s, SCHNEE, rough=0.95)
    q = welt((x, y, 0), yaw, (0, -0.3 * s, 1.95 * s))
    cone(q, 0.05 * s, 0.3 * s, "#F07A1A", rot=(math.radians(90), 0, math.radians(yaw)))
    for sx in (-0.1, 0.1): _kugel(welt((x, y, 0), yaw, (sx * s, -0.26 * s, 2.03 * s)), 0.035 * s, "#222222", seg=8)

def winterstrasse(length=100):
    box((0, -6.0, -0.12), (length, 7.0, 0.2), "#4A4E5A", bevel=0, rough=0.7, tex="asphalt")
    for x in range(-length // 2, length // 2, 4):
        box((x, -6.0, -0.01), (2.0, 0.18, 0.02), "#E6E2D0", bevel=0)
    for yy in (-9.9, -2.1):
        box((0, yy, 0.05), (length, 0.9, 0.35), SCHNEE, bevel=0.15, rough=0.95)
    box((0, 0.6, -0.05), (length, 6.0, 0.2), SCHNEE, bevel=0, rough=0.95)
    box((0, 14, -0.1), (length, 18, 0.2), SCHNEE, bevel=0, rough=0.95)
    box((0, -40, -0.22), (length + 140, 60, 0.2), SCHNEE, bevel=0, rough=0.95)

def nachtstadt(sc, seed=3, x0=-30, x1=30, hell=1.0, licht_x=None, licht_col="#7CFFA8", fenster=True, laternen=True):
    """Winterstadt bei Nacht: Fenster leuchten warm, Laternen an. licht_x: nur Fenster links davon leuchten (in licht_col)."""
    nachthimmel(sc, hell)
    random.seed(seed); rr = random.Random(seed + 50)
    winterstrasse(x1 - x0 + 40)
    x = x0; i = 0
    while x < x1:
        w = random.choice((5.5, 6.0, 6.5)); h = random.choice((5.5, 6.5, 7.5))
        cx = x + w / 2
        haus2(cx, 7.5, w, h, pal=i, garage=False); schnee_dach(cx, 7.5, w, h)
        for ii in range(2):
            for jj in range(2):
                wx = cx - w * 0.24 + ii * w * 0.48; wz = 1.9 + jj * 2.6
                if licht_x is None:
                    if fenster and rr.random() < 0.7: leucht_box((wx, 7.5 - 2.62, wz), (w * 0.25, 0.04, 1.28), "#FFC870", 2.2)
                elif wx < licht_x:
                    leucht_box((wx, 7.5 - 2.62, wz), (w * 0.25, 0.04, 1.28), licht_col, 3.5)
        if i % 2 == 0: tanne(cx + w / 2 + 2.2, 4.8, 1.0 + random.random() * 0.3, lichter=True)
        x += w + (4.4 if i % 2 == 0 else 1.6); i += 1
    for lx in range(int(x0), int(x1), 12 if laternen else 10 ** 6):
        if not laternen: break
        laterne2(lx + 3, -1.6)
        lampe((lx + 3, -2.6, 3.6), 260 * hell, color=(1.0, 0.82, 0.55), size=0.4)
    box((0, 90, 6), (220, 6, 12), "#C8D2E8", bevel=2.0, rough=0.9)

TX, TY, TH = 0.0, 22.0, 16.0      # Uhrturm am Platz
def uhr_zeiger(x, y, z, h, m, r=1.3):
    for wink, L, d in ((h * 30 + m * 0.5, r * 0.55, 0.16), (m * 6, r * 0.85, 0.1)):
        a = math.radians(wink)
        box((x + math.sin(a) * L / 2, y - 0.1, z + math.cos(a) * L / 2), (d, 0.06, L), "#2A2420", bevel=0.01, rot=(0, a, 0))

def turm(uhr=(12, 0)):
    x, y, h = TX, TY, TH
    box((x, y, h / 2), (4.0, 4.0, h), "#D8C29A", bevel=0.06, tex="ziegel")
    for zz in (4.0, 9.0, h - 0.2): box((x, y, zz), (4.4, 4.4, 0.35), "#BFA77E", bevel=0.05)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=3.1, depth=4.2, location=(x, y, h + 2.1), rotation=(0, 0, math.radians(45)))
    bpy.context.object.data.materials.append(mat("#C65A5A"))
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.0, depth=2.6, location=(x, y, h + 2.9), rotation=(0, 0, math.radians(45)))
    bpy.context.object.data.materials.append(mat(SCHNEE, 0.9))
    uz = h - 3.0
    cyl((x, y - 2.06, uz), 1.5, 0.12, "#5A4632", rot=(math.radians(90), 0, 0), verts=48)
    o = cyl((x, y - 2.12, uz), 1.35, 0.06, "#FCF8EB", rot=(math.radians(90), 0, 0), verts=48)
    o.data.materials[0] = mat("#FFF4D8", 0.5, emit=1.2)
    for k in range(12):
        a = math.radians(k * 30); box((x + math.sin(a) * 1.15, y - 2.16, uz + math.cos(a) * 1.15), (0.08, 0.02, 0.22), "#2A2420", bevel=0, rot=(0, a, 0))
    uhr_zeiger(x, y - 2.12, uz, *uhr)
    lampe((x, y - 4.5, uz), 200, color=(1.0, 0.9, 0.7), size=1.0)

def platz(sc, uhr=(12, 0), turm_an=True, hell=1.0):
    """Verschneiter Stadtplatz bei Nacht mit Häusern hinten und Uhrturm."""
    nachthimmel(sc, hell)
    box((0, 0, -0.1), (140, 140, 0.2), SCHNEE, bevel=0, rough=0.95)
    rr = random.Random(9)
    for i, x in enumerate((-22, -15, -8, 8, 15, 22)):
        hh = 6.0 + (i % 3) * 0.8; haus2(x, 26, 6.0, hh, pal=i, garage=False); schnee_dach(x, 26, 6.0, hh)
        for ii in range(2):
            for jj in range(2):
                if rr.random() < 0.75: leucht_box((x - 1.44 + ii * 2.88, 26 - 2.62, 1.9 + jj * 2.6), (1.5, 0.04, 1.28), "#FFC870", 2.2)
    for x, y, s in ((-12, 14, 1.2), (-17, 8, 1.0), (13, 15, 1.1), (18, 6, 1.3), (-20, 18, 1.0), (21, 17, 1.0)):
        tanne(x, y, s, lichter=True)
    for lx in (-6, 6):
        laterne2(lx, 4.0); lampe((lx, 3.0, 3.6), 300 * hell, color=(1.0, 0.82, 0.55), size=0.4)
    box((0, 90, 6), (220, 6, 12), "#C8D2E8", bevel=2.0, rough=0.9)
    if turm_an: turm(uhr)

def kam(sc, loc, ziel, lens=24, fokus=None, blende=3, fill=350):
    """Kamera + weiches Fülllicht von der Kamera (Gesichter bleiben in der Nacht lesbar)."""
    kamera(sc, loc, ziel, lens=lens, fokus=fokus, blende=blende)
    lampe((loc[0], loc[1], loc[2] + 1.0), fill, color=(1.0, 0.9, 0.8), size=3.0)

def flocken(t, n=40, seed=3, x0=-8, x1=8, y0=-6, y1=6, oben=7.0):
    r = random.Random(seed)
    for _ in range(n):
        x, y, ph, v = r.uniform(x0, x1), r.uniform(y0, y1), r.random(), r.uniform(0.5, 0.9)
        z = oben - ((t * v / oben + ph) % 1.0) * oben
        _kugel((x + 0.2 * math.sin(t * 2 + ph * 6), y, z), 0.035, "#FFFFFF", rough=0.9, seg=6)

# ---------------- Requisiten
def schild(x, y, z, zeilen, w=2.4, hgt=1.4, yaw=0, pfosten=True):
    if pfosten:
        for dx in (-w * 0.4, w * 0.4): box((x + dx, y + 0.05, z / 2), (0.12, 0.12, z), "#7E5634", bevel=0.03, tex="holz")
    box((x, y, z + hgt / 2 - 0.2), (w, 0.12, hgt), "#966440", bevel=0.05, tex="holz")
    box((x, y - 0.07, z + hgt / 2 - 0.2), (w - 0.2, 0.02, hgt - 0.18), "#FAF4E2", bevel=0.01, rough=0.8)
    n = len(zeilen)
    for i, (txt, sz, col) in enumerate(zeilen):
        zz = z + hgt / 2 - 0.2 + (n - 1) * 0.5 * (sz * 1.5) - i * sz * 1.5
        text3d(txt, (x, y - 0.09, zz), sz, col)

def laster(x, y, yaw=0.0, kipp=0.0, z=0.0, pfeffer=True):
    """Pfeffer-Laster (Fahrerhaus rechts, Ladefläche mit PEPPER)."""
    bpy.ops.object.empty_add(location=(x, y, z)); r = bpy.context.object
    r.rotation_euler = (math.radians(kipp), 0, math.radians(yaw))
    T = [box((1.9, 0, 1.2), (1.6, 2.0, 1.9), "#F2F2F2", bevel=0.12), box((2.35, 0, 1.55), (0.7, 1.9, 0.8), "#9FD3F5", bevel=0.06, rough=0.1),
         box((-0.8, 0, 1.45), (3.8, 2.1, 2.3), "#C8382E", bevel=0.1), box((0.2, 0, 0.4), (5.6, 1.8, 0.3), "#3A3A44", bevel=0.04)]
    for o in T: o.parent = r
    if pfeffer:
        for sy in (-1, 1):
            tt = text3d("PEPPER", (-0.8, sy * 1.07, 1.65), 0.55, "#FFFFFF", rot=(90, 0, 0 if sy < 0 else 180), extrude=0.02); tt.parent = r
            for k, dx in enumerate((-2.2, 0.6)):
                c = cyl((-0.8 + dx * 0.55, sy * 1.07, 0.85), 0.12, 0.3, "#2A2A2A", verts=10); c.parent = r
    for wx in (-2.0, 1.9):
        for wy in (-1.0, 1.0):
            c = cyl((wx, wy, 0.42), 0.42, 0.32, "#24242C", rot=(math.radians(90), 0, 0), verts=20); c.parent = r
    return r

def teich(x, y, rx=5.0, ry=3.2):
    o = cyl((x, y, 0.0), 1.0, 0.06, "#3A6EA8", verts=48); o.scale = (rx, ry, 1)
    o.data.materials.clear(); o.data.materials.append(mat("#3A6EA8", 0.06, tex="glatt"))
    cyl((x, y, -0.02), 1.0, 0.1, "#D8E6F0", verts=48).scale = (rx + 0.35, ry + 0.35, 1)

def blume(x, y, col="#FF6AA0", s=1.0, plastik=False, z=0.0):
    cyl((x, y, z + 0.3 * s), 0.025 * s, 0.6 * s, "#3E9E4A", verts=6)
    for k in range(5):
        a = k * 1.2566
        _kugel((x + 0.11 * s * math.cos(a), y + 0.11 * s * math.sin(a), z + 0.62 * s), 0.08 * s, col, sc=(1, 1, 0.5), rough=0.15 if plastik else 0.6, seg=10)
    _kugel((x, y, z + 0.64 * s), 0.06 * s, "#FFD23A", seg=10)

def feder(p, yaw=0.0, rot=0.0, s=1.0):
    box(p, (0.06 * s, 0.5 * s, 0.03 * s), "#FFF4E0", bevel=0.02, rot=(math.radians(rot), 0, math.radians(yaw)))
    box((p[0], p[1], p[2] + 0.01), (0.012, 0.56 * s, 0.012), "#E8D8B0", bevel=0, rot=(math.radians(rot), 0, math.radians(yaw)))

def schal(p, yaw=0.0):
    box(p, (0.5, 0.18, 0.12), "#E0506A", bevel=0.05, tex="streifen", rot=(0, 0, math.radians(yaw)))

def wolkenpuff(p, t, n=10, seed=1, r=0.5, col="#FFFFFF"):
    rr = random.Random(seed)
    for _ in range(n):
        a = rr.uniform(0, 6.28); L = rr.uniform(0.1, r) * (0.6 + 0.4 * min(1, t * 2))
        _kugel((p[0] + L * math.cos(a), p[1] + rr.uniform(-0.2, 0.2), p[2] + L * math.sin(a) * 0.6 + 0.2 * t), rr.uniform(0.12, 0.25), col, rough=0.95, seg=10)

def baeckerei(x, y):
    box((x, y, 3.0), (7, 5, 6.0), "#F4D7B0", bevel=0.08, tex="ziegel")
    box((x, y, 6.2), (7.6, 5.6, 0.4), "#C65A3A", bevel=0.08)
    box((x, y, 6.55), (7.7, 5.7, 0.25), SCHNEE, bevel=0.08, rough=0.95)
    for i in range(7):
        box((x - 3.0 + i, y - 2.9, 3.4), (1.0, 0.9, 0.12), "#E8463C" if i % 2 else "#FFFFFF", bevel=0.02, rot=(math.radians(-25), 0, 0))
    box((x, y - 2.55, 4.6), (3.6, 0.12, 0.9), "#5A3A22", bevel=0.04, tex="holz")
    text3d("BAKERY", (x, y - 2.63, 4.6), 0.55, "#FFE9A8", extrude=0.02)
    box((x, y - 2.52, 1.25), (1.4, 0.14, 2.5), "#6B4A36", bevel=0.05, tex="holz")
    for dx in (-2.3, 2.3): leucht_box((x + dx, y - 2.53, 1.9), (1.8, 0.1, 1.6), "#FFD98A", 2.0)
    lampe((x, y - 3.5, 2.0), 250, size=1.0)

def zimmer(sc, loecher=42, t=0.0):
    """Grannys Wohnzimmer mit Löchern in der Decke (durch die Löcher sieht man den Nachthimmel)."""
    nachthimmel(sc, 0.5, mond=False)
    box((0, 2.0, -0.1), (14, 12, 0.2), "#9A6A44", bevel=0, tex="holz")
    box((0, 5.3, 2.6), (14, 0.3, 5.4), "#E8D6E0", bevel=0.02)
    box((-4.6, 0, 2.6), (0.3, 12, 5.4), "#E8D6E0", bevel=0.02)
    box((0, 1.0, 5.3), (14, 10, 0.2), "#F2E6EC", bevel=0.02)
    r = random.Random(4)
    for i in range(loecher):
        hx, hy = -3.8 + (i % 7) * 1.25 + r.uniform(-0.2, 0.2), -1.6 + (i // 7) * 1.0 + r.uniform(-0.2, 0.2)
        o = cyl((hx, hy, 5.19), r.uniform(0.18, 0.28), 0.02, "#141A44", verts=14); o.data.materials[0] = mat("#141A44", 0.5, emit=0.6)
        if i % 3 == 0: funke((hx + 0.05, hy, 5.17), 0.025, "#FFFFFF", 8)
    box((-1.4, 1.2, 0.5), (1.6, 1.4, 1.0), "#8A4FB8", bevel=0.12)        # Sessel
    box((-1.4, 1.8, 1.4), (1.6, 0.3, 1.8), "#8A4FB8", bevel=0.12)
    box((2.6, 4.5, 2.6), (1.6, 0.1, 1.2), "#2E4A7A", bevel=0.03)          # Bild
    box((2.6, 4.45, 2.6), (1.4, 0.05, 1.0), "#F4C2D7", bevel=0.01)
    lampe((0.6, -1.0, 4.4), 260, color=(1.0, 0.82, 0.6), size=1.2)

def krawall_linien(p, t, col="#FFE65A"):
    for k in range(5):
        a = k * 1.25 + 0.3; L = 0.4 + 0.15 * math.sin(t * 20 + k)
        box((p[0] + 0.7 * math.cos(a), p[1], p[2] + 0.7 * math.sin(a)), (0.05, 0.02, L), col, bevel=0, rot=(0, -a + math.pi / 2, 0))

def serie(who, pos, yaw, t, liste, steig=6.0, gr=2.0, seed=0, flug=0.45, nach="grin", **kw):
    """Mehrmals hintereinander niesen: liste = [(t0, farbe), ...]."""
    cur = 0
    for j, (t0, col) in enumerate(liste):
        if t > t0 - 0.5: cur = j
    for j, (t0, col) in enumerate(liste):
        if j == cur: niesen(who, pos, yaw, t, t0, col, steig=steig, gr=gr, seed=seed + j, flug=flug, nach=nach, **kw)
        else: rakete(nase(pos, yaw), t, t0, col, steig=steig, flug=flug, gr=gr, seed=seed + j, lichtstark=0.5)

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Totale: alle niesen Feuerwerk – Elis ist eine Wunderkerze
    nachtstadt(sc, seed=3)
    for w, x, y, yaw, t0, col, sd in (("granny", -3.6, 1.6, 15, 0.3, FW["pink"], 1), ("mayor", -1.9, 2.6, 8, 0.8, FW["gold"], 2),
                                     ("bo", 1.9, 2.6, 70, 1.3, FW["gruen"], 3), ("kid1", 3.6, 1.6, -15, 0.55, FW["blau"], 4)):
        niesen(w, (x, y, 0), yaw, t, t0, col, steig=6.5, gr=2.0, seed=sd, seite=(w == "bo"))
    p0 = (0, 0.4, 0); te = 2.2
    fc = "smile" if t < te - 0.4 else ("o" if t < te else ("closed" if t < te + 0.3 else "worried"))
    figur("eli", p0, fc, yaw=0)
    pff(p0, 0, t, te, 0.7, 1.7)
    k = ease(t / 3.2)
    kam(sc, (0.0, -9.0 + 1.8 * k, 2.6), (0, 2.6, 3.4 + 0.6 * k), lens=22, fokus=9.0, blende=5)

def s2(sc, t, nr):   # Huss – Eli dribbelt nachts auf dem freigeschaufelten Platz
    nachtstadt(sc, seed=5)
    box((0, 1.2, 0.06), (14, 9, 0.08), "#C8623A", bevel=0, rough=0.6, tex="asphalt")
    p = (t * 3.3) % 1.0; bz = 0.25 + 0.95 * abs(math.cos(p * math.pi)); ar = -40 - 30 * abs(math.cos(p * math.pi))
    figur("eli", (0, 0.4, 0.1 + 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(0.55, -0.35, bz + 0.1)
    flocken(t, 30, 5, -3, 3, -2, 3, 4.5)
    dx, dz = wackel(t, 0.04)
    kam(sc, (0.4 + dx, -3.8, 2.2 + dz), (0.2, 0.3, 2.1), lens=32, fokus=4.0, blende=2.0, fill=250)

def s3(sc, t, nr):   # Nah: ein Kind niest – BOOM, echte Rakete, Kamera schwenkt hoch zur Explosion
    nachtstadt(sc, seed=7)
    p0 = (0.0, 1.5, 0)
    niesen("kid2", p0, -20, t, 0.8, FW["rot"], steig=7.0, gr=2.4, seed=5, flug=0.6)
    k = ease((t - 1.0) / 1.0)
    kam(sc, (1.2, -4.4, 1.9), (0.0, 1.5, lerp(2.2, 6.4, k)), lens=lerp(26, 20, k), fokus=5.2, blende=3)

def s4(sc, t, nr):   # Grannys Niesen ist rosa – die Decke hat 42 Löcher
    zimmer(sc)
    pg = (-1.4, 1.1, 0.02)
    figur("granny", pg, "o" if 0.4 < t < 0.8 else ("closed" if 0.8 <= t < 1.1 else "smile"), yaw=-10,
          arm_l=(-60, 10, 0), arm_r=(-60, -10, 0), leg_l=(-80, 0, 0), leg_r=(-80, 0, 0))
    schal((-1.4, 0.35, 1.55))
    rakete(nase(pg, -10), t, 0.8, FW["pink"], steig=2.4, flug=0.25, gr=0.9, seed=6)
    k = ease(t / dauer(nr))
    kam(sc, (1.6, -3.6, 1.4), (-0.8, 1.0, lerp(2.4, 4.0, k)), lens=20, fokus=4.4, blende=3, fill=200)

def s5(sc, t, nr):   # Frühling: Bürgermeister zwischen Blumen, niest Gold – sehr, sehr laut
    stadt2(4); himmel2(sc)
    for i in range(18):
        r = random.Random(i); blume(r.uniform(-4, 4), r.uniform(1.0, 4.0), ("#FF6AA0", "#FFD23A", "#B070FF", "#FF8A2A")[i % 4], 1.4)
    pm = (0.0, 1.2, 0)
    serie("mayor", pm, -10, t, [(t0, FW["gold"]) for t0 in (0.4, 1.1, 1.7, 2.3)], steig=5.5, seed=10, nach="worried")
    figur("kid1", (2.4, -0.2, 0), "schock", yaw=-30, arm_l=(-150, 40, 0), arm_r=(-150, -40, 0))
    kam(sc, (0.8, -5.2, 1.8), (0.3, 1.2, 3.0), lens=20, fokus=5.8, blende=3, fill=0)

def s6(sc, t, nr):   # Bäcker niest vom Mehl – jeden Morgen um sechs ist die Bäckerei eine Lichtshow
    nachtstadt(sc, seed=6, x0=-40, x1=-20)
    baeckerei(0, 7.5)
    pb = (0.0, 3.6, 0)
    serie("baker", pb, 0, t, [(0.5, FW["weiss"]), (1.2, FW["orange"]), (1.8, FW["weiss"]), (2.4, FW["gold"])], seed=20)
    wolkenpuff((-0.9, 3.0, 2.9), t, 7, 3, 0.5)
    schild(3.2, 3.8, 0.8, [("OPEN 6:00", 0.24, "#342830")], w=1.8, hgt=0.8)
    kam(sc, (0.6, -6.2, 2.2), (0.0, 4.0, 4.6), lens=20, fokus=9.8, blende=4)

def s7(sc, t, nr):   # Bos Niesen ist grün – und geht nie nach oben. Immer seitwärts.
    nachtstadt(sc, seed=8)
    pb = (-2.4, 0.6, 0)
    niesen("bo", pb, 90, t, 0.9, FW["gruen"], seite=True, steig=5.6, gr=1.8, seed=30, flug=1.0, nach="schock")
    figur("kid1", (1.8, 2.4, 0), "schock" if t > 1.3 else "smile", yaw=-150, arm_l=(-150, 0, 0) if t > 1.3 else (0, 0, 0))
    kam(sc, (-0.2, -6.6, 2.4), (0.0, 0.8, 2.4), lens=20, fokus=7.2, blende=4)

def s8(sc, t, nr):   # Ansteckend: einer niest, und die ganze Straße macht BOOM
    nachtstadt(sc, seed=9)
    leute = (("baker", -5.0, FW["weiss"]), ("granny", -2.5, FW["pink"]), ("mailman", 0.0, FW["blau"]), ("kid2", 2.5, FW["lila"]),
             ("mayor", 5.0, FW["gold"]))
    for i, (w, x, col) in enumerate(leute):
        t0 = 0.5 + i * 0.32
        niesen(w, (x, 1.0, 0), 0, t, t0, col, steig=6.0 + (i % 2), gr=2.0, seed=40 + i, flug=0.45)
    kam(sc, (0.0, -10.5, 2.4), (0.0, 1.0, 4.6), lens=20, fokus=11.0, blende=5)

def s9(sc, t, nr):   # Niemand kann absichtlich niesen – an Silvester bringt der Arzt einen Laster voll Pfeffer
    platz(sc, uhr=(8, 0), turm_an=False)
    d = dauer(nr)
    if t < d * 0.42:
        sq = 0.5 + 0.5 * math.sin(t * 14)
        figur("kid1", (0.0, 1.0, 0), "closed" if sq > 0.5 else "worried", yaw=-10, arm_l=(-30, 30, 0), arm_r=(-30, -30, 0))
        _kugel((0.2, 0.55, 2.3), 0.06, "#FF8A8A", seg=8)
        kam(sc, (0.4, -3.0, 2.0), (0.0, 1.0, 2.1), lens=30, fokus=3.6, blende=2.4)
    else:
        laster(1.6, 3.0, yaw=0)
        figur("doc", (-2.0, 1.2, 0), mund(nr, t, "grin"), yaw=-25, arm_r=(-120, 0, 0))
        _kugel(hand((-2.0, 1.2, 0), -25, -120), 0.12, "#F2F2F2", sc=(1, 1, 1.6), seg=12)
        schild(-4.6, 2.6, 0.9, [("DEC 31", 0.3, "#C83832"), ("NEW YEAR'S EVE", 0.2, "#342830")], w=2.6, hgt=1.2)
        k = ease((t - d * 0.42) / (d * 0.58))
        kam(sc, (lerp(-0.6, 0.2, k), -7.4, 2.2), (0.0, 2.4, 1.8), lens=22, fokus=8.0, blende=4)

def s10(sc, t, nr):  # Mitternacht: die ganze Stadt schnieft Pfeffer – bestes Feuerwerk der Welt
    platz(sc, uhr=(12, 0))
    leute = (("granny", -4.2), ("baker", -2.8), ("mayor", -1.4), ("doc", 1.4), ("mailman", 2.8), ("kid1", 4.2), ("bo", -5.6), ("kid2", 5.6))
    cols = (FW["pink"], FW["weiss"], FW["gold"], FW["blau"], FW["rot"], FW["lila"], FW["gruen"], FW["orange"])
    for i, (w, x) in enumerate(leute):
        t0 = 0.3 + (i * 0.23) % 1.2
        niesen(w, (x, 4.0, 0), -60 if w == "bo" else 0, t, t0, cols[i], steig=8 + (i % 3) * 2, gr=2.6, seed=50 + i, flug=0.6, seite=(w == "bo"), lichtstark=0.6)
    kam(sc, (0.0, -3.2, 1.5), (0.0, 8.0, 6.4), lens=16, fokus=7.0, blende=6)

def s11(sc, t, nr):  # Dann bin da ich, Eli: Mein Niesen ist winzig. Pff. Eine Wunderkerze.
    nachtstadt(sc, seed=11)
    p0 = (0, 0.6, 0); te = 1.2
    fc = mund(nr, t, "smile") if t < te - 0.4 else ("o" if t < te else ("closed" if t < te + 0.3 else "worried"))
    figur("eli", p0, fc, yaw=-15)
    pff(p0, -15, t, te, 0.5, 1.4)
    k = ease((t - te) / 0.8)
    kam(sc, (lerp(-0.9, -0.6, k), lerp(-4.6, -3.4, k), 2.3), (0.0, 0.4, 2.3), lens=28, fokus=lerp(5.0, 3.9, k), blende=2.2, fill=200)

def s12(sc, t, nr):  # „Is that it?“ fragt Granny. Jedes Mal.
    nachtstadt(sc, seed=11)
    p0 = (0.6, 0.6, 0)
    figur("eli", p0, "worried", yaw=-40)
    wunderkerze(welt(p0, -40, (0, -0.8, 2.34)), t, 1.0)
    figur("granny", (-0.9, 0.0, 0), mund(nr, t, "worried"), yaw=-140, head_tilt=-12, arm_r=(-60, 0, 0))
    kam(sc, (0.2, -3.6, 2.1), (-0.1, 0.3, 2.2), lens=28, fokus=3.8, blende=2.4, fill=220)

def s13(sc, t, nr):  # Silvester, sieben Uhr: der Arzt rennt auf den Platz – „Bad news!“
    platz(sc, uhr=(7, 0))
    d = dauer(nr); k = clamp(t / (d * 0.6))
    pd = (lerp(-9.0, -1.0, ease(k)), lerp(4.0, 1.0, ease(k)), 0)
    lauf_ = dict(arm_l=(30 * math.sin(t * 12), 0, 0), arm_r=(-30 * math.sin(t * 12), 0, 0), leg_l=(-30 * math.sin(t * 12), 0, 0),
                 leg_r=(30 * math.sin(t * 12), 0, 0)) if k < 1 else dict(arm_l=(-160, 20, 0), arm_r=(-160, -20, 0))
    figur("doc", (pd[0], pd[1], 0.08 * abs(math.sin(t * 12)) if k < 1 else 0), "schock" if k < 1 else mund(nr, t, "schock"), yaw=-60 if k < 1 else -10, **lauf_)
    for i, (w, x, yw) in enumerate((("eli", 1.4, 200), ("bo", 2.8, 190), ("granny", 4.0, 210))):
        figur(w, (x, -0.4, 0), "worried" if k >= 1 else "smile", yaw=yw if k < 1 else yw - 40)
    if k >= 1: krawall_linien((pd[0], pd[1] - 0.4, 2.4), t)
    kam(sc, (1.0, -8.0, 3.2), (0.0, 4.0, 4.0 if t < d * 0.4 else 2.4), lens=22, fokus=8.0, blende=4)

def s14(sc, t, nr):  # Rückblick: Bo niest seitwärts – direkt in den Pfeffer-Laster
    platz(sc, turm_an=False)
    laster(2.4, 2.2, yaw=0, kipp=0.0 if t < 1.1 else 4 * math.sin((t - 1.1) * 20) * math.exp(-(t - 1.1) * 3))
    pb = (-3.4, 1.0, 0)
    niesen("bo", pb, 90, t, 0.5, FW["gruen"], seite=True, steig=4.8, gr=1.6, seed=60, flug=0.6, nach="schock")
    if t > 1.1: wolkenpuff((1.4, 1.0, 1.6), t - 1.1, 12, 7, 1.2, "#3A3030")
    kam(sc, (-0.8, -7.4, 2.0), (-0.6, 1.6, 1.6), lens=20, fokus=8.0, blende=4)

def s15(sc, t, nr):  # Der Laster rollt in den See. Der ganze Pfeffer. Weg.
    platz(sc, turm_an=False)
    teich(0.0, 6.0, 6.0, 3.4)
    k = clamp(t / 1.2)
    z = 0.0 if k < 0.55 else -2.2 * (k - 0.55) / 0.45
    laster(lerp(-9.0, 0.0, ease(k)), 6.0, yaw=0, kipp=0 if k < 0.55 else 18 * (k - 0.55), z=z)
    if k > 0.6:
        u = t - 0.75
        for j in range(16):
            r = random.Random(j); a = r.uniform(0, 6.28)
            _kugel((1.0 * math.cos(a) * (1 + u * 2), 6.0 + 0.8 * math.sin(a) * (1 + u), max(0.1, 0.3 + 3 * u - 5 * u * u + r.uniform(0, 1))), 0.14, "#DDEEFF", rough=0.2, seg=10)
        for j in range(20):
            r = random.Random(100 + j); _kugel((r.uniform(-4, 4), 6.0 + r.uniform(-2.4, 2.4), 0.06), 0.06, "#2A2420", seg=6)
    figur("granny", (-3.2, 1.8, 0), "schock" if k > 0.6 else "worried", yaw=-160, arm_l=(-140, 0, 0) if k > 0.6 else (0, 0, 0))
    kam(sc, (3.4, -4.4, 2.8), (0.0, 5.6, 0.8), lens=22, fokus=8.0, blende=4)

def s16(sc, t, nr):  # „No pepper, no sneezes. No sneezes, no New Year.“
    platz(sc, uhr=(7, 5), turm_an=True)
    figur("doc", (0.0, 1.0, 0), mund(nr, t, "worried"), yaw=-10, arm_r=(-90 + 20 * math.sin(t * 5), 0, 0))
    schild(2.2, 1.6, 1.0, [("NO PEPPER", 0.26, "#C83832"), ("NO SNEEZES", 0.22, "#342830"), ("NO NEW YEAR", 0.22, "#342830")], w=2.4, hgt=1.4)
    for w, x, yw in (("eli", -1.6, 160), ("bo", -2.8, 170), ("mayor", -1.8, 200)):
        figur(w, (x, -0.8 if w != "mayor" else 0.4, 0), "worried", yaw=yw)
    kam(sc, (0.6, -5.0, 2.2), (0.2, 1.0, 2.4), lens=24, fokus=5.2, blende=3)

def s17(sc, t, nr):  # Alle probieren es: Plastikblume, Grannys Schal. Nichts.
    d = dauer(nr); a, b = d * 0.38, d * 0.74
    platz(sc, turm_an=False)
    if t < a:
        pm = (0.0, 1.0, 0)
        figur("mayor", pm, "closed", yaw=-10, arm_r=(-115, 20, 0))
        hp = welt(pm, -10, (0.2, -0.6, 1.85)); blume(hp[0], hp[1], "#FF3A8A", 0.6, plastik=True, z=hp[2])
        for z in range(1): box((hp[0] + 0.12, hp[1] - 0.02, hp[2] + 0.2), (0.16, 0.01, 0.07), "#FFFFFF", bevel=0); text3d("PLASTIC", (hp[0] + 0.12, hp[1] - 0.03, hp[2] + 0.2), 0.035, "#C83832")
        kam(sc, (0.6, -2.4, 2.2), (0.0, 1.0, 2.1), lens=30, fokus=2.8, blende=2.2)
    elif t < b:
        pg = (0.0, 1.0, 0)
        figur("granny", pg, "closed", yaw=-10, arm_l=(-100, 20, 0), arm_r=(-100, -20, 0))
        schal(welt(pg, -10, (0.0, -0.55, 2.15)), -10)
        kam(sc, (0.6, -2.4, 2.2), (0.0, 1.0, 2.1), lens=30, fokus=2.8, blende=2.2)
    else:
        for i, (w, x) in enumerate((("mayor", -2.4), ("granny", -0.8), ("baker", 0.8), ("mailman", 2.4))):
            figur(w, (x, 1.0, 0), "worried", yaw=0, head_tilt=8 * math.sin(i))
        text3d("...", (0.0, 0.6, 3.2), 0.7, "#FFFFFF")
        kam(sc, (0.0, -5.6, 2.0), (0.0, 1.0, 2.2), lens=24, fokus=6.6, blende=3)

def s18(sc, t, nr):  # Bo kitzelt mich mit einer Feder – dann niest ER. Seitwärts. In den Schneemann.
    platz(sc, turm_an=False)
    pe, pb = (-0.6, 1.0, 0), (0.6, 1.0, 0)
    schneemann(4.6, 1.0, 1.1, yaw=-90)
    figur("eli", pe, "closed" if t < 1.3 else ("o" if t < 2.0 else "grin"), yaw=90 if t < 1.3 else 60)
    ts = 1.4
    hit = ts + 0.55
    if t < ts:
        figur("bo", pb, "grin", yaw=-90, arm_r=(-90, 0, 0))
        hp = hand(pb, -90, -90); feder((hp[0] - 0.35 + 0.06 * math.sin(t * 25), hp[1], hp[2] + 0.35), 90, 25 * math.sin(t * 25))
    else:
        niesen("bo", pb, 90, t, ts, FW["gruen"], seite=True, steig=3.8, gr=1.8, seed=70, flug=0.55, nach="schock", vor="o")
    if t < hit:
        pass
    else:
        u = t - hit
        r = random.Random(5)
        for j in range(18):
            a = r.uniform(0, 6.28); b = r.uniform(-1, 1)
            _kugel((4.6 + 2.4 * u * math.cos(a), 1.0 + 2.4 * u * math.sin(a), max(0.2, 1.4 + 2.5 * u * b + 2 * u - 4 * u * u)), r.uniform(0.15, 0.3), SCHNEE, rough=0.95, seg=10)
    kam(sc, (1.2, -5.4, 2.0), (1.4, 1.0, 1.9), lens=22, fokus=6.0, blende=3)

def s19(sc, t, nr):  # 23:59. Die ganze Stadt steht im Schnee. Schaut hoch. Stille.
    platz(sc, uhr=(11, 59))
    for i, (w, x, y) in enumerate((("granny", -4.2, 3), ("baker", -2.8, 4.6), ("mayor", -1.4, 3), ("doc", 1.4, 3), ("mailman", 2.8, 4.6),
                                   ("kid1", 4.2, 3), ("bo", 1.0, 1.0), ("kid2", -3.2, 1.0), ("eli", 0.0, 0.0))):
        figur(w, (x, y, 0), "worried" if w != "eli" else "smile", yaw=180, head_tilt=0)
    flocken(t, 40, 9, -6, 6, -1, 6, 7.0)
    d = dauer(nr); k = ease(t / d)
    kam(sc, (lerp(0.8, 0.4, k), lerp(-7.6, -6.6, k), lerp(1.6, 2.0, k)), (0.0, 12.0, lerp(5.0, 9.0, k)), lens=18, fokus=8.0, blende=5)

def s20(sc, t, nr):  # Dann landet eine Schneeflocke auf meiner Nase
    platz(sc, turm_an=False)
    p0 = (0, 0.0, 0)
    figur("eli", p0, "smile" if t < 1.0 else "o", yaw=0)
    k = clamp(t / 1.0); n = nase(p0, 0)
    fp = (n[0] + 0.5 * (1 - k) * math.sin(t * 5), n[1] - 0.02, n[2] + 1.6 * (1 - k))
    for j in range(6):
        a = math.radians(j * 60)
        box(fp, (0.02, 0.01, 0.16), "#FFFFFF", bevel=0, rot=(0, a + t * (1 - k), 0))
    flocken(t, 18, 4, -1.5, 1.5, -1, 1, 4.0)
    kam(sc, (0.3, -1.6, 2.3), (0.0, 0.0, 2.25), lens=34, fokus=1.6, blende=2.0, fill=150)

def s21(sc, t, nr):  # Bong. Mitternacht. Pff. Eine winzige Wunderkerze. Alle seufzen.
    if t < 0.9:
        platz(sc, uhr=(12, 0))
        dx, dz = wackel(t, 0.05)
        kam(sc, (TX + dx, TY - 10.0, TH - 3.0 + dz), (TX, TY - 2.1, TH - 3.0), lens=30, fokus=7.9, blende=4, fill=0)
        return
    platz(sc, uhr=(12, 0), turm_an=False)
    p0 = (0.0, 0.0, 0); te = 1.7
    fc = "o" if t < te else ("closed" if t < te + 0.3 else "worried")
    figur("eli", p0, fc, yaw=0)
    pff(p0, 0, t, te, 0.6, 1.3)
    seufz = t > te + 0.8
    for i, (w, x, y) in enumerate((("granny", -2.0, 2.4), ("mayor", -0.6, 3.0), ("doc", 1.0, 3.0), ("bo", 2.2, 2.2))):
        figur(w, (x, y, 0), "closed" if seufz else "o", yaw=180, head_tilt=10 * (1 if seufz else 0) * (1 if i % 2 else -1))
    kam(sc, (0.2, -3.6, 2.2), (0.0, 1.0, 2.3), lens=24, fokus=3.8, blende=2.4, fill=200)

def s22(sc, t, nr):  # Die Wunderkerze schwebt herunter – genau auf die Nase des Bürgermeisters
    platz(sc, uhr=(12, 0), turm_an=False)
    pm = (0.0, 1.8, 0); pe = (-1.6, 0.4, 0)
    figur("eli", pe, "worried" if t < 1.6 else "o", yaw=-60)
    figur("mayor", pm, "worried" if t < 1.4 else "o", yaw=-10)
    n = nase(pm, -10); s0 = (-1.0, -0.2, 2.6)
    k = ease(clamp(t / 1.5))
    p = (lerp(s0[0], n[0], k) + 0.3 * math.sin(k * 6) * (1 - k), lerp(s0[1], n[1] - 0.05, k), lerp(s0[2], n[2] + 0.05, k) + 0.4 * math.sin(math.pi * k))
    wunderkerze(p, t, 1.0)
    kam(sc, (1.0, -2.8, 2.4), (-0.2, 1.4, 2.4), lens=26, fokus=3.6, blende=2.4, fill=220)

def s23(sc, t, nr):  # Der Bürgermeister niest. Ein riesiges goldenes. BOOM.
    platz(sc, uhr=(12, 0))
    pm = (0.0, 1.8, 0)
    if t < 0.7: wunderkerze(nase(pm, 0), t, 1.0)
    fc = "o" if t < 0.7 else ("closed" if t < 1.0 else "schock")
    figur("mayor", (0, 1.8 - (0.12 * math.exp(-(t - 0.7) * 8) if t > 0.7 else 0), 0), fc, yaw=0,
          arm_l=(-30, 30, 0) if t > 0.7 else (0, 0, 0), arm_r=(-30, -30, 0) if t > 0.7 else (0, 0, 0))
    rakete(nase(pm, 0), t, 0.7, FW["gold"], steig=11.0, flug=0.4, richtung=(0, 0.05, 1), gr=6.5, n=48, seed=81, lebens=1.8)
    k = ease((t - 0.8) / 0.7)
    kam(sc, (0.6, -5.0 - 3 * k, 1.8), (0.0, 1.8, lerp(2.4, 9.0, k)), lens=lerp(26, 16, k), fokus=6.0, blende=4)

def s24(sc, t, nr):  # Ansteckend: Granny. Der Bäcker. Der Arzt. Die ganze Stadt.
    platz(sc, uhr=(12, 0))
    d = dauer(nr)
    leute = (("granny", -3.0, 2.0, FW["pink"]), ("baker", -1.0, 2.6, FW["weiss"]), ("doc", 1.0, 2.6, FW["blau"]), ("kid1", 3.0, 2.0, FW["lila"]),
             ("mailman", -4.8, 4.2, FW["rot"]), ("kid2", 4.8, 4.2, FW["orange"]), ("lily", -2.0, 5.0, FW["pink"]), ("baker", 2.0, 5.0, FW["gold"]))
    for i, (w, x, y, col) in enumerate(leute):
        t0 = (0.3, 1.0, 1.7)[i] if i < 3 else 2.2 + (i - 3) * 0.12
        niesen(w, (x, y, 0), 180 if y < 3 else 180, t, t0, col, steig=8.0 + (i % 3), gr=2.6, seed=90 + i, flug=0.55, lichtstark=0.7)
    k = ease(t / d)
    kam(sc, (0.0, 9.0 - 1.0 * k, lerp(2.4, 3.2, k)), (0.0, 2.0, lerp(3.0, 6.0, k)), lens=lerp(24, 18, k), fokus=8.0, blende=5)

def s25(sc, t, nr):  # Großes Konzept-Bild: der ganze Himmel explodiert über der Stadt
    nachtstadt(sc, seed=3, x0=-40, x1=40)
    r = random.Random(12)
    cols = list(FW.values())
    for j in range(22):
        x, y = r.uniform(-26, 26), r.uniform(-2, 14)
        t0 = -0.6 + r.uniform(0, dauer(nr) - 0.6)
        rakete((x, y, 0.5), t, t0, cols[j % len(cols)], steig=r.uniform(13, 24), flug=0.6, gr=r.uniform(4.5, 7.5), n=34, seed=200 + j, lichtstark=0.5)
    for i, (w, x) in enumerate((("granny", -3), ("mayor", -1.5), ("eli", 0), ("bo", 1.5), ("doc", 3))):
        figur(w, (x, -0.5, 0), "grin", yaw=180, arm_l=(-150, 20, 0) if i % 2 else (0, 0, 0), arm_r=(-150, -20, 0) if i % 2 else (0, 0, 0))
    k = ease(t / dauer(nr))
    kam(sc, (lerp(-3, 3, k), -15.0, lerp(4.0, 5.0, k)), (0.0, 6.0, 11.0), lens=16, fokus=15.0, blende=10, fill=0)

def s26(sc, t, nr):  # Bos Rakete fliegt seitwärts die Hauptstraße runter – jedes Fenster leuchtet auf
    k = clamp(t / (dauer(nr) * 0.85)); rx = lerp(-28, 30, k)
    nachtstadt(sc, seed=3, licht_x=rx, licht_col="#7CFFA8", laternen=False)
    for j in range(14):
        funke((rx - j * 0.5, 2.0, 3.2 + 0.05 * math.sin(j + t * 20)), 0.42 - j * 0.025, FW["gruen"] if j else "#F0FFF0", 6 - j * 0.35)
    licht((rx, 1.0, 3.2), FW["gruen"], 500, 1.0)
    figur("bo", (-24.0, 0.6, 0), "schock", yaw=-90)
    kam(sc, (rx - 1.0, -4.2, 2.3), (rx - 3.5, 5.0, 3.4), lens=16, fokus=7.0, blende=5, fill=250)

def s27(sc, t, nr):  # Der Arzt schüttelt Eli die Hand: „Smallest sneeze I ever saw. Biggest New Year.“
    platz(sc, uhr=(12, 0), turm_an=False)
    pd, pe = (0.7, 1.0, 0), (-0.7, 1.0, 0)
    sh = 15 * math.sin(t * 9)
    figur("doc", pd, mund(nr, t, "grin"), yaw=-50, arm_l=(-70 + sh, 0, 0))
    figur("eli", pe, "grin", yaw=50, arm_r=(-70 - sh, 0, 0))
    wunderkerze(welt(pe, 50, (-0.75, -0.6, 1.4)), t, 0.9)
    for j in range(4):
        rakete((-6 + 4 * j, 14, 0.0), t, -0.4 + 0.6 * j, list(FW.values())[j], steig=10, gr=3.0, seed=300 + j, lichtstark=0.4)
    kam(sc, (0.0, -3.6, 2.0), (0.0, 1.0, 2.6), lens=26, fokus=4.6, blende=2.6)

def s28(sc, t, nr):  # Granny: „Is that it?“ – „Yes, Granny. That's it.“
    platz(sc, uhr=(12, 0), turm_an=False)
    pe = (0.6, 0.6, 0)
    d = dauer(nr); a = d * 0.45
    figur("granny", (-0.9, 0.0, 0), mund(nr, t, "smile") if t < a else "grin", yaw=-140, head_tilt=-12)
    figur("eli", pe, "smile" if t < a else mund(nr, t, "grin"), yaw=-40, head_tilt=(8 * math.sin(t * 8) if t > a else 0))
    wunderkerze(welt(pe, -40, (0, -0.8, 2.34)), t, 1.0)
    for j in range(3):
        rakete((-4 + 4 * j, 16, 0.0), t, -0.5 + 0.7 * j, list(FW.values())[j + 3], steig=10, gr=3.2, seed=310 + j, lichtstark=0.4)
    kam(sc, (0.2, -3.6, 2.1), (-0.1, 0.3, 2.4), lens=28, fokus=3.8, blende=2.4, fill=220)

def s29(sc, t, nr):  # Jetzt: jedes Niesen ein Feuerwerk. Meins ist nur eine Wunderkerze.
    nachtstadt(sc, seed=3)
    for w, x, y, yaw, t0, col, sd in (("granny", -3.6, 1.6, 15, 0.3, FW["pink"], 1), ("mayor", -1.9, 2.6, 8, 0.8, FW["gold"], 2),
                                     ("bo", 1.9, 2.6, 70, 1.3, FW["gruen"], 3), ("baker", 3.6, 1.6, -15, 0.55, FW["weiss"], 4)):
        niesen(w, (x, y, 0), yaw, t, t0, col, steig=6.5, gr=2.0, seed=sd + 400, seite=(w == "bo"))
    p0 = (0, 0.4, 0); te = 1.9
    fc = "smile" if t < te - 0.4 else ("o" if t < te else ("closed" if t < te + 0.3 else "grin"))
    figur("eli", p0, fc, yaw=0)
    pff(p0, 0, t, te, 0.7, 1.6)
    kam(sc, (0.0, -7.6, 2.4), (0, 2.6, 3.4), lens=22, fokus=7.8, blende=5)

def s30(sc, t, nr):  # Jedes Neujahr wartet die ganze Stadt auf meins. Happy New Year. Huss. Huss. Huss.
    platz(sc, uhr=(12, 0))
    d = dauer(nr)
    for i, (w, x, y) in enumerate((("granny", -3.0, 2.6), ("mayor", -1.5, 3.2), ("doc", 1.5, 3.2), ("bo", 3.0, 2.6), ("baker", 0.0, 3.8))):
        figur(w, (x, y, 0), "grin", yaw=180, arm_l=(-150, 20, 0) if t > d * 0.5 else (0, 0, 0), arm_r=(-150, -20, 0) if t > d * 0.5 else (0, 0, 0))
    p0 = (0, 0.0, 0); te = 0.6
    fc = mund(nr, t, "grin") if t < te - 0.3 or t > te + 0.3 else ("o" if t < te else "closed")
    figur("eli", p0, fc, yaw=0, arm_r=(-150 + 20 * math.sin(t * 9), -10, 0) if t > d * 0.5 else (0, 0, 0))
    pff(p0, 0, t, te, 0.6)
    if t > d * 0.5:
        for j in range(5):
            rakete((-6 + 3 * j, 8, 0.0), t, d * 0.5 + 0.15 * j, list(FW.values())[j], steig=10 + j, gr=3.4, seed=500 + j, lichtstark=0.5)
    flocken(t, 20, 3, -4, 4, -1, 3, 5.0)
    k = ease(t / d)
    kam(sc, (0.0, -3.8 - 2.0 * k, 2.0 + 0.6 * k), (0.0, 1.0, 2.4 + 2.0 * k), lens=24, fokus=4.0 + 2 * k, blende=3)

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
