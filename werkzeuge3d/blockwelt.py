import os
"""Blockwelt im Roblox-ähnlichen Look (eigene Figuren, keine Roblox-Assets). Blender/bpy."""
import bpy, math, os
from mathutils import Vector

HIER = os.path.dirname(os.path.abspath(__file__))

def reset():
    _M.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)

_M = {}
def _hex(h, f):
    h = h.lstrip("#"); return "#" + "".join(f"{max(0, min(255, int(int(h[i:i+2], 16) * f))):02X}" for i in (0, 2, 4))

def mat(h, rough=0.42, spec=0.5, emit=0.0, tex="fein"):
    """Material mit Oberfläche: fein (leichte Struktur), stein (Pflaster), ziegel, holz, gras, asphalt, streifen, glatt."""
    k = (h, rough, emit, tex)
    if k in _M: return _M[k]
    m = bpy.data.materials.new(h); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(h); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = lin(h); b.inputs["Emission Strength"].default_value = emit
    if tex and tex != "glatt" and not emit:
        tc = nt.nodes.new("ShaderNodeTexCoord"); L = nt.links.new
        bump = nt.nodes.new("ShaderNodeBump"); L(bump.outputs["Normal"], b.inputs["Normal"])
        def ramp(fac, a, c):
            r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = lin(a); r.color_ramp.elements[1].color = lin(c)
            L(fac, r.inputs[0]); L(r.outputs[0], b.inputs["Base Color"]); return r
        if tex in ("stein", "ziegel"):
            br = nt.nodes.new("ShaderNodeTexBrick")
            if tex == "ziegel":   # Wände: Ziegel liegen waagerecht (x+y entlang, z nach oben)
                sp_ = nt.nodes.new("ShaderNodeSeparateXYZ"); ad = nt.nodes.new("ShaderNodeMath"); cb = nt.nodes.new("ShaderNodeCombineXYZ")
                L(tc.outputs["Object"], sp_.inputs[0]); L(sp_.outputs["X"], ad.inputs[0]); L(sp_.outputs["Y"], ad.inputs[1])
                L(ad.outputs[0], cb.inputs["X"]); L(sp_.outputs["Z"], cb.inputs["Y"]); L(cb.outputs[0], br.inputs["Vector"])
            else:
                L(tc.outputs["Object"], br.inputs["Vector"])
            br.inputs["Color1"].default_value = lin(_hex(h, 1.04)); br.inputs["Color2"].default_value = lin(_hex(h, 0.86))
            br.inputs["Mortar"].default_value = lin(_hex(h, 0.62))
            br.inputs["Scale"].default_value = 1.6 if tex == "stein" else 3.2
            br.inputs["Mortar Size"].default_value = 0.02 if tex == "stein" else 0.015
            if tex == "stein": br.inputs["Brick Width"].default_value = 0.5; br.inputs["Row Height"].default_value = 0.5
            no = nt.nodes.new("ShaderNodeTexNoise"); L(tc.outputs["Object"], no.inputs["Vector"]); no.inputs["Scale"].default_value = 6
            mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; L(br.outputs["Color"], b.inputs["Base Color"])
            L(br.outputs["Fac"], bump.inputs["Height"]); bump.inputs["Strength"].default_value = 0.5
        elif tex == "holz":
            wv = nt.nodes.new("ShaderNodeTexWave"); L(tc.outputs["Object"], wv.inputs["Vector"])
            wv.inputs["Scale"].default_value = 3.0; wv.inputs["Distortion"].default_value = 6.0; wv.inputs["Detail"].default_value = 4
            ramp(wv.outputs["Fac"], _hex(h, 0.78), _hex(h, 1.08)); L(wv.outputs["Fac"], bump.inputs["Height"]); bump.inputs["Strength"].default_value = 0.15
        elif tex == "streifen":
            wv = nt.nodes.new("ShaderNodeTexWave"); L(tc.outputs["Object"], wv.inputs["Vector"]); wv.bands_direction = "Z"
            wv.inputs["Scale"].default_value = 2.2; wv.inputs["Distortion"].default_value = 0.0
            r = ramp(wv.outputs["Fac"], _hex(h, 0.7), _hex(h, 1.1)); r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[1].position = 0.5
            bump.inputs["Strength"].default_value = 0.0
        else:
            sc_ = {"fein": 40, "gras": 9, "asphalt": 90}.get(tex, 40)
            no = nt.nodes.new("ShaderNodeTexNoise"); L(tc.outputs["Object"], no.inputs["Vector"])
            no.inputs["Scale"].default_value = sc_; no.inputs["Detail"].default_value = 6
            var = {"fein": (0.93, 1.04), "gras": (0.72, 1.15), "asphalt": (0.75, 1.2)}.get(tex, (0.93, 1.04))
            ramp(no.outputs["Fac"], _hex(h, var[0]), _hex(h, var[1])); L(no.outputs["Fac"], bump.inputs["Height"])
            bump.inputs["Strength"].default_value = {"fein": 0.12, "gras": 0.4, "asphalt": 0.35}.get(tex, 0.12)
    _M[k] = m; return m

def img_mat(path):
    m = bpy.data.materials.new(os.path.basename(path)); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.5
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m

def _fin(o, color, bevel, seg=4, rough=0.42, tex="fein"):
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = seg; md.limit_method = "NONE"
    if color: o.data.materials.append(mat(color, rough, tex=tex))
    for p in o.data.polygons: p.use_smooth = True
    return o

def box(loc, size, color, bevel=0.04, rot=(0, 0, 0), rough=0.42, parent=None, tex="fein"):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.scale = [s / 2 for s in size]; bpy.ops.object.transform_apply(scale=True)
    _fin(o, color, bevel, rough=rough, tex=tex)
    if parent: o.parent = parent
    return o

def hang(top, size, color, ang=(0, 0, 0), bevel=0.04):
    """Quader, der an 'top' hängt; Drehung um diesen Punkt (Grad)."""
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0))
    o = bpy.context.object; o.scale = [s / 2 for s in size]; bpy.ops.object.transform_apply(scale=True)
    for v in o.data.vertices: v.co.z -= size[2] / 2
    o.location = top; o.rotation_euler = [math.radians(a) for a in ang]
    return _fin(o, color, bevel)

def cyl(loc, r, d, color, rot=(0, 0, 0), verts=40, bevel=0.0, tex="fein"):
    bpy.ops.mesh.primitive_cylinder_add(location=loc, radius=r, depth=d, rotation=rot, vertices=verts)
    return _fin(bpy.context.object, color, bevel, tex=tex)

def cone(loc, r, d, color, rot=(0, 0, 0), verts=12):
    bpy.ops.mesh.primitive_cone_add(location=loc, radius1=r, depth=d, rotation=rot, vertices=verts)
    return _fin(bpy.context.object, color, 0)

FIG = {
    "eli": dict(skin="#F6C9A0", top="#F07A1A", top2="#D8650E", pants="#2F4E7A", shoes="#F3F1EC",
                 sock_l="#2E7BE0", sock_r="#E0362E", hair="#7A4A2A", style="spiky", glasses=True),
    "mayor": dict(skin="#F0C6A4", top="#2A3558", top2="#C0303A", pants="#22283E", shoes="#2A2420",
                  sock_l="#22283E", sock_r="#22283E", hair="#B8B8C0", style="bald", glasses=False, sash=True),
    "granny": dict(skin="#F2CDB2", top="#4E8E5E", top2="#3E7A4E", pants="#6A5A7A", shoes="#5A4A40",
                   sock_l="#E8E0D8", sock_r="#E8E0D8", hair="#E2E2E8", style="bun", glasses=True),
    "baker": dict(skin="#E8B48C", top="#F6F4EE", top2="#DAD6CC", pants="#F0EEE6", shoes="#4A3A30",
                  sock_l="#F0EEE6", sock_r="#F0EEE6", hair="#5A3A22", style="chef", glasses=False),
    "kid1": dict(skin="#C68E64", top="#D8506A", top2="#B83E58", pants="#3A3A4A", shoes="#F0F0F0",
                 sock_l="#F0F0F0", sock_r="#F0F0F0", hair="#1E140E", style="short", glasses=False, muster="streifen"),
    "kid2": dict(skin="#F4D0B4", top="#7A5AD0", top2="#6448B8", pants="#4A3A2A", shoes="#F0F0F0",
                 sock_l="#F0F0F0", sock_r="#F0F0F0", hair="#C8823A", style="bun", glasses=False),
    "bo": dict(skin="#D9A27A", top="#3BAE7A", top2="#2E8F63", pants="#4A4A5A", shoes="#E9E4DA",
               sock_l="#F3F1EC", sock_r="#F3F1EC", hair="#2B1D14", style="beanie", hat="#F2C230", glasses=False, muster="streifen"),
    "lily": dict(skin="#F3CDB0", top="#F59AC0", top2="#E0709E", pants="#5A6FB8", shoes="#FFFFFF",
                 sock_l="#FFFFFF", sock_r="#FFFFFF", hair="#E8B040", style="long", glasses=False),
    "doc": dict(skin="#EEC4A2", top="#F4F6F8", top2="#7FB6E0", pants="#3A4A5A", shoes="#2A2420",
                sock_l="#3A4A5A", sock_r="#3A4A5A", hair="#C8C8D0", style="bald", glasses=False),
    "mailman": dict(skin="#E9B892", top="#3E6FC2", top2="#E8C23A", pants="#2C3E6A", shoes="#2A2420",
                    sock_l="#2C3E6A", sock_r="#2C3E6A", hair="#3A2A1E", style="cap", hat="#2C4E9A", glasses=False),
}

def figur(who, pos, face="smile", yaw=0.0, arm_l=(0, 0, 0), arm_r=(0, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0),
          head_tilt=0.0):
    """R6-ähnliche Blockfigur, ca. 2,1 m hoch. pos = Füße am Boden. arm_*: Drehung (x vor/zurück, y seitlich) in Grad."""
    who = {"tavi": "eli"}.get(who, who)
    sp = FIG[who]
    bpy.ops.object.empty_add(location=pos); root = bpy.context.object; root.rotation_euler = (0, 0, math.radians(yaw))
    parts = []
    # Beine
    for sx, ang, sock in ((-0.25, leg_l, sp["sock_l"]), (0.25, leg_r, sp["sock_r"])):
        top = (sx, 0, 1.0)
        parts.append(hang(top, (0.48, 0.5, 0.78), sp["pants"], ang))
        s = hang((sx, 0, 0.22), (0.46, 0.48, 0.1), sock, ang); s.location = top; s.data.transform(
            __import__("mathutils").Matrix.Translation((0, 0, -0.78))); parts.append(s)
        sh = hang(top, (0.5, 0.6, 0.14), sp["shoes"], ang); sh.data.transform(
            __import__("mathutils").Matrix.Translation((0, -0.05, -0.88))); parts.append(sh)
    # Torso (Hoodie)
    parts.append(box((0, 0, 1.5), (1.0, 0.5, 1.0), sp["top"], bevel=0.06, tex=sp.get("muster", "fein")))
    parts.append(box((0, -0.255, 1.28), (0.56, 0.02, 0.26), sp["top2"], bevel=0.03))
    parts.append(box((0, 0.2, 2.0), (0.7, 0.2, 0.12), sp["top2"], bevel=0.04))   # Kapuze hinten
    # Arme
    from mathutils import Matrix
    for sx, ang in ((-0.75, arm_l), (0.75, arm_r)):
        piv = (sx, 0, 1.76)
        a = hang(piv, (0.48, 0.48, 0.74), sp["top"], ang); a.data.transform(Matrix.Translation((0, 0, 0.22))); parts.append(a)
        h = hang(piv, (0.46, 0.46, 0.24), sp["skin"], ang); h.data.transform(Matrix.Translation((0, 0, -0.52))); parts.append(h)
    # Kopf (abgerundeter Zylinder) + Gesicht
    bpy.ops.object.empty_add(location=(0, 0, 2.0)); head = bpy.context.object; head.parent = root
    head.rotation_euler = (0, math.radians(head_tilt), 0)
    hd = cyl((0, 0, 0.32), 0.34, 0.6, sp["skin"], verts=48, bevel=0.12); hd.parent = head
    bpy.ops.mesh.primitive_plane_add(size=0.6, location=(0, -0.346, 0.3), rotation=(math.radians(90), 0, 0))
    fp = bpy.context.object; fp.data.materials.append(img_mat(os.path.join(HIER, f"face_{who}_{face}.png"))); fp.parent = head
    # Haare / Mütze
    hc = sp["hair"]
    if sp["style"] == "spiky":
        box((0, 0.05, 0.66), (0.74, 0.74, 0.16), hc, bevel=0.07).parent = head
        box((0, 0.3, 0.4), (0.72, 0.16, 0.5), hc, bevel=0.06).parent = head
        box((-0.31, 0.06, 0.48), (0.12, 0.62, 0.3), hc, bevel=0.05).parent = head
        box((0.31, 0.06, 0.48), (0.12, 0.62, 0.3), hc, bevel=0.05).parent = head
        for i, (x, y, z, rx, ry) in enumerate(((-0.22, -0.2, 0.8, -40, -25), (-0.05, -0.25, 0.83, -45, -5), (0.14, -0.22, 0.82, -40, 15),
                                               (0.28, -0.12, 0.78, -20, 35), (-0.25, 0.1, 0.82, 20, -30), (0.05, 0.12, 0.88, 25, 5),
                                               (0.25, 0.15, 0.8, 25, 30), (0.0, -0.32, 0.66, -75, 0))):
            cone((x, y, z), 0.13, 0.34, hc, rot=(math.radians(rx), math.radians(ry), 0)).parent = head
    elif sp["style"] == "beanie":
        cyl((0, 0, 0.62), 0.37, 0.28, sp["hat"], verts=48, bevel=0.1).parent = head
        cyl((0, 0, 0.5), 0.39, 0.1, sp["hat"], verts=48, bevel=0.04).parent = head
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(0, 0, 0.82)); b = bpy.context.object
        _fin(b, sp["hat"], 0).parent = head
    elif sp["style"] == "bald":
        for sx in (-1, 1):
            box((sx * 0.3, 0.05, 0.42), (0.12, 0.6, 0.22), hc, bevel=0.05).parent = head
        box((0, 0.3, 0.38), (0.62, 0.12, 0.22), hc, bevel=0.05).parent = head
    elif sp["style"] == "bun":
        box((0, 0.04, 0.64), (0.74, 0.74, 0.14), hc, bevel=0.07).parent = head
        box((0, 0.3, 0.42), (0.72, 0.16, 0.44), hc, bevel=0.06).parent = head
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(0, 0.12, 0.82)); _fin(bpy.context.object, hc, 0).parent = head
    elif sp["style"] == "short":
        box((0, 0.04, 0.64), (0.74, 0.74, 0.16), hc, bevel=0.07).parent = head
        box((0, 0.3, 0.44), (0.72, 0.16, 0.4), hc, bevel=0.06).parent = head
        box((0, -0.28, 0.58), (0.7, 0.16, 0.12), hc, bevel=0.05).parent = head
    elif sp["style"] == "chef":
        box((0, 0.05, 0.62), (0.74, 0.74, 0.12), hc, bevel=0.05).parent = head
        cyl((0, 0, 0.78), 0.33, 0.3, "#FFFFFF", verts=40, bevel=0.06).parent = head
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.38, location=(0, 0, 1.02)); o = bpy.context.object
        o.scale = (1, 1, 0.65); _fin(o, "#FFFFFF", 0).parent = head
    elif sp["style"] == "long":
        box((0, 0.04, 0.64), (0.76, 0.76, 0.16), hc, bevel=0.07).parent = head
        box((0, 0.3, 0.12), (0.76, 0.18, 1.0), hc, bevel=0.07).parent = head
        for sx in (-1, 1):
            box((sx * 0.33, 0.02, 0.28), (0.13, 0.66, 0.7), hc, bevel=0.05).parent = head
        box((-0.1, -0.29, 0.6), (0.5, 0.14, 0.14), hc, bevel=0.05).parent = head
    elif sp["style"] == "cap":
        cyl((0, 0, 0.62), 0.37, 0.24, sp["hat"], verts=48, bevel=0.08).parent = head
        box((0, -0.42, 0.53), (0.6, 0.36, 0.05), sp["hat"], bevel=0.02).parent = head
        box((0, -0.36, 0.64), (0.22, 0.02, 0.12), sp["top2"], bevel=0.01).parent = head
    if sp.get("sash"):
        s = box((0, -0.26, 1.55), (0.2, 0.03, 1.25), sp["top2"], bevel=0.02, rot=(0, math.radians(35), 0)); parts.append(s)
    for p in parts: p.parent = root
    return root


FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts", "Poppins-Bold.ttf")

def text3d(body, loc, size, color, rot=(90, 0, 0), extrude=0.004):
    bpy.ops.object.text_add(location=loc, rotation=[math.radians(r) for r in rot])
    o = bpy.context.object; o.data.body = body; o.data.size = size
    o.data.align_x = "CENTER"; o.data.align_y = "CENTER"; o.data.extrude = extrude
    o.data.font = bpy.data.fonts.load(FONT, check_existing=True)
    o.data.materials.append(mat(color, 0.6)); return o

RULES = [("1. NO RUNNING IN THE SQUARE", "#342830"), ("2. NO SINGING AFTER EIGHT", "#342830"),
         ("3. NEVER ASK WHY.", "#C83832")]

def tafel(x, y, rule4=False, hl=None, back=False, s=1.0):
    """Regeltafel, Vorderseite zeigt nach -y."""
    for dx in (-1.05, 1.05): box((x + dx * s, y, 1.0 * s), (0.16 * s, 0.16 * s, 2.0 * s), "#7E5634", bevel=0.03)
    box((x, y, 2.55 * s), (2.7 * s, 0.16 * s, 1.85 * s), "#966440", bevel=0.06)
    if back:
        box((x, y + 0.09 * s, 2.55 * s), (2.45 * s, 0.03, 1.6 * s), "#7A5034", bevel=0.01)
        return
    box((x, y - 0.09 * s, 2.55 * s), (2.45 * s, 0.03, 1.6 * s), "#FAF4E2", bevel=0.01, rough=0.8)
    text3d("TOWN RULES", (x, y - 0.115 * s, 3.12 * s), 0.27 * s, "#342830")
    box((x, y - 0.11 * s, 2.95 * s), (1.5 * s, 0.01, 0.03 * s), "#342830", bevel=0)
    rules = RULES + ([("4. ASK WHY. EVERY TIME.", "#2E6EC8")] if rule4 else [])
    for i, (r, c) in enumerate(rules):
        z = (2.7 - i * 0.3) * s
        if hl == i:
            box((x, y - 0.108 * s, z), (2.3 * s, 0.01, 0.24 * s), "#FFE45A" if i < 2 else ("#FFB0A8" if i == 2 else "#BFD8FF"), bevel=0)
        text3d(r, (x, y - 0.12 * s, z), 0.15 * s, c)

def nacht(sc):
    himmel(sc, oben="#0E1230", unten="#2E2A58", stark=0.5)
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(55), math.radians(20), math.radians(30)))
    s = bpy.context.object.data; s.energy = 1.1; s.color = (0.6, 0.7, 1.0)

def lampe(loc, energy=150, color=(1.0, 0.8, 0.5), size=0.3):
    bpy.ops.object.light_add(type="POINT", location=loc)
    l = bpy.context.object.data; l.energy = energy; l.color = color; l.shadow_soft_size = size

def spot(loc, ziel, energy=600, angle=25, color=(1.0, 0.92, 0.7)):
    bpy.ops.object.light_add(type="SPOT", location=loc); o = bpy.context.object
    o.data.energy = energy; o.data.spot_size = math.radians(angle); o.data.color = color; o.data.spot_blend = 0.5
    o.rotation_euler = (Vector(ziel) - o.location).to_track_quat("-Z", "Y").to_euler()

def laterne(x, y, an=True):
    cyl((x, y, 1.7), 0.07, 3.4, "#3E3A48")
    box((x, y, 3.55), (0.42, 0.42, 0.55), "#FFE7A8", bevel=0.05, rough=0.2)
    if an:
        lampe((x, y - 0.4, 3.4), 220)

def stadt(nacht_an=False):
    """Marktplatz: Häuser, Uhrturm, Laternen."""
    boden("#CBBFAF", "#B8AC9C")
    haus(-5.0, 10, 5.0, 7.0, "#F4B6C2", "#C65A5A"); haus(5.4, 10, 5.2, 6.4, "#BFE3D0", "#4F74BE")
    haus(-10.5, 10, 5.0, 6.0, "#FFE3A3", "#C6855A"); haus(11.0, 10, 5.0, 7.4, "#C9B8E8", "#6A4FA0")
    box((0.3, 13, 6), (3.2, 3.2, 12), "#D8C29A", bevel=0.06, tex="ziegel")
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.6, depth=3.2, location=(0.3, 13, 13.6), rotation=(0, 0, math.radians(45)))
    bpy.context.object.data.materials.append(mat("#C65A5A"))
    cyl((0.3, 11.36, 9.2), 1.25, 0.12, "#5A4632", rot=(math.radians(90), 0, 0), verts=48)
    cyl((0.3, 11.3, 9.2), 1.1, 0.12, "#FCF8EB", rot=(math.radians(90), 0, 0), verts=48)
    box((0.3, 11.2, 9.6), (0.12, 0.05, 0.8), "#2A2420", bevel=0.01)
    box((0.6, 11.2, 9.2), (0.6, 0.05, 0.14), "#2A2420", bevel=0.01)
    for x in (-7.5, 8.0): laterne(x, 6.0, an=nacht_an)

# ---------------- Umgebung
def boden(col="#D8D0C5", fuge="#C4BAAE", size=40):
    box((0, 0, -0.1), (size, size, 0.2), "#B8A48E", bevel=0, rough=0.8, tex="stein")

def haus(x, y, w, h, col, roof):
    box((x, y, h / 2), (w, 4, h), col, bevel=0.05, tex="ziegel")
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=w * 0.76, depth=w * 0.55, location=(x, y, h + w * 0.27),
                                    rotation=(0, 0, math.radians(45)))
    r = bpy.context.object; r.scale = (1, 0.62, 1); r.data.materials.append(mat(roof))
    for i in range(2):
        for j in range(3 if h > 6 else 2):
            wx = x - w * 0.22 + i * w * 0.44; wz = 1.6 + j * 2.0
            box((wx, y - 2.02, wz), (w * 0.26, 0.1, 1.25), "#FFFFFF", bevel=0.03)
            box((wx, y - 2.07, wz), (w * 0.21, 0.06, 1.05), "#FFE7B0", bevel=0.02, rough=0.15)
    box((x + w * 0.3, y - 2.03, 1.0), (w * 0.2, 0.12, 2.0), "#7A5A44", bevel=0.04, tex="holz")

def himmel(sc, oben="#7FBFF0", unten="#FFE2C2", stark=0.9):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = lin(unten); ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = lin(oben)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = stark

def licht_warm(sonne=3.0, rot=(48, -20, -35)):
    bpy.ops.object.light_add(type="SUN", rotation=[math.radians(a) for a in rot])
    s = bpy.context.object.data; s.energy = sonne; s.angle = math.radians(10); s.color = (1.0, 0.88, 0.72)

def kamera(sc, loc, ziel, lens=40, fokus=None, blende=2.0):
    bpy.ops.object.camera_add(location=loc); cam = bpy.context.object; sc.camera = cam
    cam.data.lens = lens
    cam.rotation_euler = (Vector(ziel) - cam.location).to_track_quat("-Z", "Y").to_euler()
    if fokus is not None:
        cam.data.dof.use_dof = True; cam.data.dof.focus_distance = fokus; cam.data.dof.aperture_fstop = blende
    return cam

def render(sc, out, samples=48, scale=100):
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = samples
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = scale
    sc.view_settings.view_transform = "AgX"
    try: sc.view_settings.look = "AgX - Punchy"
    except Exception: pass
    sc.view_settings.exposure = 0.45
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
