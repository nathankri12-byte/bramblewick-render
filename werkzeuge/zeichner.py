import os
"""Eigener Zeichner für Bramblewick: Figuren im Klötzchen-Stil, Schatten, Hintergründe.

Alles wird als Vektorform gezeichnet (Pillow, 2x Supersampling) und auf 1080x1920 verkleinert.
Keine fremden Bilder, keine fremden Figuren.
"""
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
SS = 2
FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts", "Poppins-Bold.ttf")


# ---------------------------------------------------------------- Farben
def rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, f):
    """f<1 dunkler, f>1 heller."""
    if f <= 1:
        return tuple(int(v * f) for v in c[:3])
    return tuple(int(v + (255 - v) * (f - 1)) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- Geometrie
def rrect(x0, y0, x1, y1, r, n=7):
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def ell(cx, cy, rx, ry, n=40):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def rot(pts, ang, px, py):
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    return [(px + (x - px) * c - (y - py) * s, py + (x - px) * s + (y - py) * c) for x, y in pts]


def tr(pts, dx, dy, s=1.0, ox=0.0, oy=0.0):
    return [(ox + (x - ox) * s + dx, oy + (y - oy) * s + dy) for x, y in pts]


# ---------------------------------------------------------------- Leinwand
class Canvas:
    def __init__(self, w=W, h=H, ss=SS, bg=(0, 0, 0, 0)):
        self.w, self.h, self.ss = w, h, ss
        self.img = Image.new("RGBA", (w * ss, h * ss), bg)
        self.d = ImageDraw.Draw(self.img)

    def _p(self, pts):
        return [(x * self.ss, y * self.ss) for x, y in pts]

    def poly(self, pts, fill, outline=None, width=0):
        self.d.polygon(self._p(pts), fill=fill, outline=outline, width=max(1, int(width * self.ss)) if outline else 0)

    def line(self, pts, fill, width):
        self.d.line(self._p(pts), fill=fill, width=int(width * self.ss), joint="curve")
        r = width * self.ss / 2
        for x, y in (pts[0], pts[-1]):
            self.d.ellipse((x * self.ss - r, y * self.ss - r, x * self.ss + r, y * self.ss + r), fill=fill)

    def ring(self, cx, cy, r, width, fill):
        s = self.ss
        self.d.ellipse(((cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s), outline=fill, width=int(width * s))

    def arc(self, cx, cy, rx, ry, a0, a1, fill, width):
        s = self.ss
        self.d.arc(((cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s), a0, a1, fill=fill, width=int(width * s))

    def paste_array(self, arr):
        """arr: HxWx3 uint8 in Zielgröße, wird hochskaliert und als Grund gesetzt."""
        big = cv2.resize(arr, (self.w * self.ss, self.h * self.ss), interpolation=cv2.INTER_LINEAR)
        self.img.paste(Image.fromarray(big).convert("RGBA"), (0, 0))

    def final(self):
        return np.array(self.img.resize((self.w, self.h), Image.LANCZOS))


def block(c, pts_fn, color, rot_ang=0.0, piv=(0, 0), depth=(9, 5), hi=True, solid=None):
    """Klötzchen-Teil: dunkle Seite, Vorderseite, heller Rand oben.
    pts_fn(inset) liefert die Form; solid = Schattenfarbe (dann nur Silhouette)."""
    base = pts_fn(0)
    if solid is not None:
        c.poly(rot(base, rot_ang, *piv), solid)
        return
    side = [(x + depth[0], y + depth[1]) for x, y in base]
    c.poly(rot(side, rot_ang, *piv), shade(color, 0.68))
    c.poly(rot(base, rot_ang, *piv), color)
    if hi:
        top = pts_fn(1)
        if top:
            c.poly(rot(top, rot_ang, *piv), shade(color, 1.22))


def rblock(c, x0, y0, x1, y1, r, color, rot_ang=0.0, piv=(0, 0), depth=(9, 5), hi=True, solid=None):
    def f(mode):
        if mode == 0:
            return rrect(x0, y0, x1, y1, r)
        hh = (y1 - y0) * 0.16
        return rrect(x0 + r * 0.6, y0 + hh * 0.35, x1 - r * 0.9, y0 + hh * 0.35 + max(6, hh * 0.55), min(r, hh) * 0.5)
    block(c, f, color, rot_ang, piv, depth, hi, solid)


# ---------------------------------------------------------------- Figuren
FIGUREN = {
    "tavi": dict(hoodie="#F07A1A", pants="#2F4E7A", skin="#F6C9A0", hair="#6B4026", shoes="#F3F1EC",
                 sock_l="#2E7BE0", sock_r="#E0362E", glasses=True, hairstyle="messy"),
    "bo": dict(hoodie="#3BAE7A", pants="#4A4A5A", skin="#D9A27A", hair="#2B1D14", shoes="#E9E4DA",
               sock_l="#FFFFFF", sock_r="#FFFFFF", glasses=False, hairstyle="beanie", beanie="#F4C430"),
    "baker": dict(hoodie="#FAFAF7", pants="#E8E4DC", skin="#F3C39A", hair="#8A5A3A", shoes="#6B4B35",
                  sock_l="#FFFFFF", sock_r="#FFFFFF", glasses=False, hairstyle="chef", wide=1.18),
    "mayor": dict(hoodie="#2C2F45", pants="#23263A", skin="#EBC09A", hair="#9A9A9A", shoes="#1B1B1B",
                  sock_l="#23263A", sock_r="#23263A", glasses=False, hairstyle="bald", sash="#C8283A"),
    "granny": dict(hoodie="#4E8F5A", pants="#7A6A8A", skin="#F1CBB0", hair="#D8D8DC", shoes="#7A4E3A",
                   sock_l="#7A6A8A", sock_r="#7A6A8A", glasses=True, hairstyle="bun"),
    "mom": dict(hoodie="#D9536F", pants="#3E4A6B", skin="#F4C8A4", hair="#7A4A2A", shoes="#F0ECE4",
                sock_l="#F0ECE4", sock_r="#F0ECE4", glasses=False, hairstyle="bun"),
    "townsfolk1": dict(hoodie="#E85D75", pants="#3A3A4E", skin="#E8B48C", hair="#3A2618", shoes="#EEE",
                       sock_l="#EEE", sock_r="#EEE", glasses=False, hairstyle="short"),
    "townsfolk2": dict(hoodie="#5B8DEF", pants="#2A2A2A", skin="#C98E66", hair="#1E1410", shoes="#EEE",
                       sock_l="#EEE", sock_r="#EEE", glasses=False, hairstyle="short"),
    "townsfolk3": dict(hoodie="#9B6FD6", pants="#4A3A2A", skin="#F2C8A2", hair="#C9873C", shoes="#EEE",
                       sock_l="#EEE", sock_r="#EEE", glasses=False, hairstyle="bun"),
}

POSE0 = dict(arm_l=8, arm_r=-8, elbow_l=0, elbow_r=0, leg_l=0, leg_r=0, head=0, lean=0, lift=0,
             eyes="normal", mouth="smile", brows="normal", look=(0, 0), crouch=0, glasses_drop=0)


def figure(c, x, y, s, who="tavi", pose=None, solid=None, flip=False):
    """Zeichnet eine Figur. (x,y) = Mitte zwischen den Füßen am Boden. s = Maßstab (1.0 ≈ 720 px hoch)."""
    sp = FIGUREN[who]
    p = dict(POSE0)
    if pose:
        p.update(pose)
    wd = sp.get("wide", 1.0)
    col = {k: rgb(v) for k, v in sp.items() if isinstance(v, str) and v.startswith("#")}
    fx = -1 if flip else 1

    # Hilfsfunktion: lokale Koordinaten -> Leinwand
    lift = p["lift"]
    crouch = p["crouch"]

    def T(pts, extra_rot=0.0, piv=(0, 0)):
        pts = rot(pts, extra_rot, *piv) if extra_rot else pts
        pts = [(fx * px, py) for px, py in pts]
        pts = rot(pts, p["lean"] * fx, 0, 0)
        return [(x + px * s, y + (py - lift) * s) for px, py in pts]

    def RB(x0, y0, x1, y1, r, color, ang=0.0, piv=(0, 0), depth=(9, 5), hi=True):
        def f(mode):
            if mode == 0:
                return T(rrect(x0, y0, x1, y1, r), ang, piv)
            hh = (y1 - y0) * 0.16
            return T(rrect(x0 + r * 0.6, y0 + hh * 0.35, x1 - r * 0.9, y0 + hh * 0.35 + max(6, hh * 0.55),
                           min(r, hh) * 0.5), ang, piv)
        block(c, f, color, 0, (0, 0), (depth[0] * s * fx, depth[1] * s), hi, solid)

    def P(pts, color, ang=0.0, piv=(0, 0)):
        c.poly(T(pts, ang, piv), solid if solid is not None else color)

    leg_h = 150 - crouch * 0.6
    hip = -210 + crouch
    # Beine
    for side, legk, sock in ((-1, "leg_l", "sock_l"), (1, "leg_r", "sock_r")):
        ang = p[legk]
        piv = (side * 40, hip)
        x0, x1 = side * 40 - 36, side * 40 + 36
        RB(x0, hip, x1, -52, 16, col["pants"], ang, piv)
        if p.get("noshoes"):
            RB(x0 - 4 + side * 3, -60, x1 + 6 + side * 3, 0, 16, col[sock], ang, piv)
        else:
            RB(x0, -58, x1, -36, 6, col[sock], ang, piv, hi=False)
            RB(x0 - 6 + side * 4, -40, x1 + 8 + side * 4, 0, 14, col["shoes"], ang, piv)

    # Arme (hinten zuerst zeichnen ist hier egal, Arme vor dem Körper wirken spielzeughaft)
    def arm(side, key, ekey):
        sh = (side * 96 * wd, hip - 190)
        ang = p[key] * side
        upper = rrect(sh[0] - 30, sh[1] - 10, sh[0] + 30, sh[1] + 110, 26)
        RB(sh[0] - 30, sh[1] - 10, sh[0] + 30, sh[1] + 110, 26, shade(col["hoodie"], 0.95), ang, sh)
        el = rot([(sh[0], sh[1] + 100)], ang, *sh)[0]
        ang2 = ang + p[ekey] * side
        RB(el[0] - 28, el[1] - 10, el[0] + 28, el[1] + 95, 24, shade(col["hoodie"], 0.95), ang2, el)
        hand = rot([(el[0], el[1] + 100)], ang2, *el)[0]
        P(ell(hand[0], hand[1], 30, 30), col["skin"])
        if solid is None:
            P(ell(hand[0] - 8, hand[1] - 10, 12, 9), shade(col["skin"], 1.2))
        return upper

    # Körper
    top = hip - 230
    RB(-100 * wd, top, 100 * wd, hip + 10, 34, col["hoodie"])
    if solid is None:
        if who in ("tavi", "bo", "townsfolk1", "townsfolk2", "townsfolk3"):
            P(rrect(-62 * wd, hip - 95, 62 * wd, hip - 25, 18), shade(col["hoodie"], 0.86))  # Bauchtasche
            P(rrect(-70, top - 14, 70, top + 26, 20), shade(col["hoodie"], 0.82))  # Kapuzenkragen
            c.line(T([(-22, top + 22), (-26, top + 85)]), shade(col["hoodie"], 1.35) + (255,), 7 * s)
            c.line(T([(22, top + 22), (26, top + 85)]), shade(col["hoodie"], 1.35) + (255,), 7 * s)
        if who == "baker":
            for yy in (top + 50, top + 100, top + 150):
                P(ell(-28, yy, 9, 9), rgb("#C9C3B8"))
                P(ell(28, yy, 9, 9), rgb("#C9C3B8"))
        if "sash" in sp:
            P([(-100 * wd, top + 20), (-70 * wd, top), (100 * wd, hip - 20), (100 * wd, hip + 10), (70 * wd, hip + 10)],
              col["sash"])
        if who == "granny":
            for yy in (top + 50, top + 100, top + 150):
                P(ell(0, yy, 8, 8), rgb("#E8D9A0"))
    arm(-1, "arm_l", "elbow_l")
    arm(1, "arm_r", "elbow_r")

    # Kopf
    hb = top - 6
    hp = (0, hb)
    ha = p["head"]
    hx0, hx1, hy0, hy1 = -130, 130, hb - 285, hb
    RB(hx0, hy0, hx1, hy1, 46, col["skin"], ha, hp, depth=(11, 6))
    if solid is not None:
        _hair(c, sp, col, T, ha, hp, hy0, solid, s)
        return

    lx, ly = p["look"]
    eye_y = hy0 + 150
    # Augen
    for side in (-1, 1):
        ex = side * 52 + lx
        e = p["eyes"]
        if e == "closed":
            c.arc(*T([(ex, eye_y + 4)], ha, hp)[0], 22 * s, 12 * s, 20, 160, (40, 30, 25, 255), 6 * s)
            continue
        ry = 28 if e != "wide" else 34
        rx = 22 if e != "wide" else 27
        if e == "sly":
            ry = 15
        P(ell(ex, eye_y, rx, ry), (255, 255, 255))
        pr = 13 if e != "wide" else 11
        P(ell(ex + lx * 0.3, eye_y + 3 + ly, pr, pr + 2), (35, 28, 24))
        P(ell(ex + lx * 0.3 - 5, eye_y - 4 + ly, 5, 5), (255, 255, 255))
        if e == "sly":
            P([(ex - rx - 4, eye_y - 22), (ex + rx + 4, eye_y - 22), (ex + rx + 4, eye_y - 6), (ex - rx - 4, eye_y - 6)],
              col["skin"])
    # Brille
    if sp.get("glasses"):
        gd = p["glasses_drop"]
        for side in (-1, 1):
            gx, gy = T([(side * 52, eye_y + gd)], ha, hp)[0]
            c.ring(gx, gy, 46 * s, 9 * s, (25, 22, 20, 255))
            if who == "tavi":
                hl = T([(side * 52 - 24, eye_y + gd - 24)], ha, hp)[0]
                c.arc(hl[0] + 24 * s, hl[1] + 24 * s, 36 * s, 36 * s, 200, 250, (255, 255, 255, 170), 5 * s)
        c.line(T([(-8, eye_y + gd - 6), (8, eye_y + gd - 6)], ha, hp), (25, 22, 20, 255), 8 * s)
    # Augenbrauen
    b = p["brows"]
    for side in (-1, 1):
        bx = side * 52
        if b == "up":
            pts = [(bx - 26, eye_y - 62), (bx + 26, eye_y - 66)]
        elif b == "worried":
            pts = [(bx - 24 * side, eye_y - 52), (bx + 24 * side, eye_y - 62)]
            pts = sorted(pts)
        elif b == "angry" or b == "sly":
            pts = [(bx - 24 * side, eye_y - 62), (bx + 24 * side, eye_y - 50)]
            pts = sorted(pts)
        else:
            pts = [(bx - 24, eye_y - 56), (bx + 24, eye_y - 56)]
        c.line(T(pts, ha, hp), shade(col["hair"], 0.8) + (255,), 9 * s)
    # Mund
    my = hy0 + 222
    m = p["mouth"]
    mc = (90, 40, 35, 255)
    if m == "smile":
        mp = T([(0, my - 12)], ha, hp)[0]
        c.arc(mp[0], mp[1], 30 * s, 22 * s, 20, 160, mc, 7 * s)
    elif m == "grin":
        P([(-38, my - 12), (38, my - 12), (24, my + 16), (-24, my + 16)], (120, 45, 40))
        P([(-30, my - 10), (30, my - 10), (26, my - 2), (-26, my - 2)], (255, 255, 255))
    elif m == "o":
        P(ell(0, my, 15, 19), (110, 40, 38))
    elif m == "flat":
        c.line(T([(-22, my), (22, my)], ha, hp), mc, 7 * s)
    elif m == "talk":
        P(ell(0, my, 22, 13), (110, 40, 38))
    elif m == "smirk":
        c.line(T([(-20, my + 2), (8, my + 2), (26, my - 8)], ha, hp), mc, 7 * s)
    # Wangen
    for side in (-1, 1):
        P(ell(side * 88, hy0 + 205, 20, 11), mix(col["skin"], (240, 130, 120), 0.45))
    _hair(c, sp, col, T, ha, hp, hy0, None, s)


def _hair(c, sp, col, T, ha, hp, hy0, solid, s):
    hs = sp["hairstyle"]
    hc = col["hair"]

    def P(pts, color):
        c.poly(T(pts, ha, hp), solid if solid is not None else color)

    if hs == "messy":
        P(rrect(-138, hy0 - 22, 138, hy0 + 62, 40), hc)
        spikes = [(-140, 30), (-120, -40), (-95, 10), (-70, -62), (-35, -8), (-5, -70), (25, -10), (60, -58),
                  (88, 0), (118, -36), (140, 30)]
        P([(xx, hy0 + yy) for xx, yy in spikes] + [(140, hy0 + 40), (-140, hy0 + 40)], hc)
        P([(-138, hy0 + 30), (-150, hy0 + 90), (-118, hy0 + 60)], hc)
        P([(132, hy0 + 30), (148, hy0 + 82), (112, hy0 + 58)], hc)
        if solid is None:
            P([(-60, hy0 - 40), (-30, hy0 - 8), (-50, hy0 + 2)], shade(hc, 1.3))
    elif hs == "beanie":
        bc = rgb(sp["beanie"])
        P(rrect(-142, hy0 - 70, 142, hy0 + 70, 60), bc)
        P(rrect(-150, hy0 + 30, 150, hy0 + 82, 22), shade(bc, 0.85))
        P(ell(0, hy0 - 78, 30, 26), shade(bc, 1.1))
    elif hs == "chef":
        P(rrect(-110, hy0 - 120, 110, hy0 + 40, 30), (250, 250, 248))
        for cx in (-80, 0, 80):
            P(ell(cx, hy0 - 125, 72, 62), (250, 250, 248))
        if solid is None:
            P(rrect(-112, hy0 + 10, 112, hy0 + 44, 10), (225, 222, 215))
    elif hs == "bald":
        P(rrect(-136, hy0 + 40, -112, hy0 + 150, 10), hc)
        P(rrect(112, hy0 + 40, 136, hy0 + 150, 10), hc)
    elif hs == "bun":
        P(rrect(-136, hy0 - 12, 136, hy0 + 70, 40), hc)
        P(ell(0, hy0 - 48, 58, 50), hc)
        if solid is None:
            P(ell(-16, hy0 - 64, 18, 12), shade(hc, 1.15))
    elif hs == "short":
        P(rrect(-136, hy0 - 14, 136, hy0 + 64, 38), hc)


# ---------------------------------------------------------------- Schatten
def shadow_layer(draw_fn, alpha=0.5, blur=7, color=(30, 24, 48), M=None):
    """draw_fn(canvas) zeichnet Silhouetten mit solid-Farbe. Rückgabe: Maske 0..1 in Zielgröße.
    M = optionale 2x3-Affinmatrix (z. B. Schatten auf dem Boden)."""
    c = Canvas()
    draw_fn(c)
    a = np.array(c.img)[:, :, 3]
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    if M is not None:
        a = cv2.warpAffine(a, np.array(M, np.float32), (W, H), flags=cv2.INTER_LINEAR)
    if blur:
        small = cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), blur / 4)
        a = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR) * 0.6 + cv2.GaussianBlur(a, (0, 0), 1.2) * 0.4
    return a * alpha, color


def apply_shadow(img, mask_color, clip=None):
    mask, color = mask_color
    if clip is not None:
        mask = mask * clip
    m = mask[:, :, None]
    out = img[:, :, :3].astype(np.float32) * (1 - m) + np.array(color, np.float32) * m
    img = img.copy()
    img[:, :, :3] = out.astype(np.uint8)
    return img


SOLID = (0, 0, 0, 255)


def over(base, layer):
    """layer: RGBA uint8 Zielgröße über base RGB/RGBA."""
    a = layer[:, :, 3:4].astype(np.float32) / 255.0
    out = base[:, :, :3].astype(np.float32) * (1 - a) + layer[:, :, :3].astype(np.float32) * a
    res = base.copy()
    res[:, :, :3] = out.astype(np.uint8)
    return res


# ---------------------------------------------------------------- Hintergrund-Bausteine
def vgrad(h, w, top, bottom):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    return (np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t).repeat(w, axis=1).astype(np.uint8)


def house(c, x0, y_base, w, h, color, roof, door=True, windows=2, rows=2, chimney=False, lit=False):
    rblock(c, x0, y_base - h, x0 + w, y_base, 10, color, depth=(14, 0), hi=False)
    # Dach
    ov = 26
    c.poly([(x0 - ov, y_base - h + 6), (x0 + w / 2, y_base - h - w * 0.42), (x0 + w + ov, y_base - h + 6)], shade(roof, 0.75))
    c.poly([(x0 - ov, y_base - h), (x0 + w / 2, y_base - h - w * 0.45), (x0 + w + ov, y_base - h)], roof)
    c.poly([(x0 - ov, y_base - h), (x0 + w / 2, y_base - h - w * 0.45), (x0 + w / 2 + 10, y_base - h - w * 0.45 + 12),
            (x0 - ov + 14, y_base - h)], shade(roof, 1.18))
    if chimney:
        rblock(c, x0 + w * 0.68, y_base - h - w * 0.42, x0 + w * 0.8, y_base - h - w * 0.15, 4, shade(roof, 0.9))
    wc = (255, 226, 150) if lit else (190, 222, 240)
    fr = (255, 255, 250)
    for r in range(rows):
        for i in range(windows):
            wx = x0 + w * (i + 0.5) / windows - 34
            wy = y_base - h + 40 + r * 150
            if door and r == rows - 1 and windows % 2 == 1 and i == windows // 2:
                continue
            c.poly(rrect(wx - 8, wy - 8, wx + 76, wy + 100, 10), fr)
            c.poly(rrect(wx, wy, wx + 68, wy + 92, 6), wc)
            c.poly([(wx, wy), (wx + 30, wy), (wx, wy + 40)], shade(wc, 1.25))
            c.line([(wx + 34, wy), (wx + 34, wy + 92)], fr, 6)
            c.line([(wx, wy + 46), (wx + 68, wy + 46)], fr, 6)
    if door:
        dx = x0 + w / 2 - 45
        c.poly(rrect(dx - 8, y_base - 190, dx + 98, y_base, 12), fr)
        c.poly(rrect(dx, y_base - 182, dx + 90, y_base, 40), shade(color, 0.55))
        c.poly(ell(dx + 72, y_base - 90, 7, 7), (230, 190, 80))


def tree(c, x, y, s, col=(92, 170, 96)):
    rblock(c, x - 18 * s, y - 160 * s, x + 18 * s, y, 8, (122, 82, 52))
    for dx, dy, r in ((-60, -230, 90), (60, -240, 95), (0, -320, 110), (0, -200, 100)):
        c.poly(ell(x + dx * s + 10, y + dy * s + 10, r * s, r * s * 0.9), shade(col, 0.72))
    for dx, dy, r in ((-60, -230, 90), (60, -240, 95), (0, -320, 110), (0, -200, 100)):
        c.poly(ell(x + dx * s, y + dy * s, r * s, r * s * 0.9), col)
    c.poly(ell(x - 40 * s, y - 350 * s, 40 * s, 28 * s), shade(col, 1.25))


def lantern(c, x, y, h=520, on=False):
    rblock(c, x - 10, y - h, x + 10, y, 4, (52, 58, 70), depth=(5, 0))
    c.poly(rrect(x - 34, y - h - 80, x + 34, y - h, 10), (52, 58, 70))
    glow = (255, 214, 120) if on else (210, 220, 228)
    c.poly(rrect(x - 24, y - h - 70, x + 24, y - h - 10, 6), glow)
    c.poly([(x - 42, y - h - 80), (x, y - h - 112), (x + 42, y - h - 80)], (52, 58, 70))


def clock_tower(c, x, y_base, w=230, h=900, color=(236, 214, 170)):
    rblock(c, x, y_base - h, x + w, y_base, 10, color, depth=(16, 0))
    c.poly([(x - 30, y_base - h), (x + w / 2, y_base - h - 300), (x + w + 30, y_base - h)], (178, 74, 64))
    c.poly([(x - 30, y_base - h), (x + w / 2, y_base - h - 300), (x + w / 2 + 12, y_base - h - 290), (x - 14, y_base - h)],
           (205, 98, 86))
    cx, cy = x + w / 2, y_base - h + 150
    c.poly(ell(cx, cy, 82, 82), (90, 70, 50))
    c.poly(ell(cx, cy, 72, 72), (252, 248, 235))
    for i in range(12):
        a = math.radians(i * 30)
        c.line([(cx + 58 * math.sin(a), cy - 58 * math.cos(a)), (cx + 66 * math.sin(a), cy - 66 * math.cos(a))],
               (60, 50, 40), 5)
    return cx, cy


def clock_hands(c, cx, cy, hour, minute):
    am = math.radians(minute * 6)
    ah = math.radians((hour % 12) * 30 + minute * 0.5)
    c.line([(cx, cy), (cx + 52 * math.sin(am), cy - 52 * math.cos(am))], (40, 34, 30), 7)
    c.line([(cx, cy), (cx + 34 * math.sin(ah), cy - 34 * math.cos(ah))], (40, 34, 30), 10)
    c.poly(ell(cx, cy, 9, 9), (180, 60, 50))


def vignette(img, strength=0.35):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
    f = 1 - strength * np.clip(d - 0.35, 0, 1) ** 1.5
    out = img.copy()
    out[:, :, :3] = (img[:, :, :3].astype(np.float32) * f[:, :, None]).astype(np.uint8)
    return out


def grade(img, tint, amount):
    out = img.copy()
    out[:, :, :3] = (img[:, :, :3].astype(np.float32) * (1 - amount) +
                     img[:, :, :3].astype(np.float32) * np.array(tint, np.float32) / 255.0 * amount).astype(np.uint8)
    return out


# ---------------------------------------------------------------- Text
def title(img, text, y, size=96, fg=(255, 255, 255), bg=(28, 22, 40), accent=None, scale=1.0, alpha=1.0):
    """Titelkarte mit abgerundetem Kasten, zentriert. accent = Wort in Gelb."""
    if alpha <= 0 or scale <= 0.01:
        return img
    font = ImageFont.truetype(FONT, int(size * scale))
    tmp = Image.new("RGBA", (W, 400), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad = int(34 * scale)
    x0 = (W - tw) / 2 - pad
    y0 = 200 - th / 2 - pad
    d.rounded_rectangle((x0, y0, x0 + tw + 2 * pad, y0 + th + 2 * pad), radius=int(28 * scale), fill=bg + (225,))
    words = text.split(" ")
    cx = (W - tw) / 2
    for i, wd in enumerate(words):
        col = (255, 212, 59) if accent and wd.strip(".?!:,") == accent else fg
        d.text((cx, 200 - th / 2 - bbox[1]), wd, font=font, fill=col + (255,))
        cx += d.textlength(wd + " ", font=font)
    arr = np.array(tmp)
    arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * alpha).astype(np.uint8)
    full = np.zeros((H, W, 4), np.uint8)
    top = int(y - 200)
    a0, a1 = max(0, top), min(H, top + 400)
    full[a0:a1] = arr[a0 - top:a1 - top]
    return over(img, full)
