"""Folge 16 – „Everybody's shoes walk home at eight… except mine“. 30-fps-Animation in Blender (Look A).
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
def walk(t, f=1.8, a=32): return a * math.sin(t * 2 * math.pi * f)
def wackel(t, s=0.03, f=7.0): return (s * math.sin(t * f * 6.283), s * 0.7 * math.cos(t * f * 5.1))
def lauf(t, f=1.8, a=35): return dict(arm_l=(walk(t, f, a), 0, 0), arm_r=(-walk(t, f, a), 0, 0), leg_l=(-walk(t, f, a), 0, 0), leg_r=(walk(t, f, a), 0, 0))
def lerp(a, b, k): return a + (b - a) * k

def welt(pos, yaw, lokal):
    """Lokaler Punkt einer Figur (vorne = -y) -> Weltkoordinaten."""
    a = math.radians(yaw); x, y, z = lokal
    return (pos[0] + x * math.cos(a) - y * math.sin(a), pos[1] + x * math.sin(a) + y * math.cos(a), pos[2] + z)

def mundpos(pos, yaw): return welt(pos, yaw, (0, -0.55, 2.2))

def _kugel(loc, r, col, sc=(1, 1, 1), rough=0.6, tex="fein", emit=0.0, seg=20):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=max(8, seg // 2))
    o = bpy.context.object; o.scale = sc
    if emit: o.data.materials.append(mat(col, 0.5, emit=emit))
    else: _fin(o, col, 0, rough=rough, tex=tex)
    for p in o.data.polygons: p.use_smooth = True
    return o
TX, TY, TH = 0.0, 14.0, 22.0      # Uhrturm

def uhr_zeiger(x, y, z, h, m, r=1.3):
    for wink, L, d in ((h * 30 + m * 0.5, r * 0.55, 0.16), (m * 6, r * 0.85, 0.1)):
        a = math.radians(wink)
        box((x + math.sin(a) * L / 2, y - 0.1, z + math.cos(a) * L / 2), (d, 0.06, L), "#2A2420", bevel=0.01, rot=(0, a, 0))
def baeckerei(x, y):
    box((x, y, 3.0), (7.0, 4, 6.0), "#FFE3B0", bevel=0.05, tex="ziegel")
    box((x, y - 2.1, 4.6), (5.0, 0.2, 0.9), "#C65A3A", bevel=0.04)
    text3d("BAKERY", (x, y - 2.22, 4.6), 0.6, "#FFF6DC", extrude=0.02)
    for i in range(7):
        box((x - 3.0 + i, y - 2.6, 3.6), (1.0, 1.1, 0.12), "#E8463C" if i % 2 else "#FFFFFF", bevel=0.02, rot=(math.radians(-25), 0, 0))
    box((x + 1.6, y - 2.03, 1.1), (1.3, 0.12, 2.2), "#6B4A36", bevel=0.04, tex="holz")
    box((x - 1.4, y - 2.03, 1.6), (2.6, 0.1, 1.6), "#FFFFFF", bevel=0.03)
    box((x - 1.4, y - 2.08, 1.6), (2.4, 0.06, 1.4), "#FFE7B0", bevel=0.02, rough=0.15)
def tisch(x, y, w=2.2, d=1.2, h=1.0):
    box((x, y, h - 0.05), (w, d, 0.1), "#9A6A44", bevel=0.03, tex="holz")
    for sx in (-1, 1):
        for sy in (-1, 1): box((x + sx * (w / 2 - 0.12), y + sy * (d / 2 - 0.12), (h - 0.1) / 2), (0.1, 0.1, h - 0.1), "#7A5034", bevel=0.02)

def schal(x, y, z, L=1.6, yaw=0, col="#E86AA0", rot=(0, 0, 0)):
    o = box((x, y, z), (L, 0.4, 0.06), col, bevel=0.02, rot=(math.radians(rot[0]), math.radians(rot[1]), math.radians(yaw)), rough=0.95, tex="streifen")
    for sx in (-1, 1):
        p = (x + sx * L / 2 * math.cos(math.radians(yaw)), y + sx * L / 2 * math.sin(math.radians(yaw)), z)
        for k in range(3): box((p[0], p[1] - 0.12 + k * 0.12, z - 0.12), (0.03, 0.03, 0.22), col, bevel=0)
    return o

def veranda(x, y):
    """Grannys Veranda: Haus, Holzboden, Geländer voller Schals."""
    haus2(x, y + 2.5, 8.0, 6.5, pal=4, garage=False)
    box((x, y - 0.4, 0.2), (8.0, 2.6, 0.4), "#B07A48", bevel=0.03, tex="holz")
    cols = ("#E86AA0", "#8A5AD0", "#3FB0A0", "#F2A23A", "#5A8AE0")
    for sx in (-1, 1):   # Geländer nur an den Seiten, vorne frei
        for dx in (2.4, 3.2, 4.0): cyl((x + sx * dx, y - 1.6, 0.9), 0.05, 1.0, "#F4EEE0", verts=8)
        box((x + sx * 3.2, y - 1.6, 1.4), (1.8, 0.12, 0.1), "#F4EEE0", bevel=0.02)
        for k in range(2): box((x + sx * (2.8 + k * 0.8), y - 1.62, 1.1), (0.4, 0.06, 0.8), cols[(k + (sx > 0) * 2) % 5], bevel=0.02, rough=0.95, tex="streifen")
    for k in range(6): schal(x - 3.0 + k * 1.2, y - 0.2 + 0.3 * math.sin(k), 0.45 + 0.05 * k, 1.3, yaw=30 * math.sin(k * 2), col=cols[(k + 2) % 5])
def podest(x, y, w=2.4, h=0.5):
    box((x, y, h / 2), (w, 1.6, h), "#C8323A", bevel=0.04)
    box((x, y - 0.81, h * 0.5), (w * 0.8, 0.02, h * 0.3), "#F2C040", bevel=0)
# ---------------- Licht / Orte
def abend(sc):
    """Abendhimmel um acht: warm-orange unten, violett-blau oben, tiefe Sonne."""
    w = bpy.data.worlds.new("wa"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = lin("#FFB070"); r.color_ramp.elements[1].position = 0.62; r.color_ramp.elements[1].color = lin("#5A5AB8")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], r.inputs[0])
    nt.links.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(70), math.radians(-10), math.radians(-60)))
    s = bpy.context.object.data; s.energy = 4.2; s.angle = math.radians(3); s.color = (1.0, 0.78, 0.55)

def himmel(sc, ab=False):
    (abend if ab else himmel2)(sc)

TX, TY, TH = 0.0, 16.0, 16.0      # Uhrturm am Platz

def turm(uhr=(8, 0)):
    x, y, h = TX, TY, TH
    box((x, y, h / 2), (4.0, 4.0, h), "#D8C29A", bevel=0.06, tex="ziegel")
    for zz in (4.0, 9.0, h - 0.2): box((x, y, zz), (4.4, 4.4, 0.35), "#BFA77E", bevel=0.05)
    box((x, y - 2.03, 1.3), (1.4, 0.12, 2.6), "#6B4A36", bevel=0.05, tex="holz")
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=3.1, depth=4.2, location=(x, y, h + 2.1), rotation=(0, 0, math.radians(45)))
    bpy.context.object.data.materials.append(mat("#C65A5A"))
    uz = h - 3.0
    cyl((x, y - 2.06, uz), 1.5, 0.12, "#5A4632", rot=(math.radians(90), 0, 0), verts=48)
    cyl((x, y - 2.12, uz), 1.35, 0.06, "#FCF8EB", rot=(math.radians(90), 0, 0), verts=48)
    for k in range(12):
        a = math.radians(k * 30); box((x + math.sin(a) * 1.15, y - 2.16, uz + math.cos(a) * 1.15), (0.08, 0.02, 0.22), "#2A2420", bevel=0, rot=(0, a, 0))
    uhr_zeiger(x, y - 2.08, uz, *uhr)

def markt(sc, uhr=(8, 0), ab=True, turm_an=True):
    himmel(sc, ab)
    box((0, 0, -0.1), (80, 80, 0.2), "#B8A48E", bevel=0, rough=0.8, tex="stein")
    haus(-8.5, 14, 5.5, 7.0, "#F4B6C2", "#C65A5A"); haus(8.5, 14, 5.5, 6.4, "#BFE3D0", "#4F74BE")
    haus(-14.5, 13, 5.0, 6.0, "#FFE3A3", "#C6855A"); haus(14.5, 13, 5.0, 7.4, "#C9B8E8", "#6A4FA0")
    for x in (-19, 19): baum(x, 8.0, 1.2)
    for (cx, cy, cz, s) in ((-18, 60, 30, 3.0), (10, 70, 38, 3.6), (26, 60, 26, 2.6)): wolke(cx, cy, cz, s)
    if turm_an: turm(uhr)

def wanduhr(x, y, z, h, m, r=0.45):
    cyl((x, y, z), r, 0.08, "#5A4632", rot=(math.radians(90), 0, 0), verts=32)
    cyl((x, y - 0.03, z), r * 0.86, 0.06, "#FCF8EB", rot=(math.radians(90), 0, 0), verts=32)
    for wink, L, d in ((h * 30 + m * 0.5, r * 0.45, 0.06), (m * 6, r * 0.7, 0.04)):
        a = math.radians(wink)
        box((x + math.sin(a) * L / 2, y - 0.08, z + math.cos(a) * L / 2), (d, 0.02, L), "#2A2420", bevel=0, rot=(0, a, 0))

def vorland():
    box((0, -40, -0.22), (240, 60, 0.2), "#B8A48E", bevel=0, rough=0.8, tex="stein")

def strasse(sc, ab=False, seed=3):
    stadt2(seed); himmel(sc, ab); vorland()

def kiesel(n=40, seed=4, x0=-5, x1=5, y0=-3, y1=3):
    r = random.Random(seed)
    for _ in range(n):
        _kugel((r.uniform(x0, x1), r.uniform(y0, y1), 0.03), r.uniform(0.05, 0.1), "#8A8690", sc=(1.2, 1, 0.6), rough=0.8, seg=8)

# ---------------- Schuhe
SCHUH = {"eli": ("#F3F1EC", "#E8752A"), "granny": ("#F59AC0", "#E8E0D8"), "mayor": ("#1E1E26", "#3A2A22"),
         "baker": ("#FFFFFF", "#C8A070"), "bo": ("#3BAE7A", "#F3F1EC"), "rot": ("#E2463C", "#F3F1EC"),
         "blau": ("#3A7BE0", "#F3F1EC"), "lila": ("#7A5AD0", "#F3F1EC"), "gelb": ("#F2C230", "#2A2420"),
         "wolle": ("#E86AA0", "#3FB0A0"), "gold": ("gold", "gold"), "braun": ("#7A4A2A", "#2A2420")}

def goldmat():
    M = blockwelt._M
    if "gold" not in M:
        m = bpy.data.materials.new("gold"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = lin("#F2C040"); b.inputs["Metallic"].default_value = 1.0
        b.inputs["Roughness"].default_value = 0.22; M["gold"] = m
    return M["gold"]

def _sbox(loc, size, col, rot=(0, 0, 0), bevel=0.05, parent=None, tex="fein"):
    if col == "gold":
        o = box(loc, size, None, bevel=bevel, rot=rot, parent=parent); o.data.materials.append(goldmat()); return o
    return box(loc, size, col, bevel=bevel, rot=rot, parent=parent, tex=tex)

def schuh(loc, yaw, stil, s=1.0, pitch=0.0):
    """Ein Schuh, Spitze zeigt nach -y (yaw dreht). loc = Sohlenmitte am Boden."""
    oben, sohle = SCHUH[stil]
    bpy.ops.object.empty_add(location=loc); r = bpy.context.object
    r.rotation_euler = (math.radians(pitch), 0, math.radians(yaw)); r.scale = (s, s, s)
    tex = "streifen" if stil == "wolle" else "fein"
    _sbox((0, 0, 0.05), (0.46, 0.72, 0.1), sohle, bevel=0.04, parent=r)
    _sbox((0, 0.06, 0.2), (0.42, 0.56, 0.22), oben, bevel=0.08, parent=r, tex=tex)
    _sbox((0, 0.2, 0.36), (0.38, 0.26, 0.16), oben, bevel=0.06, parent=r, tex=tex)
    if stil in ("eli", "bo", "rot", "blau", "lila", "gelb"):
        for k in range(3): box((0, -0.06 + k * 0.1, 0.32), (0.26, 0.035, 0.03), "#FFFFFF", bevel=0.01, parent=r)
        box((0.215, 0.05, 0.2), (0.02, 0.36, 0.06), sohle if stil != "eli" else "#E8752A", bevel=0.01, parent=r)
    if stil == "granny":
        for k in range(5): _kugel((0, 0, 0), 0.09, "#FFFFFF", rough=0.95, seg=10).parent = r
        for k, o in enumerate([o for o in r.children if o.name.startswith("Sphere")]):
            o.location = (-0.14 + 0.07 * k, -0.18, 0.3)
    return r

def paar(mitte, yaw, stil, t=0.0, f=2.4, geht=True, s=1.0, hub=0.22):
    """Schuhpaar, das von selbst läuft (abwechselnd hüpfen)."""
    ph = t * f * 2 * math.pi
    for sx, k in ((-0.27, 0.0), (0.27, math.pi)):
        lift = hub * max(0.0, math.sin(ph + k)) if geht else 0.0
        vor = 0.14 * math.cos(ph + k) if geht else 0.0
        p = welt(mitte, yaw, (sx * s, -vor * s, lift * s))
        schuh(p, yaw, stil, s, pitch=-18 * max(0.0, math.sin(ph + k)) if geht else 0)

def weg_paar(start, yaw0, richt_yaw, t, t0, stil, v=1.6, f=2.4, s=1.0):
    """Schuhe springen bei t0 von den Füßen (vor der Figur) und laufen in Richtung richt_yaw davon."""
    u = t - t0
    if u < 0: return
    if u < 0.4:
        k = u / 0.4; p = welt(start, yaw0, (0, -0.7 * k, 0)); p = (p[0], p[1], 1.0 * math.sin(math.pi * k))
        for sx in (-0.27, 0.27):
            q = welt(p, yaw0, (sx * s, 0, 0)); schuh(q, lerp(yaw0, richt_yaw, k) + 360 * k, stil, s, pitch=-30 * math.sin(math.pi * k))
        return
    a = welt(start, yaw0, (0, -0.7, 0))
    p = welt(a, richt_yaw, (0, -v * (u - 0.4), 0))
    paar(p, richt_yaw, stil, u, f, s=s)

def stink(x, y, z, t, n=3, s=1.0):
    for j in range(n):
        for k in range(6):
            h = ((t * 0.8 + k / 6.0 + j * 0.33) % 1.0)
            _kugel((x + (j - 1) * 0.25 * s + 0.12 * s * math.sin(h * 9 + j), y, z + h * 1.4 * s), 0.07 * s * (1 - 0.5 * h),
                   "#7FCB3A", emit=0.6, seg=8)

def fussabdruck(x, y, yaw=0, s=1.0):
    box((x, y, 0.012), (0.34 * s, 0.6 * s, 0.01), "#FFFFFF", bevel=0, rot=(0, 0, math.radians(yaw)), rough=0.9)

# ---------------- Figuren mit/ohne Schuhe, gezogen
def fig(who, pos, face="smile", fuss="schuh", tilt=0.0, **kw):
    """fuss: schuh | socke (Schuhe weg, Socken sichtbar). tilt = nach hinten lehnen (Grad, von den Füßen aus)."""
    sp = FIG[{"tavi": "eli"}.get(who, who)]; alt = (sp["shoes"], sp["sock_l"], sp["sock_r"])
    if fuss == "socke":
        sk = {"mayor": "#E2463C", "granny": "#F4EEE6", "baker": "#F4EEE6"}.get(who, sp["sock_l"])
        sp["shoes"] = sk
        if who in ("mayor", "granny", "baker"): sp["sock_l"] = sp["sock_r"] = sk
    try:
        r = figur(who, pos, face, **kw)
    finally:
        sp["shoes"], sp["sock_l"], sp["sock_r"] = alt
    if tilt:
        r.rotation_euler = (math.radians(-tilt), 0, r.rotation_euler[2])
    return r

def gezogen(pos, yaw, t, face="schock", tilt=35, **kw):
    """Eli wird von seinen Schuhen gezogen: lehnt nach hinten, Arme rudern, Füße zappeln."""
    a = 40 * math.sin(t * 14)
    return fig("eli", pos, face, tilt=tilt, yaw=yaw, arm_l=(-140 + a, 25, 0), arm_r=(-140 - a, -25, 0),
               leg_l=(-20 + 25 * math.sin(t * 16), 0, 0), leg_r=(-20 - 25 * math.sin(t * 16), 0, 0), **kw)

def huepf(who, pos, t, i=0, yaw=0.0):
    """Barfuß (in Socken) auf Kieseln hüpfen: autsch."""
    p = (t * 3.2 + i * 0.37) % 1.0; links = p < 0.5
    z = 0.25 * abs(math.sin(p * 2 * math.pi))
    fig(who, (pos[0], pos[1], z), "schock" if (t + i * 0.2) % 0.8 < 0.5 else "o", fuss="socke", yaw=yaw,
        leg_l=(-70, 0, 0) if links else (0, 0, 0), leg_r=(0, 0, 0) if links else (-70, 0, 0),
        arm_l=(-30, 40, 0), arm_r=(-30, -40, 0), head_tilt=10 * math.sin(t * 9 + i))

# ---------------- Requisiten
def plakat(x, y, z=2.2, s=1.0, yaw=0):
    for dx in (-1.1, 1.1): box((x + dx * s, y + 0.05, z * 0.5), (0.14, 0.14, z + 1.2 * s), "#7E5634", bevel=0.03, tex="holz")
    box((x, y, z + 0.3 * s), (2.6 * s, 0.12, 2.0 * s), "#966440", bevel=0.05, tex="holz")
    box((x, y - 0.07, z + 0.3 * s), (2.35 * s, 0.02, 1.8 * s), "#FAF4E2", bevel=0.01, rough=0.8)
    for txt, dz, sz, col in (("BIG TOWN RACE", 0.85, 0.24, "#C83832"), ("SATURDAY 7:30", 0.5, 0.17, "#342830"),
                             ("FINISH: HILL STREET", 0.2, 0.15, "#342830"), ("PRIZE:", -0.1, 0.14, "#342830"),
                             ("THE GOLDEN SHOE", -0.4, 0.2, "#C8961E")):
        text3d(txt, (x, y - 0.09, z + dz * s - 0.05 * s), sz * s, col)

def pokal(x, y, z=0.0, s=1.0, yaw=0):
    cyl((x, y, z + 0.4 * s), 0.35 * s, 0.8 * s, "#5A3A2A", verts=24, tex="holz")
    schuh((x, y, z + 0.8 * s), yaw, "gold", 1.1 * s)

def ziel(x, ywest=-9.6, yost=-2.4, riss=-1.0, t=0.0):
    """Ziellinie quer über die Straße bei x (Banner FINISH). riss>=0: Band reißt (0..1)."""
    for yy in (ywest, yost):
        cyl((x, yy, 2.0), 0.1, 4.0, "#F4F0E4", verts=12)
    ym = (ywest + yost) / 2; L = yost - ywest
    box((x, ym, 3.9), (0.08, L, 0.8), "#2E6EC8", bevel=0.03)
    text3d("FINISH", (x - 0.06, ym, 3.9), 0.6, "#FFFFFF", rot=(90, 0, -90), extrude=0.02)
    if riss < 0:
        box((x, ym, 1.1), (0.04, L, 0.08), "#E2463C", bevel=0)
    else:
        for sgn, yy in ((-1, ywest), (1, yost)):
            l = L / 2 * (1 - 0.3 * riss)
            m = (x + 0.8 * riss, yy - sgn * l / 2, 1.1 - 0.5 * riss)
            box(m, (0.04, l, 0.08), "#E2463C", bevel=0, rot=(math.radians(-sgn * 40 * riss), 0, math.radians(sgn * 50 * riss)))

def briefkasten(x, y, name="ELI", yaw=0):
    cyl((x, y, 0.6), 0.06, 1.2, "#3E3A48", verts=8)
    box((x, y, 1.3), (0.45, 0.8, 0.45), "#2E6EC8", bevel=0.1)
    box((x + 0.24, y + 0.2, 1.45), (0.03, 0.08, 0.35), "#E2463C", bevel=0.01)
    text3d(name, (x, y - 0.42, 1.3), 0.16, "#FFFFFF", rot=(90, 0, yaw))

def huegel_strasse(sc, ab=True, ziel_an=True, riss=-1.0):
    """Hill Street: Elis Haus (orange) direkt hinter der Ziellinie bei x=0."""
    himmel(sc, ab)
    strasse2(90); vorland()
    haus2(-11.0, 7.5, 6.0, 6.5, pal=2, garage=False); haus2(4.0, 7.5, 6.5, 6.5, pal=1, garage=False)
    haus2(17.0, 7.5, 6.0, 7.5, pal=3, garage=False)
    text3d("ELI", (4.3, 4.85, 3.4), 0.5, "#E8752A", extrude=0.03)
    briefkasten(1.6, 2.6)
    for x in (-5.0, 10.5): baum(x, 4.6, 1.1)
    for x in (-14, 0, 14): busch(x + 1.2, 4.3)
    box((0, 90, 6), (220, 6, 12), "#8FCF7E", bevel=2.0, rough=0.9)
    for (cx, cy, cz, s) in ((-18, 60, 26, 3.0), (6, 70, 32, 3.6), (26, 60, 24, 2.6)): wolke(cx, cy, cz, s)
    if ziel_an: ziel(4.0, riss=riss)

def zaun(x, y, L=6.0, yaw=0):
    a = math.radians(yaw)
    for k in range(int(L / 0.5) + 1):
        d = -L / 2 + k * 0.5
        box((x + d * math.cos(a), y + d * math.sin(a), 0.7), (0.16, 0.08, 1.4), "#F4EEE0", bevel=0.03, rot=(0, 0, a))
    for z in (0.45, 1.1): box((x, y + 0.06, z), (L, 0.06, 0.14), "#F4EEE0", bevel=0.02, rot=(0, 0, a))

def zimmer(sc):
    himmel2(sc)
    box((0, 2.0, -0.1), (14, 12, 0.2), "#B88A5A", bevel=0, tex="holz")
    box((-4.6, 0, 3.0), (0.3, 12, 6.2), "#D9F2D0", bevel=0.02)
    wy = 5.3
    box((-3.6, wy, 3.0), (6.0, 0.3, 6.2), "#D9F2D0", bevel=0.02); box((5.0, wy, 3.0), (4.0, 0.3, 6.2), "#D9F2D0", bevel=0.02)
    box((1.6, wy, 0.9), (2.8, 0.3, 1.8), "#D9F2D0", bevel=0.02); box((1.6, wy, 5.15), (2.8, 0.3, 1.9), "#D9F2D0", bevel=0.02)
    for dx in (-1.4, 1.4): box((1.6 + dx, wy - 0.1, 3.0), (0.12, 0.4, 2.4), "#FFFFFF", bevel=0.02)
    box((1.6, wy - 0.25, 1.85), (3.0, 0.5, 0.12), "#FFFFFF", bevel=0.02)
    box((1.6, 12, 3), (30, 0.5, 14), "#2E2A58", bevel=0)   # draußen: Abend
    box((-2.4, wy - 0.18, 3.4), (1.8, 0.06, 1.2), "#F2C230", bevel=0.02)
    text3d("BO", (-2.4, wy - 0.22, 3.4), 0.5, "#2E8F63")
    wanduhr(-2.4, wy - 0.2, 4.7, 8, 0, 0.4)
    lampe((0, 0.5, 4.5), 260, color=(1.0, 0.85, 0.65), size=1.0)

def schlafsack(x, y, col="#3A7BE0"):
    box((x, y, 0.25), (1.2, 2.6, 0.5), col, bevel=0.2, rough=0.8, tex="streifen")
    box((x, y + 1.1, 0.35), (1.0, 0.6, 0.35), "#FFFFFF", bevel=0.15, rough=0.9)

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Straße um acht: Schuhe springen ab und laufen heim – Elis Schuhe ziehen Eli mit
    strasse(sc, ab=True)
    leute = [("granny", -4.2, 2.2, 15, "granny"), ("mayor", -2.2, 3.2, 8, "mayor"), ("baker", 2.2, 3.2, -8, "baker"), ("bo", 4.2, 2.0, -15, "bo")]
    for i, (w, x, y, yaw, st) in enumerate(leute):
        t0 = 0.5 + i * 0.25
        fig(w, (x, y, 0), "o" if t > t0 else "smile", fuss="socke" if t > t0 else "schuh", yaw=yaw, head_tilt=-10 if t > t0 + 0.4 else 0)
        weg_paar((x, y, 0), yaw, -90 if x < 0 else 90, t, t0, st, v=1.8)
    d = dauer(nr); tz = d * 0.72
    if t < tz:
        fig("eli", (0, 0.6, 0), mund(nr, t, "worried"), yaw=0)
    else:
        u = t - tz; gezogen((1.8 * u * u + 0.6 * u, 0.6, 0), 90, t, tilt=min(35, u * 120))
    k = ease(t / 3.0)
    kamera(sc, (0.2, -8.0 + 2.5 * k, 2.2 - 0.2 * k), (0, 1.8, 1.5), lens=24, fokus=8.5 - 2.5 * k, blende=5)

def s2(sc, t, nr):   # Huss – Eli dribbelt
    platz(5); himmel2(sc)
    p = (t * 3.3) % 1.0; bz = 0.25 + 0.95 * abs(math.cos(p * math.pi)); ar = -40 - 30 * abs(math.cos(p * math.pi))
    figur("eli", (0, 0.4, 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(0.55, -0.35, bz)
    dx, dz = wackel(t, 0.04)
    kamera(sc, (0.4 + dx, -3.8, 2.1 + dz), (0.2, 0.3, 2.0), lens=32, fokus=4.0, blende=2.0)

def s3(sc, t, nr):   # Nah an den Füßen: Schuhe springen ab und laufen allein davon
    strasse(sc, ab=True, seed=7)
    t0 = 0.6
    fig("kid1", (0, 1.0, 0), "smile" if t < t0 else ("o" if t < 1.6 else "worried"), fuss="schuh" if t < t0 else "socke", yaw=0,
        head_tilt=-12 if t > t0 else 0)
    weg_paar((0, 1.0, 0), 0, 60, t, t0, "rot", v=1.2)
    kamera(sc, (0.9, -2.6, 0.7), (0.2, 0.6, 0.6), lens=24, fokus=2.9, blende=2.6)

def s4(sc, t, nr):   # Granny auf der Veranda: ihre Pantoffeln brechen um sechs auf, gaaanz langsam
    strasse2(80); himmel2(sc)
    veranda(0, 3.0)
    wanduhr(-2.6, 3.5, 3.2, 6, 0, 0.5)
    fig("granny", (-0.6, 2.8, 0.4), mund(nr, t, "smile"), fuss="socke", yaw=10, head_tilt=4 * math.sin(t * 3))
    paar((0.4 + 0.25 * t, 1.6 - 0.12 * t, 0.4), 60, "granny", t, f=0.8, hub=0.1)
    d = dauer(nr); k = ease(t / d)
    kamera(sc, (lerp(1.4, 0.8, k), lerp(-3.8, -2.8, k), 1.6), (0.2, 2.2, 1.0), lens=28, fokus=lerp(5.6, 4.6, k), blende=3)

def s5(sc, t, nr):   # Bürgermeister-Rede: Schuhe laufen weg, er redet in roten Socken weiter
    strasse(sc, seed=4)
    podest(0, 2.0)
    d = dauer(nr); t0 = d * 0.25
    fig("mayor", (0, 2.0, 0.5), mund(nr, t, "smile") if t < d * 0.6 else mund(nr, t, "worried"), fuss="schuh" if t < t0 else "socke",
        yaw=0, arm_r=(-60 - 20 * math.sin(t * 4), 0, 0))
    if t >= t0:
        u = t - t0
        if u < 0.5:
            weg_paar((0, 2.0, 0.5), 0, -90, t, t0, "mayor", v=1.6)
        else:
            paar((-0.8 - 1.5 * (u - 0.5), 1.3, 0.0), -90, "mayor", u, 2.4)
    text3d("SPEECH", (0, 1.19, 0.28), 0.14, "#F2C040")
    kamera(sc, (0.6, -3.8, 1.4), (-0.3, 1.2, 1.3), lens=24, fokus=4.6, blende=3)

def s6(sc, t, nr):   # Bäcker-Schuhe: Mehlspuren bis nach Hause
    strasse2(80); himmel(sc, True); vorland()
    baeckerei(0, 7.5)
    fig("baker", (1.6, 4.6, 0), mund(nr, t, "grin"), fuss="socke", yaw=-20)
    x = -0.6 - 1.3 * t
    for k in range(int((0.0 - x) / 0.45) + 1):
        fussabdruck(-0.4 - k * 0.45, 3.4 + (0.12 if k % 2 else -0.12), yaw=90)
    paar((x, 3.4, 0), 90 - 180, "baker", t, 2.6)
    for j in range(5): _kugel((x + 0.5 + 0.2 * j, 3.4, 0.2 + 0.15 * j * ((t * 3 + j) % 1)), 0.06 + 0.03 * j, "#FFFFFF", rough=0.95, seg=8)
    kamera(sc, (-0.4 - 0.6 * t, -1.6, 1.4), (-0.6 - 0.9 * t, 3.8, 0.9), lens=22, fokus=5.0, blende=3)

def s7(sc, t, nr):   # Bos Turnschuhe stinken – alle anderen Schuhe wechseln die Straßenseite
    strasse(sc, seed=6)
    xb = -2.0 + 1.2 * t
    paar((xb, 0.3, 0), -90, "bo", t, 2.4)
    stink(xb, 0.3, 0.4, t, s=1.2)
    for i, (st, x0) in enumerate((("rot", 4.0), ("blau", 5.6), ("lila", 7.2), ("gelb", 8.8))):
        k = ease((t - 0.4 - i * 0.15) / 0.8)
        paar((x0 - 1.0 * t, lerp(0.3, -5.5, k), 0), lerp(90, 160, math.sin(math.pi * k)), st, t + i * 0.2, 2.6)
    kamera(sc, (2.0, -9.0, 3.6), (2.6, -1.6, 0.4), lens=26, fokus=9.0, blende=4)

def s8(sc, t, nr):   # Abkürzung: Schuhe hüpfen geradeaus über das Auto und durch den Busch
    strasse(sc, seed=2)
    d = dauer(nr); u = t / d
    x = lerp(-9.0, 9.0, u)
    z = 0.0
    if -7.4 < x < -4.4: z = 1.75 * math.sin(math.pi * (x + 7.4) / 3.0) + 0.0
    paar((x, -7.5, z), -90, "blau", t, 3.0)
    for j in range(6):
        if x > 4.2:
            _kugel((4.2 + 0.4 * j, -7.4 + 0.3 * math.sin(j * 2), 0.6 + 0.6 * ((t * 2 + j * 0.3) % 1)), 0.12, "#3FA34D", rough=0.7, seg=8)
    busch(4.2, -7.5, 0.9)
    kamera(sc, (0.6 * x, -13.0, 2.4), (0.8 * x, -7.0, 0.8), lens=26, fokus=6.2, blende=4)

def s9(sc, t, nr):   # Eli: um acht gehen seine Schuhe auch – mit ihm drin
    strasse(sc, ab=True)
    d = dauer(nr); tz = d * 0.55
    if t < tz:
        fig("eli", (0, 1.0, 0), mund(nr, t, "smile"), yaw=0)
        kx = 0.0
    else:
        u = t - tz; kx = 1.4 * u * u + 0.8 * u
        gezogen((kx, 1.0, 0), 90, t, face=mund(nr, t, "schock"), tilt=min(35, u * 110))
    kamera(sc, (0.3 + 0.6 * kx, -3.4, 1.6), (0.6 * kx, 1.0, 1.4), lens=24, fokus=4.4, blende=3)

def s10(sc, t, nr):  # Übernachtung bei Bo: um acht wird Eli füßevoran aus dem Fenster gezogen
    zimmer(sc)
    schlafsack(-1.6, 1.6, "#3BAE7A"); schlafsack(1.4, 1.2, "#F07A1A")
    fig("bo", (-1.6, 0.7, 0), "o" if t > 0.5 else "grin", yaw=40, head_tilt=-6)
    d = dauer(nr); k = ease(t / (d * 0.85))
    pos = (lerp(1.4, 1.6, k), lerp(1.4, 6.8, k), lerp(0.3, 2.3, k))
    gezogen(pos, 180, t, face="schock", tilt=lerp(45, 80, k))
    kamera(sc, (-1.6, -3.6, 2.4), (0.6, 3.2, 1.8), lens=22, fokus=6.0, blende=4)

def s11(sc, t, nr):  # Postbote hängt das Plakat auf
    markt(sc, ab=False)
    plakat(0, 3.0)
    d = dauer(nr)
    fig("mailman", (-1.8, 2.4, 0), mund(nr, t, "grin"), yaw=-30, arm_r=(-110 if t < d * 0.4 else -40, 0, 0))
    for i, (w, x, yaw) in enumerate((("kid1", 2.2, -20), ("kid2", 3.6, -35))):
        fig(w, (x, 1.2, 0), "o" if t > d * 0.5 else "smile", yaw=180 + 10 * i)
    k = ease(t / d)
    kamera(sc, (lerp(-0.6, 0.0, k), lerp(-6.0, -4.4, k), 2.2), (0, 3.0, lerp(2.0, 2.4, k)), lens=26, fokus=lerp(9.0, 7.4, k), blende=4)

def s12(sc, t, nr):  # Goldener Schuh auf dem Sockel, Postbote zeigt drauf
    markt(sc, ab=False)
    plakat(-1.8, 4.6)
    pokal(0.8, 1.6, 0.0, 1.0, yaw=-20 + 20 * t)
    for k in range(6):
        a = t * 2 + k; _kugel((0.8 + 0.8 * math.cos(a), 1.6 + 0.3 * math.sin(a), 1.4 + 0.4 * math.sin(a * 1.7)), 0.05, "#FFF2A0", emit=6, seg=8)
    fig("mailman", (-0.9, 1.3, 0), mund(nr, t, "grin"), yaw=-50, arm_r=(-80, 20, 0))
    kamera(sc, (0.6, -2.6, 1.5), (0.4, 1.6, 1.1), lens=26, fokus=4.2, blende=2.4)

def s13(sc, t, nr):  # Hill Street: Ziellinie direkt vor Elis Haus
    huegel_strasse(sc, ab=False)
    d = dauer(nr); k = ease(t / d)
    fig("eli", (1.0, -1.0, 0), "o" if t > d * 0.5 else mund(nr, t, "smile"), yaw=-150 if t > d * 0.5 else 20, head_tilt=-6)
    kamera(sc, (lerp(-4.0, -2.0, k), lerp(-6.5, -5.5, k), 2.0), (lerp(1.6, 2.6, k), lerp(-0.4, 1.0, k), 2.2), lens=24,
           fokus=lerp(7.5, 6.0, k), blende=4)

def s14(sc, t, nr):  # Granny überholt Eli auf dem Weg zum Briefkasten
    huegel_strasse(sc, ab=False, ziel_an=False)
    d = dauer(nr)
    xg = lerp(-4.0, 1.0, ease(t / d)); xe = lerp(-5.0, -2.0, ease(t / d))
    fig("granny", (xg, 2.0, 0), "grin", yaw=90, **lauf(t, 1.2, 15))
    fig("eli", (xe, 0.6, 0), "worried" if t > 1.0 else mund(nr, t, "worried"), yaw=90, **lauf(t, 3.0, 40))
    kamera(sc, (lerp(-1.6, 0.4, t / d), -6.0, 1.8), (lerp(-2.0, 0.0, t / d), 1.6, 1.3), lens=24, fokus=7.0, blende=4)

def s15(sc, t, nr):  # Bo läuft mit Stinkeschuhen hinter Eli her – Eli rennt vor dem Geruch weg
    strasse(sc, seed=5)
    x = -4.0 + 2.4 * t
    fig("eli", (x, -5.0, 0), "schock", yaw=90, **lauf(t, 3.2, 45))
    fig("bo", (x - 2.4, -5.6, 0), "grin", yaw=90, **lauf(t, 2.4, 35))
    stink(x - 2.0, -5.6, 0.3, t, n=3, s=1.4)
    stink(x - 1.0, -5.3, 0.8, t + 0.5, n=2, s=1.6)
    kamera(sc, (x + 2.4, -11.5, 2.0), (x - 0.6, -5.2, 1.2), lens=26, fokus=7.2, blende=3)

def s16(sc, t, nr):  # Gestrickte Rennpantoffeln laufen um sechs ohne Eli los
    strasse2(80); himmel2(sc)
    veranda(0, 3.0)
    wanduhr(-2.6, 3.5, 3.2, 6, 0, 0.5)
    d = dauer(nr); t0 = d * 0.4
    fig("granny", (-1.6, 2.6, 0.4), "grin", fuss="socke", yaw=20)
    fig("eli", (0.6, 1.8, 0.4), "grin" if t < t0 else "worried", fuss="schuh" if t < t0 else "socke", yaw=-10, head_tilt=-8 if t > t0 else 0)
    if t < t0:
        # Pantoffeln über den Schuhen (sichtbar als Strick)
        for sx in (-0.25, 0.25): schuh(welt((0.6, 1.8, 0.4), -10, (sx, -0.05, 0)), -10, "wolle", 1.08)
    else:
        weg_paar((0.6, 1.8, 0.4), -10, 70, t, t0, "wolle", v=0.9, f=1.2)
    kamera(sc, (0.8, -3.0, 1.6), (0.2, 1.8, 1.0), lens=26, fokus=4.8, blende=3)

LAEUFER = [("granny", -3.0, "granny"), ("mayor", -1.6, "mayor"), ("baker", -0.2, "baker"), ("kid1", 1.2, "rot"),
           ("kid2", 2.6, "lila"), ("mailman", 4.0, "braun"), ("bo", 5.4, "bo"), ("lily", -4.4, "blau")]

def s17(sc, t, nr):  # Start am Platz: Pfiff – alle rennen los (auf die Kamera zu)
    markt(sc, uhr=(7, 30), ab=True)
    d = dauer(nr); t0 = d * 0.45
    box((0, 1.0, 0.012), (12, 0.25, 0.01), "#FFFFFF", bevel=0)
    for i, (w, x, st) in enumerate(LAEUFER):
        if w == "mailman": continue
        u = max(0.0, t - t0 - 0.05 * i); y = 1.6 - 3.2 * u - 1.0 * u * u
        fig(w, (x, y, 0), "grin" if t > t0 else "smile", yaw=0, **(lauf(t + i * 0.1, 2.6, 40) if t > t0 else {}))
    fig("eli", (0.5, 2.8 - (2.0 * max(0, t - t0 - 0.3)), 0), "worried", yaw=0, **(lauf(t, 2.6, 40) if t > t0 + 0.3 else {}))
    fig("mailman", (6.6, 0.4, 0), "o" if t > t0 - 0.2 and t < t0 + 0.4 else "smile", yaw=-40, arm_r=(-120, 0, 0))
    kamera(sc, (1.0, -9.0, 2.0), (0.6, 1.4, 1.4), lens=26, fokus=9.0, blende=4)

def s18(sc, t, nr):  # 19:59 – alle weit vorne, Eli ganz hinten, sogar Granny (in Socken) vor ihm
    strasse(sc, ab=True, seed=9)
    for i, (w, x, st) in enumerate(LAEUFER):
        if w == "granny": continue
        fig(w, (-12.0 + 1.4 * i + 2.0 * t, -6.8 + 1.2 * math.sin(i * 2.3), 0), "grin", yaw=90, **lauf(t + i * 0.13, 2.4, 40))
    fig("granny", (-1.0 + 1.0 * t, -4.8, 0), "grin", fuss="socke", yaw=90, **lauf(t, 1.4, 20))
    fig("eli", (5.2 + 0.6 * t, -6.0, 0), mund(nr, t, "worried"), yaw=90, **lauf(t, 2.0, 30))
    kamera(sc, (9.5 + 0.6 * t, -9.0, 1.9), (2.0 + 0.6 * t, -5.8, 1.6), lens=26, fokus=8.6, blende=5)

def s19(sc, t, nr):  # Bong – acht Uhr: alle Schuhe springen von den Läufern ab
    d = dauer(nr)
    if t < 0.9:
        markt(sc, uhr=(8, 0), ab=True)
        dx, dz = wackel(t, 0.05)
        kamera(sc, (TX + dx, TY - 10.0, TH - 3.0 + dz), (TX, TY - 2.1, TH - 3.0), lens=30, fokus=7.9, blende=4)
        return
    strasse(sc, ab=True, seed=9)
    for i, (w, x, st) in enumerate(LAEUFER):
        p = (-6.0 + 1.6 * i, -6.8 + 1.2 * math.sin(i * 2.3), 0); t0 = 1.0 + 0.06 * i
        fig(w, p, "o" if t > t0 else "grin", fuss="socke" if t > t0 else "schuh", yaw=90, **({} if t > t0 else lauf(t + i * 0.13, 2.4, 40)))
        weg_paar(p, 90, 180 if i % 2 else -10, t, t0, st, v=2.0)
    kamera(sc, (1.0, -15.0, 3.0), (0.0, -6.0, 1.0), lens=24, fokus=9.0, blende=6)

def s20(sc, t, nr):  # Barfuß auf Kieseln: autsch, autsch
    strasse(sc, ab=True, seed=9)
    kiesel(70, 4, -6, 6, -9, -3)
    for i, (w, x, st) in enumerate(LAEUFER):
        huepf(w, (-5.0 + 1.5 * i, -6.4 + 1.0 * math.sin(i * 2.3), 0), t, i, yaw=10 * math.sin(i))
    kamera(sc, (0.4, -13.0, 1.6), (0.0, -6.2, 1.2), lens=26, fokus=6.6, blende=4)

def s21(sc, t, nr):  # Elis Schuhe drehen um – und rennen los
    strasse(sc, ab=True, seed=9)
    d = dauer(nr); t1 = d * 0.35
    if t < t1:
        k = ease(t / t1); fig("eli", (0, -6.0, 0), "o", yaw=lerp(90, 270, k))
    else:
        u = t - t1; gezogen((-(2.0 * u * u + 1.2 * u), -6.0, 0), 270, t, tilt=min(40, u * 140))
    huepf("granny", (2.4, -4.6, 0), t, 1, yaw=-20); huepf("bo", (-3.0, -4.4, 0), t, 3, yaw=20)
    kx = 0.0 if t < t1 else -(2.0 * (t - t1) ** 2 + 1.2 * (t - t1)) * 0.6
    kamera(sc, (0.6 + kx, -11.5, 1.5), (-0.4 + kx, -6.0, 1.4), lens=24, fokus=5.6, blende=3)

def s22(sc, t, nr):  # Kürzester Weg: durch die Bäckerei – über den Zaun – unter dem Bürgermeister durch
    d = dauer(nr); a, b = d * 0.36, d * 0.68
    if t < a:
        strasse2(80); himmel(sc, True); baeckerei(0, 7.5)
        u = t / a
        gezogen((lerp(4.0, -4.0, u), 4.0, 0), 270, t, tilt=40)
        for j in range(5):
            _kugel((lerp(4.0, -4.0, u) + 0.6 + 0.5 * j, 4.0 + 0.4 * math.sin(j), 1.4 + 0.8 * math.sin(j + t * 6)), 0.2, "#D99A4E", sc=(1.6, 1, 0.8), rough=0.8, seg=10)
        kamera(sc, (0.4, -3.2, 1.8), (0.0, 4.0, 1.4), lens=22, fokus=7.2, blende=4)
    elif t < b:
        strasse(sc, ab=True, seed=2); zaun(0.0, -2.0, 7.0)
        u = (t - a) / (b - a); x = lerp(3.2, -3.2, u)
        gezogen((x, -2.0, 2.2 * math.sin(math.pi * u)), 270, t, tilt=lerp(30, 70, math.sin(math.pi * u)))
        kamera(sc, (0.0, -8.0, 1.8), (0.0, -2.0, 1.8), lens=24, fokus=6.0, blende=4)
    else:
        strasse(sc, ab=True, seed=4)
        u = (t - b) / (d - b)
        fig("mayor", (0, -5.0, 0), "schock", fuss="socke", yaw=0, leg_l=(0, -25, 0), leg_r=(0, 25, 0), arm_l=(-30, 40, 0), arm_r=(-30, -40, 0))
        gezogen((lerp(3.0, -3.0, u), -5.0, 0.05), 270, t, tilt=80)
        kamera(sc, (0.4, -9.0, 1.2), (0.0, -5.0, 1.2), lens=26, fokus=4.0, blende=3)

def s23(sc, t, nr):  # Alle hüpfen – Eli fliegt vorbei
    strasse(sc, ab=True, seed=9)
    kiesel(60, 5, -8, 8, -9, -3)
    for i, (w, x, st) in enumerate(LAEUFER):
        huepf(w, (-7.0 + 2.0 * i, -4.4 + 0.6 * math.sin(i * 2.3), 0), t, i, yaw=-90 + 30 * math.sin(i))
    x = lerp(-10.0, 10.0, t / dauer(nr))
    gezogen((x, -7.5, 0.5), 90, t, face="grin", tilt=70)
    for j in range(5): box((x - 2.0 - 0.6 * j, -7.5, 1.0 + 0.3 * j), (1.0 + 0.3 * j, 0.03, 0.04), "#FFFFFF", bevel=0)
    kamera(sc, (0.4, -16.0, 2.6), (0.0, -6.0, 1.2), lens=24, fokus=8.5, blende=5)

def s24(sc, t, nr):  # Ratsch – Eli reißt die Ziellinie vor seinem Haus
    d = dauer(nr); tr = d * 0.35
    riss = -1.0 if t < tr else min(1.0, (t - tr) / 0.5)
    huegel_strasse(sc, ab=True, riss=riss)
    x = lerp(-6.0, 4.0, min(1.0, t / tr)) if t < tr else 4.0 + 2.0 * min(1.0, (t - tr) / 0.6)
    gezogen((x, -6.0, 0), 90, t, face="schock" if t < tr else "grin", tilt=40)
    fig("mailman", (6.0, -1.6, 0), "o" if t > tr else "smile", yaw=-120, arm_r=(-150, 0, 0))
    dx, dz = wackel(t, 0.05 * max(0, 1 - abs(t - tr) * 2))
    kamera(sc, (lerp(-2.0, 0.0, t / d) + dx, -14.5, 2.0 + dz), (3.2, -5.4, 1.8), lens=26, fokus=9.4, blende=5)

def s25(sc, t, nr):  # Gewonnen – ohne einen Schritt. Eli sitzt vor der Haustür, die Stadt hüpft von hinten an
    huegel_strasse(sc, ab=True, riss=1.0)
    fig("eli", (4.4, 2.0, 0), mund(nr, t, "grin"), yaw=-80, arm_l=(-160, 20, 0), arm_r=(-160, -20, 0))
    fig("mailman", (6.0, -1.6, 0), "grin", yaw=-120, arm_r=(-150, 0, 0))
    for i, w in enumerate(("granny", "bo", "baker")):
        huepf(w, (-9.0 + 1.6 * i + 0.8 * t, -6.0 + 0.6 * i, 0), t, i, yaw=-90)
    kamera(sc, (lerp(0.5, 1.5, t / dauer(nr)), -6.0, 1.8), (3.6, 1.0, 1.6), lens=26, fokus=7.6, blende=4)

def s26(sc, t, nr):  # Bürgermeister (in roten Socken) überreicht den goldenen Schuh
    huegel_strasse(sc, ab=True, ziel_an=False)
    d = dauer(nr); k = ease((t - 0.2) / (d * 0.5))
    fig("mayor", (5.4, -1.0, 0), mund(nr, t, "smile"), fuss="socke", yaw=-60, arm_r=(-70, 0, 0), arm_l=(-70, 0, 0))
    fig("eli", (3.0, -2.0, 0), "grin", yaw=60, arm_l=(-70 * k, 0, 0), arm_r=(-70 * k, 0, 0))
    h = (lerp(4.6, 3.8, k), lerp(-1.6, -1.9, k), 1.45)
    schuh(h, 90, "gold", 1.1)
    kamera(sc, (4.6, -7.4, 1.3), (4.2, -1.5, 1.0), lens=24, fokus=6.0, blende=3)

def s27(sc, t, nr):  # Bos Turnschuhe warten draußen vor der Tür (Schild), Bo kommt in Socken an
    strasse(sc, ab=True, seed=6)
    box((0, 3.6, 1.3), (1.2, 0.1, 0.8), "#FAF4E2", bevel=0.03)
    text3d("SHOES", (0, 3.53, 1.45), 0.2, "#C83832"); text3d("WAIT OUTSIDE", (0, 3.53, 1.18), 0.14, "#342830")
    box((0, 3.65, 0.65), (0.08, 0.08, 1.3), "#7E5634", bevel=0.02)
    box((0.8, 4.1, 0.02), (1.6, 1.0, 0.04), "#8A5A3A", bevel=0.02, rough=0.9)
    paar((0.8, 3.9, 0.04), 0, "bo", t, geht=False)
    stink(0.8, 3.9, 0.4, t, s=1.1)
    d = dauer(nr); xb = lerp(-5.0, -1.0, ease(t / (d * 0.7)))
    fig("bo", (xb, 3.0, 0), "worried" if t > d * 0.7 else "smile", fuss="socke", yaw=90,
        **(lauf(t, 2.4, 30) if t < d * 0.7 else {}))
    kamera(sc, (0.0, -2.0, 1.4), (-0.3, 3.2, 0.8), lens=24, fokus=4.4, blende=3)

def s28(sc, t, nr):  # Acht Uhr: alle Schuhe laufen heim – Eli wird fröhlich winkend mitgezogen
    strasse(sc, ab=True, seed=3)
    r = random.Random(5); st = ["rot", "blau", "lila", "gelb", "granny", "baker", "mayor", "braun", "bo"]
    for i in range(14):
        x0 = r.uniform(-12, 8); y0 = r.uniform(-9, -3); yaw = r.choice((90, -90))
        paar((x0 + (1.2 if yaw == 90 else -1.2) * t, y0, 0), yaw, st[i % len(st)], t + i * 0.1, 2.6, s=0.9)
    for i, w in enumerate(("granny", "baker", "kid2")):
        fig(w, (-6.0 + 5.0 * i, 0.8, 0), "grin", fuss="socke", yaw=0, arm_r=(-150, 0, 0) if (t + i) % 1.0 < 0.5 else (-120, 0, 0))
    gezogen((-4.0 + 2.2 * t, -6.0, 0), 90, t, face="grin", tilt=30)
    kamera(sc, (-2.0 + 1.6 * t, -16.0, 3.0), (-2.0 + 1.6 * t, -5.0, 0.8), lens=26, fokus=11.0, blende=6)

def s29(sc, t, nr):  # Der goldene Schuh hüpft um acht zu Elis Haus – Huss, Huss, Huss
    huegel_strasse(sc, ab=True, ziel_an=False)
    d = dauer(nr)
    p = (t * 3.3) % 1.0; bz = 0.25 + 0.95 * abs(math.cos(p * math.pi)); ar = -40 - 30 * abs(math.cos(p * math.pi))
    fig("eli", (3.0, 2.0, 0), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0))
    ball(3.55, 1.25, bz)
    xg = lerp(-4.0, 1.6, ease(t / (d * 0.6)))
    if t < d * 0.6:
        schuh((xg, 1.2, 0.25 * abs(math.sin(t * 7))), 90, "gold", 1.0, pitch=-15 * abs(math.sin(t * 7)))
    else:
        schuh((1.6, 1.2, 0), 30, "gold", 1.0)
    kamera(sc, (1.8, -3.0, 1.4), (2.0, 1.4, 1.1), lens=26, fokus=4.4, blende=2.8)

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
