"""Bramblewick 2.0 – hellere, detailreichere Blockstadt im Roblox-Look (eigene Assets)."""
import math, random
from blockwelt import *
from blockwelt import _fin

PAL_HAUS = [("#F5F1E8", "#3F7FD6"), ("#FFD7A8", "#D9573A"), ("#CFE8FF", "#2E5D9E"), ("#FFE98A", "#4C9E5A"),
            ("#F4C2D7", "#8A4FB8"), ("#D9F2D0", "#2F7D6B")]

def himmel2(sc):
    w = bpy.data.worlds.new("w2"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = lin("#BFE6FF"); r.color_ramp.elements[1].position = 0.6; r.color_ramp.elements[1].color = lin("#3C9BF0")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], r.inputs[0])
    nt.links.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.1
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(42), math.radians(-18), math.radians(-40)))
    s = bpy.context.object.data; s.energy = 4.6; s.angle = math.radians(4); s.color = (1.0, 0.95, 0.86)

def wolke(x, y, z, s=1.0):
    for dx, dz, r in ((0, 0, 1.4), (1.3, -0.2, 1.1), (-1.3, -0.25, 1.0), (0.5, 0.6, 1.0), (-0.6, 0.5, 0.9)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r * s, location=(x + dx * s, y, z + dz * s), segments=16, ring_count=10)
        o = bpy.context.object; o.scale = (1, 0.6, 0.75); _fin(o, "#FFFFFF", 0, rough=0.9)

def baum(x, y, s=1.0, col="#4DB35A"):
    cyl((x, y, 1.0 * s), 0.18 * s, 2.0 * s, "#7A5232", verts=12)
    for dx, dy, dz, r in ((0, 0, 2.6, 1.15), (0.6, 0.2, 2.2, 0.8), (-0.55, -0.1, 2.25, 0.85), (0.1, 0.1, 3.3, 0.75)):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=r * s, subdivisions=2, location=(x + dx * s, y + dy * s, dz * s))
        _fin(bpy.context.object, col, 0, rough=0.7)

def busch(x, y, s=0.6, col="#3FA34D"):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=s, subdivisions=2, location=(x, y, s * 0.7))
    o = bpy.context.object; o.scale = (1.3, 1, 0.8); _fin(o, col, 0, rough=0.7)

def auto(x, y, col="#E2463C", rot=0):
    bpy.ops.object.empty_add(location=(x, y, 0)); r = bpy.context.object; r.rotation_euler = (0, 0, math.radians(rot))
    for o in (box((0, 0, 0.6), (3.6, 1.7, 0.7), col, bevel=0.15), box((-0.2, 0, 1.2), (2.0, 1.5, 0.65), col, bevel=0.15),
              box((-0.2, 0, 1.22), (2.05, 1.52, 0.45), "#9FD3F5", bevel=0.1, rough=0.1)):
        o.parent = r
    for wx in (-1.1, 1.1):
        for wy in (-0.85, 0.85):
            c = cyl((wx, wy, 0.38), 0.38, 0.3, "#24242C", rot=(math.radians(90), 0, 0), verts=20); c.parent = r
    return r

def haus2(x, y, w=6.0, h=6.5, pal=0, garage=True):
    wand, dach = PAL_HAUS[pal % len(PAL_HAUS)]
    box((x, y, h / 2), (w, 5, h), wand, bevel=0.08)
    box((x, y, h + 0.2), (w + 0.6, 5.6, 0.4), dach, bevel=0.08)            # Flachdach mit Kante
    box((x, y - 2.55, h * 0.52), (w + 0.2, 0.25, 0.25), dach, bevel=0.05)   # Zierband
    for i in range(2):
        for j in range(2):
            wx = x - w * 0.24 + i * w * 0.48; wz = 1.9 + j * 2.6
            box((wx, y - 2.52, wz), (w * 0.3, 0.12, 1.5), "#FFFFFF", bevel=0.04)
            box((wx, y - 2.58, wz), (w * 0.25, 0.06, 1.28), "#8FCBF2", bevel=0.03, rough=0.08)
    box((x + w * 0.05, y - 2.54, 1.1), (1.2, 0.14, 2.2), "#6B4A36", bevel=0.05)
    box((x + w * 0.05, y - 3.1, 0.06), (1.8, 1.0, 0.12), "#BFB5A8", bevel=0.03)
    if garage:
        box((x + w * 0.5 + 1.6, y + 0.5, 1.4), (3.2, 4.0, 2.8), wand, bevel=0.06)
        box((x + w * 0.5 + 1.6, y - 1.52, 1.25), (2.6, 0.1, 2.3), "#E8E8EC", bevel=0.03)

def strasse2(length=80):
    box((0, -6.0, -0.12), (length, 7.0, 0.2), "#55575F", bevel=0, rough=0.6)
    for x in range(-length // 2, length // 2, 4):
        box((x, -6.0, -0.01), (2.0, 0.18, 0.02), "#F6F2E0", bevel=0)
    for yy in (-9.6, -2.4):
        box((0, yy, 0.0), (length, 0.25, 0.25), "#B9B9C0", bevel=0.03)
    box((0, 0.6, -0.05), (length, 6.0, 0.2), "#D9D3C8", bevel=0, rough=0.7)       # Gehweg
    for x in range(-length // 2, length // 2, 2):
        box((x, 0.6, 0.052), (0.04, 6.0, 0.004), "#C2BBAE", bevel=0)
    box((0, 14, -0.1), (length, 18, 0.2), "#7CCB6A", bevel=0, rough=0.8)           # Rasen hinter den Häusern

def laterne2(x, y):
    cyl((x, y, 2.0), 0.08, 4.0, "#2F3440", verts=12)
    box((x, y - 0.5, 4.0), (0.12, 1.1, 0.12), "#2F3440", bevel=0.02)
    box((x, y - 1.0, 3.85), (0.5, 0.5, 0.25), "#FFF3C4", bevel=0.05, rough=0.2)

def stadt2(seed=3, x0=-30, x1=30):
    random.seed(seed)
    strasse2(x1 - x0 + 20)
    x = x0; i = 0
    while x < x1:
        w = random.choice((5.5, 6.0, 6.5)); h = random.choice((5.5, 6.5, 7.5))
        haus2(x + w / 2, 7.5, w, h, pal=i, garage=(i % 2 == 0))
        if i % 2 == 0: baum(x + w + 2.6, 4.6, 1.0 + random.random() * 0.3)
        busch(x + 1.2, 4.3); busch(x + w - 0.8, 4.3, 0.5, "#57B85F")
        x += w + (4.4 if i % 2 == 0 else 1.6); i += 1
    for lx in range(int(x0), int(x1), 12): laterne2(lx + 3, -1.8)
    auto(-6, -7.5, "#E2463C"); auto(9, -4.5, "#3A7BE0", rot=180)
    for (cx, cy, cz, s) in ((-18, 60, 26, 3.0), (6, 70, 32, 3.6), (26, 60, 24, 2.6), (-2, 55, 18, 2.0)):
        wolke(cx, cy, cz, s)
    box((0, 90, 6), (220, 6, 12), "#8FCF7E", bevel=2.0, rough=0.9)   # Hügel hinten

def platz(seed=5):
    """Basketballplatz neben der Straße (für die Huss-Szenen)."""
    stadt2(seed)
    box((0, 1.2, 0.06), (14, 9, 0.08), "#E0703A", bevel=0, rough=0.5)
    box((0, 1.2, 0.105), (12.6, 7.6, 0.01), "#F2F2F2", bevel=0)
    box((0, 1.2, 0.11), (12.4, 7.4, 0.01), "#E0703A", bevel=0)
    cyl((5.6, 1.2, 1.7), 0.1, 3.4, "#3A3A44", verts=12)
    box((5.6, 1.2, 3.6), (0.1, 1.8, 1.1), "#FFFFFF", bevel=0.03)
    bpy.ops.mesh.primitive_torus_add(location=(5.15, 1.2, 3.15), major_radius=0.32, minor_radius=0.03)
    _fin(bpy.context.object, "#E8461E", 0)

def ball(x, y, z, r=0.24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z), segments=24, ring_count=12)
    return _fin(bpy.context.object, "#E8751E", 0, rough=0.6)
