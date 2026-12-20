"""Wetter-Bausteine (Folge 011): persönliche Wölkchen, Regen, Schnee, Zucker, Blitz, Regenbogen, Sturm."""
import math, random
import bmesh
from blockwelt import *
from blockwelt import _fin

RB = ["#FF4A4A", "#FF9A2A", "#FFE23A", "#4CCB5A", "#3A8BFF", "#9A5AE8"]
WOLKE_FARBE = {"weiss": "#FFFFFF", "grau": "#9AA0AC", "dunkel": "#4E5462", "zucker": "#FFF6EC"}


def wolkchen(pos, s=0.5, col="#FFFFFF", t=0.0, seed=0):
    """Kleine Kumuluswolke (mehrere Kugeln). pos = Mitte unten."""
    x, y, z = pos
    z += 0.06 * math.sin(t * 2.4 + seed)
    for i, (dx, dz, r) in enumerate(((0, 0.25, 1.0), (0.95, 0.05, 0.75), (-0.95, 0.02, 0.72), (0.35, 0.75, 0.7), (-0.4, 0.65, 0.62))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r * s, location=(x + dx * s, y, z + dz * s), segments=20, ring_count=12)
        o = bpy.context.object; o.scale = (1, 0.75, 0.8); _fin(o, col, 0, rough=0.95, tex="glatt")
    return (x, y, z)


def kopf_z(z_fuss=0.0):
    return z_fuss + 3.45


def regen(mitte, breite, oben, unten, t, n=14, col="#7FC4FF", seed=1, speed=5.0, schraeg=0.0, dick=0.025):
    random.seed(seed)
    x0, y0 = mitte
    for i in range(n):
        dx, dy, ph = random.uniform(-breite, breite), random.uniform(-breite * 0.5, breite * 0.5), random.random()
        L = oben - unten; k = (t * speed / L + ph) % 1.0; z = oben - k * L
        o = cyl((x0 + dx + schraeg * k * L, y0 + dy, z), dick, 0.22 + abs(schraeg) * 0.1, col, verts=6)
        if schraeg: o.rotation_euler = (0, math.atan(schraeg), 0)


def flocken(mitte, breite, oben, unten, t, n=16, col="#FFFFFF", seed=2, speed=1.2, r=0.06):
    random.seed(seed)
    x0, y0 = mitte
    for i in range(n):
        dx, dy, ph = random.uniform(-breite, breite), random.uniform(-breite * 0.5, breite * 0.5), random.random()
        L = oben - unten; k = (t * speed / L + ph) % 1.0; z = oben - k * L
        bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=1, location=(x0 + dx + 0.12 * math.sin(t * 3 + i), y0 + dy, z))
        _fin(bpy.context.object, col, 0, rough=0.9, tex="glatt")


def blitz(oben, unten, col="#FFE65A", breite=0.12, seed=3):
    """Zickzack-Blitz von oben nach unten (leuchtend)."""
    random.seed(seed)
    pts = [Vector(oben)]
    n = 4
    for i in range(1, n):
        f = i / n
        p = Vector(oben).lerp(Vector(unten), f); p.x += random.choice((-1, 1)) * 0.35 * (Vector(oben) - Vector(unten)).length / 4
        pts.append(p)
    pts.append(Vector(unten))
    m = mat(col, 0.5, emit=8.0)
    for a, b in zip(pts, pts[1:]):
        d = b - a; c = (a + b) / 2
        bpy.ops.mesh.primitive_cube_add(location=c); o = bpy.context.object
        o.scale = (breite / 2, breite / 2, d.length / 2 + 0.05)
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); o.data.materials.append(m)
    lampe(tuple((Vector(oben) + Vector(unten)) / 2), 300, color=(1.0, 0.95, 0.6), size=0.5)


def regenbogen(mitte, r=1.0, dicke=0.08, y_dreh=0.0, anteil=1.0, emit=0.6):
    """Halbkreis-Regenbogen in der x-z-Ebene, Füße bei mitte (z). anteil<1 = wächst von links."""
    x, y, z = mitte
    for i, c in enumerate(RB):
        rr = r - i * dicke * 1.9
        bpy.ops.mesh.primitive_torus_add(location=(0, 0, 0), major_radius=rr, minor_radius=dicke, major_segments=64, minor_segments=8,
                                         rotation=(math.radians(90), 0, 0))
        o = bpy.context.object
        bpy.ops.object.transform_apply(rotation=True)
        bm = bmesh.new(); bm.from_mesh(o.data)
        lim = math.pi * (1 - anteil)
        weg = [v for v in bm.verts if v.co.z < -0.001 or math.atan2(v.co.z, -v.co.x) > math.pi - lim + 1e-4]
        bmesh.ops.delete(bm, geom=weg, context="VERTS"); bm.to_mesh(o.data); bm.free()
        o.location = (x, y, z); o.rotation_euler = (0, 0, math.radians(y_dreh))
        o.data.materials.append(mat(c, 0.4, emit=emit))
        for p in o.data.polygons: p.use_smooth = True


def kopfwolke(pos_fuss, art="weiss", t=0.0, seed=0, s=0.42):
    """Persönliche Wolke über dem Kopf + Wetter. art: weiss, regenbogen, schnee, zucker, donner, grau."""
    x, y, z0 = pos_fuss
    z = kopf_z(z0)
    col = {"schnee": "#C9D3E0", "donner": "#4E5462", "grau": "#8A909C", "zucker": "#FFF6EC"}.get(art, "#FFFFFF")
    wolkchen((x, y, z), s, col, t, seed)
    if art == "regenbogen":
        regenbogen((x + 0.1, y - 0.05, z + 0.1), r=0.55, dicke=0.035, anteil=min(1.0, 0.3 + t), emit=1.2)
    elif art == "schnee":
        flocken((x, y), 0.4, z - 0.05, z0 + 2.7, t, n=12, seed=seed)
    elif art == "zucker":
        flocken((x, y), 0.35, z - 0.05, z0 + 1.2, t, n=22, seed=seed, speed=1.8, r=0.035, col="#FFFFFF")
    elif art == "donner":
        if (t * 3.0 + seed) % 1.0 < 0.35:
            blitz((x + 0.1, y - 0.1, z - 0.1), (x - 0.1, y - 0.3, z0 + 2.9), breite=0.06, seed=int(t * 3) + seed)
    elif art == "regen":
        regen((x, y), 0.4, z - 0.05, z0 + 0.1, t, n=12, seed=seed)


def sturm(t, mitte=(0, 3.0), hoehe=9.0, breite=12.0, wachstum=1.0, n=36, seed=9):
    """Riesige Sturmwolke über dem Platz."""
    random.seed(seed)
    x0, y0 = mitte
    for i in range(n):
        dx, dy = random.uniform(-breite, breite) * wachstum, random.uniform(-3, 3) * wachstum
        r = random.uniform(1.6, 2.8) * (0.4 + 0.6 * wachstum)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x0 + dx + 0.3 * math.sin(t + i), y0 + dy, hoehe + random.uniform(-0.6, 1.2)),
                                             segments=16, ring_count=10)
        o = bpy.context.object; o.scale = (1.2, 0.9, 0.7)
        _fin(o, random.choice(("#3E4350", "#4A505E", "#565C6A")), 0, rough=1.0, tex="glatt")
