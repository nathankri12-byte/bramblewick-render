"""Folge 15 – „Everybody's words fall out of their mouth… except mine“. 30-fps-Animation in Blender (Look A).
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

# ---------------- Wörter als echte Buchstaben
_SM = {}
def stilmat(stil, i=0):
    if stil == "wolle":
        return mat(("#E86AA0", "#8A5AD0", "#3FB0A0", "#F2A23A")[i % 4], 0.95, tex="streifen")
    if stil == "gold":
        _SM = blockwelt._M
        if "gold" not in _SM:
            m = bpy.data.materials.new("gold"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = lin("#F2C040"); b.inputs["Metallic"].default_value = 1.0
            b.inputs["Roughness"].default_value = 0.22; _SM["gold"] = m
        return _SM["gold"]
    if stil == "brot": return mat("#D99A4E", 0.75, tex="fein")
    if stil == "ziegel": return mat("#8E8E98", 0.9, tex="stein")
    if stil == "eli": return mat("#FF8A2A", 0.4, emit=0.9)
    if stil == "kid": return mat("#E2463C", 0.45)
    return mat("#FFFFFF", 0.5)

def buchstabe(ch, loc, s, stil, i=0, rot=(0, 0, 0), yaw=0.0):
    """Ein Buchstabe, steht aufrecht und schaut nach -y (yaw dreht ihn). rot = zusätzliche Kippung (Grad)."""
    o = text3d(ch, loc, s, "#FFFFFF", rot=(90 + rot[0], rot[1], yaw + rot[2]), extrude=s * 0.13)
    o.data.materials[0] = stilmat(stil, i)
    o.data.bevel_depth = s * 0.015
    return o

def wort(txt, mitte, s, stil, yaw=0.0, abst=0.68, z_fn=None, rot_fn=None, xy_fn=None):
    """Ganzes Wort. z_fn(i) -> z oder None (noch nicht da); rot_fn(i) -> Kippung; xy_fn(i) -> (dx, dy) Zusatz."""
    n = len(txt); w = s * abst
    for i, ch in enumerate(txt):
        if ch == " ": continue
        z = mitte[2] if z_fn is None else z_fn(i)
        if z is None: continue
        p = welt((mitte[0], mitte[1], 0), yaw, ((i - (n - 1) / 2) * w, 0, 0))
        if xy_fn: dx, dy = xy_fn(i); p = (p[0] + dx, p[1] + dy, 0)
        buchstabe(ch, (p[0], p[1], z), s, stil, i, rot_fn(i) if rot_fn else (0, 0, 0), yaw)

def boden_z(s): return s * 0.36

def faellt(t, t0, z0, s, g=11.0, zboden=0.0):
    """Fallender Buchstabe: z oder None vor dem Start."""
    u = t - t0
    if u < 0: return None
    z = z0 - 0.5 * g * u * u
    zb = boden_z(s) + zboden
    if z > zb: return z
    ua = math.sqrt(2 * (z0 - zb) / g); hop = max(0.0, 0.25 * math.sin((u - ua) * 9) * math.exp(-(u - ua) * 6))
    return zb + abs(hop)

def schwebt(t, t0, z0, v=1.6):
    u = t - t0
    if u < 0: return None
    return z0 + v * u + 0.5 * u * u

def spricht_fallend(txt, pos, yaw, t, t0, s, stil, vor=0.9, gap=0.07, g=11.0, kipp=True):
    """Wort kommt aus dem Mund (Buchstabe für Buchstabe) und fällt vor der Figur zu Boden."""
    m = welt(pos, yaw, (0, -vor, 0)); z0 = mundpos(pos, yaw)[2]
    wort(txt, (m[0], m[1], 0), s, stil, yaw=yaw, z_fn=lambda i: faellt(t, t0 + i * gap, z0, s, g, pos[2]),
         rot_fn=(lambda i: (8 * math.sin(i * 2.3), 0, 10 * math.sin(i * 1.7))) if kipp else None)

def spricht_schwebend(txt, pos, yaw, t, t0, s, v=1.6, gap=0.07, vor=0.7, sway=0.15):
    m = welt(pos, yaw, (0, -vor, 0)); z0 = mundpos(pos, yaw)[2]
    wort(txt, (m[0], m[1], 0), s, "eli", yaw=yaw, z_fn=lambda i: schwebt(t, t0 + i * gap, z0, v),
         rot_fn=lambda i: (0, 6 * math.sin(t * 3 + i), 0), xy_fn=lambda i: (sway * math.sin(t * 2.2 + i * 0.9), 0))

def liegt(txt, mitte, s, stil, yaw=0.0, seed=1):
    r = random.Random(seed)
    rr = [(r.uniform(-12, 12), r.uniform(-10, 10), r.uniform(-14, 14)) for _ in txt]
    wort(txt, (mitte[0], mitte[1], boden_z(s)), s, stil, yaw=yaw, rot_fn=lambda i: rr[i])

# ---------------- Requisiten / Orte
def strasse(sc, seed=3):
    stadt2(seed); himmel2(sc)

TX, TY, TH = 0.0, 14.0, 22.0      # Uhrturm

def uhr_zeiger(x, y, z, h, m, r=1.3):
    for wink, L, d in ((h * 30 + m * 0.5, r * 0.55, 0.16), (m * 6, r * 0.85, 0.1)):
        a = math.radians(wink)
        box((x + math.sin(a) * L / 2, y - 0.1, z + math.cos(a) * L / 2), (d, 0.06, L), "#2A2420", bevel=0.01, rot=(0, a, 0))

def hahn(x, y, z, s=1.0):
    cyl((x, y, z - 0.6 * s), 0.05 * s, 1.4 * s, "#3A3A44", verts=8)
    _kugel((x, y, z + 0.2 * s), 0.35 * s, "#2A2A30", sc=(1.3, 0.4, 1.0), rough=0.4)
    _kugel((x - 0.35 * s, y, z + 0.55 * s), 0.18 * s, "#2A2A30", sc=(1, 0.5, 1), rough=0.4)
    cone((x + 0.5 * s, y, z + 0.5 * s), 0.25 * s, 0.6 * s, "#2A2A30", rot=(0, math.radians(-30), 0), verts=4)
    box((x - 0.4 * s, y, z + 0.75 * s), (0.12 * s, 0.05, 0.14 * s), "#C83A3A", bevel=0.01)

STAPEL_W = ["HUSS", "HUSS", "HUSS", "HUSS", "HI", "OK", "HUSS", "NO", "YES", "WHY", "HUSS", "HUSS", "FOUR", "HI", "WOW",
            "HUSS", "OOPS", "HUSS", "HELLO", "HUSS", "HUSS", "MOM", "HUSS", "LOL", "HUSS"]

def stapel(n=160, seed=7):
    """Dreizehn Jahre Elis Wörter, festgeklebt rund um Dach und Hahn."""
    r = random.Random(seed); buch = "".join(STAPEL_W)
    for i in range(n):
        a = r.uniform(0, 6.283); hgt = r.uniform(0, 1)
        rad = 3.0 * (1 - hgt) + 0.6 + r.uniform(-0.2, 0.5)
        x = TX + rad * math.cos(a); y = TY + rad * math.sin(a); z = TH + 0.4 + hgt * 4.6
        buchstabe(buch[i % len(buch)], (x, y, z), r.uniform(0.45, 0.85), "eli", i,
                  rot=(r.uniform(-30, 30), r.uniform(-40, 40), r.uniform(-30, 30)), yaw=math.degrees(a) + 90)
    for j, w in enumerate(("HUSS", "HUSS", "HUSS")):   # gut lesbar vorne
        wort(w, (TX - 1.2 + j * 1.2, TY - 2.7 - 0.15 * j, TH + 1.2 + 0.9 * j), 0.55, "eli", yaw=0, rot_fn=lambda i: (0, 8 * math.sin(i + j), 0))

def turm(uhr=(10, 10), mit_stapel=False, aufgeben=False, geburtstag=False, taube_mitte=False, hahn_an=True):
    x, y, h = TX, TY, TH
    box((x, y, h / 2), (4.0, 4.0, h), "#D8C29A", bevel=0.06, tex="ziegel")
    for zz in (4.0, 11.0, h - 0.2): box((x, y, zz), (4.4, 4.4, 0.35), "#BFA77E", bevel=0.05)
    box((x, y - 2.03, 1.3), (1.4, 0.12, 2.6), "#6B4A36", bevel=0.05, tex="holz")
    for zz in (7.0, 13.5): box((x, y - 2.04, zz), (0.8, 0.1, 1.4), "#5A7EB0", bevel=0.04, rough=0.1)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=3.1, depth=4.2, location=(x, y, h + 2.1), rotation=(0, 0, math.radians(45)))
    bpy.context.object.data.materials.append(mat("#C65A5A"))
    uz = h - 3.0
    cyl((x, y - 2.06, uz), 1.5, 0.12, "#5A4632", rot=(math.radians(90), 0, 0), verts=48)
    cyl((x, y - 2.12, uz), 1.35, 0.06, "#FCF8EB", rot=(math.radians(90), 0, 0), verts=48)
    for k in range(12):
        a = math.radians(k * 30); box((x + math.sin(a) * 1.15, y - 2.16, uz + math.cos(a) * 1.15), (0.08, 0.02, 0.22), "#2A2420", bevel=0, rot=(0, a, 0))
    uhr_zeiger(x, y - 2.08, uz, *uhr)
    if hahn_an: hahn(x, y, h + 4.9)
    if taube_mitte:   # Bänkchen für Tauben auf halber Höhe
        box((x - 0.6, y - 2.5, h / 2 - 0.3), (1.6, 0.9, 0.1), "#9A6A44", bevel=0.02, tex="holz")
        box((x - 0.6, y - 2.15, h / 2 + 0.05), (1.6, 0.1, 0.6), "#9A6A44", bevel=0.02, tex="holz")
        text3d("PIGEON REST", (x - 0.6, y - 2.22, h / 2 + 0.7), 0.16, "#2A2420")
    if mit_stapel: stapel()
    if aufgeben: wort("I GIVE UP", (x, y - 3.3, h + 0.3), 0.6, "eli", yaw=0)
    if geburtstag:
        wort("HAPPY", (x, y - 4.6, h + 3.0), 0.8, "eli", yaw=0)
        wort("BIRTHDAY,", (x, y - 4.6, h + 2.0), 0.8, "eli", yaw=0)
        wort("TOWN!", (x, y - 4.6, h + 1.1), 0.7, "eli", yaw=0)

def markt(sc, uhr=(10, 10), **kw):
    himmel2(sc)
    box((0, 0, -0.1), (70, 70, 0.2), "#B8A48E", bevel=0, rough=0.8, tex="stein")
    haus(-8.5, 12, 5.5, 7.0, "#F4B6C2", "#C65A5A"); haus(8.5, 12, 5.5, 6.4, "#BFE3D0", "#4F74BE")
    haus(-14.5, 11, 5.0, 6.0, "#FFE3A3", "#C6855A"); haus(14.5, 11, 5.0, 7.4, "#C9B8E8", "#6A4FA0")
    for x in (-19, 19): baum(x, 6.0, 1.2)
    for i in range(-8, 9):   # Wimpel
        cone((i * 1.1, 6.5, 5.6 - 0.18 * math.cos(i * 0.35)), 0.28, 0.55, ("#FF4A4A", "#FFE23A", "#3A8BFF", "#4CCB5A")[i % 4],
             rot=(math.radians(180), 0, 0), verts=3)
    for (cx, cy, cz, s) in ((-18, 60, 30, 3.0), (10, 70, 38, 3.6), (26, 60, 26, 2.6)): wolke(cx, cy, cz, s)
    turm(uhr=uhr, **kw)

def torte(x, y, yaw=0, stueck_weg=False):
    bpy.ops.object.empty_add(location=(x, y, 0)); r = bpy.context.object; r.rotation_euler = (0, 0, math.radians(yaw))
    ps = [box((0, 0, 0.45), (4.2, 2.6, 0.3), "#9A6A44", bevel=0.04, tex="holz")]
    for wx in (-1.5, 1.5):
        for wy in (-1.3, 1.3): ps.append(cyl((wx, wy, 0.3), 0.3, 0.16, "#3A3A44", rot=(math.radians(90), 0, 0), verts=16))
    ps.append(cyl((0, 0, 1.15), 1.9, 1.1, "#F59AC0", verts=48, bevel=0.06))
    ps.append(cyl((0, 0, 2.15), 1.4, 0.9, "#FFF6EA", verts=48, bevel=0.06))
    ps.append(cyl((0, 0, 2.9), 0.9, 0.6, "#F59AC0", verts=48, bevel=0.05))
    for k in range(14):
        a = k / 14 * 6.283; ps.append(_kugel((1.9 * math.cos(a), 1.9 * math.sin(a), 1.72), 0.16, "#FFFFFF", rough=0.8))
    for k in range(10):
        a = k / 10 * 6.283; ps.append(_kugel((1.4 * math.cos(a), 1.4 * math.sin(a), 2.62), 0.12, "#E8463C", rough=0.4))
    for k in range(5):
        a = k / 5 * 6.283; px, py = 0.5 * math.cos(a), 0.5 * math.sin(a)
        ps.append(cyl((px, py, 3.45), 0.05, 0.5, ("#3A8BFF", "#FFE23A", "#4CCB5A")[k % 3], verts=8))
    t = text3d("100", (0, -1.93, 1.15), 0.6, "#E8463C", extrude=0.03); ps.append(t)
    if stueck_weg: ps.append(box((1.2, -1.0, 2.1), (0.8, 0.8, 0.95), "#E9D6C0", bevel=0.02))
    for p in ps: p.parent = r
    for k in range(5):   # Flammen (nicht Kind des Empties, damit Emission einfach bleibt)
        a = k / 5 * 6.283; p = welt((x, y, 0), yaw, (0.5 * math.cos(a), 0.5 * math.sin(a), 3.8))
        _kugel(p, 0.07, "#FFC23A", sc=(1, 1, 1.6), emit=8, seg=8)
    return r

def taube(loc, yaw=0, s=1.0, t=0.0, fluegel=0.0, keucht=False, mit_y=False):
    bpy.ops.object.empty_add(location=loc); r = bpy.context.object; r.rotation_euler = (0, 0, math.radians(yaw)); r.scale = (s, s, s)
    ps = [_kugel((0, 0, 0.3), 0.22, "#9AA0B0", sc=(1, 1.3, 0.9), rough=0.7), _kugel((0, -0.25, 0.55), 0.13, "#7A8096", rough=0.7),
          _kugel((0, -0.18, 0.42), 0.12, "#6AB09A", sc=(1, 0.6, 0.7), rough=0.3),
          cone((0, -0.4, 0.53 - 0.03 * keucht), 0.04, 0.12, "#F2B23A", rot=(math.radians(100), 0, 0), verts=8)]
    for sx in (-1, 1):
        ps.append(_kugel((sx * 0.05, -0.33, 0.6), 0.03, "#FFFFFF", rough=0.3, tex="glatt", seg=10))
        ps.append(hang((sx * 0.2, 0.05, 0.42), (0.04, 0.3, 0.22), "#7A8096", (0, sx * (10 + 80 * fluegel), 0), bevel=0.02))
        ps.append(box((sx * 0.07, 0.0, 0.05), (0.03, 0.03, 0.12), "#E08A6A", bevel=0))
    ps.append(box((0, 0.33, 0.28), (0.18, 0.2, 0.05), "#7A8096", bevel=0.02, rot=(math.radians(-20), 0, 0)))
    if keucht: ps.append(box((0, -0.47, 0.48), (0.04, 0.06, 0.02), "#E07A8A", bevel=0.005))
    for p in ps: p.parent = r
    if mit_y:
        p = welt(loc, yaw, (0, -0.55 * s, 0.4 * s)); buchstabe("Y", p, 0.5, "eli", yaw=yaw)
    return r

def baeckerei(x, y):
    box((x, y, 3.0), (7.0, 4, 6.0), "#FFE3B0", bevel=0.05, tex="ziegel")
    box((x, y - 2.1, 4.6), (5.0, 0.2, 0.9), "#C65A3A", bevel=0.04)
    text3d("BAKERY", (x, y - 2.22, 4.6), 0.6, "#FFF6DC", extrude=0.02)
    for i in range(7):
        box((x - 3.0 + i, y - 2.6, 3.6), (1.0, 1.1, 0.12), "#E8463C" if i % 2 else "#FFFFFF", bevel=0.02, rot=(math.radians(-25), 0, 0))
    box((x + 1.6, y - 2.03, 1.1), (1.3, 0.12, 2.2), "#6B4A36", bevel=0.04, tex="holz")
    box((x - 1.4, y - 2.03, 1.6), (2.6, 0.1, 1.6), "#FFFFFF", bevel=0.03)
    box((x - 1.4, y - 2.08, 1.6), (2.4, 0.06, 1.4), "#FFE7B0", bevel=0.02, rough=0.15)

def zimmer(sc):
    himmel2(sc)
    box((0, 2.0, -0.1), (14, 12, 0.2), "#B88A5A", bevel=0, tex="holz")
    box((-4.6, 0, 3.0), (0.3, 12, 6.2), "#CFE8FF", bevel=0.02, tex="fein")
    # Rückwand mit offenem Fenster (Loch aus vier Teilen)
    wy = 5.3
    box((-3.6, wy, 3.0), (6.0, 0.3, 6.2), "#CFE8FF", bevel=0.02); box((5.0, wy, 3.0), (4.0, 0.3, 6.2), "#CFE8FF", bevel=0.02)
    box((1.6, wy, 0.9), (2.8, 0.3, 1.8), "#CFE8FF", bevel=0.02); box((1.6, wy, 5.15), (2.8, 0.3, 1.9), "#CFE8FF", bevel=0.02)
    for dx in (-1.4, 1.4): box((1.6 + dx, wy - 0.1, 3.0), (0.12, 0.4, 2.4), "#FFFFFF", bevel=0.02)
    box((1.6, wy - 0.25, 1.85), (3.0, 0.5, 0.12), "#FFFFFF", bevel=0.02)
    box((1.6, 9, 3), (20, 0.5, 10), "#8FCF7E", bevel=0)   # draußen: Wiese
    box((-2.2, wy - 0.18, 3.4), (2.6, 0.06, 1.6), "#2E5A44", bevel=0.02)   # Tafel
    text3d("2 + 2 = ?", (-2.2, wy - 0.22, 3.4), 0.36, "#FFFFFF")
    lampe((0, 0.5, 4.5), 250, color=(1.0, 0.92, 0.8), size=1.0)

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

def leiter_wolle(x, y, t, schlapp=1.0):
    """Gestrickte Leiter, die am Turm hochsoll und umknickt."""
    cols = ("#E86AA0", "#3FB0A0")
    for k in range(14):
        z = 0.3 + k * 0.55
        knick = schlapp * max(0, k - 3) * 9 * (1 + 0.15 * math.sin(t * 3))
        a = math.radians(min(85, knick))
        px = x + sum(0.55 * math.sin(math.radians(min(85, schlapp * max(0, j - 3) * 9))) for j in range(k))
        pz = 0.3 + sum(0.55 * math.cos(math.radians(min(85, schlapp * max(0, j - 3) * 9))) for j in range(k))
        for sx in (-0.4, 0.4): box((px, y + sx, pz), (0.12, 0.12, 0.6), cols[0], bevel=0.04, rot=(0, a, 0), rough=0.95, tex="streifen")
        box((px, y, pz), (0.1, 0.8, 0.1), cols[1], bevel=0.03, rot=(0, a, 0), rough=0.95, tex="streifen")

def schnuere(von, nach, n=1):
    """Dünne Schnur zwischen zwei Punkten."""
    v = Vector(nach) - Vector(von); L = v.length; m = (Vector(von) + Vector(nach)) / 2
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=L, location=m, vertices=6)
    o = bpy.context.object; o.rotation_euler = v.to_track_quat("Z", "Y").to_euler(); o.data.materials.append(mat("#F4F0E4", 0.8))

def podest(x, y, w=2.4, h=0.5):
    box((x, y, h / 2), (w, 1.6, h), "#C8323A", bevel=0.04)
    box((x, y - 0.81, h * 0.5), (w * 0.8, 0.02, h * 0.3), "#F2C040", bevel=0)

# Stadt am Turm (Samstag)
MENGE = [("granny", -5.2, 2.0, 15), ("baker", -3.4, 3.2, 10), ("mayor", -1.6, 2.2, 5), ("lily", 2.2, 2.6, -8),
         ("mailman", 4.0, 3.0, -12), ("kid1", 5.8, 2.0, -15), ("kid2", -6.8, 3.4, 18), ("doc", 7.4, 3.2, -18)]

def menge(gesicht="smile", ohne=(), dy=0.0):
    for i, (w, x, y, yaw) in enumerate(MENGE):
        if w in ohne: continue
        g = gesicht(i, w) if callable(gesicht) else gesicht
        figur(w, (x, y + dy, 0), g, yaw=yaw + 180 if g == "hinten" else yaw)

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):   # Straße: alle reden, Buchstaben fallen – Elis Buchstaben fliegen hoch
    strasse(sc)
    leute = [("granny", -4.2, 2.2, 15, "wolle", "HI"), ("mayor", -2.2, 3.2, 8, "gold", "OK"), ("baker", 2.2, 3.2, -8, "brot", "YUM"),
             ("bo", 4.2, 2.0, -15, "ziegel", "HEY")]
    for i, (w, x, y, yaw, st, txt) in enumerate(leute):
        figur(w, (x, y, 0), "grin" if (t + i * 0.4) % 1.6 < 0.8 else "smile", yaw=yaw, head_tilt=4 * math.sin(t * 2 + i))
        spricht_fallend(txt, (x, y, 0), yaw, t, 0.15 + i * 0.35, 0.75, st, vor=1.1)
    figur("eli", (0, 0.6, 0), mund(nr, t, "worried"), yaw=0, head_tilt=6 * math.sin(t * 2))
    spricht_schwebend("MINE", (0, 0.6, 0), 0, t, dauer(nr) * 0.6, 0.7, v=0.9, gap=0.05)
    k = ease(t / 3.0)
    kamera(sc, (0.2, -10.0 + 4.5 * k, 2.6 - 0.2 * k), (0, 1.8, 2.0), lens=24, fokus=10.5 - 4.5 * k, blende=5)

def s2(sc, t, nr):   # Huss – Eli dribbelt, bei jedem Huss steigt ein oranges HUSS auf
    platz(5); himmel2(sc)
    p = (t * 3.3) % 1.0; bz = 0.25 + 0.95 * abs(math.cos(p * math.pi)); ar = -40 - 30 * abs(math.cos(p * math.pi))
    figur("eli", (0, 0.4, 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0), head_tilt=4 * math.sin(t * 9))
    ball(0.55, -0.35, bz)
    for j, t0 in enumerate((0.0, 0.3, 0.6)):
        spricht_schwebend("HUSS", (0.3 * (j - 1), 0.4, 0), -15, t, t0, 0.28, v=2.2, gap=0.02)
    dx, dz = wackel(t, 0.04)
    kamera(sc, (0.4 + dx, -3.8, 2.1 + dz), (0.2, 0.3, 2.2), lens=32, fokus=4.0, blende=2.0)

def s3(sc, t, nr):   # kid1 sagt HELLO – Buchstaben plumpsen vor ihm auf den Boden
    strasse(sc, 7)
    figur("kid1", (0, 1.0, 0), mund(nr, t, "grin"), yaw=10)
    spricht_fallend("HELLO", (0, 1.0, 0), 10, t, 0.35, 0.42, "kid", vor=1.0, gap=0.1)
    liegt("HI", (-1.6, 0.2, 0), 0.4, "kid", yaw=20, seed=3); liegt("OK", (1.8, 0.4, 0), 0.4, "kid", yaw=-15, seed=4)
    kamera(sc, (0.6, -3.4, 1.0), (0.1, 0.4, 0.9), lens=26, fokus=3.6, blende=2.6)

def s4(sc, t, nr):   # Granny auf der Veranda, ihre Wörter sind gestrickt, überall Schals
    strasse2(80); himmel2(sc)
    veranda(0, 3.0)
    figur("granny", (-0.6, 2.8, 0.4), mund(nr, t, "grin"), yaw=10, head_tilt=4 * math.sin(t * 3))
    spricht_fallend("AND THEN", (-0.6, 2.8, 0.4), 10, t, 0.3, 0.32, "wolle", vor=0.9, gap=0.07)
    liegt("TEA", (1.6, 2.4, 0.4), 0.34, "wolle", yaw=-10, seed=5)
    d = dauer(nr); k = ease(t / d)
    kamera(sc, (lerp(1.2, 0.6, k), lerp(-4.0, -2.8, k), 1.9), (lerp(0.3, 0.0, k), 2.6, 1.6), lens=28, fokus=lerp(6.6, 5.4, k), blende=3)

def s5(sc, t, nr):   # Bürgermeister: drei goldene Wörter pro Tag, schwer
    strasse(sc, 4)
    podest(0, 2.0)
    pos = (0, 2.0, 0.5)
    figur("mayor", pos, mund(nr, t, "smile"), yaw=0)
    d = dauer(nr)
    for j, (w, t0) in enumerate((("GOOD", d * 0.5), ("MORNING", d * 0.66), ("EVERYONE", d * 0.82))):
        m = welt((0, 2.0, 0), 0, (0, -1.4 - j * 0.7, 0)); z0 = 2.7
        wort(w, (m[0], m[1], 0), 0.32, "gold", z_fn=lambda i, t0=t0: faellt(t, t0, z0, 0.32, 16),
             rot_fn=lambda i: (0, 0, 4 * math.sin(i)))
    text3d("3 WORDS A DAY", (0, 1.15, 0.28), 0.12, "#F2C040")
    kamera(sc, (0.3, -3.6, 1.7), (0.0, 0.8, 1.6), lens=26, fokus=4.4, blende=3)

def s6(sc, t, nr):   # Bäcker sagt HELLO aus Brot – Kundin beißt ins O
    strasse2(80); himmel2(sc)
    baeckerei(0, 7.5)
    figur("baker", (-0.8, 4.4, 0), mund(nr, t, "grin"), yaw=20)
    d = dauer(nr)
    liegt("ELLO", (-0.35, 3.0, 0), 0.4, "brot", yaw=20, seed=6)
    k = ease((t - d * 0.4) / (d * 0.4))
    figur("kid2", (1.3, 3.0, 0), "grin" if (t > d * 0.75 and t % 0.4 < 0.2) else "smile", yaw=-60, arm_r=(-70 * k, 0, 0))
    hand = welt((1.3, 3.0, 0), -60, (0.75, -0.55 * k, 1.3 + 0.6 * k))
    buchstabe("H", (lerp(-1.0, hand[0], k), lerp(3.25, hand[1], k), lerp(0.14, hand[2], k)), 0.4, "brot", rot=(0, 0, 20 - 80 * k))
    kamera(sc, (0.6, -1.6, 1.5), (0.2, 3.4, 1.2), lens=26, fokus=4.8, blende=3)

def s7(sc, t, nr):   # Bo: Ziegel-Wörter, falsch geschrieben (HELO)
    strasse(sc, 6)
    figur("bo", (0, 1.4, 0), mund(nr, t, "grin"), yaw=0, arm_r=(-20, 0, 0))
    d = dauer(nr)
    spricht_fallend("HELO", (0, 1.4, 0), 0, t, 0.15, 0.55, "ziegel", vor=1.1, gap=0.08, g=16)
    liegt("FRENS", (1.2, -0.6, 0), 0.4, "ziegel", yaw=-20, seed=8)
    dx, dz = wackel(t, 0.06 * max(0, 1 - abs(t - 0.75) * 3))
    kamera(sc, (0.5 + dx, -3.6, 1.4 + dz), (0.1, 0.4, 1.1), lens=26, fokus=3.6, blende=2.8)

def s8(sc, t, nr):   # Vogelperspektive: die Straße voller Buchstaben, alle schauen nach unten
    strasse(sc, 2)
    r = random.Random(11)
    for i in range(14):
        st = r.choice(("wolle", "brot", "ziegel", "kid", "gold")); rz = r.uniform(-40, 40)
        wort(r.choice(("HI", "YES", "NO", "WOW", "OK", "THANKS")), (r.uniform(-6, 6), r.uniform(-3.0, 3.5), 0.06), 0.75, st, yaw=rz,
             rot_fn=lambda i: (-90, 0, 0))
    for i, (w, x, y) in enumerate((("granny", -3.5, 1.5), ("baker", 2.5, 2.4), ("mailman", -0.5, -2.2), ("bo", 4.5, -0.8), ("kid1", -5.5, -1.2))):
        figur(w, (x, y, 0), "smile", yaw=20 * math.sin(i * 2), head_tilt=0)
    d = dauer(nr); k = ease(t / d)
    kamera(sc, (0.0, lerp(-5.0, -1.5, k), lerp(9.0, 12.0, k)), (0.0, 0.6, 0.0), lens=24, fokus=lerp(10.3, 12.1, k), blende=8)

def s9(sc, t, nr):   # Eli: seine Wörter fliegen hoch, Kamera schaut hinterher
    strasse(sc)
    figur("eli", (0, 1.0, 0), mund(nr, t, "smile"), yaw=0, head_tilt=3 * math.sin(t * 2))
    spricht_schwebend("HI", (0, 1.0, 0), 0, t, 0.1, 0.45, v=1.2)
    spricht_schwebend("UP", (0.2, 1.0, 0), 0, t, 1.0, 0.45, v=1.4)
    d = dauer(nr); k = ease((t - 0.6) / (d - 0.6))
    kamera(sc, (0.3, -3.2, 1.8), (0.0, 1.0, lerp(2.2, 6.5, k)), lens=26, fokus=3.8, blende=3)

def s10(sc, t, nr):  # Klassenzimmer: Elis Antwort FOUR schwebt aus dem Fenster, Lehrer schaut ratlos
    zimmer(sc)
    tisch(0.8, 2.9, 1.6, 1.0, 0.9)
    figur("eli", (0.8, 3.6, 0), mund(nr, t, "grin"), yaw=-15, arm_r=(-150, 0, 0) if t < 1.0 else (0, 0, 0))
    d = dauer(nr); t0 = 0.3
    u = max(0.0, t - t0); kz = ease(u / 0.9); ky = ease((u - 0.6) / 1.6)
    if t > t0:
        wort("FOUR", (lerp(0.6, 1.6, ky), lerp(2.9, 7.5, ky), lerp(2.3, 3.4, kz) + 0.2 * ky), 0.45, "eli", yaw=-15,
             rot_fn=lambda i: (0, 6 * math.sin(t * 3 + i), 0))
    figur("doc", (-1.2, 1.7, 0), "worried" if t > d * 0.55 else "smile", yaw=125, head_tilt=8 * math.sin(t * 1.5))
    kamera(sc, (0.0, -2.2, 2.1), (0.2, 3.4, 2.4), lens=22, fokus=5.4, blende=4)

def s11(sc, t, nr):  # Bäcker rollt eine Torte so groß wie ein Auto auf den Platz
    markt(sc)
    d = dauer(nr); k = ease(t / (d * 0.7))
    x = lerp(-9.0, 0.0, k)
    figur("baker", (x - 3.0, 1.0, 0), mund(nr, t, "grin"), yaw=-90, **(lauf(t, 1.6, 25) if k < 0.98 else {}), )
    torte(x, 1.0)
    auto(4.8, 1.2, "#3A7BE0", rot=0)
    for i, (w, xx) in enumerate((("kid1", 6.5), ("granny", -6.0))):
        figur(w, (xx, -1.5, 0), "o", yaw=180 + 30 * (1 if xx > 0 else -1))
    kamera(sc, (lerp(-3.0, 0.8, k), -10.5, 2.6), (lerp(-4.0, 0.8, k), 1.0, 2.0), lens=26, fokus=11.5, blende=5)

def s12(sc, t, nr):  # „Saturday, noon, the town turns one hundred.“ – Brot-Buchstaben
    markt(sc)
    torte(1.8, 1.4)
    figur("baker", (-1.2, 0.8, 0), mund(nr, t, "grin"), yaw=20, arm_r=(-120, -20, 0))
    spricht_fallend("SATURDAY", (-1.2, 0.8, 0), 20, t, 0.2, 0.3, "brot", vor=0.9, gap=0.05)
    spricht_fallend("NOON", (-1.2, 0.8, 0), 20, t, 0.85, 0.36, "brot", vor=1.7, gap=0.06)
    kamera(sc, (0.4, -4.4, 1.9), (0.2, 1.0, 1.7), lens=26, fokus=4.8, blende=3)

def s13(sc, t, nr):  # Bäcker zeigt zum Turm – Kamera kippt hoch bis zur Spitze
    markt(sc)
    torte(1.8, 1.4)
    figur("baker", (-1.2, 0.8, 0), mund(nr, t, "grin"), yaw=-150, arm_r=(-160, 0, 0))
    d = dauer(nr); k = ease((t - d * 0.25) / (d * 0.65))
    kamera(sc, (lerp(-1.0, 0.0, k), lerp(-5.0, -9.0, k), lerp(1.9, 2.0, k)), (lerp(-0.6, 0.0, k), lerp(1.0, TY, k), lerp(1.9, TH + 2.5, k)),
           lens=lerp(26, 22, k), fokus=lerp(5.8, 26, k), blende=lerp(3, 8, k))

def s14(sc, t, nr):  # Turm so hoch – Tauben machen auf halber Höhe Pause
    markt(sc, taube_mitte=True)
    d = dauer(nr); k = ease(t / d)
    for i, dx in enumerate((-1.1, -0.4, 0.2)):
        taube((TX - 0.6 + dx, TY - 2.55, TH / 2 - 0.25), yaw=0, s=0.9, t=t, keucht=True, fluegel=0.3 * (1 + math.sin(t * 6 + i)))
    taube((TX + 1.8 + 0.4 * math.sin(t * 3), TY - 3.4, TH / 2 - 1.0 + 0.6 * t), yaw=-30, s=0.9, t=t, fluegel=0.5 + 0.5 * math.sin(t * 20))
    kamera(sc, (lerp(-1.0, -0.6, k), lerp(-4.0, 6.5, k), lerp(4.0, TH / 2 + 0.6, k)), (TX - 0.6, TY - 2.4, lerp(14.0, TH / 2, k)),
           lens=26, fokus=lerp(19, 5.2, k), blende=lerp(5, 2.8, k))

def s15(sc, t, nr):  # Grannys Strickleiter knickt um; Bürgermeister: goldenes Wort auf den Fuß
    markt(sc)
    d = dauer(nr)
    if t < d * 0.45:
        figur("granny", (-2.2, 9.6, 0), "worried", yaw=-30)
        leiter_wolle(-0.6, TY - 2.6, t, schlapp=ease(t / (d * 0.35)))
        kamera(sc, (-1.0, 2.6, 2.6), (-0.4, 11.0, 2.6), lens=24, fokus=8.8, blende=4)
    else:
        u = t - d * 0.45
        figur("mayor", (0, 1.0, 0), "o" if u < 0.7 else "schock", yaw=0, leg_r=(-50 if u > 0.9 else 0, 0, 0))
        wort("UP", (0.0, 0.4, 0), 0.5, "gold", z_fn=lambda i: faellt(t, d * 0.45 + 0.25 + i * 0.05, 2.6, 0.5, 16))
        kamera(sc, (0.4, -3.2, 1.5), (0.0, 0.8, 1.2), lens=26, fokus=3.8, blende=2.8)

def s16(sc, t, nr):  # Idee: Elis Wörter gehen hoch
    markt(sc)
    figur("eli", (0, 0.8, 0), mund(nr, t, "grin") if t > 0.3 else "o", yaw=0, head_tilt=-6)
    spricht_schwebend("UP", (0, 0.8, 0), 0, t, 0.75, 0.5, v=1.6)
    _kugel((0.6, 0.6, 3.1 + 0.1 * math.sin(t * 8)), 0.12, "#FFE23A", emit=6, seg=10) if t < 0.8 else None
    kamera(sc, (0.2, -2.4, 2.1), (0.0, 0.8, 2.6), lens=30, fokus=3.2, blende=2.4)

def s17(sc, t, nr):  # HAPPY BIRTHDAY fliegt hoch, Wind treibt es weg, Taube schnappt das Y
    markt(sc)
    d = dauer(nr); t0 = 0.5
    figur("eli", (0, 0.8, 0), mund(nr, t, "grin") if t < d * 0.6 else "worried", yaw=0, arm_l=(-150, 20, 0) if t < 1.4 else (0, 0, 0))
    u = max(0.0, t - t0); wind = 2.4 * max(0, u - 0.6) ** 1.6
    if t > t0:
        wort("HAPPY", (wind, 0.2, 2.6 + 1.6 * u), 0.42, "eli", rot_fn=lambda i: (0, 10 * math.sin(t * 4 + i), 0))
        wort("BIRTHDA", (wind * 1.15 - 0.15, 0.2, 2.0 + 1.6 * u), 0.42, "eli", rot_fn=lambda i: (0, 10 * math.sin(t * 4 + i), 0))
    ty = d * 0.72
    if t < ty and t > t0:
        buchstabe("Y", (wind * 1.15 + 1.45, 0.2, 2.0 + 1.6 * u), 0.42, "eli")
    if t > ty - 0.5:
        v = t - (ty - 0.5)
        taube((wind * 1.15 + 1.45 + 2.5 - 5 * min(v, 0.5) + 3 * max(0, v - 0.5), 0.6, 2.0 + 1.6 * (ty - t0) + 0.3 + 1.2 * max(0, v - 0.5)),
              yaw=-90 if v < 0.5 else 90, s=1.1, t=t, fluegel=0.5 + 0.5 * math.sin(t * 22), mit_y=v > 0.5)
    k = ease(u / 2.2)
    kamera(sc, (lerp(0.3, 1.8, k), -4.0 - 1.5 * k, lerp(1.8, 3.8, k)), (lerp(0.0, 1.6, k), 0.6, lerp(2.0, 5.6, k)), lens=24, fokus=5.0, blende=4)

def s18(sc, t, nr):  # Bo bindet Schnüre an Elis Buchstaben – wie Luftballons. „Hold on.“
    markt(sc)
    figur("eli", (-1.2, 0.8, 0), "grin", yaw=20)
    bo = (0.6, 0.8, 0)
    figur("bo", bo, mund(nr, t, "grin"), yaw=-10, arm_r=(-150, 0, 0))
    hand = welt(bo, -10, (0.75, -0.2, 3.1))
    txt = "HAPPY"
    for i, ch in enumerate(txt):
        p = (hand[0] - 1.2 + i * 0.6 + 0.12 * math.sin(t * 2 + i), hand[1], 4.6 + 0.25 * math.sin(t * 1.7 + i * 1.3))
        buchstabe(ch, p, 0.5, "eli", i, rot=(0, 6 * math.sin(t * 2 + i), 0))
        schnuere(hand, (p[0], p[1], p[2] - 0.2))
    d = dauer(nr)
    kamera(sc, (0.4, -4.6, 2.6), (0.0, 0.8, 2.9), lens=24, fokus=5.4, blende=3)

def s19(sc, t, nr):  # Bos Ziegel HOLD NO fallen auf die Schnüre – alles kracht runter
    markt(sc)
    d = dauer(nr)
    figur("eli", (-1.2, 0.8, 0), "worried" if t > 0.8 else "grin", yaw=20)
    bo = (0.6, 0.8, 0)
    figur("bo", bo, "o" if t < d * 0.5 else "schock", yaw=-10, arm_r=(-150, 0, 0) if t < 0.8 else (-40, 0, 0))
    hand = welt(bo, -10, (0.75, -0.2, 3.1))
    tf = 0.8
    wort("HOLD NO", (0.4, 0.2, 0), 0.48, "ziegel", z_fn=lambda i: faellt(t, 0.2 + i * 0.03, 3.6, 0.48, 14),
         rot_fn=lambda i: (6 * math.sin(i), 0, 8 * math.sin(i * 2)))
    for i, ch in enumerate("HAPPY"):
        z = faellt(t, tf + i * 0.04, 4.6, 0.5, 14) if t >= tf else None
        if z is None: z = 4.6 + 0.25 * math.sin(min(t, tf) * 1.7 + i * 1.3)
        p = (hand[0] - 1.2 + i * 0.6, hand[1] - 0.3, z)
        buchstabe(ch, p, 0.5, "eli", i, rot=(0, 30 * min(1, max(0, t - tf)) * math.sin(i * 3), 0))
        if t < tf: schnuere(hand, (p[0], p[1], p[2] - 0.2))
    dx, dz = wackel(t, 0.06 * max(0, 1 - abs(t - 1.1) * 2))
    kamera(sc, (0.4 + dx, -4.6, 2.2 + dz), (0.0, 0.8, 2.0), lens=24, fokus=5.4, blende=3)

def s20(sc, t, nr):  # Samstag 11:59, kein Wind, ganze Stadt unter dem Turm
    markt(sc, uhr=(11, 59))
    menge("smile")
    figur("eli", (0.3, 1.2, 0), "worried", yaw=0)
    figur("bo", (-0.4 + 1.6, 1.6, 0), "smile", yaw=-10)
    torte(-2.6, 6.0, yaw=0)
    for i in range(-8, 9): pass
    d = dauer(nr); k = ease(t / d)
    kamera(sc, (lerp(-2.0, 1.0, k), -13.0, 1.4), (0.0, TY, lerp(9.0, 12.0, k)), lens=20, fokus=14, blende=8)

def s21(sc, t, nr):  # „I give up.“ – die Wörter schweben aus Elis Mund
    markt(sc, uhr=(11, 59))
    figur("eli", (0, 1.0, 0), mund(nr, t, "worried"), yaw=0, head_tilt=-8)
    figur("bo", (1.6, 1.6, 0), "worried", yaw=-30)
    spricht_schwebend("I GIVE UP", (0, 1.0, 0), 0, t, dauer(nr) * 0.45, 0.32, v=1.0, gap=0.05)
    kamera(sc, (0.4, -2.6, 2.1), (0.1, 1.0, 2.5), lens=30, fokus=3.6, blende=2.4)

def s22(sc, t, nr):  # Kamera folgt den Wörtern bis zur Spitze – sie bleiben kleben
    d = dauer(nr); k = ease(t / (d * 0.75))
    markt(sc, uhr=(11, 59))
    z = lerp(3.0, TH + 0.3, k)
    if k < 1.0:
        wort("I GIVE UP", (TX, TY - 3.3, z), 0.6, "eli", rot_fn=lambda i: (0, 6 * math.sin(t * 3 + i) * (1 - k), 0))
    else:
        wort("I GIVE UP", (TX, TY - 3.3, TH + 0.3), 0.6, "eli")
    stapel()
    menge("smile")
    if t > d * 0.75:
        _kugel((TX, TY - 3.5, TH + 0.3), 1.6 * (1 - ease((t - d * 0.75) / 0.3)) + 0.01, "#FFFFFF", emit=3, seg=12)
    kamera(sc, (TX + 1.0, TY - 11.0, lerp(4.0, TH - 1.5, k)), (TX, TY - 3.3, z + 0.8), lens=26, fokus=8.5, blende=6)

def s23(sc, t, nr):  # Alle schauen hoch – zum ersten Mal (von oben gesehen)
    markt(sc, uhr=(11, 59), mit_stapel=True, aufgeben=True)
    for i, (w, x, y, yaw) in enumerate(MENGE):
        figur(w, (x, y - 6.0, 0), "o", yaw=180 + yaw * 0.5, head_tilt=0)
    figur("eli", (0.3, -4.6, 0), "o", yaw=180); figur("bo", (1.6, -4.2, 0), "o", yaw=170)
    d = dauer(nr); k = ease(t / d)
    kamera(sc, (TX + 0.6, TY - 3.0, TH - 2.0 - 2.0 * k), (0.3, -4.0, 1.2), lens=lerp(55, 75, k), fokus=21, blende=8)

def s24(sc, t, nr):  # Reveal: Turmspitze voller Buchstaben – Kamera fliegt herum
    markt(sc, uhr=(11, 59), mit_stapel=True, aufgeben=True)
    d = dauer(nr); a = math.radians(lerp(-125, -55, ease(t / d)))
    r = 11.0
    kamera(sc, (TX + r * math.cos(a), TY + r * math.sin(a), TH + 3.0), (TX, TY, TH + 2.2), lens=26, fokus=11, blende=5)

def s25(sc, t, nr):  # Nah: HUSS HUSS HUSS, dreizehn Jahre lang
    markt(sc, uhr=(11, 59), mit_stapel=True, aufgeben=True)
    d = dauer(nr); k = ease(t / d)
    kamera(sc, (TX + lerp(-1.0, 1.0, k), TY - 7.0, TH + 2.4), (TX, TY - 2.7, TH + 2.1), lens=34, fokus=4.4, blende=3)

def s26(sc, t, nr):  # HAPPY BIRTHDAY, TOWN! fliegt hoch – neben I GIVE UP
    d = dauer(nr)
    if t < d * 0.4:
        markt(sc, uhr=(11, 59))
        figur("eli", (0, 1.0, 0), mund(nr, t, "grin"), yaw=0, arm_l=(-160, 20, 0), arm_r=(-160, -20, 0))
        figur("bo", (1.6, 1.6, 0), "grin", yaw=-30)
        spricht_schwebend("HAPPY", (0, 1.0, 0), 0, t, 0.2, 0.42, v=2.0, gap=0.04)
        kamera(sc, (0.4, -3.0, 1.6), (0.1, 1.0, 2.6), lens=26, fokus=3.8, blende=2.8)
    else:
        markt(sc, uhr=(11, 59), mit_stapel=True, aufgeben=True, geburtstag=True)
        k = ease((t - d * 0.4) / (d * 0.5))
        kamera(sc, (TX + 0.5, TY - 13.0 + 3.0 * k, TH + 1.6), (TX, TY - 3.0, TH + 1.9), lens=30, fokus=10.0 - 3.0 * k, blende=5)

def s27(sc, t, nr):  # Bong. Mittag. Bürgermeister gibt Eli die Torte: GOOD. JOB. ELI.
    d = dauer(nr)
    if t < d * 0.3:
        markt(sc, uhr=(12, 0), mit_stapel=True, aufgeben=True, geburtstag=True)
        dx, dz = wackel(t, 0.05)
        kamera(sc, (TX + dx, TY - 9.0, TH - 3.0 + dz), (TX, TY - 2.1, TH - 3.0), lens=30, fokus=6.9, blende=4)
    else:
        markt(sc, uhr=(12, 0))
        torte(0.4, 2.6)
        figur("eli", (-1.4, 0.6, 0), "grin", yaw=30)
        figur("mayor", (1.8, 0.4, 0), mund(nr, t, "smile"), yaw=-40)
        for j, (w, t0) in enumerate((("GOOD", d * 0.5), ("JOB", d * 0.65), ("ELI", d * 0.8))):
            m = welt((1.8, 0.4, 0), -40, (0, -1.3 - 0.7 * j, 0))
            wort(w, (m[0], m[1], 0), 0.32, "gold", yaw=-40, z_fn=lambda i, t0=t0: faellt(t, t0, 2.7, 0.32, 16))
        kamera(sc, (0.0, -4.6, 1.9), (0.2, 1.0, 1.8), lens=24, fokus=5.0, blende=3)

def s28(sc, t, nr):  # Bo mit Tortenstück: THANK YUO aus Ziegeln
    markt(sc, uhr=(12, 0))
    torte(-1.8, 3.2, stueck_weg=True)
    figur("bo", (0.4, 1.0, 0), mund(nr, t, "grin"), yaw=-10, arm_r=(-70, 0, 0))
    box(welt((0.4, 1.0, 0), -10, (0.75, -0.75, 1.45)), (0.5, 0.5, 0.5), "#E9D6C0", bevel=0.03)
    spricht_fallend("THANK YUO", (0.4, 1.0, 0), -10, t, 0.15, 0.36, "ziegel", vor=1.0, gap=0.04, g=16)
    figur("eli", (-1.6, 1.4, 0), lach(t), yaw=30)
    kamera(sc, (0.3, -3.6, 1.6), (0.0, 0.8, 1.2), lens=26, fokus=3.8, blende=2.8)

def s29(sc, t, nr):  # Schlussbild: alle reden, alles fällt – nur Elis Wörter steigen zur Turmspitze
    markt(sc, uhr=(12, 5), mit_stapel=True, aufgeben=True, geburtstag=True)
    stile = {"granny": "wolle", "baker": "brot", "mayor": "gold", "lily": "kid", "mailman": "kid", "kid1": "kid", "kid2": "kid", "doc": "kid"}
    for i, (w, x, y, yaw) in enumerate(MENGE):
        figur(w, (x, y - 2.0, 0), "grin" if (t + i * 0.3) % 1.4 < 0.7 else "smile", yaw=yaw)
        spricht_fallend(("HI", "YAY", "WOW", "YUM")[i % 4], (x, y - 2.0, 0), yaw, t, 0.2 + i * 0.25, 0.3, stile[w], vor=0.8)
    figur("bo", (1.0, -0.6, 0), "grin", yaw=-10); liegt("YAY", (1.0, -1.6, 0), 0.32, "ziegel", seed=2)
    figur("eli", (0.0, -1.2, 0), mund(nr, t, "grin"), yaw=0)
    spricht_schwebend("TOP", (0.0, -1.2, 0), 0, t, dauer(nr) * 0.7, 0.4, v=2.5)
    d = dauer(nr); k = ease(t / d)
    kamera(sc, (0.3, lerp(-8.0, -16.0, k), lerp(2.0, 4.0, k)), (0.0, lerp(0.0, TY, k), lerp(2.0, TH - 2.0, k)), lens=lerp(26, 22, k),
           fokus=lerp(7.5, 30, k), blende=lerp(4, 9, k))

def s30(sc, t, nr):  # Huss – alle schauen hoch zu Elis HUSS
    platz(5); himmel2(sc)
    p = (t * 3.3) % 1.0; bz = 0.25 + 0.95 * abs(math.cos(p * math.pi)); ar = -40 - 30 * abs(math.cos(p * math.pi))
    figur("eli", (0, 0.4, 0.04 * abs(math.sin(t * 8))), mund(nr, t, "grin"), yaw=-15, arm_r=(ar, 0, 0), arm_l=(20, 15, 0),
          leg_l=(-15, 0, 0), leg_r=(15, 0, 0))
    ball(0.55, -0.35, bz)
    for j, t0 in enumerate((0.75, 1.05, 1.35)):
        spricht_schwebend("HUSS", (0.3 * (j - 1), 0.4, 0), -15, t, t0, 0.28, v=2.2, gap=0.02)
    figur("bo", (-2.0, 1.8, 0), "o", yaw=30, head_tilt=-8)
    figur("lily", (2.2, 1.8, 0), lach(t), yaw=-35, head_tilt=8)
    dx, dz = wackel(t, 0.03)
    kamera(sc, (0.4 + dx, -5.0, 2.0 + dz), (0.1, 0.6, 2.4), lens=28, fokus=5.0, blende=2.4)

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
