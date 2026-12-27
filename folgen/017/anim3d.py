"""Folge 17 – „Everything you throw comes right back… except mine“. 30-fps-Animation in Blender (Look A, Winter).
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
def walk(t, f=1.8, a=32): return a * math.sin(t * 2 * math.pi * f)
def wackel(t, s=0.03, f=7.0): return (s * math.sin(t * f * 6.283), s * 0.7 * math.cos(t * f * 5.1))
def lauf(t, f=1.8, a=35): return dict(arm_l=(walk(t, f, a), 0, 0), arm_r=(-walk(t, f, a), 0, 0), leg_l=(-walk(t, f, a), 0, 0), leg_r=(walk(t, f, a), 0, 0))
def lerp(a, b, k): return a + (b - a) * k
def lerp3(a, b, k): return tuple(lerp(a[i], b[i], k) for i in range(3))

def welt(pos, yaw, lokal):
    """Lokaler Punkt einer Figur (vorne = -y) -> Weltkoordinaten."""
    a = math.radians(yaw); x, y, z = lokal
    return (pos[0] + x * math.cos(a) - y * math.sin(a), pos[1] + x * math.sin(a) + y * math.cos(a), pos[2] + z)

def hand(pos, yaw, ang, seite=1):
    """Position der rechten (seite=1) / linken (-1) Hand bei Armwinkel ang (x-Drehung, Grad)."""
    a = math.radians(ang); L = 0.66
    return welt(pos, yaw, (0.75 * seite, L * math.sin(a), 1.76 - L * math.cos(a)))

def _kugel(loc, r, col, sc=(1, 1, 1), rough=0.6, tex="fein", emit=0.0, seg=20):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=max(8, seg // 2))
    o = bpy.context.object; o.scale = sc
    if emit: o.data.materials.append(mat(col, 0.5, emit=emit))
    else: _fin(o, col, 0, rough=rough, tex=tex)
    for p in o.data.polygons: p.use_smooth = True
    return o

SCHNEE = "#EEF3F9"
def schneeball(loc, r=0.17):
    return _kugel(loc, r, "#F7FAFD", rough=0.95, seg=12)

def flocken(t, n=40, seed=3, x0=-8, x1=8, y0=-6, y1=6, oben=7.0):
    r = random.Random(seed)
    for _ in range(n):
        x, y, ph, v = r.uniform(x0, x1), r.uniform(y0, y1), r.random(), r.uniform(0.5, 0.9)
        z = oben - ((t * v / oben + ph) % 1.0) * oben
        _kugel((x + 0.2 * math.sin(t * 2 + ph * 6), y, z), 0.035, "#FFFFFF", rough=0.9, seg=6)

# ---------------- Flugbahnen
def wurf(p0, p1, k, h=1.5):
    k = clamp(k); p = lerp3(p0, p1, k)
    return (p[0], p[1], p[2] + h * math.sin(math.pi * k))

def bumerang(p0, p1, k, h=1.6, seite=1.2):
    """Hin (k 0..0.5) im Bogen, kurz vorm Ziel kehrt es um und kommt seitlich versetzt zurück (k 0.5..1)."""
    k = clamp(k)
    if k <= 0.5:
        return wurf(p0, p1, k * 2, h)
    u = (k - 0.5) * 2; p = wurf(p1, p0, u, h * 0.55)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy) + 1e-9
    s = seite * math.sin(math.pi * u)
    return (p[0] - dy / L * s, p[1] + dx / L * s, p[2])

def wurfarm(t, t0, T):
    """Armwinkel rechts: ausholen, werfen, auffangen."""
    if t < t0 - 0.35: return 0.0
    if t < t0: return lerp(0, 50, (t - (t0 - 0.35)) / 0.35)
    if t < t0 + 0.2: return lerp(50, -140, (t - t0) / 0.2)
    if t < t0 + T * 0.75: return lerp(-140, -40, ease((t - t0 - 0.2) / 0.4))
    return -90.0

def werfer(who, pos, yaw, t, t0, T=1.4, weit=6.0, h=1.8, seite=1.2, face=None, ding="ball", fuss_z=0.0, **kw):
    """Figur wirft etwas, das umkehrt und in die Hand zurückkommt."""
    ang = wurfarm(t, t0, T)
    fc = face or ("grin" if t0 <= t <= t0 + T else "smile")
    fig = figur(who, pos, fc, yaw=yaw, arm_r=(ang, 0, 0), **kw)
    h0 = hand(pos, yaw, -90)
    if t < t0 + 0.2:
        p = hand(pos, yaw, ang)
    elif t < t0 + T:
        ziel = welt(pos, yaw, (0.75, -weit, 1.2))
        p = bumerang(h0, ziel, (t - t0 - 0.2) / (T - 0.2), h, seite)
    else:
        p = h0
    ding_an(ding, p, t)
    return fig

def ding_an(ding, p, t=0.0, yaw=0):
    if ding == "ball": schneeball(p)
    elif ding == "zeitung": zeitung(p, t * 600, yaw)
    elif ding == "brot": brot(p, t * 400)
    elif ding == "rede": rede(p, t * 500)
    elif ding == "baseball": _kugel(p, 0.14, "#F4F0E6", rough=0.6, seg=14)

# ---------------- Winterstadt
def schnee_dach(x, y, w, h):
    box((x, y, h + 0.5), (w + 0.75, 5.75, 0.24), SCHNEE, bevel=0.1, rough=0.9)

def tanne(x, y, s=1.0):
    cyl((x, y, 0.5 * s), 0.16 * s, 1.0 * s, "#6A4A30", verts=10)
    for i, (z, r) in enumerate(((1.4, 1.2), (2.3, 0.95), (3.1, 0.68))):
        cone((x, y, z * s), r * s, 1.3 * s, "#2E7A50", verts=12)
        cone((x, y, (z + 0.32) * s), r * 0.62 * s, 0.7 * s, SCHNEE, verts=12)

def schneemann(x, y, s=1.0, yaw=0):
    _kugel((x, y, 0.55 * s), 0.6 * s, SCHNEE, rough=0.95)
    _kugel((x, y, 1.35 * s), 0.42 * s, SCHNEE, rough=0.95)
    _kugel((x, y, 1.95 * s), 0.3 * s, SCHNEE, rough=0.95)
    q = welt((x, y, 0), yaw, (0, -0.3 * s, 1.95 * s))
    cone(q, 0.05 * s, 0.3 * s, "#F07A1A", rot=(math.radians(90), 0, math.radians(yaw)))
    for sx in (-0.1, 0.1): _kugel(welt((x, y, 0), yaw, (sx * s, -0.26 * s, 2.03 * s)), 0.035 * s, "#222222", seg=8)

def winterstrasse(length=100):
    box((0, -6.0, -0.12), (length, 7.0, 0.2), "#6A6E78", bevel=0, rough=0.7, tex="asphalt")
    for x in range(-length // 2, length // 2, 4):
        box((x, -6.0, -0.01), (2.0, 0.18, 0.02), "#F6F2E0", bevel=0)
    for yy in (-9.9, -2.1):
        box((0, yy, 0.05), (length, 0.9, 0.35), SCHNEE, bevel=0.15, rough=0.95)
    box((0, 0.6, -0.05), (length, 6.0, 0.2), SCHNEE, bevel=0, rough=0.95)
    box((0, 14, -0.1), (length, 18, 0.2), SCHNEE, bevel=0, rough=0.95)
    box((0, -40, -0.22), (length + 140, 60, 0.2), SCHNEE, bevel=0, rough=0.95)

def winterstadt(sc, seed=3, x0=-30, x1=30, autos=True):
    himmel2(sc)
    random.seed(seed)
    winterstrasse(x1 - x0 + 40)
    x = x0; i = 0
    while x < x1:
        w = random.choice((5.5, 6.0, 6.5)); h = random.choice((5.5, 6.5, 7.5))
        haus2(x + w / 2, 7.5, w, h, pal=i, garage=False); schnee_dach(x + w / 2, 7.5, w, h)
        if i % 2 == 0: tanne(x + w + 2.2, 4.8, 1.0 + random.random() * 0.3)
        x += w + (4.4 if i % 2 == 0 else 1.6); i += 1
    for lx in range(int(x0), int(x1), 12): laterne2(lx + 3, -1.6)
    if autos:
        auto(-6, -7.5, "#E2463C"); box((-6.2, -7.5, 1.6), (1.9, 1.4, 0.18), SCHNEE, bevel=0.08)
    for (cx, cy, cz, s) in ((-18, 60, 26, 3.0), (6, 70, 32, 3.6), (26, 60, 24, 2.6)): wolke(cx, cy, cz, s)
    box((0, 90, 6), (220, 6, 12), "#F4F7FB", bevel=2.0, rough=0.9)

TX, TY, TH = 0.0, 22.0, 16.0      # Uhrturm am Schneefeld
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
    cyl((x, y - 2.12, uz), 1.35, 0.06, "#FCF8EB", rot=(math.radians(90), 0, 0), verts=48)
    for k in range(12):
        a = math.radians(k * 30); box((x + math.sin(a) * 1.15, y - 2.16, uz + math.cos(a) * 1.15), (0.08, 0.02, 0.22), "#2A2420", bevel=0, rot=(0, a, 0))
    uhr_zeiger(x, y - 2.08, uz, *uhr)

def schneefeld(sc, uhr=(12, 0), turm_an=True):
    """Großes Schneefeld (Park) mit Häusern hinten und Uhrturm."""
    himmel2(sc)
    box((0, 0, -0.1), (140, 140, 0.2), SCHNEE, bevel=0, rough=0.95)
    for i, x in enumerate((-22, -15, -8, 8, 15, 22)):
        hh = 6.0 + (i % 3) * 0.8; haus2(x, 26, 6.0, hh, pal=i, garage=False); schnee_dach(x, 26, 6.0, hh)
    for x, y, s in ((-12, 14, 1.2), (-17, 8, 1.0), (13, 15, 1.1), (18, 6, 1.3), (-20, 18, 1.0), (21, 17, 1.0)):
        tanne(x, y, s)
    for (cx, cy, cz, s) in ((-18, 60, 26, 3.0), (6, 70, 32, 3.6), (26, 60, 24, 2.6)): wolke(cx, cy, cz, s)
    box((0, 90, 6), (220, 6, 12), "#F4F7FB", bevel=2.0, rough=0.9)
    if turm_an: turm(uhr)

def ziegel_wand(x0, y, z0, breite, hoehe, bw=0.9, bh=0.5, tiefe=0.8, zinnen=True):
    """Liste von Schneeblöcken (Mitte, Größe) einer Wand entlang x."""
    L = []; nx = max(1, int(round(breite / bw))); nz = max(1, int(round(hoehe / bh)))
    for j in range(nz):
        off = (bw / 2) if j % 2 else 0.0
        for i in range(nx):
            cx = x0 - breite / 2 + bw / 2 + i * bw + off
            if cx > x0 + breite / 2 - bw * 0.3: continue
            L.append(((cx, y, z0 + bh / 2 + j * bh), (bw * 0.96, tiefe, bh * 0.94)))
    if zinnen:
        for i in range(0, nx, 2):
            cx = x0 - breite / 2 + bw / 2 + i * bw
            L.append(((cx, y, z0 + nz * bh + bh / 2), (bw * 0.96, tiefe, bh * 0.94)))
    return L

GROSS = dict(x=0.0, y=8.0, breite=10.0, hoehe=5.0)
def festung_bloecke(x, y, breite, hoehe):
    B = ziegel_wand(x, y, 0.0, breite, hoehe)
    for sx in (-1, 1):   # Seitenwände (nach hinten)
        for j in range(int(hoehe / 0.5)):
            for i in range(3):
                B.append(((x + sx * (breite / 2 - 0.4), y + 0.9 + i * 0.9, 0.25 + j * 0.5), (0.8, 0.86, 0.47)))
    return B

def festung(x, y, breite=10.0, hoehe=5.0, flagge="#E2463C", knall=-1.0, seed=7, flag_an=True, t=0.0):
    """Schneefestung (Vorderseite nach -y). knall 0..1: Blöcke fliegen weg."""
    B = festung_bloecke(x, y, breite, hoehe); r = random.Random(seed)
    for (c, s) in B:
        if knall < 0:
            box(c, s, SCHNEE, bevel=0.06, rough=0.95)
        else:
            vx, vy, vz = r.uniform(-6, 6), r.uniform(1, 7), r.uniform(2, 9); u = knall * 1.2
            p = (c[0] + vx * u, c[1] + vy * u, max(0.25, c[2] + vz * u - 9.0 * u * u))
            rr = r.uniform(-1, 1) * 4 * u
            box(p, s, SCHNEE, bevel=0.06, rough=0.95, rot=(rr, rr * 0.7, rr * 0.4))
    if flag_an:
        top = hoehe + 0.5
        if knall < 0:
            fahne((x, y + 0.6, top), flagge, t)
        else:
            u = knall
            fahne((x + 3 * u, y + 0.6 + 4 * u, top + 6 * u - 6 * u * u), flagge, t, rot=u * 4)

def fahne(fuss, col, t=0.0, rot=0.0, h=2.6):
    x, y, z = fuss
    cyl((x, y, z + h / 2), 0.06, h, "#7E5634", rot=(rot, rot * 0.5, 0), verts=10)
    w = math.sin(t * 6) * 0.12
    zf = z + h - 0.45
    if rot:
        zf = z + h * math.cos(rot) - 0.45; x = x + h * math.sin(rot * 0.5)
    box((x + 0.62, y, zf), (1.1, 0.04, 0.7), col, bevel=0.02, rot=(0, rot, w))

def kinder_fort(x, y, flagge="#3A7BE0", t=0.0):
    for (c, s) in ziegel_wand(x, y, 0.0, 5.0, 1.5):
        box(c, s, SCHNEE, bevel=0.06, rough=0.95)
    fahne((x - 2.0, y + 0.2, 1.5), flagge, t, h=1.8)

# ---------------- Requisiten
def zeitung(p, rot=0.0, yaw=0.0):
    a = math.radians(rot)
    box(p, (0.5, 0.36, 0.1), "#E8E2D2", bevel=0.02, rot=(a, a * 0.3, math.radians(yaw)))

def brot(p, rot=0.0):
    a = math.radians(rot)
    box(p, (0.3, 0.2, 0.16), "#C88A44", bevel=0.06, rot=(a, a * 0.5, 0))

def rede(p, rot=0.0):
    a = math.radians(rot)
    box(p, (0.36, 0.06, 0.48), "#EEDDA0", bevel=0.01, rot=(a * 0.2, a, 0))

def papierflieger(p, yaw=0.0, pitch=0.0, s=1.0):
    bpy.ops.object.empty_add(location=p); r = bpy.context.object
    r.rotation_euler = (math.radians(pitch), 0, math.radians(yaw)); r.scale = (s, s, s)
    for sx in (-1, 1):
        o = box((sx * 0.12, 0, 0.02), (0.24, 0.6, 0.012), "#FFFFFF", bevel=0, rot=(0, math.radians(sx * 12), math.radians(sx * 10)))
        o.parent = r
    box((0, 0.02, -0.04), (0.02, 0.56, 0.1), "#F2F2F2", bevel=0).parent = r
    return r

def ente(x, y, yaw=0.0, t=0.0, boese=True, futter=False, s=1.0):
    bob = 0.04 * math.sin(t * 5 + x)
    _kugel((x, y, 0.22 * s + bob), 0.32 * s, "#FFFFFF", sc=(1.0, 1.35, 0.75), rough=0.7, seg=14)
    hp = welt((x, y, 0), yaw, (0, -0.32 * s, (0.62 if not futter else 0.32) * s + bob))
    _kugel(hp, 0.19 * s, "#3FA05A", rough=0.5, seg=14)
    auf = 0.08 * max(0.0, math.sin(t * 14 + x)) if boese else 0.0
    sp = welt((x, y, 0), yaw, (0, -0.5 * s, (0.6 if not futter else 0.3) * s + bob))
    box((sp[0], sp[1], sp[2] + auf / 2), (0.14 * s, 0.18 * s, 0.05 * s), "#F2A020", bevel=0.02, rot=(0, 0, math.radians(yaw)))
    box((sp[0], sp[1], sp[2] - 0.05 * s - auf / 2), (0.13 * s, 0.16 * s, 0.04 * s), "#E08A10", bevel=0.02, rot=(0, 0, math.radians(yaw)))
    for sx in (-1, 1):
        e = welt((x, y, 0), yaw, (sx * 0.1 * s, -0.46 * s, (0.7 if not futter else 0.4) * s + bob))
        _kugel(e, 0.03 * s, "#111111", seg=8)
        if boese:
            b = welt((x, y, 0), yaw, (sx * 0.1 * s, -0.47 * s, (0.78 if not futter else 0.48) * s + bob))
            box(b, (0.12 * s, 0.02, 0.03 * s), "#111111", bevel=0, rot=(0, math.radians(sx * 25), math.radians(yaw)))

def teich(x, y, rx=4.0, ry=2.6):
    cyl((x, y, 0.0), 1.0, 0.06, "#4E9ED8", verts=48).scale = (rx, ry, 1)
    o = bpy.context.object; o.data.materials.clear(); o.data.materials.append(mat("#4E9ED8", 0.08, tex="glatt"))
    cyl((x, y, -0.02), 1.0, 0.1, "#D8E6F0", verts=48).scale = (rx + 0.3, ry + 0.3, 1)

def schild(x, y, z, zeilen, w=2.4, hgt=1.4, yaw=0, pfosten=True):
    if pfosten:
        for dx in (-w * 0.4, w * 0.4): box((x + dx, y + 0.05, z / 2), (0.12, 0.12, z), "#7E5634", bevel=0.03, tex="holz")
    box((x, y, z + hgt / 2 - 0.2), (w, 0.12, hgt), "#966440", bevel=0.05, tex="holz")
    box((x, y - 0.07, z + hgt / 2 - 0.2), (w - 0.2, 0.02, hgt - 0.18), "#FAF4E2", bevel=0.01, rough=0.8)
    n = len(zeilen)
    for i, (txt, sz, col) in enumerate(zeilen):
        zz = z + hgt / 2 - 0.2 + (n - 1) * 0.5 * (sz * 1.5) - i * sz * 1.5
        text3d(txt, (x, y - 0.09, zz), sz, col)

def plakat(x, y, z=2.0, s=1.0):
    for dx in (-1.2, 1.2): box((x + dx * s, y + 0.05, z * 0.5), (0.14, 0.14, z + 1.3 * s), "#7E5634", bevel=0.03, tex="holz")
    box((x, y, z + 0.3 * s), (2.8 * s, 0.12, 2.1 * s), "#966440", bevel=0.05, tex="holz")
    box((x, y - 0.07, z + 0.3 * s), (2.55 * s, 0.02, 1.9 * s), "#FAF4E2", bevel=0.01, rough=0.8)
    for txt, dz, sz, col in (("BIG", 0.95, 0.2, "#C83832"), ("SNOWBALL FIGHT", 0.68, 0.24, "#C83832"),
                             ("KIDS vs GROWN-UPS", 0.32, 0.17, "#2E6EC8"), ("SATURDAY 12:00", 0.0, 0.18, "#342830"),
                             ("KNOCK OFF THE FLAG!", -0.35, 0.15, "#342830")):
        text3d(txt, (x, y - 0.09, z + dz * s - 0.05 * s), sz * s, col)
    schneeball((x + 0.9 * s, y - 0.12, z - 0.45 * s), 0.12 * s); schneeball((x - 0.9 * s, y - 0.12, z - 0.45 * s), 0.12 * s)

def klasse(sc, tafel_txt=("MATH TEST", "TUESDAY"), rot=False):
    himmel2(sc)
    box((0, 2.0, -0.1), (16, 14, 0.2), "#B88A5A", bevel=0, tex="holz")
    box((0, 5.2, 3.0), (16, 0.3, 6.2), "#F2E6C8", bevel=0.02)
    box((-6.0, 0, 3.0), (0.3, 12, 6.2), "#F2E6C8", bevel=0.02)
    box((0, 5.0, 2.8), (5.6, 0.1, 2.4), "#2E4A3A", bevel=0.03)
    box((0, 4.95, 1.55), (5.8, 0.25, 0.1), "#9A6A44", bevel=0.02)
    for i, s in enumerate(tafel_txt):
        text3d(s, (0, 4.93, 3.5 - i * 0.75), 0.42 if i == 0 else 0.36, "#FF8A7A" if (rot and i == 0) else "#F4F4EE")
    # Fenster rechts (Winterlicht)
    box((7.0, 0, 3.0), (0.3, 12, 6.2), "#F2E6C8", bevel=0.02)
    box((6.85, 1.0, 3.2), (0.1, 3.0, 2.2), "#CFE8FF", bevel=0.02, rough=0.1)
    lampe((0, 0, 5.2), 300, color=(1.0, 0.92, 0.8), size=1.5)

def pult(x, y):
    box((x, y, 0.9), (1.4, 0.9, 0.08), "#C89A64", bevel=0.02, tex="holz")
    for sx in (-0.6, 0.6): box((x + sx, y, 0.45), (0.08, 0.8, 0.9), "#7A5034", bevel=0.01)
    box((x, y - 0.05, 0.95), (0.4, 0.5, 0.02), "#FFFFFF", bevel=0)

def traenen(pos, yaw, t):
    for sx in (-0.13, 0.13):
        for k in range(3):
            u = (t * 1.6 + k / 3.0) % 1.0
            p = welt(pos, yaw, (sx, -0.38 - 0.05 * u, 2.3 - 0.6 * u))
            _kugel(p, 0.04, "#6AC0FF", rough=0.1, seg=8)

def granny_haus(x, y):
    haus2(x, y, 7.0, 5.5, pal=4, garage=False); schnee_dach(x, y, 7.0, 5.5)

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Totale: alle werfen Schneebälle, die zurückkommen – Elis fliegt weg
    winterstadt(sc, seed=3)
    leute = [("granny", -3.6, 1.6, 15, 0.3), ("mayor", -1.9, 2.6, 8, 0.55), ("bo", 1.9, 2.6, -8, 0.4), ("kid1", 3.6, 1.6, -15, 0.7)]
    for w, x, y, yaw, t0 in leute:
        werfer(w, (x, y, 0), yaw, t, t0, T=1.6, weit=4.0, h=2.0, seite=1.2)
    te = 1.4; p0 = (0, 0.4, 0)
    ang = wurfarm(t, te, 9)
    figur("eli", p0, "smile" if t < te else ("o" if t < te + 1.0 else "worried"), yaw=0,
          arm_r=(ang if t < te + 0.9 else -90, 0, 0))
    if t < te + 0.2: schneeball(hand(p0, 0, ang))
    else:
        u = t - te - 0.2; schneeball((0.75, 0.4 - 7 * u, 1.9 + 3 * u - 0.5 * u * u))
    flocken(t, 30, 3, -7, 7, -3, 4)
    k = ease(t / 3.0)
    kamera(sc, (0.0, -9.0 + 1.8 * k, 2.6), (0, 2.6, 2.6 + 0.4 * k), lens=24, fokus=9.0, blende=5)

def s2(sc, t, nr):   # Huss – Eli dribbelt auf dem freigeschaufelten Platz
    winterstadt(sc, seed=5, autos=False)
    box((0, 1.2, 0.06), (14, 9, 0.08), "#C8623A", bevel=0, rough=0.6, tex="asphalt")
    p = (t * 3.3) % 1.0; bz = 0.25 + 0.95 * abs(math.cos(p * math.pi)); ar = -40 - 30 * abs(math.cos(p * math.pi))
    figur("eli", (0, 0.4, 0.1 + 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(0.55, -0.35, bz + 0.1)
    flocken(t, 30, 5, -3, 3, -2, 3, 4.5)
    dx, dz = wackel(t, 0.04)
    kamera(sc, (0.4 + dx, -3.8, 2.2 + dz), (0.2, 0.3, 2.1), lens=32, fokus=4.0, blende=2.0)

def s3(sc, t, nr):   # Nah: Wurf – der Schneeball dreht in der Luft um und landet wieder in der Hand
    winterstadt(sc, seed=7)
    p0 = (0.0, 1.5, 0)
    werfer("kid1", p0, -25, t, 0.6, T=2.6, weit=4.5, h=1.6, seite=1.2, face="grin" if t > 3.0 else None)
    d = dauer(nr); k = ease(t / d)
    kamera(sc, (lerp(1.6, 1.2, k), -4.8, 1.8), (-0.5, 0.2, 2.0), lens=22, fokus=5.4, blende=3)

def s4(sc, t, nr):   # Postbote wirft die Zeitung an die Tür – sie kommt zurück (Zeitung von 2020)
    winterstadt(sc, seed=4, autos=False)
    p0 = (-1.2, -0.2, 0)
    werfer("mailman", p0, 155, t, 0.7, T=1.8, weit=6.0, h=1.4, seite=1.0, ding="zeitung")
    tz = 0.7 + 1.8
    if t > tz:
        box((-0.4, -0.9, 2.9), (1.6, 0.06, 0.6), "#FAF4E2", bevel=0.02, rot=(0, 0, math.radians(-40)))
        text3d("NEWS: 2020", (-0.38, -0.93, 2.9), 0.22, "#342830", rot=(90, 0, -40))
    k = ease(t / dauer(nr))
    kamera(sc, (lerp(1.8, 1.4, k), 4.0, 2.3), (-1.0, -0.6, 1.7), lens=22, fokus=5.2, blende=3)

def s5(sc, t, nr):   # Granny wirft Brot zu den Enten – es kommt zurück, die Enten sind wütend
    schneefeld(sc, turm_an=False)
    teich(1.6, 2.6)
    for i, (x, y, yw) in enumerate(((0.4, 2.0, -30), (1.8, 3.0, -45), (2.8, 1.9, -60))):
        ente(x, y, yw, t + i)
    werfer("granny", (-1.0, 0.0, 0), 130, t, 0.5, T=1.6, weit=3.2, h=1.2, seite=0.8, ding="brot")
    kamera(sc, (-0.6, -5.6, 2.3), (0.3, 1.2, 1.1), lens=22, fokus=6.2, blende=3)

def s6(sc, t, nr):   # Bürgermeister wirft die alte Rede in den Müll – sie fliegt zurück
    winterstadt(sc, seed=6, autos=False)
    cyl((1.3, -1.2, 0.5), 0.4, 1.0, "#4A5A6A", verts=20)
    werfer("mayor", (-0.6, 0.6, 0), 45, t, 0.5, T=1.6, weit=2.6, h=1.4, seite=0.6, ding="rede")
    if t > 2.1:
        box((-0.6, -0.9, 2.7), (1.6, 0.06, 0.6), "#FAF4E2", bevel=0.02)
        text3d("SPEECH 1999", (-0.6, -0.94, 2.7), 0.22, "#C8961E")
    kamera(sc, (0.4, -4.6, 1.9), (0.4, 0.6, 1.8), lens=26, fokus=4.8, blende=3)

def s7(sc, t, nr):   # Bo spielt alleine Fangen – Anzeigetafel: nie verloren
    schneefeld(sc, turm_an=False)
    schild(1.8, 2.6, 1.4, [("BO vs BO", 0.24, "#2E8F63"), ("WINS: 4812", 0.2, "#342830"), ("LOSSES: 0", 0.2, "#C83832")], w=2.6, hgt=1.5)
    werfer("bo", (-0.8, 0.8, 0), -15, t, 0.3, T=1.6, weit=3.0, h=2.6, seite=0.6, ding="baseball", face="grin")
    kamera(sc, (0.0, -4.2, 1.7), (0.4, 1.4, 1.8), lens=26, fokus=4.6, blende=3)

def s8(sc, t, nr):   # Verstecken bringt nichts: der Schneeball kurvt um den Baum und trifft
    schneefeld(sc, turm_an=False)
    tanne(0.0, 1.6, 1.5)
    hit = 1.7
    fig = figur("kid2", (0.6, 2.8, 0), "worried" if t < hit else "schock", yaw=120, head_tilt=-6 if t > hit else 0)
    # Kurve von links um den Baum herum zum Kopf
    k = clamp(t / hit)
    ang = math.radians(lerp(200, 20, k)); R = lerp(4.0, 0.0, k)
    p = (0.6 + R * math.cos(ang), 2.8 + R * math.sin(ang) * 0.8, lerp(2.4, 2.75, k) + 0.6 * math.sin(math.pi * k))
    if t < hit: schneeball(p)
    else:
        for j in range(6):
            a = j * 1.05; u = min(1.0, (t - hit) / 0.4)
            _kugel((0.6 + 0.35 * u * math.cos(a), 2.8 + 0.35 * u * math.sin(a), 2.8 + 0.25 * u), 0.06, "#F7FAFD", rough=0.95, seg=8)
        _kugel((0.6, 2.8, 2.72), 0.2, "#F7FAFD", sc=(1.3, 1.3, 0.5), rough=0.95, seg=12)
    kamera(sc, (4.8, 0.2, 2.8), (0.2, 2.4, 1.9), lens=24, fokus=5.0, blende=3)

def s9(sc, t, nr):   # Eli wirft – nichts kommt zurück. Erst einen Tag später.
    winterstadt(sc, seed=8, autos=False)
    p0 = (0, 0.6, 0); t0 = 0.3
    ang = wurfarm(t, t0, 9)
    d = dauer(nr)
    figur("eli", p0, "smile" if t < 1.0 else mund(nr, t, "worried"), yaw=-15, arm_r=(ang if t < 1.4 else -90, 0, 0), head_tilt=4 * math.sin(t * 3))
    if t < t0 + 0.2: schneeball(hand(p0, -15, ang))
    else:
        u = t - t0 - 0.2; schneeball(welt(p0, -15, (0.75, -6.0 * u, 1.9 + 3 * u - 1.5 * u * u)))
    if t > d * 0.62:
        k = ease((t - d * 0.62) / 0.4)
        box((-1.4, -0.6, 2.9), (1.3 * k + 0.01, 0.08, 0.6 * k + 0.01), "#F07A1A", bevel=0.04)
        if k > 0.9: text3d("+1 DAY", (-1.4, -0.66, 2.9), 0.26, "#FFFFFF")
    kamera(sc, (-0.9, -3.8, 2.0), (-0.4, 0.6, 2.1), lens=26, fokus=4.4, blende=2.4)

def s10(sc, t, nr):  # Klassenzimmer, Mathe-Test – ein Papierflieger von Montag trifft Eli am Dienstag
    klasse(sc)
    for (x, y, w) in ((-2.4, 1.0, "kid1"), (2.4, 1.0, "kid2"), (0.0, -0.8, "eli")):
        pult(x, y - 0.6)
        figur(w, (x, y, 0), "worried" if w != "eli" else ("schock" if t > 2.6 else "worried"), yaw=0,
              arm_l=(-60, 0, 0), arm_r=(-60, 0, 0), head_tilt=-6 if (w == "eli" and t > 2.6) else 0)
    hit = 2.6
    if t < hit:
        k = t / hit
        p = (lerp(6.6, 0.15, k), lerp(1.0, -0.8, k), lerp(3.6, 2.75, k) + 0.25 * math.sin(k * 9))
        papierflieger(p, 90 + 20 * math.sin(k * 5), -10)
    else:
        papierflieger((0.25, -0.75, 2.85), 70, 40)
    kamera(sc, (1.5, -5.2, 2.6), (0.5, 1.2, 2.2), lens=24, fokus=4.8, blende=3)

def s11(sc, t, nr):  # Lehrer: „Eli! Detention!“
    klasse(sc, ("DETENTION!", "ELI"), rot=True)
    pult(0.0, -1.4)
    papierflieger((0.3, -1.4, 0.98), 30, 0)
    figur("eli", (0.0, -0.8, 0), "schock", yaw=0, arm_l=(-60, 0, 0), arm_r=(-60, 0, 0))
    figur("doc", (-2.2, 2.6, 0), mund(nr, t, "worried"), yaw=-10, arm_r=(-100, 0, 0), head_tilt=6 * math.sin(t * 10))
    dx, dz = wackel(t, 0.02)
    kamera(sc, (1.8 + dx, -4.0, 2.4 + dz), (-0.8, 2.0, 2.2), lens=22, fokus=5.0, blende=3)

def s12(sc, t, nr):  # Bo zeigt das Plakat: Big Snowball Fight
    winterstadt(sc, seed=2, autos=False)
    plakat(0.6, 2.2)
    d = dauer(nr)
    figur("bo", (-1.6, 1.4, 0), mund(nr, t, "grin"), yaw=-35, arm_r=(-110 if t < d * 0.6 else -70, 0, 0))
    figur("eli", (-2.8, -0.2, 0), "o" if t > d * 0.4 else "smile", yaw=170)
    k = ease(t / d)
    kamera(sc, (lerp(-1.6, -0.6, k), lerp(-6.4, -5.0, k), 2.3), (0.0, 2.2, lerp(2.1, 2.4, k)), lens=26, fokus=lerp(8.0, 6.8, k), blende=4)

def s13(sc, t, nr):  # Totale: zwei Festungen. Kinder haben nie gewonnen.
    schneefeld(sc)
    festung(GROSS["x"], GROSS["y"], GROSS["breite"], GROSS["hoehe"], t=t)
    kinder_fort(0.0, -6.0, t=t)
    schild(5.2, -6.6, 0.9, [("KIDS  0", 0.3, "#2E6EC8"), ("GROWN-UPS  47", 0.24, "#C83832")], w=2.8, hgt=1.2)
    d = dauer(nr); k = ease(t / d)
    kamera(sc, (lerp(8.0, 6.0, k), lerp(-16.0, -14.0, k), lerp(7.0, 6.0, k)), (0.0, 0.0, 1.8), lens=24, fokus=15.0, blende=8)

def s14(sc, t, nr):  # Die Kinder werfen auf die Fahne – jeder Ball dreht kurz davor um
    schneefeld(sc, turm_an=False)
    festung(0.0, 8.0, 10.0, 5.0, t=t)
    for i, (w, x, t0) in enumerate((("kid1", -2.0, 0.2), ("kid2", 0.0, 0.5), ("lily", 2.0, 0.8))):
        p0 = (x, -2.0, 0); ang = wurfarm(t, t0, 1.8)
        figur(w, p0, "grin" if t < t0 + 1.0 else "worried", yaw=180, arm_r=(ang, 0, 0))
        h0 = hand(p0, 180, -90); ziel = (0.0, 7.0, 6.6)
        if t < t0 + 0.2: schneeball(hand(p0, 180, ang))
        elif t < t0 + 1.8: schneeball(bumerang(h0, ziel, (t - t0 - 0.2) / 1.6, 1.5, 1.0))
        else: schneeball(h0)
    kamera(sc, (6.0, -7.0, 2.4), (0.0, 4.0, 3.6), lens=24, fokus=10.0, blende=5)

def s15(sc, t, nr):  # Bo: „But yours don't. Yours keep going.“
    schneefeld(sc, turm_an=False)
    kinder_fort(0.0, 2.0, t=t)
    figur("bo", (-0.9, 0.0, 0), mund(nr, t, "grin"), yaw=-30, arm_r=(-80, -20, 0))
    figur("eli", (0.9, 0.0, 0), "o", yaw=30, arm_r=(-80, 0, 0))
    schneeball(hand((0.9, 0.0, 0), 30, -80))
    kamera(sc, (0.0, -3.6, 1.9), (0.0, 0.0, 2.0), lens=28, fokus=3.8, blende=2.4)

def s16(sc, t, nr):  # Problem is: Eli kann nicht werfen – zwei Meter. Rückwärts.
    schneefeld(sc, turm_an=False)
    p0 = (0.6, 0.6, 0); t0 = 0.7
    ang = wurfarm(t, t0, 9)
    figur("eli", p0, mund(nr, t, "worried") if t < 1.3 else "schock", yaw=-90, arm_r=(ang if t < 1.3 else 20, 0, 0))
    if t < t0 + 0.05: schneeball(hand(p0, -90, ang))
    else:
        k = clamp((t - t0 - 0.05) / 0.7); p = wurf(hand(p0, -90, 50), (2.6, 0.6, 0.17), k, 1.2)
        schneeball(p)
    d = dauer(nr)
    figur("bo", (-2.0, 1.4, 0), "worried" if t < d * 0.6 else "closed", yaw=-140, arm_r=(-150 if t > d * 0.6 else 0, 30, 0))
    kamera(sc, (0.2, -4.6, 1.8), (0.3, 0.9, 1.5), lens=24, fokus=4.8, blende=3)

def s17(sc, t, nr):  # Freitag, Training: 300 Schneebälle – in den Fluss, in den Baum, auf Grannys Dach
    d = dauer(nr); a, b = d * 0.42, d * 0.7
    if t < a:   # Eli wirft wild, Bo daneben, Schild
        schneefeld(sc, turm_an=False)
        schild(3.6, 2.6, 1.0, [("FRIDAY", 0.26, "#342830"), ("12:00", 0.3, "#C83832")], w=2.0, hgt=1.2)
        for j in range(14): schneeball((-2.6 + (j % 5) * 0.3, 0.8 + (j // 5) * 0.3, 0.17 + 0.0 * j), 0.15)
        tt = (t * 2.6) % 1.0
        ang = -140 if tt < 0.4 else 40
        figur("eli", (-0.6, 0.4, 0), "grin", yaw=-160 + 40 * math.sin(t * 5), arm_r=(ang, 0, 0))
        figur("bo", (1.6, 0.8, 0), mund(nr, t, "grin"), yaw=-20, arm_r=(-120 if tt < 0.5 else -90, 0, 0))
        for j in range(4):
            u = ((t * 2.6) - j * 0.25) % 1.0
            schneeball(wurf((-0.5, 0.0, 2.0), (-6 + 4 * j, 16, 3), u, 3.0))
        kamera(sc, (0.4, -4.8, 1.9), (0.0, 1.0, 1.9), lens=24, fokus=5.2, blende=3)
    elif t < b:   # Fluss + Baum
        schneefeld(sc, turm_an=False)
        box((0, 3.0, 0.0), (40, 3.0, 0.08), "#4E9ED8", bevel=0, rough=0.08, tex="glatt")
        tanne(3.2, 6.0, 1.4)
        for j in range(5): schneeball((2.6 + 0.4 * j, 5.8, 2.2 + 0.6 * (j % 3)), 0.15)
        u = (t - a) / (b - a)
        for j, (x0, x1) in enumerate(((-6, -1.5), (-6, 0.8), (-6, 3.0))):
            k = clamp(u * 1.6 - j * 0.3)
            if 0 < k < 1:
                zz = 3.2 if j == 2 else 0.0
                schneeball(wurf((x0, -2.0, 2.5), (x1, 3.0 if j < 2 else 5.8, zz), k, 1.6))
            elif k >= 1 and j < 2:
                for m in range(3): cyl((x1, 3.0, 0.05), 0.2 + 0.3 * m * (u * 1.6 - j * 0.3 - 1 + 0.3), 0.02, "#E8F4FF", verts=24)
        kamera(sc, (0.0, -6.0, 2.6), (0.4, 3.4, 1.4), lens=24, fokus=7.0, blende=4)
    else:         # Grannys Dach
        schneefeld(sc, turm_an=False)
        granny_haus(0.0, 7.5)
        figur("granny", (0.4, 4.2, 0), "o", yaw=0, head_tilt=-14)
        u = (t - b) / (d - b)
        for j in range(10):
            k = clamp(u * 2.4 - j * 0.12)
            ziel = (-2.8 + 0.6 * j, 7.0 + 0.4 * (j % 3), 6.0)
            if k > 0: schneeball(wurf((-8, -2.0, 2.5), ziel, k, 3.0) if k < 1 else ziel, 0.18)
        kamera(sc, (1.6, -6.0, 2.8), (0.0, 5.0, 4.0), lens=22, fokus=10.0, blende=5)

def s18(sc, t, nr):  # Einer fliegt direkt zu Bo – er fängt ihn. Sein erster Fang. Tränen.
    schneefeld(sc, turm_an=False)
    pe, pb = (-1.2, 0.6, 0), (1.2, 0.6, 0)
    t0 = 0.3; T = 0.9
    ang = wurfarm(t, t0, 9)
    figur("eli", pe, "grin", yaw=90, arm_r=(ang if t < t0 + 0.8 else -40, 0, 0))
    catch = t0 + 0.2 + T
    figur("bo", pb, "o" if t < catch + 0.6 else ("grin" if t < 2.6 else "worried"), yaw=-90, arm_r=(-90, 0, 0), arm_l=(-90, 0, 0))
    hb = hand(pb, -90, -90)
    if t < t0 + 0.2: schneeball(hand(pe, 90, ang))
    elif t < catch: schneeball(wurf(hand(pe, 90, -90), hb, (t - t0 - 0.2) / T, 0.8))
    else: schneeball(hb)
    if t > 2.2: traenen(pb, -90, t)
    kamera(sc, (0.4, -5.6, 1.9), (0.2, 0.6, 1.9), lens=22, fokus=6.0, blende=3)

def s19(sc, t, nr):  # Samstag, Mittag: die Festung der Großen so groß wie ein Haus, Bürgermeister oben mit Fahne
    schneefeld(sc, uhr=(12, 0))
    festung(0.0, 8.0, 10.0, 5.0, t=t)
    figur("mayor", (1.4, 8.0, 5.0), mund(nr, t, "grin"), yaw=0, arm_r=(-150, 0, 0))
    for i, (w, x) in enumerate((("baker", -3.4), ("mailman", -1.6), ("granny", 3.8))):
        figur(w, (x, 8.0, 5.0), "grin", yaw=0)
    figur("eli", (-1.8, -2.4, 0), "worried", yaw=160)
    figur("bo", (2.0, -2.6, 0), "grin", yaw=200)
    d = dauer(nr); k = ease(t / d)
    kamera(sc, (lerp(0.0, 0.6, k), lerp(-8.5, -7.2, k), 1.2), (0.4, 8.0, lerp(4.6, 5.2, k)), lens=22, fokus=8.0, blende=5)

def s20(sc, t, nr):  # Eli wirft: zwei Meter. Alle lachen.
    schneefeld(sc, turm_an=False)
    festung(0.0, 8.0, 10.0, 5.0, t=t)
    figur("mayor", (1.4, 8.0, 5.0), lach(t) if t > 0.8 else "smile", yaw=0, arm_l=(-30, 30, 0), arm_r=(-30, -30, 0))
    for i, (w, x) in enumerate((("baker", -3.4), ("mailman", -1.6), ("granny", 3.8))):
        figur(w, (x, 8.0, 5.0), lach(t + i * 0.1) if t > 0.8 else "smile", yaw=0)
    p0 = (0.0, -1.0, 0); t0 = 0.25
    ang = wurfarm(t, t0, 9)
    figur("eli", p0, "smile" if t < 0.9 else "worried", yaw=180, arm_r=(ang if t < 1.0 else -40, 0, 0))
    if t < t0 + 0.2: schneeball(hand(p0, 180, ang))
    else: schneeball(wurf(hand(p0, 180, -140), (0.4, 1.0, 0.17), clamp((t - t0 - 0.2) / 0.5), 0.6))
    kamera(sc, (2.6, -6.4, 1.8), (0.0, 3.0, 2.4), lens=24, fokus=7.0, blende=4)

def s21(sc, t, nr):  # „Prisoner!“ – Eli sitzt hinter der Festung, direkt unter der Fahne
    schneefeld(sc, turm_an=False)
    festung(0.0, 8.0, 10.0, 5.0, t=t)
    d = dauer(nr); k = ease(t / (d * 0.35))
    figur("mayor", (1.6, 8.0, 5.0), mund(nr, t, "grin"), yaw=160, arm_r=(-120, 0, 0), arm_l=(-60, 0, 0), head_tilt=-15)
    figur("eli", (0.0, 9.6, lerp(3.0, 0.0, k)), "schock" if k < 1 else "worried", yaw=180,
          leg_l=(-80, 0, 0) if k >= 1 else (0, 0, 0), leg_r=(-80, 0, 0) if k >= 1 else (0, 0, 0))
    kamera(sc, (3.0, 16.0, 2.8), (0.4, 9.0, 3.4), lens=22, fokus=7.5, blende=4)

def s22(sc, t, nr):  # „Then I heard it. Whoosh.“ – Eli schaut hoch
    schneefeld(sc, turm_an=False)
    festung(0.0, 8.0, 10.0, 5.0, t=t)
    figur("eli", (0.0, 10.4, 0.0), "worried" if t < 0.5 else "schock", yaw=180, head_tilt=0, leg_l=(-80, 0, 0), leg_r=(-80, 0, 0))
    r = random.Random(2)
    for j in range(20):
        _kugel((r.uniform(-14, 14) * (1 - 0.3 * t), 40 + r.uniform(-5, 5), 14 + r.uniform(-3, 6) - 2 * t), 0.18, "#F7FAFD", rough=0.95, seg=10)
    dx, dz = wackel(t, 0.03)
    kamera(sc, (0.6 + dx, 12.8, 1.4 + dz), (0.0, 10.4, 2.2), lens=28, fokus=2.6, blende=2.2)

QUELLEN = [(-22, 26, 2.0), (-10, 34, 8.0), (18, 30, 6.0), (22, 10, 1.0), (-20, 6, 4.0)]
def ballstrom(t, n=120, ziel=(0.0, 10.4, 1.4), seed=11, dauer_flug=2.6, gr=0.45):
    r = random.Random(seed)
    for j in range(n):
        q = QUELLEN[j % len(QUELLEN)]
        st = (q[0] + r.uniform(-4, 4), q[1] + r.uniform(-4, 4), q[2] + r.uniform(0, 4))
        k = clamp((t - r.uniform(0, 1.2)) / dauer_flug)
        if 0 < k < 1:
            schneeball(wurf(st, (ziel[0] + r.uniform(-0.3, 0.3), ziel[1], ziel[2] + r.uniform(-0.3, 0.6)), k, r.uniform(3, 8)), gr)

def s23(sc, t, nr):  # Mittag. Genau einen Tag nach dem Training: 300 Schneebälle kommen heim
    if t < 1.0:
        schneefeld(sc, uhr=(12, 0))
        dx, dz = wackel(t, 0.05)
        kamera(sc, (TX + dx, TY - 10.0, TH - 3.0 + dz), (TX, TY - 2.1, TH - 3.0), lens=30, fokus=7.9, blende=4)
        return
    schneefeld(sc, uhr=(12, 0))
    festung(0.0, 8.0, 10.0, 5.0, t=t)
    ballstrom(t - 1.0, 160, gr=0.5)
    kamera(sc, (5.0, -5.0, 6.5), (0.0, 12.0, 6.0), lens=18, fokus=14.0, blende=10)

def s24(sc, t, nr):  # Aus dem Fluss, aus dem Baum, von Grannys Dach – direkt zu mir, durch die Festung
    d = dauer(nr); q = d / 4
    if t < q:   # Fluss
        schneefeld(sc, turm_an=False)
        box((0, 3.0, 0.0), (40, 3.0, 0.08), "#4E9ED8", bevel=0, rough=0.08, tex="glatt")
        u = t / q
        for j in range(8):
            x = -3 + j * 0.9; k = clamp(u * 1.5 - (j % 4) * 0.15)
            schneeball((x, 3.0, 0.1 + 4.0 * k), 0.18)
            cyl((x, 3.0, 0.05), 0.2 + 0.5 * k, 0.02, "#E8F4FF", verts=20)
        kamera(sc, (0.0, -5.0, 1.6), (0.0, 3.0, 2.0), lens=24, fokus=7.0, blende=4)
    elif t < 2 * q:   # Baum
        schneefeld(sc, turm_an=False)
        tanne(0.0, 3.0, 1.6)
        u = (t - q) / q
        for j in range(10):
            a = j * 0.63; k = clamp(u * 1.4 - (j % 3) * 0.12)
            schneeball((0.8 * math.cos(a) + 3 * k * math.cos(a), 3.0 + 0.8 * math.sin(a), 2.0 + 0.3 * j + 2.5 * k), 0.17)
        kamera(sc, (0.0, -5.0, 2.6), (0.0, 3.0, 3.0), lens=24, fokus=8.0, blende=4)
    elif t < 3 * q:   # Grannys Dach
        schneefeld(sc, turm_an=False)
        granny_haus(0.0, 7.5)
        u = (t - 2 * q) / q
        figur("granny", (0.4, 4.2, 0), "schock", yaw=0, arm_l=(-150, 0, 0), arm_r=(-150, 0, 0))
        for j in range(10):
            k = clamp(u * 1.6 - (j % 4) * 0.1)
            schneeball((-2.8 + 0.6 * j + 3 * k, 7.0 + 0.4 * (j % 3) - 8 * k, 6.0 + 3 * k), 0.2)
        kamera(sc, (1.6, -6.0, 2.8), (0.0, 5.0, 4.0), lens=22, fokus=10.0, blende=5)
    else:              # durch die Festung
        schneefeld(sc, turm_an=False)
        u = (t - 3 * q) / q
        festung(0.0, 8.0, 10.0, 5.0, t=t)
        r = random.Random(4)
        for j in range(30):
            k = (u * 1.5 + r.random()) % 1.0
            schneeball((r.uniform(-4, 4), lerp(-6.0, 9.0, k), r.uniform(0.6, 4.6)), 0.32)
        dx, dz = wackel(t, 0.06)
        kamera(sc, (5.0 + dx, -3.0, 2.4 + dz), (0.0, 6.0, 2.8), lens=22, fokus=9.0, blende=5)

def s25(sc, t, nr):  # Die Festung explodiert, die Fahne fliegt, der Bürgermeister landet im Schnee
    schneefeld(sc, turm_an=False)
    kn = clamp(t / 1.6)
    festung(0.0, 8.0, 10.0, 5.0, knall=kn, t=t)
    u = clamp(t / 1.5)
    mp = (1.6 + 2.5 * u, 8.8 + 3.0 * u, max(0.0, 5.5 + 3.0 * u - 8.5 * u * u))
    figur("mayor", mp, "schock", yaw=40 * u, arm_l=(-160, 30, 0), arm_r=(-160, -30, 0), leg_l=(-40 * u, 0, 0))
    if t > 1.5:
        _kugel((mp[0], mp[1], 0.3), 0.9, SCHNEE, sc=(1.4, 1.4, 0.5), rough=0.95)
    for j in range(25):
        r = random.Random(j); k = clamp(t / 1.2)
        schneeball((r.uniform(-5, 5) + r.uniform(-3, 3) * k, 8.0 + 6 * k, 0.5 + r.uniform(0, 5) + 3 * k - 4 * k * k), 0.15)
    kamera(sc, (1.4, -6.0, 2.6), (0.6, 8.0, 3.8), lens=20, fokus=13.0, blende=6)

def s26(sc, t, nr):  # Die Kinder haben gewonnen – zum ersten Mal
    schneefeld(sc, turm_an=False)
    festung(0.0, 8.0, 10.0, 5.0, knall=1.0, t=0, flag_an=False)
    for i, (w, x) in enumerate((("kid1", -2.4), ("bo", -0.8), ("kid2", 0.8), ("lily", 2.4))):
        j = 0.3 * abs(math.sin(t * 7 + i))
        figur(w, (x, 2.0, j), lach(t + i * 0.1), yaw=0, arm_l=(-160, 20, 0), arm_r=(-160, -20, 0))
    fahne((-0.8, 2.6, 2.6), "#3A7BE0", t, h=2.0)
    flocken(t, 30, 9, -5, 5, 0, 3, 5.0)
    kamera(sc, (0.0, -6.0, 1.6), (0.0, 2.0, 1.9), lens=26, fokus=8.0, blende=4)

def s27(sc, t, nr):  # Und ich? 300 Schneebälle haben mich gefunden. Ich war ein Schneemann.
    schneefeld(sc, turm_an=False)
    festung(0.0, 8.0, 10.0, 5.0, knall=1.0, t=0, flag_an=False)
    pe = (0.0, 2.0, 0)
    k = ease(t / 1.2)
    figur("eli", pe, "schock" if t < 1.0 else "grin", yaw=0)
    _kugel((0, 2.0, 0.7), 0.25 + 0.75 * k, SCHNEE, rough=0.95)
    _kugel((0, 2.0, 1.45), 0.15 + 0.42 * k, SCHNEE, rough=0.95)
    if k > 0.9:
        for (yy, zz) in ((1.06, 0.5), (1.03, 0.95), (1.45, 1.5)): _kugel((0, yy, zz), 0.06, "#222222", seg=8)
    if t < 1.2:
        r = random.Random(3)
        for j in range(12):
            a = r.uniform(0, 6.28); u = clamp((t - j * 0.08) / 0.4)
            if 0 < u < 1: schneeball((3 * math.cos(a) * (1 - u), 2.0 + 3 * math.sin(a) * (1 - u), 1.5 + 2 * (1 - u)), 0.15)
    figur("bo", (2.2, 2.4, 0), lach(t), yaw=-30)
    kamera(sc, (0.6, -2.8, 2.0), (0.6, 2.0, 1.8), lens=26, fokus=4.8, blende=2.6)

def s28(sc, t, nr):  # Der Bürgermeister hält eine Rede – dieselbe von 1999
    schneefeld(sc, turm_an=False)
    festung(0.0, 8.0, 10.0, 5.0, knall=1.0, t=0, flag_an=False)
    figur("mayor", (0.0, 4.0, 0.3), mund(nr, t, "smile"), yaw=0, arm_l=(-80, 20, 0), arm_r=(-80, -20, 0))
    _kugel((0.0, 4.0, 0.0), 1.2, SCHNEE, sc=(1.6, 1.2, 0.4), rough=0.95)
    box((0.0, 3.2, 1.5), (0.6, 0.05, 0.8), "#EEDDA0", bevel=0.01)
    text3d("1999", (0.0, 3.17, 1.6), 0.16, "#8A6A20")
    for i, (w, x) in enumerate((("kid1", -2.4), ("kid2", 2.4), ("bo", -1.2))):
        figur(w, (x, 1.0, 0), "closed", yaw=180 + 15 * (1 if x < 0 else -1), head_tilt=12 * math.sin(t * 2 + i))
    kamera(sc, (0.8, -1.6, 2.0), (0.0, 4.0, 2.2), lens=24, fokus=5.6, blende=3)

def s29(sc, t, nr):  # Jetzt darf ich Grannys Enten füttern – sie haben einen ganzen Tag zum Fressen
    schneefeld(sc, turm_an=False)
    teich(1.8, 2.6)
    for (x, y) in ((1.0, 2.4), (2.2, 3.0), (2.6, 2.0)): brot((x, y, 0.08), 20 * x)
    for i, (x, y, yw) in enumerate(((0.8, 2.0, 160), (2.0, 3.4, 190), (3.0, 2.4, 130))):
        ente(x, y, yw, t + i, boese=False, futter=(math.sin(t * 6 + i) > 0))
    p0 = (-0.6, 0.2, 0); t0 = 0.3
    ang = wurfarm(t, t0, 9)
    figur("eli", p0, "grin", yaw=130, arm_r=(ang if t < 1.0 else -40, 0, 0))
    if t < t0 + 0.2: brot(hand(p0, 130, ang))
    elif t < 1.2: brot(wurf(hand(p0, 130, -140), (1.4, 2.8, 0.08), (t - t0 - 0.2) / 0.7, 0.8), t * 400)
    else: brot((1.4, 2.8, 0.08))
    figur("granny", (-1.7, 1.4, 0), "grin", yaw=-160)
    kamera(sc, (-0.2, -4.4, 1.9), (0.5, 1.7, 1.0), lens=24, fokus=5.0, blende=3)

def s30(sc, t, nr):  # Alle werfen und fangen – Eli fängt einen Schneeball von gestern
    winterstadt(sc, seed=3)
    for w, x, y, yaw, t0 in (("granny", -4.6, 1.6, 200, 0.3), ("baker", -2.4, 2.4, 190, 0.6), ("bo", 2.4, 2.4, 170, 0.4), ("kid2", 4.6, 1.6, 160, 0.8)):
        werfer(w, (x, y, 0), yaw, t, t0, T=1.6, weit=5.0, h=2.2, seite=1.4)
    p0 = (0, 0.4, 0); hp = hand(p0, 0, -150)
    ankunft = 2.0
    figur("eli", p0, "grin" if t > ankunft else "smile", yaw=0, arm_r=(-150, 0, 0))
    if t < ankunft:
        schneeball(wurf((0, 18, 8), hp, t / ankunft, 2.0))
    else:
        schneeball(hp)
    flocken(t, 30, 3, -7, 7, -3, 4)
    kamera(sc, (0.0, -8.0, 2.6), (0, 2.4, 2.6), lens=24, fokus=8.2, blende=5)

def s31(sc, t, nr):  # Schneeball heute? Wir sehen uns morgen. Huss. Huss. Huss.
    winterstadt(sc, seed=5, autos=False)
    box((0, 1.2, 0.06), (14, 9, 0.08), "#C8623A", bevel=0, rough=0.6, tex="asphalt")
    d = dauer(nr); tw = d * 0.55
    if t < tw:
        wink = -150 + 25 * math.sin(t * 10)
        figur("eli", (0, 0.4, 0.1), mund(nr, t, "grin"), yaw=-10, arm_r=(wink, -10, 0), arm_l=(-60, 0, 0))
        schneeball(hand((0, 0.4, 0.1), -10, -60, -1))
    else:
        u = t - tw
        p = (u * 3.3) % 1.0; bz = 0.25 + 0.95 * abs(math.cos(p * math.pi)); ar = -40 - 30 * abs(math.cos(p * math.pi))
        figur("eli", (0, 0.4, 0.1 + 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
              leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
        ball(0.55, -0.35, bz + 0.1)
    flocken(t, 30, 5, -3, 3, -2, 3, 4.5)
    kamera(sc, (0.4, -3.8, 2.2), (0.2, 0.3, 2.1), lens=32, fokus=4.0, blende=2.0)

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
