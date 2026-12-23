"""Folge 13 – „Everybody's house grows one floor every birthday… except mine“. 30-fps-Animation in Blender (Look A).
python3 anim3d.py <teil> <anzahl_teile>   |   python3 anim3d.py probe <szene> <t> [scale]"""
import sys, os, math, json, time, random
import numpy as np, soundfile as sf
H_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H_, "../../werkzeuge3d"))
from blockwelt import *
from blockwelt import _fin
import bmesh
from mathutils import Matrix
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
def walk(t, f=1.8, a=32): return a * math.sin(t * 2 * math.pi * f)
def wackel(t, s=0.03, f=7.0): return (s * math.sin(t * f * 6.283), s * 0.7 * math.cos(t * f * 5.1))
def lauf(t, f=1.8, a=35): return dict(arm_l=(walk(t, f, a), 0, 0), arm_r=(-walk(t, f, a), 0, 0), leg_l=(-walk(t, f, a), 0, 0), leg_r=(walk(t, f, a), 0, 0))
def hops(t, f=1.8, h=0.05): return h * abs(math.sin(t * f * math.pi * 2))
def elastisch(x):
    """0..1 mit Überschwingen (Stockwerk ploppt auf)."""
    x = max(0.0, min(1.0, x))
    return 1 - math.exp(-6 * x) * math.cos(x * 10)

# ---------------- Türme (das Konzept-Bild)
FH = 2.6   # Stockwerkhöhe
PAL = {"granny": ("#E5DDF2", "#6A4FA0", "ziegel"), "bo": ("#BFE3D0", "#2E8F63", "ziegel"), "lily": ("#F9C6DA", "#C0507E", "fein"),
       "baker": ("#FFE3B0", "#C65A3A", "ziegel"), "a": ("#CFE8FF", "#2E5D9E", "fein"), "b": ("#FFE98A", "#4C9E5A", "ziegel"),
       "c": ("#F5F1E8", "#3F7FD6", "ziegel"), "d": ("#D9F2D0", "#2F7D6B", "fein"),
       "eli": ("#FFC07A", "#D9573A", "ziegel"), "eli_unten": ("#FFD9A8", "#D9573A", "ziegel")}
LICHT = [False]   # Abend: Fenster leuchten

def _cube(bm, c, s, mi):
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    for f in {f for v in r["verts"] for f in v.link_faces}: f.material_index = mi

def turm(x, y, n, pal, w=6.0, d=5.0, beug=None, tuer=True, top_frac=1.0, z0=0.0, seed=0):
    """Turm aus n Stockwerken als EIN Mesh. beug(i) -> x-Versatz (Wackeln). top_frac: Höhe des obersten Stockwerks (Ploppen).
    Gibt (z_dach, dx_dach) zurück – z_dach = Höhe, auf der man oben steht."""
    if n <= 0: return z0, 0.0
    wand, rand, tex = PAL[pal]
    lit = LICHT[0]
    mats = [mat(wand, 0.6, tex=tex), mat(rand, 0.45), mat("#8FCBF2", 0.08, tex="glatt"), mat("#FFFFFF", 0.4),
            mat("#6B4A36", 0.5, tex="holz"), mat("#FFD98A", 0.3, emit=2.2), mat("#2A3050", 0.2, tex="glatt")]
    bm = bmesh.new(); rnd = random.Random(seed * 1000 + int(x * 7) + n)
    zb = z0; h = FH; dx = 0.0
    for i in range(n):
        h = FH * (top_frac if i == n - 1 else 1.0)
        if h < 0.05: break
        dx = beug(i) if beug else 0.0
        cx = x + dx
        _cube(bm, (cx, y, zb + h / 2), (w, d, h - 0.01), 0)
        _cube(bm, (cx, y, zb + h - 0.05), (w + 0.25, d + 0.25, 0.2 * min(1, h / FH)), 1)
        if h > 1.0:
            gl = (lambda: 5 if rnd.random() < 0.78 else 6) if lit else (lambda: 2)
            for sy in (-1, 1):
                for wx in (-w * 0.25, w * 0.25):
                    if i == 0 and tuer and z0 == 0.0 and sy < 0 and wx > 0: continue
                    if z0 > 0 and i == 0 and tuer and sy < 0 and wx > 0: continue
                    _cube(bm, (cx + wx, y + sy * (d / 2 + 0.03), zb + h * 0.55), (w * 0.3, 0.08, h * 0.5), 3)
                    _cube(bm, (cx + wx, y + sy * (d / 2 + 0.07), zb + h * 0.55), (w * 0.25, 0.06, h * 0.42), gl())
            for sx in (-1, 1):
                _cube(bm, (cx + sx * (w / 2 + 0.03), y, zb + h * 0.55), (0.08, d * 0.4, h * 0.5), 3)
                _cube(bm, (cx + sx * (w / 2 + 0.07), y, zb + h * 0.55), (0.06, d * 0.34, h * 0.42), gl())
        if i == 0 and tuer:
            _cube(bm, (cx + w * 0.25, y - d / 2 - 0.04, zb + 1.1), (1.2, 0.1, 2.2), 4)
        zb += h
    top = zb
    for (ox, oy, sx_, sy_) in ((0, -d / 2 - 0.05, w + 0.3, 0.25), (0, d / 2 + 0.05, w + 0.3, 0.25),
                                (-w / 2 - 0.05, 0, 0.25, d + 0.3), (w / 2 + 0.05, 0, 0.25, d + 0.3)):
        _cube(bm, (x + dx + ox, y + oy, top + 0.25), (sx_, sy_, 0.5), 1)
    me = bpy.data.meshes.new("turm"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("turm", me); bpy.context.collection.objects.link(o)
    for m in mats: o.data.materials.append(m)
    return top + 0.1, dx

def eli_haus(x=0.0, y=7.5, extra=0, frac=1.0, beug=None):
    """Elis Haus: 'extra' neue Stockwerke unten, oben das alte Häuschen (Tür, Türstufe, Schornstein).
    Gibt dict(top, z0, stufe) zurück; stufe = Stehplatz vor der Tür."""
    z = 0.0
    if extra > 0.001:
        n = int(math.ceil(extra - 1e-6)); fr = extra - (n - 1)
        z, _ = turm(x, y, n, "eli_unten", tuer=False, top_frac=fr)
        z -= 0.1
    z0 = z
    top, _ = turm(x, y, 1, "eli", z0=z0, tuer=True)
    box((x + 1.5, y - 2.5 - 0.55, z0 + 0.06), (1.9, 1.1, 0.14), "#BFB5A8", bevel=0.03, tex="stein")   # Türstufe
    box((x - 1.8, y + 1.0, top + 0.8), (0.7, 0.7, 1.6), "#C65A3A", bevel=0.04, tex="ziegel")         # Schornstein
    box((x + 1.5, y - 2.56, z0 + 2.45), (1.6, 0.08, 0.28), "#5A3A22", bevel=0.02, tex="holz")
    text3d("ELI", (x + 1.5, y - 2.61, z0 + 2.45), 0.2, "#FFE9A8", extrude=0.01)
    return dict(top=top, z0=z0, stufe=(x + 1.5, y - 2.5 - 0.5, z0 + 0.13))

TURME = [("granny", -17, 91, 7), ("bo", -8.5, 13, 5), ("lily", 8.5, 12, 6), ("baker", 17.5, 40, 7),
         ("a", -26, 22, 6), ("b", 26.5, 30, 6), ("c", -35, 9, 6), ("d", 35.5, 55, 7), ("b", -44, 35, 6),
         ("c", 44.5, 17, 6), ("a", -53, 60, 7), ("baker", 53.5, 26, 6), ("d", -62, 14, 6), ("lily", 62.5, 44, 6)]
def turm_von(name):
    for p, x, n, w in TURME:
        if p == name: return x, n, w

def dach(name, beug=None):
    x, n, w = turm_von(name); return x + (beug(n - 1) if beug else 0), 7.5, n * FH + 0.1

def wolkenmeer(z=212, cx=-17, seed=4, n=26, r0=6, r1=40):
    random.seed(seed)
    for i in range(n):
        a = random.uniform(0, 6.283); r = random.uniform(r0, r1)
        wolke(cx + r * math.cos(a), 7.5 + r * math.sin(a), z + random.uniform(-4, 4), random.uniform(3.0, 5.5))

def abend(sc, k=0.0):
    """k=0 Abendrot, k=1 Nacht."""
    def mix(a, b):
        A = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; B = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
        return "#" + "".join(f"{int(A[j] + (B[j] - A[j]) * k):02X}" for j in range(3))
    himmel(sc, oben=mix("#26306E", "#0C1030"), unten=mix("#FF9A5A", "#4A3070"), stark=0.75 - 0.35 * k)
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(78), 0, math.radians(-35)))
    s = bpy.context.object.data; s.energy = 2.6 * (1 - k) + 0.3; s.color = (1.0, 0.62, 0.38); s.angle = math.radians(3)
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(40), 0, math.radians(150)))
    s = bpy.context.object.data; s.energy = 0.5 + 0.5 * k; s.color = (0.55, 0.65, 1.0)

def sterne(n=60):
    random.seed(77)
    for i in range(n):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.5, subdivisions=1, location=(random.uniform(-160, 160), 300, random.uniform(40, 220)))
        bpy.context.object.data.materials.append(mat("#FFFFFF", 0.5, emit=6.0))

def hochstadt(sc, eli_extra=0, eli_frac=1.0, abends=None, bo_beug=None, gegenueber=False, wolken=True, nur=None, lily_n=None):
    """Die Turmstraße. abends=None: Tag; sonst k (0 Abendrot … 1 Nacht)."""
    LICHT[0] = abends is not None
    strasse2(200)
    box((0, 0, -0.32), (900, 900, 0.2), "#5FA84F" if abends is None else "#2E5A30", bevel=0, rough=0.9, tex="gras")
    for p, x, n, w in TURME:
        if nur and p not in nur and abs(x) > 30: continue
        if p == "lily" and lily_n is not None and abs(x) < 20: n = lily_n
        turm(x, 7.5, n, p, w=w, beug=bo_beug if p == "bo" else None, seed=int(x))
    e = eli_haus(0.0, 7.5, eli_extra, eli_frac)
    for bx in (-12.5, 12.8, -21.5, 22.0): busch(bx, 4.4, 0.6)
    for lx in range(-60, 61, 12): laterne2(lx + 3, -1.8)
    auto(-14, -7.5, "#E2463C"); auto(11, -4.5, "#3A7BE0", rot=180)
    if gegenueber:
        random.seed(9)
        for i, gx in enumerate(range(-63, 64, 9)):
            turm(gx, -21.0, random.choice((5, 7, 9, 12, 16, 22)), "abcd"[i % 4], w=6, seed=100 + i)
    if wolken:
        wolkenmeer()
        for (cx, cy, cz, s) in ((-40, 120, 40, 5.0), (10, 140, 55, 6.0), (50, 120, 36, 4.4), (-5, 110, 28, 3.4)):
            wolke(cx, cy, cz, s)
    box((0, 160, 10), (500, 8, 22), "#8FCF7E" if abends is None else "#3A5A40", bevel=3.0, rough=0.9)
    if abends is None: himmel2(sc)
    else: abend(sc, abends)
    return e

# ---------------- Requisiten
def torte(x, y, z, n=14, flamme=1.0, s=1.0):
    cyl((x, y, z + 0.16 * s), 0.5 * s, 0.32 * s, "#FFE9F0", verts=40)
    cyl((x, y, z + 0.42 * s), 0.4 * s, 0.2 * s, "#FF8AC0", verts=40)
    for i in range(n):
        a = i / n * 6.283; cx, cy = x + 0.3 * s * math.cos(a), y + 0.3 * s * math.sin(a)
        cyl((cx, cy, z + 0.63 * s), 0.025 * s, 0.22 * s, ("#4AA8FF", "#FFE02E", "#FF5A8A")[i % 3], verts=8)
        if flamme > 0.03:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04 * s * flamme, location=(cx, cy, z + 0.78 * s), segments=10, ring_count=6)
            o = bpy.context.object; o.scale = (1, 1, 1.7); o.data.materials.append(mat("#FFC24A", 0.5, emit=10.0))
    if flamme > 0.03: lampe((x, y - 0.2, z + 1.0 * s), 60 * flamme, color=(1.0, 0.7, 0.35), size=0.3)

def tisch(x, y, w=2.4, d=1.4, h=1.0):
    box((x, y, h - 0.05), (w, d, 0.1), "#B88A5A", bevel=0.03, tex="holz")
    for sx in (-1, 1):
        for sy in (-1, 1): box((x + sx * (w / 2 - 0.15), y + sy * (d / 2 - 0.15), (h - 0.1) / 2), (0.12, 0.12, h - 0.1), "#8A6040", bevel=0.02)

def tasse(x, y, z, col="#4AA8FF", dz=0.0, rot=0.0):
    o = cyl((x, y, z + 0.11 + dz), 0.11, 0.22, col, verts=20); o.rotation_euler = (rot, rot * 0.6, 0)

def brief(loc, rot=(0, 0, 0)):
    o = box(loc, (0.42, 0.03, 0.28), "#FFFFFF", bevel=0.01, rot=rot)
    box((loc[0] + 0.12, loc[1] - 0.02, loc[2] + 0.06), (0.08, 0.01, 0.08), "#E8463C", bevel=0, rot=rot)
    return o

def schleuder(hand, yaw=0, zug=0.0):
    """Y-Schleuder in der Hand; zug = wie weit das Band gespannt ist (0..1)."""
    x, y, z = hand
    box((x, y, z), (0.08, 0.08, 0.4), "#7A5232", bevel=0.02, tex="holz")
    for s in (-1, 1): box((x + s * 0.1, y, z + 0.3), (0.06, 0.06, 0.3), "#7A5232", bevel=0.02, rot=(0, math.radians(-25 * s), 0), tex="holz")
    box((x, y + 0.25 * zug, z + 0.42), (0.26, 0.04 + 0.5 * zug, 0.04), "#E8463C", bevel=0.01)

def lineal(x, y, z, h=2.6):
    box((x, y, z + h / 2), (0.14, 0.05, h), "#F2C230", bevel=0.01)
    for i in range(1, 13):
        box((x - 0.04, y - 0.03, z + i * h / 13), (0.07, 0.01, 0.02), "#2A2420", bevel=0)

def karton(loc, rot=(0, 0, 0), s=1.0):
    o = box(loc, (1.7 * s, 1.7 * s, 1.3 * s), "#C8A06A", bevel=0.03, rot=rot, rough=0.8)
    box(loc, (1.74 * s, 0.3 * s, 1.34 * s), "#E8D8A8", bevel=0.01, rot=rot)
    return o

def brot(loc):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=loc, segments=16, ring_count=10)
    o = bpy.context.object; o.scale = (0.7, 0.7, 1.6); o.data.materials.append(mat("#D9A055", 0.6)); return o

def korb(x, y, z, seil_bis=None):
    cyl((x, y, z + 0.25), 0.42, 0.5, "#B8834A", verts=24, tex="holz")
    for dx, dy in ((-0.12, 0.05), (0.1, -0.08), (0.0, 0.15)): brot((x + dx, y + dy, z + 0.6))
    bpy.ops.mesh.primitive_torus_add(location=(x, y, z + 0.6), major_radius=0.42, minor_radius=0.03, rotation=(math.radians(90), 0, 0))
    _fin(bpy.context.object, "#8A5A30", 0)
    if seil_bis:
        L = seil_bis - (z + 1.05); cyl((x, y, z + 1.05 + L / 2), 0.025, L, "#E8DCC0", verts=8)

def lunchbox(loc):
    x, y, z = loc
    box((x, y, z), (0.5, 0.25, 0.36), "#E8463C", bevel=0.04)
    bpy.ops.mesh.primitive_torus_add(location=(x, y, z + 0.2), major_radius=0.12, minor_radius=0.025, rotation=(math.radians(90), 0, 0))
    _fin(bpy.context.object, "#2A2420", 0)

def bett(x, y, z, yaw=0):
    bpy.ops.object.empty_add(location=(x, y, z)); r = bpy.context.object; r.rotation_euler = (0, 0, math.radians(yaw))
    for o in (box((0, 0, 0.25), (1.7, 2.7, 0.5), "#8A6040", bevel=0.04, tex="holz"), box((0, 0, 0.58), (1.55, 2.55, 0.22), "#FFFFFF", bevel=0.06),
              box((0, 1.0, 0.78), (1.1, 0.45, 0.2), "#FFFFFF", bevel=0.08), box((0, -0.35, 0.72), (1.6, 1.75, 0.12), "#A65CFF", bevel=0.05),
              box((0, 1.4, 0.8), (1.7, 0.12, 1.1), "#8A6040", bevel=0.04, tex="holz")):
        o.parent = r

def zaun(x0, x1, y, h=2.2):
    x = x0
    while x <= x1:
        box((x, y, h / 2), (0.34, 0.08, h), "#B8875A", bevel=0.02, tex="holz"); x += 0.42
    for zz in (0.6, h - 0.5): box(((x0 + x1) / 2, y + 0.07, zz), (x1 - x0 + 0.4, 0.06, 0.16), "#9A6A44", bevel=0.01, tex="holz")

def komet(x, z, y=260, s=1.0, ang=-25):
    """Komet: Kopf + Schweif nach oben rechts."""
    bpy.ops.mesh.primitive_ico_sphere_add(radius=3.0 * s, subdivisions=3, location=(x, y, z))
    bpy.context.object.data.materials.append(mat("#F2FAFF", 0.5, emit=30.0))
    bpy.ops.mesh.primitive_ico_sphere_add(radius=6.0 * s, subdivisions=3, location=(x, y + 1, z))
    bpy.context.object.data.materials.append(mat("#6FB8FF", 0.5, emit=1.5))
    a = math.radians(ang); dvec = Vector((math.cos(a), 0, -math.sin(a))) * -1   # Schweif zeigt weg von der Flugrichtung
    L = 70 * s; c = Vector((x, y + 2, z)) + dvec * (L / 2)
    bpy.ops.mesh.primitive_cone_add(radius1=7.0 * s, radius2=1.6 * s, depth=L, location=c, vertices=24)
    o = bpy.context.object; o.rotation_euler = (-dvec).to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(mat("#8FD8FF", 0.5, emit=4.0))

def kueche(sc, nacht_an=False):
    himmel2(sc)
    box((0, 2.0, -0.1), (14, 12, 0.2), "#E8E0D0", bevel=0, tex="stein")
    box((0, 5.3, 3.0), (14, 0.3, 6.2), "#FFE3C2", bevel=0.02, tex="fein")
    box((-4.6, 0, 3.0), (0.3, 12, 6.2), "#FFE3C2", bevel=0.02, tex="fein")
    box((3.2, 5.1, 2.6), (2.2, 0.12, 1.6), "#FFFFFF", bevel=0.03)                     # Fenster
    box((3.2, 5.05, 2.6), (1.9, 0.08, 1.3), "#16204A" if nacht_an else "#8FCBF2", bevel=0.02, rough=0.08)
    box((-3.6, 4.4, 1.0), (1.4, 1.4, 2.0), "#F2F2F2", bevel=0.05)                       # Schrank
    if nacht_an:
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.data.type == "SUN": o.data.energy = 0.3; o.data.color = (0.6, 0.7, 1.0)
        sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.15

def uhr(x, y, z, txt="8:59"):
    box((x, y, z), (1.3, 0.12, 0.55), "#1A1A22", bevel=0.04)
    o = text3d(txt, (x, y - 0.07, z), 0.34, "#FF3A2A", extrude=0.01); o.data.materials[0] = mat("#FF3A2A", 0.5, emit=6.0)

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Die Turmstraße – alle Häuser hoch, Elis Häuschen klein in der Mitte
    hochstadt(sc)
    figur("eli", (0.3, 1.8, 0), "worried", yaw=0, head_tilt=8 * math.sin(t * 2))
    for i, (w, x, y) in enumerate((("granny", -15.5, 2.6), ("bo", -7.5, 2.4), ("lily", 8.2, 2.2), ("baker", 16.5, 2.6), ("mailman", -3.6, 0.6))):
        figur(w, (x, y, 0), "smile", yaw=(-1 if x > 0 else 1) * 15, head_tilt=4 * math.sin(t * 2 + i))
    k = ease(t / 3.2)
    kamera(sc, (0.6, -13 - 12 * k, 1.6 + 3.0 * k), (0, 6, 10 + 7 * k), lens=22, fokus=14 + 12 * k, blende=8)

def dribbel(t, f=2.2):
    p = (t * f) % 1.0; z = 0.25 + 0.95 * abs(math.cos(p * math.pi)); return z, -40 - 30 * abs(math.cos(p * math.pi))

def s2(sc, t, nr):   # Huss – Eli dribbelt vor seinem Häuschen
    hochstadt(sc)
    bz, ar = dribbel(t, 2.6)
    figur("eli", (0, 1.2, 0.04 * abs(math.sin(t * 8))), mund(nr, t, "worried"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(0.55, 0.85, bz)
    dx, dz = wackel(t, 0.04)
    kamera(sc, (0.6 + dx, -2.6, 1.0 + dz), (0.1, 2.0, 2.6), lens=26, fokus=3.9, blende=2.4)

def s3(sc, t, nr):   # Kerzen auspusten – boom – oben ploppt ein Stockwerk drauf
    LICHT[0] = False
    strasse2(120); himmel2(sc)
    box((0, 0, -0.32), (600, 600, 0.2), "#5FA84F", bevel=0, rough=0.9, tex="gras")
    turm(-9, 7.5, 13, "b", w=6, seed=3); turm(9, 7.5, 6, "c", w=6, seed=4)
    d = dauer(nr)
    tb = d * 0.42
    f = elastisch((t - tb) / 0.8) if t > tb else 0.0
    turm(0, 7.5, 10 if f > 0 else 9, "d", w=6, top_frac=f if f > 0 else 1.0, seed=5)
    tisch(0.3, 1.8, 1.8, 1.1)
    torte(0.3, 1.8, 1.0, n=10, flamme=max(0.0, 1.0 - max(0.0, t - d * 0.25) * 4), s=0.9)
    blas = d * 0.18 < t < d * 0.36
    figur("kid2", (0.3, 2.8, 0), "o" if blas else ("schock" if f > 0 and t < tb + 0.6 else "grin"), yaw=0,
          arm_l=(0, 150, 0) if f > 0 else (0, 0, 0), arm_r=(0, -150, 0) if f > 0 else (0, 0, 0))
    for i, (w, x) in enumerate((("bo", -1.6), ("lily", 2.2))):
        figur(w, (x, 2.0, 0), lach(t + i * 0.2) if f > 0 else "smile", yaw=(25 if x < 0 else -25))
    if f > 0:
        for i in range(10):
            a = i / 10 * 6.283 + t * 2; r = 4 + 3 * (t - tb)
            bpy.ops.mesh.primitive_ico_sphere_add(radius=0.18, subdivisions=1, location=(r * math.cos(a), 4.0, 25.5 + r * 0.6 * math.sin(a)))
            bpy.context.object.data.materials.append(mat(("#FFE02E", "#FF5A8A", "#4AA8FF")[i % 3], 0.5, emit=6.0))
    kamera(sc, (2.6, -15.5, 3.0), (0.3, 6, 12.5), lens=22, fokus=15.5, blende=8)

def s4(sc, t, nr):   # Granny: Tür unten mit Lunchbox, Kamera fährt hoch bis über die Wolken – Bett auf dem Dach
    hochstadt(sc)
    gx, gn, gw = turm_von("granny"); top = gn * FH + 0.1
    d = dauer(nr)
    figur("granny", (gx + 1.5, 3.6, 0), mund(nr, t, "smile"), yaw=-10, arm_r=(-25, 0, 0))
    lunchbox((gx + 2.3, 3.25, 1.0))
    bett(gx - 0.8, 8.0, top, yaw=0)
    figur("granny", (gx + 1.4, 6.8, top), "closed" if t % 1.6 < 1.3 else "smile", yaw=-15, arm_r=(-40, 0, 0))
    lunchbox((gx + 2.1, 6.3, top + 1.2))
    k = ease((t - 0.9) / (d * 0.62))
    zc = 1.6 + (top + 1.6) * k
    kamera(sc, (gx + 5.5 - 1.5 * k, -6.5 - 1.5 * k, zc), (gx + 1.0, 6.0, 1.4 + (top - 0.2) * k + 6 * math.sin(k * math.pi)),
           lens=24, fokus=10, blende=6)

def s5(sc, t, nr):   # Bäcker oben lässt den Korb runter – unten wartet kid1. Und wartet.
    hochstadt(sc)
    bx, bn, bw = turm_von("baker"); top = bn * FH + 0.1
    d = dauer(nr)
    if t < d * 0.58:
        zk = top - 2.0 - 2.5 * t
        r = figur("baker", (bx - 0.6, 5.4, top), mund(nr, t, "grin"), yaw=0, arm_r=(-80, 0, 0), arm_l=(-80, 0, 0))
        r.rotation_euler.x = math.radians(15)
        korb(bx - 0.6, 4.2, zk, seil_bis=top + 1.2)
        kamera(sc, (bx + 3.0, 1.0, top + 3.5), (bx - 0.6, 3.6, top - 6.0), lens=22, fokus=6, blende=8)
    else:
        u = t - d * 0.58
        cyl((bx - 0.6, 4.2, 18), 0.025, 36, "#E8DCC0", verts=8)
        tap = 15 * abs(math.sin(u * 8))
        figur("kid1", (bx - 0.3, 3.2, 0), "worried", yaw=200, arm_l=(-40, 0, 0), leg_r=(-tap, 0, 0), head_tilt=6 * math.sin(u * 3))
        kamera(sc, (bx + 2.8, -3.5, 1.4), (bx - 0.4, 3.6, 2.6), lens=24, fokus=7.5, blende=3)

def bo_beug(t, A=1.2, f=1.7):
    return lambda i, _n=13: A * math.sin(t * f * 6.283) * (i / _n) ** 2

def s6(sc, t, nr):   # Bo hüpft auf dem Dach – der ganze Turm wackelt
    d = dauer(nr)
    amp_ = 0.4 + 1.0 * ease((t - 1.2) / 1.0)
    b = bo_beug(t, amp_)
    hochstadt(sc, bo_beug=b)
    x, y, z = dach("bo", b)
    hz = 0.9 * abs(math.sin(t * math.pi * 1.7))
    figur("bo", (x, y - 1.0, z + hz), "grin" if hz > 0.3 else "o", yaw=-10, arm_l=(0, 140 * (hz > 0.3), 0), arm_r=(0, -140 * (hz > 0.3), 0),
          leg_l=(-20 * (hz > 0.3), 0, 0), leg_r=(20 * (hz > 0.3), 0, 0))
    kamera(sc, (-1.5, -26, 17), (-6.5, 7.5, 17.5), lens=26, fokus=29, blende=8)

def s7(sc, t, nr):   # Postbote schießt Brief mit Schleuder hoch – Lily fängt ihn auf dem Dach
    hochstadt(sc)
    lx, ln, lw = turm_von("lily"); top = ln * FH + 0.1
    d = dauer(nr); tl = d * 0.5
    zug = ease(t / tl) if t < tl else 0.0
    figur("mailman", (lx + 1.0, 1.6, 0), mund(nr, t, "grin"), yaw=200, arm_r=(-150, 0, 0), arm_l=(-110 + 40 * zug, 0, 0))
    schleuder((lx + 0.5, 1.2, 2.6), zug=zug)
    k = ease((t - tl) / (d * 0.45))
    if t >= tl:
        bz = 3.0 + (top + 1.2 - 3.0) * k; by = 1.2 + (5.6 - 1.2) * k
        brief((lx + 0.5 - 1.0 * k, by, bz), rot=(t * 9, t * 5, 0))
    else:
        bz, by = 3.0, 1.2
    figur("lily", (lx - 0.6, 5.8, top), "o" if k < 0.95 else "grin", yaw=10, arm_r=(-160, 0, 0), arm_l=(-160, 0, 0))
    kamera(sc, (lx + 4.5, -6.0, 1.6 + max(0, bz - 2.0) * 0.85), (lx, 4.0, 1.8 + max(0, bz - 1.8)), lens=26, fokus=9, blende=5)

def s8(sc, t, nr):   # Eli vor seinem Häuschen – Kran fährt hoch, Riesen ringsum
    hochstadt(sc)
    figur("eli", (1.5, 2.0, 0), mund(nr, t, "worried"), yaw=0, arm_l=(0, 30, 0), arm_r=(0, -30, 0))
    k = ease(t / (dauer(nr) * 0.9))
    kamera(sc, (1.5, -3.5 - 14 * k, 2.2 + 38 * k), (1.0, 3.0, 1.4 - 1.0 * k), lens=24, fokus=4 + 40 * k, blende=8)

def s9(sc, t, nr):   # Bo misst mit Lineal an Elis Wand
    hochstadt(sc)
    d = dauer(nr); spricht = t > d * 0.45
    figur("bo", (3.1, 3.9, 0), mund(nr, t, "smile") if spricht else "worried", yaw=-40 if spricht else 160, arm_r=(-70, 0, 0) if not spricht else (0, 0, 0),
          head_tilt=-6 * math.sin(t * 2))
    lineal(2.1, 4.9, 0.0, 2.6); box((2.1, 4.85, 1.3), (0.3, 0.06, 2.6), "#F2C230", bevel=0.01)
    figur("eli", (-1.0, 3.0, 0), "worried", yaw=35)
    kamera(sc, (1.2, -2.9, 1.7), (0.6, 4.0, 1.5), lens=26, fokus=5.6, blende=2.8)

def s10(sc, t, nr):  # Lily auf ihrem Dach – die ganze Welt
    hochstadt(sc, gegenueber=True)
    lx, ln, lw = turm_von("lily"); top = ln * FH + 0.1
    figur("lily", (lx, 5.4, top), mund(nr, t, "smile"), yaw=-150 if t < dauer(nr) * 0.5 else -10, arm_l=(0, 60, 0), arm_r=(0, -60, 0), head_tilt=5 * math.sin(t * 2))
    a = 0.25 * t
    kamera(sc, (lx - 1.5 + 2 * math.sin(a), 10.5, top + 3.5), (lx + 1.0, -30, top - 12), lens=22, fokus=6, blende=8)

def s11(sc, t, nr):  # Elis Fenster: man sieht … einen Zaun
    LICHT[0] = False; himmel2(sc)
    box((0, 2.0, -0.1), (14, 12, 0.2), "#B88A5A", bevel=0, tex="holz")
    for (cx, sx) in ((-4.0, 6.4), (4.0, 6.4)): box((cx, 5.0, 3.0), (sx, 0.3, 6.2), "#FFE3C2", bevel=0.02)
    box((0, 5.0, 0.55), (1.6, 0.3, 1.1), "#FFE3C2", bevel=0.02); box((0, 5.0, 4.6), (1.6, 0.3, 3.4), "#FFE3C2", bevel=0.02)
    box((0, 4.9, 1.12), (1.9, 0.5, 0.1), "#FFFFFF", bevel=0.02)
    box((0, 25, -0.12), (60, 40, 0.2), "#5FA84F", bevel=0, tex="gras")
    zaun(-5, 5, 6.1, 2.3)
    turm(-10, 30, 22, "a", seed=1); turm(6, 34, 30, "b", seed=2)
    lampe((0, 1.0, 4.5), 200, color=(1.0, 0.9, 0.75), size=1.0)
    figur("eli", (-1.3, 3.4, 0), "worried", yaw=160, head_tilt=6 * math.sin(t * 1.5))
    k = ease(t / dauer(nr))
    kamera(sc, (0.5, 0.2 - 0.5 * k, 2.1), (0.0, 6.0, 1.9), lens=26, fokus=5.0, blende=4)

def s12(sc, t, nr):  # Lily lehnt sich übers Geländer und ruft runter
    hochstadt(sc)
    lx, ln, lw = turm_von("lily"); top = ln * FH + 0.1
    d = dauer(nr)
    lean = 22 + 4 * math.sin(t * 2)
    r = figur("lily", (lx - 0.4, 5.1, top), mund(nr, t, "smile"), yaw=10, arm_r=(-60, 0, 0) if t > d * 0.55 else (-20, 0, 0), arm_l=(-30, 0, 0))
    r.rotation_euler.x = math.radians(lean)
    figur("eli", (lx - 1.6, 0.8, 0), "o", yaw=170)
    if t < d * 0.4:
        kamera(sc, (lx - 2.2, -4.5, 1.2), (lx - 0.5, 5.0, 24.0), lens=40, fokus=32, blende=6)
    else:
        kamera(sc, (lx + 1.0, -1.5, top - 1.0), (lx - 0.4, 5.0, top + 1.3), lens=32, fokus=6.5, blende=3)

def s13(sc, t, nr):  # Küche: Torte mit 14 Kerzen, Banner, Eli schaut zur Decke
    kueche(sc)
    text3d("HAPPY 14", (0.4, 5.12, 4.4), 0.7, "#E8463C", extrude=0.02)
    tisch(0.4, 2.2, 2.4, 1.4)
    torte(0.4, 2.0, 1.0, n=14, flamme=0.0)
    d = dauer(nr); hoch = t > d * 0.62
    figur("eli", (0.4, 3.3, 0), mund(nr, t, "worried"), yaw=0, head_tilt=(-12 if hoch else 0) + 3 * math.sin(t * 2))
    k = ease(t / d)
    kamera(sc, (1.2, -2.4 + 0.6 * k, 2.3), (0.4, 2.6, 1.9 + 0.8 * hoch), lens=28, fokus=4.8, blende=2.8)

def s14(sc, t, nr):  # Eli klebt drei Kartons aufs Dach
    hochstadt(sc)
    top = FH + 0.1
    karton((-1.0, 7.8, top + 0.65)); karton((-1.0, 7.8, top + 1.95), rot=(0, 0, 0.12)); karton((-0.9, 7.8, top + 3.25), rot=(0, 0, -0.1))
    figur("eli", (1.3, 7.0, top), mund(nr, t, "grin"), yaw=60, arm_r=(-90 + 25 * math.sin(t * 9), 0, 0), arm_l=(-70, 0, 0))
    bpy.ops.mesh.primitive_torus_add(location=(0.4, 6.2, top + 1.3 + 0.1 * math.sin(t * 9)), major_radius=0.14, minor_radius=0.05, rotation=(math.radians(90), 0, 0))
    _fin(bpy.context.object, "#B8B8C0", 0)
    k = ease(t / dauer(nr))
    kamera(sc, (4.5 - 1.0 * k, -5.5, 5.2), (0.0, 7.5, 4.0), lens=26, fokus=10, blende=5)

def s15(sc, t, nr):  # Bo hüpft – Turm wackelt – die Kartons fliegen weg
    d = dauer(nr)
    amp_ = 0.6 + 1.2 * ease((t - 0.4) / 0.8)
    b = bo_beug(t, amp_)
    hochstadt(sc, bo_beug=b)
    x, y, z = dach("bo", b)
    hz = 0.9 * abs(math.sin(t * math.pi * 1.7))
    figur("bo", (x, y - 1.0, z + hz), "grin", yaw=10, arm_l=(0, 140, 0), arm_r=(0, -140, 0))
    top = FH + 0.1; tf = d * 0.5
    for i, (bx, bz, r0) in enumerate(((-1.0, top + 0.65, 0), (-1.0, top + 1.95, 0.12), (-0.9, top + 3.25, -0.1))):
        if t < tf: karton((bx, 7.8, bz), rot=(0, 0, r0))
        else:
            u = t - tf; karton((bx + 7 * u * (1 + i * 0.4), 7.8 - 2 * u, bz + 5 * u * (1 + 0.3 * i) - 2 * u * u), rot=(u * 3 * (i + 1), u * 2, r0 + u * 4))
    figur("eli", (1.3, 7.0, top), "schock" if t > tf else "smile", yaw=-20, arm_l=(0, 120 * (t > tf), 0), arm_r=(0, -120 * (t > tf), 0))
    dx, dz = wackel(t, 0.15 if t > tf else 0.02)
    kamera(sc, (-1.0 + dx, -21, 12 + dz), (-2.5, 7.5, 13.5), lens=24, fokus=28, blende=8)

def s16(sc, t, nr):  # Eli klettert außen an Lilys Turm hoch: Stock eins, Stock zwei
    hochstadt(sc)
    lx, ln, lw = turm_von("lily")
    for i, txt in ((0, "1"), (1, "2"), (2, "3")):
        text3d(txt, (lx - 2.9, 4.88, i * FH + 0.6), 0.6, "#FFFFFF", extrude=0.02)
    d = dauer(nr); z = 0.2 + 5.0 * ease(t / d)
    a = 30 * math.sin(t * 7)
    figur("eli", (lx - 1.8, 4.5, z), "worried", yaw=180, arm_l=(-160 + a, 0, 0), arm_r=(-160 - a, 0, 0), leg_l=(-30 - a, 0, 0), leg_r=(-30 + a, 0, 0))
    kamera(sc, (lx + 2.5, -5.0, 2.5 + z * 0.6), (lx - 1.2, 5.0, 2.8 + z * 0.8), lens=24, fokus=10, blende=5)

def s17(sc, t, nr):  # Brotkorb kommt runter – auf Elis Kopf – Eli fällt
    hochstadt(sc)
    lx, ln, lw = turm_von("lily")
    d = dauer(nr); th = d * 0.55
    ze0 = 5.2
    if t < th:
        ze = ze0; kz = 30 - (30 - (ze0 + 2.6)) * ease(t / th) ** 1.6
        figur("eli", (lx - 1.8, 4.5, ze), "worried" if t < th * 0.6 else "schock", yaw=180 if t < th * 0.6 else 160,
              arm_l=(-160, 0, 0), arm_r=(-160, 0, 0), leg_l=(-30, 0, 0), leg_r=(-30, 0, 0))
        korb(lx - 1.8, 4.5, kz, seil_bis=60)
    else:
        u = ease((t - th) / (d * 0.3)); ze = ze0 * (1 - u * u)
        figur("eli", (lx - 1.8, 3.8, ze), "schock", yaw=200, arm_l=(0, 150, 0), arm_r=(0, -150, 0), leg_l=(-40, 0, 0), leg_r=(20, 0, 0))
        korb(lx - 1.8, 3.8, ze + 2.3, seil_bis=60)
    dx, dz = wackel(t, 0.12 if abs(t - th) < 0.3 else 0.0)
    kamera(sc, (lx + 3.5 + dx, -7.0, 4.0 + dz), (lx - 1.5, 4.5, 4.2), lens=24, fokus=12, blende=5)

def s18(sc, t, nr):  # Samstagabend: alle auf den Dächern, Fenster leuchten
    hochstadt(sc, abends=0.2, gegenueber=False)
    for i, w in enumerate(("bo", "lily", "baker", "granny")):
        if w == "granny": continue
        x, y, z = dach(w)
        figur(w, (x, y - 1.5, z), "smile", yaw=10 * math.sin(t + i), head_tilt=4 * math.sin(t * 2 + i))
    for w, nm in (("kid1", "a"), ("kid2", "b"), ("mailman", "c"), ("doc", "d")):
        x, y, z = dach(nm); figur(w, (x, y - 1.5, z), "smile", yaw=0)
    sterne()
    k = ease(t / dauer(nr))
    kamera(sc, (-1 + 3 * k, -24 - 3 * k, 33), (0, 7.5, 30.5), lens=24, fokus=31, blende=8)

def s19(sc, t, nr):  # Küche nachts: 14 brennende Kerzen, Uhr 8:59
    kueche(sc, nacht_an=True)
    tisch(0.4, 2.2, 2.4, 1.4)
    torte(0.4, 2.0, 1.0, n=14, flamme=1.0 + 0.08 * math.sin(t * 20))
    uhr(-1.8, 5.1, 3.6, "8:59")
    figur("eli", (0.4, 3.3, 0), mund(nr, t, "smile"), yaw=0, head_tilt=3 * math.sin(t * 2))
    k = ease(t / dauer(nr))
    kamera(sc, (1.6 - 0.8 * k, -2.6 + 0.4 * k, 2.4), (0.0, 3.0, 2.0), lens=26, fokus=5.0, blende=2.8)

def s20(sc, t, nr):  # Wunsch – pusten – Flammen aus
    kueche(sc, nacht_an=True)
    tisch(0.4, 2.2, 2.4, 1.4)
    d = dauer(nr); tb = d * 0.5
    fl = 1.0 if t < tb else max(0.0, 1.0 - (t - tb) * 4)
    torte(0.4, 2.0, 1.0, n=14, flamme=fl)
    if fl < 0.5: lampe((3.2, 4.0, 2.6), 80, color=(0.5, 0.6, 1.0), size=1.0)
    figur("eli", (0.4, 3.0, 0), "closed" if t < tb else "o", yaw=0)
    kamera(sc, (0.6, 0.6, 1.95), (0.4, 3.0, 1.9), lens=30, fokus=2.6, blende=2.0)

def s21(sc, t, nr):  # Boden bebt, Tassen klappern – das Haus fährt hoch
    kueche(sc, nacht_an=True)
    lampe((3.2, 4.0, 2.6), 120, color=(0.5, 0.6, 1.0), size=1.0)
    lampe((0.4, 0.5, 4.0), 60, color=(1.0, 0.8, 0.6), size=1.0)
    tisch(0.4, 2.2, 2.4, 1.4)
    torte(0.4, 2.0, 1.0, n=14, flamme=0.0)
    s = 0.04 + 0.08 * ease(t / dauer(nr))
    for i, (cx, col) in enumerate(((-0.5, "#4AA8FF"), (1.3, "#FFE02E"), (-0.2, "#FF5A8A"))):
        tasse(cx, 1.9 + 0.3 * (i % 2), 1.0, col, dz=abs(math.sin(t * 40 + i)) * s, rot=math.sin(t * 33 + i) * s * 2)
    figur("eli", (0.4, 3.3, 0), "schock", yaw=0, arm_l=(0, 60, 0), arm_r=(0, -60, 0))
    up = ease((t - dauer(nr) * 0.65) / 0.6)
    box((3.2, 5.0, 2.6 - 3 * up), (1.8, 0.04, 0.2), "#FFD98A", bevel=0)   # Lichtstreifen im Fenster rauscht nach unten
    dx, dz = wackel(t, s, 11)
    kamera(sc, (1.0 + dx, -2.6, 2.3 + dz), (0.4, 3.0, 1.8 + dz), lens=26, fokus=5.2, blende=2.8)

def wachs(t, n0, n1, t0, t1):
    u = max(0.0, min(1.0, (t - t0) / max(1e-6, t1 - t0)))
    return n0 + (n1 - n0) * u

def s22(sc, t, nr):  # Außen: Elis Haus schießt hoch – fünf, zehn Stockwerke
    d = dauer(nr)
    ex = wachs(t, 1.0, 11.0, 0.0, d)
    e = hochstadt(sc, eli_extra=ex, abends=0.25)
    sx, sy, sz = e["stufe"]
    figur("eli", (sx, sy, sz), "schock", yaw=0, arm_l=(0, 120, 0), arm_r=(0, -120, 0))
    for i in range(8):
        a = i / 8 * 6.283 + t; bpy.ops.mesh.primitive_ico_sphere_add(radius=0.5, subdivisions=1, location=(3.5 * math.cos(a), 4.2 + 1.5 * math.sin(a), 0.5 + 0.4 * (i % 3)))
        _fin(bpy.context.object, "#C8BCA8", 0, rough=1.0)
    zc = sz + 1.0
    kamera(sc, (6.5, -20, zc * 0.85 + 2), (0.5, 6, zc * 0.85), lens=24, fokus=22, blende=8)

def s23(sc, t, nr):  # Dreizehn Geburtstage auf einmal – Weitwinkel, langsam ausrollen bis 13 neue Stockwerke
    d = dauer(nr)
    u = ease(t / (d * 0.75))
    ex = 11.0 + 2.0 * u
    e = hochstadt(sc, eli_extra=ex, abends=0.3)
    sx, sy, sz = e["stufe"]
    figur("eli", (sx, sy, sz), "o" if t < d * 0.6 else "grin", yaw=0, arm_l=(0, 60, 0), arm_r=(0, -60, 0))
    for i in range(13):   # 13 kleine Kerzenlichter an den neuen Stockwerken
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, location=(-3.3, 4.6, i * FH + 1.6), segments=10, ring_count=6)
        o = bpy.context.object; o.scale = (1, 1, 1.6); o.data.materials.append(mat("#FFC24A", 0.5, emit=8.0 * min(1.0, max(0.0, (ex - i)))))
    a = 0.12 * t
    kamera(sc, (-8 + 10 * a, -34, 18), (0, 7.5, 19), lens=24, fokus=40, blende=11)

def s24(sc, t, nr):  # Stopp – genau neben Lilys Dach, zwei Stockwerke höher
    bounce = 0.15 * math.exp(-5 * t) * math.sin(t * 18)
    e = hochstadt(sc, eli_extra=13 + bounce, abends=0.4)
    sx, sy, sz = e["stufe"]
    lx, ln, lw = turm_von("lily"); top = ln * FH + 0.1
    figur("eli", (sx, sy, sz), "grin" if t > 1.0 else "o", yaw=-25, arm_r=(0, -40, 0))
    figur("lily", (lx - 2.0, 5.2, top), "schock", yaw=-40)
    kamera(sc, (4.8, -6.8, top + 1.5), (3.8, 5.0, top + 2.2), lens=24, fokus=11, blende=4)

def s25(sc, t, nr):  # „Eli? Your house grew!“ – „Saving up.“
    e = hochstadt(sc, eli_extra=13, abends=0.45)
    sx, sy, sz = e["stufe"]
    lx, ln, lw = turm_von("lily"); top = ln * FH + 0.1
    d = dauer(nr); te = d * 0.75
    figur("lily", (lx - 2.0, 5.2, top), "schock" if t < d * 0.3 else (mund(nr, t, "grin") if t < te else "grin"), yaw=-50,
          arm_l=(0, 40, 0) if t < d * 0.3 else (-60, 0, 0))
    figur("eli", (sx, sy, sz), mund(nr, t, "grin") if t >= te else "smile", yaw=40, arm_r=(0, -30, 0))
    kamera(sc, (4.0, -5.0, top + 3.0), (4.0, 5.0, top + 3.2), lens=24, fokus=10, blende=3)

def s26(sc, t, nr):  # Der Komet – die ganze Welt
    e = hochstadt(sc, eli_extra=13, abends=0.8, gegenueber=True)
    sx, sy, sz = e["stufe"]
    lx, ln, lw = turm_von("lily"); top = ln * FH + 0.1
    figur("eli", (0.8, 6.0, e["top"]), "grin", yaw=-20, head_tilt=3 * math.sin(t * 2))
    figur("lily", (lx - 2.0, 5.2, top), "grin", yaw=20)
    sterne()
    komet(40 - 30 * t, 130 - 8 * t, y=-260, s=1.2, ang=-25)
    kamera(sc, (3.5, 16.0, 41.0), (0.0, -40.0, 33.0), lens=22, fokus=11, blende=11)

def s27(sc, t, nr):  # Granny winkt über den Wolken – mit Lunchbox
    LICHT[0] = True
    abend(sc, 0.85); sterne()
    gx, gn, gw = turm_von("granny"); top = gn * FH + 0.1
    turm(gx, 7.5, gn, "granny", w=gw, seed=int(gx))
    wolkenmeer()
    bett(gx - 0.8, 8.0, top, yaw=0)
    wv = 40 * math.sin(t * 8)
    figur("granny", (gx + 1.3, 6.6, top), "grin", yaw=-25, arm_r=(0, -150 + wv, 0), arm_l=(-60, 0, 0))
    lunchbox((gx + 0.6, 6.0, top + 1.25))
    komet(-95 - 15 * t, top + 75 - 6 * t, y=260, s=1.0, ang=-25)
    lampe((gx + 2, 3.0, top + 4), 400, color=(0.7, 0.8, 1.0), size=3)
    kamera(sc, (gx + 4.5, 0.5, top + 2.6), (gx + 0.5, 7.5, top + 2.2), lens=26, fokus=7.5, blende=4)

def s28(sc, t, nr):  # Tag: wie Szene 1, aber Elis Haus ist jetzt hoch
    e = hochstadt(sc, eli_extra=13)
    sx, sy, sz = e["stufe"]
    figur("eli", (sx, sy, sz), mund(nr, t, "grin"), yaw=0, arm_r=(0, -150 + 30 * math.sin(t * 8), 0))
    for i, (w, x, y) in enumerate((("granny", -15.5, 2.6), ("bo", -7.5, 2.4), ("lily", 8.2, 2.2), ("baker", 16.5, 2.6))):
        figur(w, (x, y, 0), "smile", yaw=(-1 if x > 0 else 1) * 15, head_tilt=4 * math.sin(t * 2 + i))
    k = ease(t / 3.4)
    kamera(sc, (0.6, -25 - 4 * k, 4.0 + 6 * k), (0, 6, 17 + 3 * k), lens=22, fokus=28, blende=8)

def s29(sc, t, nr):  # Postbote schießt den Brief hoch – Elis Gesicht. Huss.
    e = hochstadt(sc, eli_extra=13)
    sx, sy, sz = e["stufe"]
    d = dauer(nr); tl = 0.45; th = 0.95
    zug = ease(t / tl) if t < tl else 0.0
    figur("mailman", (2.6, 0.6, 0), "worried", yaw=190, arm_r=(-150, 0, 0), arm_l=(-110 + 40 * zug, 0, 0))
    schleuder((2.1, 0.2, 2.6), zug=zug)
    if t < tl:
        kamera(sc, (5.0, -4.5, 1.3), (2.0, 2.0, 3.5), lens=26, fokus=6, blende=4)
        figur("eli", (sx, sy, sz), "smile", yaw=0)
        return
    k = ease((t - tl) / (th - tl))
    if t < th:
        bz = 3.0 + (sz + 2.3 - 3.0) * k; bx = 2.1 + (sx - 2.1) * k; by = 0.2 + (sy - 0.3 - 0.2) * k
        brief((bx, by, bz), rot=(t * 9, t * 5, 0))
        figur("eli", (sx, sy, sz), "smile", yaw=0)
        kamera(sc, (bx + 4.0, by - 7.0, bz + 0.5), (bx, by + 2, bz + 1.0), lens=26, fokus=8, blende=4)
    else:
        brief((sx, sy - 0.37, sz + 2.35), rot=(math.radians(90) * 0, 0, 0.2))
        figur("eli", (sx, sy, sz), mund(nr, t, "schock") if t > th + 0.15 else "schock", yaw=0, arm_l=(0, 60, 0), arm_r=(0, -60, 0))
        dx, dz = wackel(t, 0.05 if t < th + 0.3 else 0.0)
        kamera(sc, (sx + 1.2 + dx, sy - 3.6, sz + 2.3 + dz), (sx, sy, sz + 2.1), lens=30, fokus=3.8, blende=2.4)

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
