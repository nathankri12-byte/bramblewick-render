"""Folge 14 – „Everybody's pet looks exactly like them… except mine“. 30-fps-Animation in Blender (Look A).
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
def mixfarbe(a, b, k):
    A = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; B = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(A[j] + (B[j] - A[j]) * k):02X}" for j in range(3))

def welt(pos, yaw, lokal):
    """Lokaler Punkt einer Figur (vorne = -y) -> Weltkoordinaten."""
    a = math.radians(yaw); x, y, z = lokal
    return (pos[0] + x * math.cos(a) - y * math.sin(a), pos[1] + x * math.sin(a) + y * math.cos(a), pos[2] + z)

HALT = dict(arm_l=(-70, 12, 0), arm_r=(-70, -12, 0))     # beide Arme nach vorn: hält etwas vor dem Bauch
HALT_P = (0.0, -0.78, 1.32)                               # wo das Gehaltene sitzt (lokal)

# ---------------- Tiere (alle aus eigenen Grundformen)
def _kugel(loc, r, col, sc=(1, 1, 1), rough=0.6, tex="fein", emit=0.0, seg=20):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=max(8, seg // 2))
    o = bpy.context.object; o.scale = sc
    if emit: o.data.materials.append(mat(col, 0.5, emit=emit))
    else: _fin(o, col, 0, rough=rough, tex=tex)
    for p in o.data.polygons: p.use_smooth = True
    return o

def _ring(loc, r, dicke, col, rot=(90, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(location=loc, major_radius=r, minor_radius=dicke, major_segments=24, minor_segments=6,
                                     rotation=[math.radians(a) for a in rot])
    return _fin(bpy.context.object, col, 0)

def augen(ps, x, y, z, r=0.07, abst=0.11, blick=0.0, zu=False):
    """Zwei Comic-Augen, schauen nach -y. blick verschiebt die Pupillen seitlich."""
    for sx in (-1, 1):
        if zu:
            ps.append(box((x + sx * abst, y - r * 0.6, z), (r * 1.6, 0.02, 0.025), "#1A1414", bevel=0.005))
            continue
        ps.append(_kugel((x + sx * abst, y, z), r, "#FFFFFF", rough=0.3, tex="glatt", seg=16))
        ps.append(_kugel((x + sx * abst + blick * r * 0.4, y - r * 0.75, z), r * 0.5, "#1A1414", rough=0.2, tex="glatt", seg=12))

def brille(ps, x, y, z, abst=0.11, r=0.085, col="#2A2420"):
    for sx in (-1, 1): ps.append(_ring((x + sx * abst, y, z), r, 0.014, col))
    ps.append(box((x, y, z + 0.01), (abst * 2 - 2 * r, 0.02, 0.02), col, bevel=0.004))

def _wurzel(pos, yaw, s):
    bpy.ops.object.empty_add(location=pos); r = bpy.context.object
    r.rotation_euler = (0, 0, math.radians(yaw)); r.scale = (s, s, s); return r

def _haengen(r, ps):
    for p in ps: p.parent = r
    return r

def kopf_deko(ps, stil, x, y, z, rk, hut=None, haar=None):
    """Hut/Haare wie beim Besitzer. z = Kopfoberseite."""
    if stil == "chef":
        ps.append(cyl((x, y, z + 0.08), rk * 0.75, rk * 0.5, "#FFFFFF", verts=24, bevel=0.03))
        ps.append(_kugel((x, y, z + 0.36 * rk + 0.16), rk * 0.95, "#FFFFFF", sc=(1, 1, 0.65), rough=0.8))
    elif stil == "beanie":
        ps.append(_kugel((x, y, z - 0.02), rk * 1.02, hut, sc=(1, 1, 0.8), rough=0.8))
        ps.append(cyl((x, y, z - 0.1 * rk), rk * 1.06, 0.08, hut, verts=24, bevel=0.02))
        ps.append(_kugel((x, y, z + rk * 0.8), rk * 0.25, hut, rough=0.9))
    elif stil == "cap":
        ps.append(_kugel((x, y, z - 0.02), rk * 0.95, hut, sc=(1, 1, 0.6), rough=0.6))
        ps.append(box((x, y - rk * 0.95, z - 0.04), (rk * 1.2, rk * 0.8, 0.03), hut, bevel=0.01))
        ps.append(box((x, y - rk * 0.9, z + 0.06), (rk * 0.4, 0.02, rk * 0.25), "#E8C23A", bevel=0.005))
    elif stil == "dutt":
        ps.append(_kugel((x, y + 0.05, z - 0.02), rk * 0.95, haar, sc=(1, 1, 0.55), rough=0.9))
        ps.append(_kugel((x, y + rk * 0.25, z + rk * 0.45), rk * 0.45, haar, rough=0.9))
    elif stil == "stachel":
        ps.append(_kugel((x, y + 0.02, z - rk * 0.15), rk * 0.98, haar, sc=(1, 1, 0.55), rough=0.9))
        for i, (dx, dy, rx, ry) in enumerate(((-0.6, -0.3, -40, -25), (-0.15, -0.45, -45, -5), (0.35, -0.35, -40, 15), (0.7, -0.1, -20, 35),
                                              (-0.6, 0.3, 20, -30), (0.05, 0.25, 25, 5), (0.6, 0.35, 25, 30), (0.0, -0.65, -70, 0))):
            ps.append(cone((x + dx * rk, y + dy * rk, z + 0.1 * rk), rk * 0.32, rk * 0.85, haar, rot=(math.radians(rx), math.radians(ry), 0)))
    elif stil == "lang":
        ps.append(_kugel((x, y + 0.02, z - rk * 0.15), rk * 1.04, haar, sc=(1, 1, 0.6), rough=0.9))
        ps.append(box((x, y + rk * 0.75, z - rk * 1.2), (rk * 1.9, rk * 0.45, rk * 2.3), haar, bevel=0.04))
        for sx in (-1, 1): ps.append(box((x + sx * rk * 0.95, y + rk * 0.1, z - rk * 0.9), (rk * 0.32, rk * 1.4, rk * 1.7), haar, bevel=0.03))
        ps.append(box((x - rk * 0.25, y - rk * 0.8, z - rk * 0.2), (rk * 1.1, rk * 0.3, rk * 0.35), haar, bevel=0.03))

def pudel(pos, yaw=0, s=1.0, t=0.0, stift=False, augen_zu=False):
    """Grannys Pudel: graue Locken, Dutt, Lesebrille, grüner Pulli. Sitzt."""
    r = _wurzel(pos, yaw, s); ps = []; w = "#E6E4EC"
    ps.append(_kugel((0, 0.05, 0.42), 0.3, "#4E8E5E", sc=(1, 0.9, 1.15), rough=0.8))          # Pulli-Körper
    for i in range(8):
        a = i / 8 * 6.283; ps.append(_kugel((0.27 * math.cos(a), 0.05 + 0.22 * math.sin(a), 0.16), 0.11, w, rough=0.95))
    for sx in (-0.14, 0.14): ps.append(_kugel((sx, -0.2, 0.08), 0.1, w, rough=0.95))            # Pfoten
    hz = 0.95 + 0.02 * math.sin(t * 2)
    ps.append(_kugel((0, -0.02, hz), 0.22, w, rough=0.95))                                        # Kopf
    ps.append(_kugel((0, -0.22, hz - 0.06), 0.11, w, sc=(1, 1.1, 0.8), rough=0.95))               # Schnauze
    ps.append(_kugel((0, -0.33, hz - 0.04), 0.035, "#2A2020", rough=0.3, tex="glatt"))
    for sx in (-1, 1): ps.append(_kugel((sx * 0.22, 0.0, hz - 0.08), 0.1, w, sc=(0.7, 0.8, 1.4), rough=0.95))
    augen(ps, 0, -0.17, hz + 0.06, r=0.05, abst=0.085, zu=augen_zu)
    brille(ps, 0, -0.23, hz + 0.06, abst=0.085, r=0.06)
    kopf_deko(ps, "dutt", 0, 0, hz + 0.2, 0.22, haar="#C8C8D2")
    if stift:
        ps.append(cyl((0.18, -0.3, 0.5), 0.015, 0.22, "#2E6EC8", rot=(math.radians(60), 0, 0), verts=8))
    return _haengen(r, ps)

def hund2(pos, yaw=0, s=1.0, t=0.0, kopf=0.0, schwanz=0.0, col="#D9A060", huete="chef", schuerze=True, mund_auf=False):
    """Bäckerhund: hellbraun, Kochmütze, Schürze. Sitzt aufrecht."""
    r = _wurzel(pos, yaw, s); ps = []
    ps.append(_kugel((0, 0.05, 0.4), 0.3, col, sc=(0.9, 1.0, 1.2), rough=0.7))
    if schuerze: ps.append(box((0, -0.2, 0.42), (0.36, 0.06, 0.46), "#F6F4EE", bevel=0.03))
    for sx in (-0.13, 0.13): ps.append(_kugel((sx, -0.2, 0.07), 0.09, col, sc=(1, 1.3, 0.7), rough=0.7))
    bpy.ops.object.empty_add(location=(0, -0.02, 0.88)); k = bpy.context.object; k.rotation_euler = (math.radians(kopf), 0, 0)
    kp = [_kugel((0, 0, 0), 0.22, col, rough=0.7), _kugel((0, -0.2, -0.06), 0.12, "#F2E2C8", sc=(1, 1.1, 0.8), rough=0.7),
          _kugel((0, -0.31, -0.03), 0.04, "#2A2020", rough=0.3, tex="glatt")]
    for sx in (-1, 1): kp.append(hang((sx * 0.2, 0.0, 0.12), (0.08, 0.16, 0.26), "#9A6A3A", (0, sx * 15, 0), bevel=0.03))
    if mund_auf: kp.append(box((0, -0.25, -0.15), (0.1, 0.06, 0.05), "#E05A6A", bevel=0.02))
    augen(kp, 0, -0.16, 0.07, r=0.05, abst=0.085)
    if huete: kopf_deko(kp, huete, 0, 0, 0.18, 0.22)
    for p in kp: p.parent = k
    k.parent = r
    ps.append(hang((0, 0.3, 0.3), (0.07, 0.07, 0.3), col, (-120, math.degrees(math.sin(schwanz)) * 0.5, 0), bevel=0.03))
    return _haengen(r, ps)

def papagei(pos, yaw=0, s=1.0, t=0.0, fluegel=0.0, brief_im_schnabel=False):
    """Postboten-Papagei: blau, gelber Bauch, blaue Mütze, Umhängetasche. fluegel 0..1 = Flügel offen."""
    r = _wurzel(pos, yaw, s); ps = []
    ps.append(_kugel((0, 0, 0.3), 0.17, "#3E6FC2", sc=(1, 0.9, 1.4), rough=0.5))
    ps.append(_kugel((0, -0.09, 0.27), 0.12, "#F2D23A", sc=(1, 0.6, 1.3), rough=0.5))
    ps.append(_kugel((0, -0.02, 0.6), 0.14, "#3E6FC2", rough=0.5))
    ps.append(cone((0, -0.17, 0.57), 0.05, 0.12, "#F29A2A", rot=(math.radians(100), 0, 0), verts=10))
    augen(ps, 0, -0.1, 0.64, r=0.04, abst=0.065)
    kopf_deko(ps, "cap", 0, -0.02, 0.7, 0.14, hut="#2C4E9A")
    for sx in (-1, 1):
        o = hang((sx * 0.15, 0.0, 0.42), (0.05, 0.16, 0.34), "#2C58A8", (0, sx * (10 + 80 * fluegel), 0), bevel=0.03); ps.append(o)
    ps.append(hang((0, 0.14, 0.16), (0.12, 0.04, 0.3), "#2C58A8", (-150, 0, 0), bevel=0.02))
    for sx in (-0.06, 0.06): ps.append(box((sx, -0.02, 0.06), (0.04, 0.08, 0.12), "#F29A2A", bevel=0.01))
    ps.append(box((0.14, -0.02, 0.24), (0.06, 0.16, 0.14), "#8A5A30", bevel=0.02))                  # Tasche
    if brief_im_schnabel:
        ps.append(box((0, -0.28, 0.54), (0.22, 0.02, 0.14), "#FFFFFF", bevel=0.005))
    return _haengen(r, ps)

def katze(pos, yaw=0, s=1.0, t=0.0, schwanz=0.0, sprung=0.0, augen_gross=False, blick=0.0):
    """Bos Katze: braun, grün gestreifter Pulli, gelbe Mütze. sprung 0..1 streckt den Körper."""
    r = _wurzel(pos, yaw, s); ps = []; col = "#B98A62"
    ps.append(_kugel((0, 0.05, 0.38 + 0.1 * sprung), 0.28, "#3BAE7A", sc=(0.9, 1.0 + 0.6 * sprung, 1.15), rough=0.7, tex="streifen"))
    for sx in (-0.12, 0.12):
        ps.append(_kugel((sx, -0.2 - 0.25 * sprung, 0.07 + 0.2 * sprung), 0.08, col, sc=(1, 1.3, 0.7), rough=0.8))
    hz = 0.84 + 0.12 * sprung
    ps.append(_kugel((0, -0.03 - 0.25 * sprung, hz), 0.21, col, sc=(1.1, 1, 0.95), rough=0.8))
    for sx in (-1, 1): ps.append(cone((sx * 0.15, -0.03 - 0.25 * sprung, hz + 0.2), 0.06, 0.14, col, rot=(0, math.radians(sx * 20), 0), verts=4))
    ps.append(_kugel((0, -0.22 - 0.25 * sprung, hz - 0.04), 0.03, "#E07A8A", rough=0.3, tex="glatt"))
    for sx in (-1, 1):
        for dz in (-0.03, -0.06): ps.append(box((sx * 0.13, -0.2 - 0.25 * sprung, hz + dz - 0.01), (0.12, 0.005, 0.006), "#2A2420", bevel=0))
    augen(ps, 0, -0.17 - 0.25 * sprung, hz + 0.05, r=0.065 if augen_gross else 0.05, abst=0.085, blick=blick)
    kopf_deko(ps, "beanie", 0, -0.03 - 0.25 * sprung, hz + 0.12, 0.2, hut="#F2C230")
    ps.append(hang((0, 0.28, 0.2), (0.06, 0.06, 0.45), col, (-70 - 40 * math.sin(schwanz), 20 * math.cos(schwanz), 0), bevel=0.03))
    return _haengen(r, ps)

def hamster(pos, yaw=0, s=1.0, t=0.0, winken=0.0, mund_auf=False):
    """Lilys Hamster (sieht aus wie Eli): oranger Hoodie, Stachelhaare, Brille, Socken rot/blau."""
    r = _wurzel(pos, yaw, s); ps = []
    ps.append(_kugel((0, 0, 0.26), 0.25, "#F07A1A", sc=(1, 0.95, 1.0), rough=0.7))
    ps.append(box((0, -0.21, 0.2), (0.22, 0.05, 0.12), "#D8650E", bevel=0.02))                     # Hoodie-Tasche
    ps.append(_kugel((0, -0.03, 0.58), 0.19, "#F6C9A0", sc=(1.05, 1, 0.95), rough=0.6))             # Kopf
    for sx in (-1, 1): ps.append(_kugel((sx * 0.15, 0.02, 0.73), 0.06, "#F6C9A0", sc=(1, 0.5, 1), rough=0.6))
    ps.append(_kugel((0, -0.21, 0.54), 0.03, "#E08A7A", rough=0.3, tex="glatt"))
    if mund_auf: ps.append(box((0, -0.2, 0.47), (0.07, 0.03, 0.04), "#B03A3A", bevel=0.01))
    augen(ps, 0, -0.17, 0.62, r=0.045, abst=0.075)
    brille(ps, 0, -0.205, 0.62, abst=0.075, r=0.055)
    kopf_deko(ps, "stachel", 0, -0.02, 0.74, 0.19, haar="#7A4A2A")
    for sx, col in ((-1, "#2E7BE0"), (1, "#E0362E")): ps.append(_kugel((sx * 0.1, -0.12, 0.04), 0.06, col, sc=(1, 1.3, 0.7)))
    ps.append(hang((-0.2, -0.05, 0.36), (0.07, 0.07, 0.16), "#F07A1A", (0, -30, 0), bevel=0.02))
    ps.append(hang((0.2, -0.05, 0.36), (0.07, 0.07, 0.16), "#F07A1A", (0, 30 + 120 * winken + 20 * winken * math.sin(t * 14), 0), bevel=0.02))
    return _haengen(r, ps)

def fisch(pos, yaw=0, s=1.0, t=0.0, schwimm=0.0):
    """Bubbles, der Goldfisch (sieht aus wie Lily): rosa, lange blonde Haare. Schaut nach -y (Kamera)."""
    r = _wurzel(pos, yaw, s); ps = []
    w = 25 * math.sin(t * 9) + schwimm
    ps.append(_kugel((0, 0, 0), 0.16, "#F59AC0", sc=(1.25, 0.8, 1.0), rough=0.35))
    ps.append(_kugel((0, -0.06, -0.06), 0.1, "#FFD0E2", sc=(1.2, 0.6, 0.8), rough=0.35))
    o = cone((0.24, 0, 0), 0.1, 0.16, "#E0709E", rot=(0, math.radians(-90), math.radians(w * 0.3)), verts=4); o.scale = (1, 0.25, 1); ps.append(o)
    for sx in (-1, 1): ps.append(_kugel((sx * 0.08, -0.06, -0.12), 0.05, "#E0709E", sc=(0.6, 0.2, 1.0)))
    augen(ps, -0.05, -0.12, 0.04, r=0.04, abst=0.06)
    ps.append(box((-0.05, -0.135, -0.05), (0.05, 0.01, 0.015), "#C0507E", bevel=0.004))
    kopf_deko(ps, "lang", -0.03, 0.0, 0.14, 0.15, haar="#FFCE3A")
    for sx in (-1, 1): ps.append(box((-0.03 + sx * 0.15, -0.02, -0.08), (0.06, 0.12, 0.3), "#FFCE3A", bevel=0.02))
    return _haengen(r, ps)

def glasmat(col="#CFEFFF", alpha=0.1):
    m = bpy.data.materials.new("glas" + col); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(col); b.inputs["Roughness"].default_value = 0.05; b.inputs["Alpha"].default_value = alpha
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m

def glas_kugel(loc, r=0.36, fisch_an=True, t=0.0, fisch_dx=0.0, wasser=True, brille_drauf=False, yaw=0.0, fisch_yaw=0.0):
    """Goldfischglas mit Bubbles. loc = Mitte der Kugel."""
    x, y, z = loc
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16)
    o = bpy.context.object; o.data.materials.append(glasmat()); [setattr(p, "use_smooth", True) for p in o.data.polygons]
    if wasser:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 0.93, location=(x, y, z - 0.02), segments=32, ring_count=16)
        o = bpy.context.object; o.scale = (1, 1, 0.85); o.data.materials.append(glasmat("#7FC8F0", 0.08))
    _ring((x, y, z + r * 0.86), r * 0.5, 0.025, "#DDF2FF", rot=(0, 0, 0))
    box((x, y + r * 0.2, z - r * 0.8), (r * 0.9, r * 0.5, 0.04), "#E8D8A8", bevel=0.01).data.materials[0] = mat("#C8B88A", 0.9)
    if brille_drauf:   # mit Filzstift aufs Glas gemalt
        a = math.radians(yaw)
        for sx in (-1, 1):
            px = x + (-math.sin(a)) * 0 + math.cos(a) * sx * 0.11; py = y - r * 0.98
            _ring((px, py, z + 0.05), 0.075, 0.012, "#151515")
        box((x, y - r * 0.99, z + 0.06), (0.07, 0.012, 0.012), "#151515", bevel=0)
    if fisch_an:
        fisch((x + fisch_dx + 0.04 * math.sin(t * 2), y, z - 0.03 + 0.02 * math.sin(t * 3)), yaw=fisch_yaw, s=0.95, t=t)

def rucksack(root, wackel=0.0, offen=0.0):
    """Lilys Rucksack am Rücken (+y). wackel 0..1, offen 0..1 = Klappe auf."""
    w = math.radians(8 * wackel * math.sin(time_t[0] * 22))
    b = box((0, 0.48, 1.45), (0.78, 0.36, 0.9), "#7A5AD0", bevel=0.08, rot=(0, w, 0)); b.parent = root
    for sx in (-0.3, 0.3): s = box((sx, 0.27, 1.55), (0.1, 0.06, 0.8), "#5A3EA8", bevel=0.02); s.parent = root
    p = box((0, 0.67, 1.3), (0.5, 0.06, 0.35), "#9A7AE8", bevel=0.04, rot=(0, w, 0)); p.parent = root
    ang = math.radians(-125 * offen)
    hy, hz = 0.67, 1.95
    k = box((0, hy - 0.19 * math.cos(ang), hz - 0.19 * math.sin(ang)), (0.8, 0.38, 0.1), "#6A4AC0", bevel=0.04, rot=(ang, w, 0))
    k.parent = root
    return b

time_t = [0.0]

# ---------------- Requisiten / Orte
def strasse(sc, seed=3):
    stadt2(seed); himmel2(sc)

def markt(sc):
    stadt(); himmel2(sc)
    for x in (-14, 14): baum(x, 6.0, 1.2)
    cyl((-6.5, 2.5, 0.35), 1.6, 0.7, "#BFB5A8", verts=40, tex="stein")      # Brunnen
    cyl((-6.5, 2.5, 0.72), 1.35, 0.06, "#7FC8F0", verts=40, tex="glatt")
    cyl((-6.5, 2.5, 1.2), 0.25, 1.4, "#BFB5A8", verts=20, tex="stein")
    for i in range(-8, 9):   # Wimpel
        cone((i * 1.1, 6.5, 5.6 - 0.18 * math.cos(i * 0.35)), 0.28, 0.55, ("#FF4A4A", "#FFE23A", "#3A8BFF", "#4CCB5A")[i % 4],
             rot=(math.radians(180), 0, 0), verts=3)

def stativkamera(x, y, yaw=0, blitz=0.0):
    bpy.ops.object.empty_add(location=(x, y, 0)); r = bpy.context.object; r.rotation_euler = (0, 0, math.radians(yaw))
    ps = []
    for a in (0, 120, 240):
        o = hang((0, 0, 1.5), (0.06, 0.06, 1.6), "#3A3A44", (22 * math.cos(math.radians(a)), 22 * math.sin(math.radians(a)), 0), bevel=0.01); ps.append(o)
    ps += [box((0, 0, 1.75), (0.7, 0.45, 0.45), "#2A2A30", bevel=0.05), cyl((0, 0.32, 1.75), 0.15, 0.25, "#1A1A1E", rot=(math.radians(90), 0, 0), verts=20),
           box((0.2, -0.05, 2.05), (0.22, 0.2, 0.16), "#F2F2F2", bevel=0.02)]
    for p in ps: p.parent = r
    if blitz > 0:
        p = welt((x, y, 0), yaw, (0.2, 0.15, 2.05)); lampe(p, 3000 * blitz, color=(1.0, 1.0, 1.0), size=0.4)
        _kugel(p, 0.14, "#FFFFFF", emit=40 * blitz)
    return r

def plakat(x, y, z, zeilen, w=2.4, h=3.0, yaw=0, farbe="#FFF6DC"):
    bpy.ops.object.empty_add(location=(x, y, z)); r = bpy.context.object; r.rotation_euler = (0, 0, math.radians(yaw))
    ps = [box((0, 0, 0), (w, 0.06, h), farbe, bevel=0.02, rough=0.9)]
    for (txt, dz, gr, col) in zeilen:
        o = text3d(txt, (0, -0.04, dz), gr, col, extrude=0.005); ps.append(o)
    for sx in (-1, 1): ps.append(_kugel((sx * (w / 2 - 0.12), -0.05, h / 2 - 0.12), 0.05, "#E8463C"))
    for p in ps: p.parent = r
    return r

def brett(x, y, w=4.0, h=2.0):
    for dx in (-w / 2 + 0.15, w / 2 - 0.15): box((x + dx, y, 1.4), (0.15, 0.15, 2.8), "#7E5634", bevel=0.03, tex="holz")
    box((x, y + 0.05, 2.0), (w, 0.12, h), "#9A6A44", bevel=0.04, tex="holz")

def bank(x, y, yaw=0):
    bpy.ops.object.empty_add(location=(x, y, 0)); r = bpy.context.object; r.rotation_euler = (0, 0, math.radians(yaw))
    ps = [box((0, 0, 0.75), (3.0, 0.8, 0.12), "#B07A48", bevel=0.02, tex="holz"), box((0, 0.38, 1.25), (3.0, 0.1, 0.6), "#B07A48", bevel=0.02, tex="holz")]
    for dx in (-1.3, 1.3): ps.append(box((dx, 0, 0.37), (0.12, 0.7, 0.74), "#3A3A44", bevel=0.02))
    for p in ps: p.parent = r

def zeitung(loc, rot=(0, 0, 0)):
    o = box(loc, (0.5, 0.36, 0.02), "#F4F0E4", bevel=0.005, rough=0.9, rot=rot)
    x, y, z = loc
    for i in range(4):
        for j in range(4):
            if (i + j) % 3 == 0: box((x - 0.15 + i * 0.1, y - 0.12 + j * 0.08, z + 0.012), (0.07, 0.05, 0.005), "#2A2420", bevel=0, rot=rot)
    return o

def briefkasten(x, y, col="#3A7BE0"):
    cyl((x, y, 0.5), 0.05, 1.0, "#3A3A44", verts=8)
    box((x, y, 1.15), (0.5, 0.7, 0.4), col, bevel=0.1)

def brief(loc, rot=(0, 0, 0), s=1.0):
    o = box(loc, (0.42 * s, 0.03, 0.28 * s), "#FFFFFF", bevel=0.01, rot=rot)
    return o

def kalender(loc, rot=(0, 0, 0), s=1.0):
    x, y, z = loc
    o = box(loc, (0.5 * s, 0.03, 0.7 * s), "#FFFFFF", bevel=0.01, rot=rot)
    box((x, y - 0.02, z + 0.15 * s), (0.42 * s, 0.01, 0.3 * s), "#7FBFF0", bevel=0, rot=rot)
    return o

def topf_kaputt(x, y):
    for i, (dx, dy, rz) in enumerate(((0, 0, 0.3), (0.3, 0.15, 1.2), (-0.25, 0.2, 2.0), (0.1, -0.25, 2.8))):
        box((x + dx, y + dy, 0.06), (0.25, 0.2, 0.1), "#C8623A", bevel=0.02, rot=(0, 0, rz))
    _kugel((x, y + 0.05, 0.12), 0.18, "#6A4A30", sc=(1.4, 1.2, 0.5), rough=1.0)
    for i in range(3): cyl((x - 0.1 + i * 0.1, y, 0.35), 0.015, 0.4, "#3FA34D", verts=6, rot=(0.4 * (i - 1), 0.3, 0))

def brot(loc):
    return _kugel(loc, 0.3, "#D9A055", sc=(1.4, 0.8, 0.6), rough=0.6)

def baeckerei(x, y):
    box((x, y, 3.0), (7.0, 4, 6.0), "#FFE3B0", bevel=0.05, tex="ziegel")
    box((x, y - 2.1, 4.6), (5.0, 0.2, 0.9), "#C65A3A", bevel=0.04)
    text3d("BAKERY", (x, y - 2.22, 4.6), 0.6, "#FFF6DC", extrude=0.02)
    for i in range(7):   # Markise
        box((x - 3.0 + i, y - 2.6, 3.6), (1.0, 1.1, 0.12), "#E8463C" if i % 2 else "#FFFFFF", bevel=0.02, rot=(math.radians(-25), 0, 0))
    box((x + 1.6, y - 2.03, 1.1), (1.3, 0.12, 2.2), "#6B4A36", bevel=0.04, tex="holz")
    box((x - 1.4, y - 2.03, 1.6), (2.6, 0.1, 1.6), "#FFFFFF", bevel=0.03)
    box((x - 1.4, y - 2.08, 1.6), (2.4, 0.06, 1.4), "#FFE7B0", bevel=0.02, rough=0.15)

def verbot_schild(x, y, z):
    box((x, y, z), (0.9, 0.05, 0.9), "#FFFFFF", bevel=0.02)
    _ring((x, y - 0.04, z), 0.36, 0.05, "#E8463C")
    box((x, y - 0.045, z), (0.7, 0.02, 0.08), "#E8463C", bevel=0, rot=(0, math.radians(45), 0))
    text3d("NO DOGS", (x, y - 0.05, z - 0.62), 0.16, "#2A2420", extrude=0.005)
    # kleine Kochmütze im Kreis
    cyl((x, y - 0.03, z - 0.08), 0.12, 0.14, "#F2F2F2", rot=(math.radians(90), 0, 0), verts=16)
    _kugel((x, y - 0.03, z + 0.1), 0.15, "#F2F2F2", sc=(1, 0.3, 0.7))

def zimmer(sc):
    himmel2(sc)
    box((0, 2.0, -0.1), (14, 12, 0.2), "#B88A5A", bevel=0, tex="holz")
    box((0, 5.3, 3.0), (14, 0.3, 6.2), "#CFE8FF", bevel=0.02, tex="fein")
    box((-4.6, 0, 3.0), (0.3, 12, 6.2), "#CFE8FF", bevel=0.02, tex="fein")
    box((2.6, 5.1, 2.8), (2.2, 0.12, 1.8), "#FFFFFF", bevel=0.03)
    box((2.6, 5.05, 2.8), (1.9, 0.08, 1.5), "#8FCBF2", bevel=0.02, rough=0.08)
    lampe((0, 0.5, 4.5), 250, color=(1.0, 0.92, 0.8), size=1.0)

def tisch(x, y, w=2.2, d=1.2, h=1.0):
    box((x, y, h - 0.05), (w, d, 0.1), "#9A6A44", bevel=0.03, tex="holz")
    for sx in (-1, 1):
        for sy in (-1, 1): box((x + sx * (w / 2 - 0.12), y + sy * (d / 2 - 0.12), (h - 0.1) / 2), (0.1, 0.1, h - 0.1), "#7A5034", bevel=0.02)

def dribbel(t, f=2.2):
    p = (t * f) % 1.0; z = 0.25 + 0.95 * abs(math.cos(p * math.pi)); return z, -40 - 30 * abs(math.cos(p * math.pi))

# Reihe fürs Kalenderfoto (Markt): (wer, x, tier)
REIHE = [("granny", -6.6, "pudel"), ("baker", -4.2, "hund"), ("mailman", -1.6, "papagei"), ("eli", 0.6, "glas"),
         ("lily", 2.2, "rucksack"), ("bo", 4.6, "katze"), ("kid1", 6.8, None)]

def tier_bei(wer, art, x, y, yaw, t, i=0, gesicht="smile"):
    """Haustier neben/auf dem Besitzer."""
    p = welt((x, y, 0), yaw, (0.95, -0.45, 0))
    if art == "pudel": pudel(p, yaw=yaw, s=1.35, t=t + i)
    elif art == "hund": hund2(p, yaw=yaw, s=1.35, t=t, schwanz=t * 10 + i)
    elif art == "papagei": papagei(welt((x, y, 0), yaw, (0.66, 0.05, 2.0)), yaw=yaw, s=1.15, t=t)
    elif art == "katze": katze(p, yaw=yaw, s=1.35, t=t, schwanz=t * 3 + i)

# ---------------- Szenen: f(sc, t, nr)
PAARE = [("granny", -3.9, 2.0, "pudel"), ("baker", -2.0, 3.4, "hund"), ("mailman", 1.9, 3.2, "papagei"), ("bo", 3.4, 1.6, "katze")]

def s1(sc, t, nr):   # Straße: alle mit Doppelgänger-Haustier, Eli in der Mitte mit dem Lily-Fisch
    strasse(sc)
    for i, (w, x, y, a) in enumerate(PAARE):
        yaw = (-1 if x > 0 else 1) * 12
        figur(w, (x, y, 0), "smile", yaw=yaw, head_tilt=4 * math.sin(t * 2 + i))
        tier_bei(w, a, x, y, yaw, t, i)
    figur("eli", (0, 0.4, 0), "worried", yaw=0, head_tilt=6 * math.sin(t * 2), **HALT)
    glas_kugel(welt((0, 0.4, 0), 0, HALT_P), t=t)
    k = ease(t / 2.8)
    kamera(sc, (0.3, -10.5 + 3.5 * k, 2.6 - 0.3 * k), (0, 1.6, 1.7), lens=24, fokus=10.9 - 3.5 * k, blende=5)

def s2(sc, t, nr):   # Huss – Eli dribbelt, das Glas steht auf der Mauer
    platz(5); himmel2(sc)
    bz, ar = dribbel(t, 2.6)
    figur("eli", (0, 0.4, 0.04 * abs(math.sin(t * 8))), mund(nr, t, "worried"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(0.55, -0.35, bz)
    dx, dz = wackel(t, 0.04)
    kamera(sc, (0.4 + dx, -3.6, 2.0 + dz), (0.2, 0.3, 1.8), lens=36, fokus=3.8, blende=2.0)

def s3(sc, t, nr):   # Neuer Welpe wird zur Kopie von kid1: Fell -> Ringelpulli, Haare
    strasse(sc, 7)
    d = dauer(nr); k = ease((t - d * 0.35) / (d * 0.5))
    figur("kid1", (-0.6, 1.0, 0), mund(nr, t, "grin"), yaw=20, arm_r=(-30, 0, 0))
    col = mixfarbe("#E8D8B8", "#D8506A", k)
    hund2((0.7, 0.6, 0), yaw=-25, s=1.15, t=t, kopf=-10 + 10 * math.sin(t * 3), schwanz=t * 12, col=col, huete=None, schuerze=False)
    if k > 0.45:   # Haare wie kid1
        p = welt((0.7, 0.6, 0), -25, (0, -0.02 * 1.15, (0.88 + 0.2) * 1.15))
        box((p[0], p[1], p[2] + 0.02), (0.42, 0.42, 0.12 * min(1, (k - 0.45) * 4)), "#1E140E", bevel=0.05)
    if k > 0.75:
        for i in range(3):
            o = box(welt((0.7, 0.6, 0), -25, (0, -0.32, 0.35 + i * 0.14)), (0.5, 0.02, 0.05), "#B83E58", bevel=0)
            o.rotation_euler = (0, 0, math.radians(-25))
    for i in range(6 if 0.05 < k < 0.95 else 0):
        a = i / 6 * 6.283 + t * 5
        _kugel((0.7 + 0.6 * math.cos(a), 0.4, 0.8 + 0.5 * math.sin(a)), 0.05, ("#FFE02E", "#FFFFFF")[i % 2], emit=6.0, seg=8)
    kamera(sc, (0.6, -4.6, 1.5), (0.2, 0.8, 1.0), lens=30, fokus=5.2, blende=2.8)

def s4(sc, t, nr):   # Granny auf der Bank, Pudel macht Kreuzworträtsel – mit Kuli
    strasse(sc, 4)
    bank(0, 2.2)
    figur("granny", (-0.8, 2.0, 0.55), mund(nr, t, "smile"), yaw=10, leg_l=(-80, 0, 0), leg_r=(-80, 0, 0))
    pudel((0.65, 2.0, 0.82), yaw=-5, s=1.05, t=t, stift=True)
    zeitung((0.72, 1.55, 1.05), rot=(math.radians(-40), 0, 0))
    d = dauer(nr); k = ease((t - d * 0.4) / (d * 0.4))
    kamera(sc, (lerp(-0.2, 0.9, k), lerp(-4.5, -2.4, k), lerp(1.8, 1.9, k)), (lerp(0.0, 0.7, k), 2.0, lerp(1.6, 1.75, k)), lens=30,
           fokus=lerp(4.7, 2.6, k), blende=2.8)

def s5(sc, t, nr):   # Bäckerhund mit Kochmütze darf nicht rein (Schild), Bäcker schaut streng
    strasse2(80); himmel2(sc)
    baeckerei(0, 7.5)
    verbot_schild(-0.2, 5.38, 1.6)
    d = dauer(nr); rein = t > d * 0.55
    figur("baker", (1.6, 4.6, 0), mund(nr, t, "smile") if not rein else "worried", yaw=200 if rein else 180, arm_l=(-20, 0, 0))
    hund2((0.2, 3.4, 0), yaw=180 if t < d * 0.3 else 200, s=1.15, t=t, kopf=-15, schwanz=t * (3 if rein else 10))
    brot((-1.2, 4.9, 1.4)); brot((-1.6, 4.9, 1.45))
    kamera(sc, (lerp(2.2, 1.0, ease(t / d)), -1.6, 1.4), (0.5, 4.0, 1.3), lens=26, fokus=4.4, blende=3)

def s6(sc, t, nr):   # Postbote mit Papagei auf der Schulter; Papagei wirft Brief in den falschen Kasten
    strasse(sc, 2)
    d = dauer(nr); x = -1.0 + 0.6 * t
    figur("mailman", (x, 0.6, 0), mund(nr, t, "grin"), yaw=80, **lauf(t, 1.6, 25))
    tb = d * 0.55
    papagei(welt((x, 0.6, 0), 80, (-0.66, 0.05, 2.0)), yaw=80 if t < tb else 140, t=t, fluegel=0.8 if t > tb else 0.0, brief_im_schnabel=t < tb)
    briefkasten(1.8, 2.4, "#3A7BE0"); briefkasten(-2.2, 2.4, "#E2463C")
    text3d("No. 7", (1.8, 2.04, 1.15), 0.12, "#FFFFFF"); text3d("No. 9", (-2.2, 2.04, 1.15), 0.12, "#FFFFFF")
    if t > tb:
        k = ease((t - tb) / 0.6); p0 = welt((x, 0.6, 0), 80, (-0.66, -0.25, 2.55))
        brief((lerp(p0[0], -2.2, k), lerp(p0[1], 2.1, k), lerp(p0[2], 1.3, k) + 0.6 * math.sin(k * math.pi)), rot=(t * 6, t * 4, 0))
    kamera(sc, (x + 0.4, -5.6, 2.4), (x - 0.2, 1.4, 1.7), lens=26, fokus=6.0, blende=3.5)

def s7(sc, t, nr):   # Bo und Katze nebeneinander, kaputter Topf, Bo zeigt auf die Katze – gleiche Pose
    strasse(sc, 6)
    topf_kaputt(0.2, 0.6)
    d = dauer(nr); zeig = t > d * 0.4
    figur("bo", (-0.8, 1.2, 0), mund(nr, t, "worried"), yaw=25 if zeig else 0, arm_r=(-90, -30, 0) if zeig else (0, 0, 0))
    katze((0.9, 1.0, 0), yaw=-15, s=1.5, t=t, schwanz=t * 3, blick=-1 if zeig else 0)
    if t > d * 0.75:   # Granny schaut zwischen beiden hin und her
        figur("granny", (2.6, -0.4, 0), "worried", yaw=-50 + 30 * math.sin(t * 5))
    kamera(sc, (0.6, -4.8, 1.7), (0.1, 1.0, 1.1), lens=28, fokus=5.0, blende=3)

def s8(sc, t, nr):   # Lily: niemand hat ihr Haustier gesehen – „It's shy.“ Rucksack wackelt leicht
    strasse(sc, 8)
    time_t[0] = t
    r = figur("lily", (0, 1.0, 0), mund(nr, t, "smile"), yaw=-30 if t > dauer(nr) * 0.5 else 20, head_tilt=5 * math.sin(t * 2))
    d = dauer(nr)
    rucksack(r, wackel=1.0 if d * 0.62 < t < d * 0.85 else 0.0)
    kamera(sc, (2.2, -3.0, 2.2), (0.2, 1.0, 1.75), lens=32, fokus=4.2, blende=2.6)

def s9(sc, t, nr):   # Eli nah: Stachelhaare, Brille, oranger Hoodie – Kamera fährt von oben nach unten
    strasse(sc)
    figur("eli", (0, 1.0, 0), mund(nr, t, "smile"), yaw=0, head_tilt=3 * math.sin(t * 2))
    k = ease(t / dauer(nr))
    kamera(sc, (0.2, -1.8, 2.7 - 1.0 * k), (0.0, 1.0, 2.75 - 1.1 * k), lens=32, fokus=2.8, blende=2.2)

def s10(sc, t, nr):  # Bubbles im Glas – lange blonde Haare. Dann Lily dahinter: genau gleich
    zimmer(sc)
    tisch(0, 2.0)
    glas_kugel((0, 1.9, 1.32), t=t)
    d = dauer(nr); k = ease((t - d * 0.7) / 0.4)
    if t > d * 0.6:
        figur("lily", (0.9, 3.6, 0), "smile", yaw=-15)
    kamera(sc, (lerp(0.0, 0.25, k), lerp(0.45 - 0.2 * ease(t / d), -1.3, k), lerp(1.38, 1.7, k)), (lerp(0.0, 0.4, k), lerp(1.9, 2.6, k), lerp(1.32, 1.8, k)),
           lens=34, fokus=lerp(1.45, 3.3, k), blende=lerp(2.4, 4.0, k))

def s11(sc, t, nr):  # Bo drückt das Gesicht ans Glas
    zimmer(sc)
    tisch(0, 2.0)
    glas_kugel((0, 1.9, 1.32), t=t, fisch_yaw=0)
    d = dauer(nr); eli_spricht = t > d * 0.62
    figur("bo", (0.0, 2.75, -0.85), mund(nr, t, "o") if not eli_spricht else "o", yaw=0, arm_l=(-50, 0, 0), arm_r=(-50, 0, 0))
    figur("eli", (1.6, 2.4, 0), mund(nr, t, "worried") if eli_spricht else "worried", yaw=120)
    kamera(sc, (lerp(-0.6, 0.4, ease(t / d)), 0.2, 1.7), (0.1, 2.4, 1.6), lens=30, fokus=2.0, blende=2.8)

def s12(sc, t, nr):  # Granny hängt das Plakat auf
    strasse(sc, 9)
    brett(0, 2.6, 3.6, 2.4)
    d = dauer(nr); k = ease(t / (d * 0.3))
    plakat(-0.1, 2.48, lerp(3.2, 2.0, k), [("CALENDAR PHOTO", 0.75, 0.24, "#C8323A"), ("EVERYBODY", 0.35, 0.2, "#2A2420"),
                                           ("WITH THEIR PET!", 0.05, 0.2, "#2A2420"), ("FRIDAY", -0.4, 0.26, "#2E6EC8"), ("10:00", -0.78, 0.32, "#2E6EC8")],
           w=2.4, h=2.1)
    figur("granny", (1.6, 1.8, 0), mund(nr, t, "smile"), yaw=-30, arm_l=(-110 + 30 * (1 - k), 0, 0))
    pudel((2.6, 1.4, 0), yaw=-20, t=t)
    zk = ease((t - d * 0.4) / (d * 0.5))
    kamera(sc, (lerp(1.0, 0.0, zk), lerp(-4.5, -2.4, zk), 2.0), (lerp(0.6, -0.1, zk), 2.5, lerp(1.9, 2.0, zk)), lens=30,
           fokus=lerp(7.1, 4.9, zk), blende=4)

def s13(sc, t, nr):  # Vorstellung: erste Reihe – Eli und Lily nebeneinander, Glas in Elis Händen
    markt(sc)
    figur("eli", (-0.6, 1.0, 0), "worried", yaw=0, **HALT)
    glas_kugel(welt((-0.6, 1.0, 0), 0, HALT_P), t=t)
    time_t[0] = t
    r = figur("lily", (0.75, 1.0, 0), "smile", yaw=-10)
    rucksack(r)
    d = dauer(nr); k = ease(t / d)
    hl = t > d * 0.55
    figur("granny", (0.0, 5.2, 0), "smile", yaw=180); stativkamera(0.0, 4.2, yaw=180)
    kamera(sc, (lerp(0.0, -0.4, k) if not hl else -0.55, -3.4 + 0.8 * hl, 1.6 if not hl else 1.45), (0.0 if not hl else -0.6, 1.0, 1.6 if not hl else 1.35),
           lens=30 if not hl else 36, fokus=4.4 if not hl else 2.6, blende=2.8)

def s14(sc, t, nr):  # Eli malt Brille aufs Glas – Bubbles schwimmt dahinter raus
    zimmer(sc)
    tisch(0, 2.0)
    d = dauer(nr); fertig = t > d * 0.45
    glas_kugel((0, 1.9, 1.32), t=t, brille_drauf=fertig, fisch_dx=0.0 if not fertig else 0.17 * ease((t - d * 0.6) / 0.5))
    figur("eli", (0.9, 2.9, 0), mund(nr, t, "grin") if not fertig else ("grin" if t < d * 0.6 else "worried"), yaw=150,
          arm_r=(-70 + 10 * math.sin(t * 14) * (not fertig), 0, 0))
    if not fertig:
        cyl((0.3, 1.62, 1.45), 0.025, 0.3, "#151515", rot=(math.radians(60), 0, 0), verts=8)
    kamera(sc, (0.0, 0.55, 1.4), (0.05, 1.9, 1.36), lens=34, fokus=1.35, blende=2.4)

def s15(sc, t, nr):  # Eli mit Bos Katze im Arm, Granny blinzelt: „Eli, why are you holding Bo?“ – Bo dahinter
    strasse(sc, 5)
    figur("eli", (0, 1.0, 0), "smile" if t < dauer(nr) * 0.4 else "worried", yaw=10, **HALT)
    katze(welt((0, 1.0, 0), 10, (0, -0.7, 0.92)), yaw=10, s=0.9, t=t)
    d = dauer(nr); spricht = t > d * 0.4
    figur("granny", (2.0, -0.6, 0), mund(nr, t, "worried") if spricht else "worried", yaw=-60, head_tilt=8 * math.sin(t * 1.5))
    figur("bo", (-1.8, 2.6, 0), "grin", yaw=20, arm_r=(0, -40, 0))
    k = ease((t - d * 0.4) / 0.5)
    kamera(sc, (lerp(-1.6, -0.9, k), -3.6, 1.8), (lerp(0.3, 1.2, k), 0.6, 1.6), lens=30, fokus=4.4, blende=3)

def reihe(t, gesicht=None, ohne=(), extra=None):
    """Kalenderfoto-Reihe auf dem Markt (Blick nach -y, Granny + Kamera vorne)."""
    for i, (w, x, a) in enumerate(REIHE):
        if w in ohne: continue
        g = gesicht(i, w) if callable(gesicht) else (gesicht or "smile")
        if a == "glas":
            figur(w, (x, 1.0, 0), g, yaw=0, **HALT); glas_kugel(welt((x, 1.0, 0), 0, HALT_P), t=t)
        elif a == "rucksack":
            time_t[0] = t; r = figur(w, (x, 1.0, 0), g, yaw=0); rucksack(r)
        else:
            figur(w, (x, 1.0, 0), g, yaw=0, head_tilt=3 * math.sin(t * 2 + i))
            if a: tier_bei(w, a, x, 1.0, 0, t, i)

def s16(sc, t, nr):  # Freitag 10 Uhr: ganze Stadt in einer Reihe, Granny an der Kamera
    markt(sc)
    reihe(t)
    for i, (w, x) in enumerate((("kid2", -5.4), ("doc", -2.8), ("mayor", 3.4), ("kid1", 5.6))):
        figur(w, (x, 3.0, 0.4), "smile", yaw=0)
    box((0, 3.0, 0.2), (14, 1.6, 0.4), "#9A6A44", bevel=0.03, tex="holz")
    figur("granny", (0.6, -5.6, 0), "smile", yaw=160); stativkamera(0.0, -4.6, yaw=180)
    k = ease(t / dauer(nr))
    kamera(sc, (lerp(-3.0, 0.5, k), -11.5, 3.0), (0.0, 1.0, 1.8), lens=24, fokus=12, blende=6)

def s17(sc, t, nr):  # Eli versteckt das Glas hinter dem Rücken; Lilys Rucksack wackelt
    markt(sc)
    figur("eli", (0.0, 1.0, 0), "worried", yaw=0, arm_l=(40, 15, 0), arm_r=(40, -15, 0))
    glas_kugel((0.0, 1.55, 1.0), t=t, r=0.32)
    time_t[0] = t
    r = figur("lily", (1.4, 1.0, 0), "smile", yaw=-10)
    d = dauer(nr); rucksack(r, wackel=1.0 if t > d * 0.6 else 0.0)
    figur("bo", (-1.5, 1.2, 0), "smile", yaw=10); katze((-2.3, 0.8, 0), yaw=10, t=t)
    k = ease(t / d)
    kamera(sc, (lerp(-1.5, 2.6, k), 5.2, 1.9), (lerp(0.0, 1.3, k), 1.0, 1.3), lens=30, fokus=4.4, blende=2.6)

def s18(sc, t, nr):  # Katze sieht den Fisch – große Augen – springt
    markt(sc)
    d = dauer(nr); ts = d * 0.5
    figur("eli", (0.0, 1.0, 0), "worried", yaw=0, arm_l=(40, 15, 0), arm_r=(40, -15, 0))
    glas_kugel((0.0, 1.55, 1.0), t=t, r=0.32)
    figur("bo", (-1.5, 1.2, 0), "smile" if t < ts else "o", yaw=10)
    if t < ts:
        katze((-1.4, 1.8, 0), yaw=-110, t=t, augen_gross=True, schwanz=t * 8)
        kamera(sc, (-2.6, 2.6, 0.6), (-0.6, 1.6, 0.8), lens=30, fokus=2.6, blende=2.2)
    else:
        u = ease((t - ts) / 0.5)
        katze((lerp(-1.4, -0.3, u), lerp(1.8, 1.6, u), 1.2 * math.sin(u * math.pi * 0.85)), yaw=-110, t=t, sprung=1.0, augen_gross=True)
        dx, dz = wackel(t, 0.05)
        kamera(sc, (-1.2 + dx, 4.6, 1.6 + dz), (-0.4, 1.4, 1.0), lens=26, fokus=3.4, blende=3)

def s19(sc, t, nr):  # Glas fliegt hoch, Bubbles landet in Lilys Händen
    markt(sc)
    d = dauer(nr)
    figur("eli", (0.0, 1.0, 0), "schock", yaw=0, arm_l=(0, 140, 0), arm_r=(0, -140, 0))
    k = ease(t / (d * 0.75))
    lily_halt = k > 0.6
    figur("lily", (1.4, 1.0, 0), "o" if not lily_halt else "schock", yaw=-10, **(HALT if lily_halt else {}))
    gx, gy = lerp(0.0, 1.0, k), lerp(1.3, 0.6, k); gz = 1.2 + 3.2 * math.sin(k * math.pi * 0.9)
    if k < 0.85:
        glas_kugel((gx - 0.5, gy, gz + 0.3), t=t, r=0.32, fisch_an=False, wasser=False)
        fisch((gx, gy, gz), yaw=t * 400 if k < 0.95 else 0, s=1.0, t=t)
        for i in range(8):
            a = i / 8 * 6.283; _kugel((gx + 0.4 * math.cos(a) * k, gy, gz + 0.3 * math.sin(a) * k), 0.05, "#9AD8FF", rough=0.1, tex="glatt", seg=8)
    else:
        p = welt((1.4, 1.0, 0), -10, HALT_P)
        fisch((p[0], p[1] - 0.05, p[2] + 0.12), yaw=0, s=1.0, t=t)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.32, location=(2.6, 0.2, 0.32)); bpy.context.object.data.materials.append(glasmat())
    kamera(sc, (0.6, -4.6, 1.8 + 0.5 * math.sin(k * math.pi)), (0.7, 1.0, 1.6 + 1.6 * math.sin(k * math.pi)), lens=24, fokus=5.0, blende=3.5)

def s20(sc, t, nr):  # Alle starren. Lilys Haare – Fisch-Haare. Lilys Gesicht – Fischgesicht.
    markt(sc)
    d = dauer(nr)
    p = welt((1.4, 1.0, 0), 0, HALT_P)
    time_t[0] = t
    r = figur("lily", (1.4, 1.0, 0), "o", yaw=0, arm_l=(-110, 12, 0), arm_r=(-110, -12, 0))
    rucksack(r)
    fisch((1.4, 0.32, 2.35), yaw=0, s=1.0, t=t)
    if t < d * 0.3:
        for i, (w, x) in enumerate((("granny", -3.2), ("baker", -1.6), ("mailman", 4.4), ("bo", 5.8))):
            figur(w, (x, -0.6, 0), "schock", yaw=180 + (20 if x < 0 else -20))
        kamera(sc, (1.4, -6.5, 2.2), (1.4, 0.6, 2.0), lens=24, fokus=7, blende=4)
    else:
        k = ease((t - d * 0.3) / (d * 0.6))
        kamera(sc, (lerp(1.0, 1.85, k), -0.9, 2.3), (lerp(1.05, 1.75, k), 0.6, 2.3), lens=34, fokus=1.5, blende=2.2)

def s21(sc, t, nr):  # Lily wird knallrot – Rucksack geht auf
    markt(sc)
    d = dauer(nr)
    rot = ease(t / (d * 0.4))
    alt = blockwelt.FIG["lily"]["skin"]; blockwelt.FIG["lily"]["skin"] = mixfarbe("#F3CDB0", "#F06A6A", rot)
    time_t[0] = t
    r = figur("lily", (0, 1.0, 0), "worried", yaw=-20 if t < d * 0.5 else 30, arm_l=(-110, 12, 0), arm_r=(-110, -12, 0))
    blockwelt.FIG["lily"]["skin"] = alt
    fisch((welt((0, 1.0, 0), -20 if t < d * 0.5 else 30, (0, -0.68, 2.35))), yaw=0, t=t)
    auf = ease((t - d * 0.55) / 0.3)
    rucksack(r, wackel=1.0 if t > d * 0.35 else 0.0, offen=auf)
    if t < d * 0.5:
        kamera(sc, (0.3, -2.4, 2.4), (0.0, 1.0, 2.3), lens=34, fokus=3.4, blende=2.4)
    else:
        kamera(sc, (-1.8, 3.6, 2.4), (0.0, 1.4, 1.8), lens=30, fokus=3.4, blende=2.6)

def s22(sc, t, nr):  # Hamster klettert raus: Stachelhaare, Brille, oranger Hoodie
    markt(sc)
    d = dauer(nr)
    time_t[0] = t
    r = figur("lily", (0, 1.0, 0), "o", yaw=0, **HALT)
    fisch(welt((0, 1.0, 0), 0, (0, -0.85, 1.45)), yaw=0, t=t)
    rucksack(r, offen=1.0)
    k = ease(t / (d * 0.5))
    hp = welt((0, 1.0, 0), 0, (lerp(0.1, 0.6, k), lerp(0.55, 0.05, k), lerp(1.95, 2.02, k) + 0.25 * math.sin(k * math.pi)))
    hamster(hp, yaw=lerp(160, 0, ease((t - d * 0.3) / 0.5)), s=0.9, t=t, winken=1.0 if t > d * 0.72 else 0.0)
    zk = ease((t - d * 0.4) / 0.6)
    kamera(sc, (lerp(1.6, 0.6, zk), lerp(3.0, -1.9, zk), 2.5), (lerp(0.3, 0.45, zk), lerp(0.9, 0.8, zk), 2.25), lens=32, fokus=lerp(2.4, 2.8, zk), blende=2.4)

def s23(sc, t, nr):  # Ganze Stadt keucht – dann Eli und Hamster nebeneinander
    markt(sc)
    d = dauer(nr)
    if t < d * 0.4:
        reihe(t, gesicht="schock", ohne=("eli",))
        figur("eli", (0.6, 1.0, 0), "schock", yaw=0)
        hamster(welt((2.2, 1.0, 0), 0, (0.55, 0.15, 2.0)), yaw=0, s=0.9, t=t)
        kamera(sc, (0.0, -10.5, 2.6), (0.0, 1.0, 1.8), lens=24, fokus=11, blende=5)
    else:
        figur("eli", (0.0, 1.0, 0), "schock", yaw=15)
        time_t[0] = t
        r = figur("lily", (1.4, 1.0, 0), "worried", yaw=-30)
        hamster(welt((1.4, 1.0, 0), -30, (0.55, 0.15, 2.0)), yaw=-30, s=0.9, t=t, mund_auf=True)
        kamera(sc, (0.95, -2.7, 2.5), (0.95, 1.0, 2.35), lens=26, fokus=3.6, blende=2.8)

def s24(sc, t, nr):  # Lily flüstert: „The pet shop. They mixed them up.“
    markt(sc)
    time_t[0] = t
    figur("eli", (-0.4, 1.0, 0), "o", yaw=40)
    r = figur("lily", (0.6, 0.9, 0), mund(nr, t, "worried"), yaw=-40, arm_l=(-110, 12, 0), arm_r=(-60, 0, 0))
    rucksack(r, offen=1.0)
    fisch(welt((0.6, 0.9, 0), -40, (-0.4, -0.68, 2.3)), yaw=-40, t=t)
    hamster(welt((0.6, 0.9, 0), -40, (0.55, 0.15, 2.0)), yaw=-40, s=0.9, t=t)
    kamera(sc, (0.6, -2.6, 2.3), (0.1, 1.0, 2.3), lens=30, fokus=3.4, blende=2.4)

def s25(sc, t, nr):  # Tausch: Hamster zu Eli, Fisch zu Lily
    markt(sc)
    d = dauer(nr)
    k = ease((t - d * 0.3) / (d * 0.5))
    figur("eli", (-0.6, 1.0, 0), "smile" if k > 0.9 else "o", yaw=45, arm_l=(-80, 0, 0), arm_r=(-80, 0, 0))
    r = figur("lily", (0.6, 1.0, 0), "smile", yaw=-45, arm_l=(-80, 0, 0), arm_r=(-80, 0, 0))
    a = (-0.05, 0.35, 1.45); b = (0.05, 0.35, 1.45)
    hamster((lerp(b[0] + 0.1, a[0] - 0.2, k), lerp(0.45, 0.4, k), 1.3 + 0.35 * math.sin(k * math.pi)), yaw=lerp(-45, 45, k) + 180 * 0, s=0.85, t=t)
    glas_kugel((lerp(a[0] - 0.2, b[0] + 0.2, k), lerp(0.2, 0.25, k), 1.55 + 0.35 * math.sin(k * math.pi)), r=0.3, t=t)
    kamera(sc, (0.0, -2.4, 1.9), (0.0, 0.6, 1.6), lens=30, fokus=2.8, blende=2.6)

def s26(sc, t, nr):  # Klick! Blitz – Kalenderfoto. Bo zeigt auf die Katze.
    markt(sc)
    d = dauer(nr)
    REIHE2 = [("granny", -6.6, "pudel"), ("baker", -4.2, "hund"), ("mailman", -1.6, "papagei"), ("bo", 4.6, "katze"), ("kid1", 6.8, None)]
    for i, (w, x, a) in enumerate(REIHE2):
        if w == "bo" and t > d * 0.45:
            figur(w, (x, 1.0, 0), "worried", yaw=20, arm_r=(-90, -30, 0))
        else:
            figur(w, (x, 1.0, 0), "grin", yaw=0)
        if a: tier_bei(w, a, x, 1.0, 0, t, i)
    figur("eli", (0.4, 1.0, 0), "grin", yaw=0, **HALT); hamster(welt((0.4, 1.0, 0), 0, (0, -0.78, 1.1)), yaw=0, s=0.85, t=t)
    figur("lily", (1.9, 1.0, 0), "grin", yaw=0, **HALT); glas_kugel(welt((1.9, 1.0, 0), 0, HALT_P), t=t)
    topf_kaputt(5.6, 0.4)
    bl = max(0.0, 1.0 - t * 3.5)
    stativkamera(-2.8, -4.6, yaw=200, blitz=bl)
    if t < d * 0.45:
        kamera(sc, (0.6, -8.0, 2.2), (0.6, 1.0, 1.8), lens=24, fokus=9.0, blende=8)
    else:
        kamera(sc, (4.4, -3.6, 1.8), (5.1, 1.0, 1.3), lens=30, fokus=4.6, blende=3)

def s27(sc, t, nr):  # Papagei fliegt mit Kalendern, wirft sie in die falschen Häuser
    strasse(sc, 3)
    d = dauer(nr); x = -9 + 6.0 * t
    papagei((x, 3.0, 5.0 + 0.3 * math.sin(t * 6)), yaw=90, s=1.6, t=t, fluegel=0.5 + 0.5 * math.sin(t * 18))
    for i, t0 in enumerate((0.4, 1.0, 1.6)):
        if t > t0:
            u = t - t0; x0 = -9 + 6.0 * t0
            kalender((x0 + 2.0 * u, 3.0 + 2.5 * u, 5.0 - 4.5 * u * u), rot=(u * 5, u * 3, 0), s=1.0)
    briefkasten(-4.0, 3.2, "#E2463C"); text3d("No. 2", (-4.0, 2.84, 1.15), 0.12, "#FFFFFF")
    kamera(sc, (x - 0.6, -2.0, 4.2), (x, 3.0, 4.2), lens=28, fokus=5.0, blende=5)

def s28(sc, t, nr):  # wie Szene 1 – jetzt Eli mit Hamster, Lily mit Fischglas
    strasse(sc)
    for i, (w, x, y, a) in enumerate(PAARE):
        yaw = (-1 if x > 0 else 1) * 12
        figur(w, (x, y, 0), "smile", yaw=yaw, head_tilt=4 * math.sin(t * 2 + i))
        tier_bei(w, a, x, y, yaw, t, i)
    figur("eli", (-0.6, 0.4, 0), mund(nr, t, "grin"), yaw=10)
    hamster(welt((-0.6, 0.4, 0), 10, (0.55, 0.15, 2.0)), yaw=10, s=0.9, t=t)
    figur("lily", (0.9, 0.6, 0), "grin", yaw=-10, **HALT); glas_kugel(welt((0.9, 0.6, 0), -10, HALT_P), t=t)
    k = ease(t / 2.8)
    kamera(sc, (0.3, -5.5 - 9 * k, 2.4 + 0.6 * k), (0.1, 1.2, 1.9), lens=30, fokus=6 + 9 * k, blende=5)

def s29(sc, t, nr):  # Eli Junior auf Elis Kopf, beide dribbeln; Lily lacht. Huss.
    platz(5); himmel2(sc)
    bz, ar = dribbel(t, 2.6)
    ez = 0.04 * abs(math.sin(t * 8))
    figur("eli", (0, 0.4, ez), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0), leg_l=(-15, 0, 0), leg_r=(15, 0, 0))
    ball(0.55, -0.35, bz)
    hp = welt((0, 0.4, ez), -15, (0.0, 0.05, 2.62))
    hamster(hp, yaw=-15, s=0.55, t=t, winken=0.0)
    ball(hp[0] + 0.2, hp[1] - 0.15, hp[2] + 0.12 + 0.25 * abs(math.cos((t * 2.6 % 1) * math.pi)), r=0.05)
    figur("lily", (1.9, 1.6, 0), lach(t), yaw=-40, **HALT); glas_kugel(welt((1.9, 1.6, 0), -40, HALT_P), t=t)
    dx, dz = wackel(t, 0.03)
    kamera(sc, (0.9 + dx, -4.4, 2.2 + dz), (0.6, 0.6, 1.9), lens=32, fokus=4.8, blende=2.4)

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
