"""Gemeinsame Kulissen und Helfer für alle Folgen (Bramblewick)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zeichner import *  # noqa

WALL = 1420     # Unterkante der Hauswände
FEET = 1600     # Füße auf dem Gehweg
STREET = 1700


# ---------------------------------------------------------------- Kulissen
def street_bg(mode="day", houses=None, tower=False, clock=(4, 30)):
    if mode == "day":
        sky = vgrad(H, W, (128, 194, 242), (248, 232, 205))
    elif mode == "afternoon":
        sky = vgrad(H, W, (120, 170, 230), (255, 205, 150))
    else:  # evening
        sky = vgrad(H, W, (52, 60, 120), (232, 140, 110))
    c = Canvas()
    c.paste_array(sky)
    # Wolken
    if mode != "evening":
        for cx, cy, s in ((180, 260, 1.0), (820, 380, 0.8), (560, 150, 0.6)):
            for dx, r in ((-70, 60), (0, 85), (75, 62)):
                c.poly(ell(cx + dx * s, cy, r * s * 1.1, r * s * 0.8), (255, 255, 255, 230))
    hs = houses or [(-80, 470, 640, "#F4B6C2", "#C65A5A", True), (390, 400, 720, "#BFE3D0", "#4F74BE", False),
                    (790, 420, 600, "#FFE3A3", "#C6855A", True)]
    lit = mode == "evening"
    cc = None
    if tower:
        cc = clock_tower(c, 410, WALL, 260, 940)
    for x0, w, h, col, roof, chim in hs:
        house(c, x0, WALL, w, h, rgb(col), rgb(roof), windows=2, rows=3 if h > 600 else 2, chimney=chim, lit=lit)
    if tower:
        clock_hands(c, cc[0], cc[1], *clock)
    # Gehweg und Straße
    c.poly([(0, WALL), (W, WALL), (W, STREET), (0, STREET)], (216, 208, 197))
    for i in range(-60, W + 60, 150):
        c.line([(i, WALL), (i - 40, STREET)], (198, 190, 179), 4)
    c.line([(0, WALL + 2), (W, WALL + 2)], (190, 182, 170), 6)
    c.poly([(0, STREET), (W, STREET), (W, H), (0, H)], (112, 114, 124))
    c.poly([(0, STREET), (W, STREET), (W, STREET + 26), (0, STREET + 26)], (168, 168, 174))
    for i in range(40, W, 260):
        c.poly(rrect(i, 1830, i + 150, 1848, 8), (236, 236, 230))
    img = c.final()
    if mode == "afternoon":
        img = grade(img, (255, 214, 170), 0.25)
    if mode == "evening":
        img = grade(img, (150, 150, 230), 0.35)
    return img


def wall_clip():
    m = np.zeros((H, W), np.float32)
    m[:WALL] = 1
    m[WALL:WALL + 8] = np.linspace(1, 0, 8)[:, None]
    return m


def floor_clip():
    m = np.zeros((H, W), np.float32)
    m[WALL:] = 1
    return m


def ground_matrix(fy, k=0.95, sq=0.22):
    """Schatten fällt nach rechts vorn auf den Boden."""
    return [[1, -k, k * fy], [0, -sq, (1 + sq) * fy]]


def fig_layer(draws):
    c = Canvas()
    for d in draws:
        d(c)
    return c.final()


def with_shadows(bg, wall_draws=(), ground_draws=(), wall_alpha=0.5, wall_blur=8, ground=None, clip=None):
    img = bg
    if ground_draws:
        for fy, fn in ground_draws:
            g = shadow_layer(fn, alpha=0.42, blur=14, M=ground_matrix(fy) if ground != "blob" else None)
            img = apply_shadow(img, g, floor_clip() if clip is None else None)
    if wall_draws:
        sh = shadow_layer(lambda c: [d(c) for d in wall_draws], alpha=wall_alpha, blur=wall_blur)
        img = apply_shadow(img, sh, wall_clip() if clip is None else clip)
    return img


def blob(x, y, rx=170, ry=30):
    return lambda c: c.poly(ell(x, y, rx, ry), SOLID)


def finish(img, vig=0.32):
    return vignette(img, vig)


# ---------------------------------------------------------------- Innenräume
def interior(wall, panel, floor, window=None, light=(255, 236, 200)):
    c = Canvas()
    c.paste_array(vgrad(H, W, shade(wall, 1.05), shade(wall, 0.92)))
    c.poly([(0, 1100), (W, 1100), (W, WALL), (0, WALL)], panel)
    c.line([(0, 1100), (W, 1100)], shade(panel, 0.8), 10)
    for i in range(0, W, 135):
        c.line([(i, 1110), (i, WALL)], shade(panel, 0.85), 4)
    c.poly([(0, WALL), (W, WALL), (W, H), (0, H)], floor)
    for i in range(-400, W + 400, 110):
        c.line([(i, WALL), (W / 2 + (i - W / 2) * 2.4, H)], shade(floor, 0.85), 4)
    if window:
        x0, y0, x1, y1 = window
        c.poly(rrect(x0 - 16, y0 - 16, x1 + 16, y1 + 16, 14), (250, 246, 238))
        c.paste_array  # noqa
        c.poly(rrect(x0, y0, x1, y1, 8), (170, 214, 245))
        c.poly([(x0, y0), (x0 + (x1 - x0) * 0.5, y0), (x0, y0 + (y1 - y0) * 0.45)], (205, 232, 250))
        c.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], (250, 246, 238), 12)
        c.line([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)], (250, 246, 238), 12)
    return c


def bread(c, x, y, s=1.0):
    c.poly(ell(x + 6, y + 6, 70 * s, 38 * s), (150, 90, 40))
    c.poly(ell(x, y, 70 * s, 38 * s), (214, 150, 80))
    for dx in (-30, 0, 30):
        c.line([(x + dx * s - 10, y - 18 * s), (x + dx * s + 10, y + 4 * s)], (240, 200, 140), 6)


# ---------------------------------------------------------------- Figuren-Kürzel
def F(x, y, s, who, pose=None, flip=False):
    return lambda c: figure(c, x, y, s, who, pose, flip=flip)


def S(x, y, s, who, pose=None, flip=False):
    return lambda c: figure(c, x, y, s, who, pose, solid=SOLID, flip=flip)


WALLDX, WALLDY = 200, -70   # Verschiebung Figur -> Wandschatten (Licht von links)


def dino(c, x, y, s, step=0.0, solid=SOLID):
    """Freundlicher Dino-Umriss (Füße bei x,y)."""
    def P(pts):
        c.poly([(x + px * s, y + py * s) for px, py in pts], solid)
    P(ell(0, -330, 210, 150))                                         # Körper
    P([(150, -380), (420, -470 + 30 * math.sin(step)), (430, -430 + 30 * math.sin(step)), (180, -260)])  # Schwanz
    P(rrect(-260, -640, -60, -430, 60))                                # Hals/Kopf
    P(rrect(-380, -680, -120, -540, 50))                               # Kopf
    P([(-300, -545), (-140, -545), (-160, -510), (-290, -515)])        # Kiefer
    for i in range(5):
        P([(-60 + i * 60, -470), (-35 + i * 60, -530), (-10 + i * 60, -470)])  # Zacken
    lf = 40 * math.sin(step)
    P(rrect(-120, -220 - max(0, lf), -40, 0 - max(0, lf), 25))         # Beine
    P(rrect(40, -220 - max(0, -lf), 120, 0 - max(0, -lf), 25))
    P(rrect(-170, -380, -120, -300, 18))                               # Ärmchen




# ---------------------------------------------------------------- Erweiterungen (Folge 2+)
def glow(img, x, y, r, color=(255, 210, 120), strength=0.8):
    """Weiches Licht (additiv), auf Viertelgröße berechnet."""
    h4, w4 = H // 4, W // 4
    yy, xx = np.mgrid[0:h4, 0:w4].astype(np.float32)
    d = np.sqrt((xx - x / 4) ** 2 + (yy - y / 4) ** 2) / (r / 4)
    g = np.clip(1 - d, 0, 1) ** 2 * strength
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    out = img.copy()
    add = g[:, :, None] * np.array(color, np.float32)
    out[:, :, :3] = np.clip(img[:, :, :3].astype(np.float32) + add, 0, 255).astype(np.uint8)
    return out


def light_cone(img, x, y_top, y_bot, w_top, w_bot, color=(255, 214, 140), strength=0.35):
    m = np.zeros((H, W), np.uint8)
    pts = np.array([[x - w_top / 2, y_top], [x + w_top / 2, y_top], [x + w_bot / 2, y_bot], [x - w_bot / 2, y_bot]], np.int32)
    cv2.fillPoly(m, [pts], 255)
    m = cv2.GaussianBlur(cv2.resize(m, (W // 4, H // 4)), (0, 0), 6)
    m = cv2.resize(m, (W, H)).astype(np.float32) / 255 * strength
    out = img.copy()
    out[:, :, :3] = np.clip(img[:, :, :3].astype(np.float32) + m[:, :, None] * np.array(color, np.float32), 0, 255).astype(np.uint8)
    return out


def night_street(lights=(True, True, True), tower=True, clock=(9, 0), stars=True, darkness=0.0, lit_windows=True,
                 lantern_x=(140, 560, 960)):
    """Nachtstraße. lights: an/aus je Laterne. darkness 0..1 macht alles dunkler."""
    sky = vgrad(H, W, (14, 18, 48), (52, 48, 96))
    c = Canvas()
    c.paste_array(sky)
    if stars:
        rng = np.random.default_rng(3)
        for _ in range(70):
            x, y, r = rng.uniform(0, W), rng.uniform(0, 900), rng.uniform(1.5, 3.5)
            c.poly(ell(x, y, r, r), (255, 255, 230, 220))
    c.poly(ell(860, 240, 70, 70), (250, 244, 214))
    c.poly(ell(885, 225, 62, 62), (22, 26, 60))
    cc = None
    if tower:
        cc = clock_tower(c, 410, WALL, 260, 940, color=(150, 140, 170))
    hs = [(-80, 470, 640, "#8E7FA8", "#5E4A78", True), (720, 450, 600, "#7F8FB0", "#4A5A80", True)]
    for x0, w, h, col, roof, chim in hs:
        house(c, x0, WALL, w, h, rgb(col), rgb(roof), windows=2, rows=3 if h > 600 else 2, chimney=chim, lit=lit_windows)
    if tower:
        clock_hands(c, cc[0], cc[1], *clock)
    c.poly([(0, WALL), (W, WALL), (W, STREET), (0, STREET)], (92, 92, 118))
    for i in range(-60, W + 60, 150):
        c.line([(i, WALL), (i - 40, STREET)], (80, 80, 104), 4)
    c.poly([(0, STREET), (W, STREET), (W, H), (0, H)], (48, 50, 70))
    c.poly([(0, STREET), (W, STREET), (W, STREET + 26), (0, STREET + 26)], (78, 78, 98))
    for x, on in zip(lantern_x, lights):
        lantern(c, x, FEET + 30, 640, on=on)
    img = c.final()
    for x, on in zip(lantern_x, lights):
        if on:
            img = glow(img, x, FEET + 30 - 640 - 40, 260, strength=0.55)
            img = light_cone(img, x, FEET - 640, FEET + 60, 60, 420, strength=0.28)
    if darkness:
        img = grade(img, (40, 40, 80), darkness)
    return img


def dog(c, x, y, s=1.0, tail=0.0, solid=None, ear="#8A5A3A"):
    """Biscuit: kleiner weißer Hund mit braunem Ohr. (x,y) = Pfoten am Boden."""
    def P(pts, col):
        c.poly([(x + px * s, y + py * s) for px, py in pts], solid if solid is not None else col)
    white = (246, 244, 238)
    P(rrect(-120, -170, 120, -60, 40), shade(white, 0.85) if solid is None else None)
    P(rrect(-125, -175, 115, -65, 40), white)
    for lx in (-95, -45, 45, 85):
        P(rrect(lx - 16, -80, lx + 16, 0, 12), white)
    P(rot([(110, -150), (190, -240), (205, -228), (125, -135)], tail * 25, 110, -150), white)
    P(rrect(-210, -290, -60, -150, 40), white)
    P(rrect(-200, -300, -150, -200, 18), rgb(ear))
    P(rrect(-110, -290, -66, -205, 18), white)
    if solid is None:
        c.poly(ell(x - 160 * s, y - 225 * s, 12 * s, 14 * s), (30, 24, 22))
        c.poly(ell(x - 108 * s, y - 225 * s, 12 * s, 14 * s), (30, 24, 22))
        c.poly(ell(x - 136 * s, y - 190 * s, 16 * s, 11 * s), (40, 30, 28))
        c.arc(x - 136 * s, y - 180 * s, 22 * s, 14 * s, 20, 160, (90, 40, 35, 255), 5 * s)


def burst(img, x, y, text="SQUEAK!", size=70, color=(255, 214, 59), rot_deg=-8, scale=1.0):
    """Comic-Knall mit Text."""
    if scale <= 0.01:
        return img
    c = Canvas()
    n = 14
    r1, r2 = 150 * scale * size / 70, 105 * scale * size / 70
    pts = []
    for i in range(2 * n):
        r = r1 if i % 2 == 0 else r2
        a = math.pi * i / n
        pts.append((x + r * 1.25 * math.cos(a), y + r * 0.8 * math.sin(a)))
    c.poly([(px + 8, py + 8) for px, py in pts], (40, 30, 40, 200))
    c.poly(pts, color)
    font = ImageFont.truetype(FONT, int(size * scale * SS))
    tb = c.d.textbbox((0, 0), text, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    c.d.text((x * SS - tw / 2, y * SS - th / 2 - tb[1]), text, font=font, fill=(40, 24, 40, 255))
    lay = c.final()
    if rot_deg:
        M = cv2.getRotationMatrix2D((x, y), rot_deg, 1.0)
        lay = cv2.warpAffine(lay, M, (W, H))
    return over(img, lay)


def bubble(img, x, y, text, size=54, tail_dx=-60):
    """Sprechblase."""
    c = Canvas()
    font = ImageFont.truetype(FONT, int(size * SS))
    tb = c.d.textbbox((0, 0), text, font=font)
    tw, th = (tb[2] - tb[0]) / SS, (tb[3] - tb[1]) / SS
    pad = 34
    c.poly(rrect(x - tw / 2 - pad + 6, y - th / 2 - pad + 8, x + tw / 2 + pad + 6, y + th / 2 + pad + 8, 40), (30, 24, 40, 140))
    c.poly([(x - 20, y + th / 2 + pad - 4), (x + 20, y + th / 2 + pad - 4), (x + tail_dx, y + th / 2 + pad + 60)], (255, 255, 255))
    c.poly(rrect(x - tw / 2 - pad, y - th / 2 - pad, x + tw / 2 + pad, y + th / 2 + pad, 40), (255, 255, 255))
    c.d.text(((x - tw / 2) * SS, (y - th / 2) * SS - tb[1]), text, font=font, fill=(40, 30, 40, 255))
    return over(img, c.final())


# ---------------------------------------------------------------- Requisiten (Folge 4+)
def key(c, x, y, s=1.0, col=(232, 190, 70), rot_deg=0):
    pts_ring = ell(x - 60 * s, y, 42 * s, 42 * s)
    hole = ell(x - 60 * s, y, 18 * s, 18 * s)
    shaft = rrect(x - 25 * s, y - 12 * s, x + 90 * s, y + 12 * s, 6)
    teeth = [rrect(x + 50 * s, y + 8 * s, x + 64 * s, y + 34 * s, 3), rrect(x + 72 * s, y + 8 * s, x + 86 * s, y + 26 * s, 3)]
    allp = [pts_ring, shaft] + teeth
    for p in allp:
        c.poly(rot([(px + 5, py + 6) for px, py in p], rot_deg, x, y), shade(col, 0.6))
    for p in allp:
        c.poly(rot(p, rot_deg, x, y), col)
    c.poly(rot(hole, rot_deg, x, y), (40, 34, 50, 255))
    c.poly(rot(ell(x - 72 * s, y - 14 * s, 9 * s, 6 * s), rot_deg, x, y), shade(col, 1.3))


def box(c, x, y, w=260, h=170, col=(150, 96, 60), open_=False):
    rblock(c, x - w / 2, y - h, x + w / 2, y, 14, col, depth=(14, 6))
    c.poly(rrect(x - w / 2 + 20, y - h * 0.6, x + w / 2 - 20, y - h * 0.5, 4), shade(col, 0.75))
    c.poly(rrect(x - 22, y - h * 0.62, x + 22, y - h * 0.38, 6), (232, 190, 70))
    if open_:
        c.poly([(x - w / 2, y - h), (x + w / 2, y - h), (x + w / 2 - 20, y - h - 120), (x - w / 2 + 20, y - h - 120)],
               shade(col, 1.15))
        c.poly(ell(x, y - h - 10, w * 0.35, 26), (255, 236, 170, 200))


def letter(c, x, y, w=220, h=150, rot_deg=-6):
    p = rot(rrect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, 6), rot_deg, x, y)
    c.poly([(px + 6, py + 8) for px, py in p], (60, 50, 60, 120))
    c.poly(p, (250, 246, 232))
    for i in range(4):
        c.line(rot([(x - w / 2 + 24, y - h / 2 + 30 + i * 26), (x + w / 2 - 30 - (i == 3) * 70, y - h / 2 + 30 + i * 26)],
                   rot_deg, x, y), (120, 110, 150, 255), 5)


def cake(c, x, y, s=1.0, candles=13):
    rblock(c, x - 170 * s, y - 150 * s, x + 170 * s, y, 22, (250, 220, 230), depth=(12, 6))
    c.poly(rrect(x - 175 * s, y - 165 * s, x + 175 * s, y - 120 * s, 22), (255, 250, 245))
    for i in range(5):
        c.poly(ell(x - 140 * s + i * 70 * s, y - 120 * s, 22 * s, 18 * s), (255, 250, 245))
    for i in range(candles):
        cx = x - 150 * s + i * (300 * s / max(1, candles - 1))
        c.poly(rrect(cx - 6 * s, y - 230 * s, cx + 6 * s, y - 165 * s, 3), [(120, 170, 240), (240, 120, 150), (250, 210, 90)][i % 3])
        c.poly(ell(cx, y - 245 * s, 8 * s, 14 * s), (255, 200, 80))


def library(warm=True):
    c = Canvas()
    c.paste_array(vgrad(H, W, (96, 70, 52), (70, 50, 38)))
    cols = [(178, 60, 60), (60, 110, 170), (70, 140, 90), (210, 160, 60), (130, 80, 150), (220, 120, 70)]
    for sx in (0, 560):
        rblock(c, sx + 20, 200, sx + 500, 1440, 8, (110, 74, 48), depth=(12, 0), hi=False)
        for shelf in range(5):
            y = 300 + shelf * 230
            c.poly(rrect(sx + 30, y + 180, sx + 490, y + 200, 3), (86, 56, 36))
            x = sx + 40
            k = 0
            while x < sx + 470:
                bw = 26 + (k * 7) % 22
                bh = 140 + (k * 13) % 40
                col = cols[(k + shelf) % len(cols)]
                c.poly(rrect(x, y + 180 - bh, x + bw, y + 180, 3), col)
                c.poly(rrect(x + 4, y + 180 - bh + 14, x + bw - 4, y + 180 - bh + 22, 1), shade(col, 1.3))
                x += bw + 3
                k += 1
    c.poly([(0, WALL), (W, WALL), (W, H), (0, H)], (150, 110, 80))
    for i in range(-400, W + 400, 110):
        c.line([(i, WALL), (W / 2 + (i - W / 2) * 2.4, H)], (130, 94, 66), 4)
    img = c.final()
    if warm:
        img = glow(img, W / 2, 200, 700, color=(255, 210, 140), strength=0.25)
    return img


def bedroom(night=False):
    c = interior(rgb("#C9D8F0") if not night else rgb("#3A4470"), rgb("#8FA0C8") if not night else rgb("#2E355A"),
                 rgb("#B08A64") if not night else rgb("#5A4A40"), window=(660, 300, 980, 720))
    if night:
        c.poly(rrect(660, 300, 980, 720, 8), (20, 24, 60))
        c.poly(ell(880, 400, 36, 36), (250, 244, 214))
    # Schreibtisch
    rblock(c, 80, 1240, 640, 1310, 12, rgb("#A0704A"), depth=(0, 12))
    rblock(c, 110, 1310, 160, 1700, 8, rgb("#7E5634"))
    rblock(c, 560, 1310, 610, 1700, 8, rgb("#7E5634"))
    c.poly([(470, 1240), (540, 1060), (600, 1060)], (60, 60, 70))
    c.poly([(520, 1080), (640, 1080), (610, 1000), (550, 1000)], (250, 210, 120))
    return c.final()


def sheet(c, x, y, rot_deg=0, done=False, s=1.0):
    p = rot(rrect(x - 90 * s, y - 120 * s, x + 90 * s, y + 120 * s, 6), rot_deg, x, y)
    c.poly([(px + 6, py + 8) for px, py in p], (40, 40, 60, 110))
    c.poly(p, (255, 255, 250))
    for i in range(6):
        c.line(rot([(x - 70 * s, y - 90 * s + i * 34 * s), (x + 70 * s, y - 90 * s + i * 34 * s)], rot_deg, x, y),
               (170, 190, 230, 255), 3)
        if done and i < 5:
            c.line(rot([(x - 60 * s, y - 96 * s + i * 34 * s), (x + (20 + (i * 17) % 40) * s, y - 96 * s + i * 34 * s)],
                       rot_deg, x, y), (60, 60, 90, 255), 4)


def pencil(c, x, y, rot_deg=0, s=1.0):
    p = rot([(x - 110 * s, y - 12 * s), (x + 70 * s, y - 12 * s), (x + 110 * s, y), (x + 70 * s, y + 12 * s),
             (x - 110 * s, y + 12 * s)], rot_deg, x, y)
    c.poly(p, (250, 200, 60))
    c.poly(rot([(x + 70 * s, y - 12 * s), (x + 110 * s, y), (x + 70 * s, y + 12 * s)], rot_deg, x, y), (240, 210, 170))
    c.poly(rot(rrect(x - 125 * s, y - 12 * s, x - 100 * s, y + 12 * s, 4), rot_deg, x, y), (240, 130, 150))


def ant(c, x, y, s=1.0, col=(60, 40, 40), leg=0.0):
    for i, (dx, r) in enumerate(((-40, 20), (0, 16), (42, 26))):
        c.poly(ell(x + dx * s, y - 40 * s, r * s * 1.2, r * s), col)
    for i in (-1, 0, 1):
        a = leg * (1 if i % 2 else -1)
        c.line([(x + i * 16 * s, y - 34 * s), (x + i * 26 * s + a * 10 * s, y)], col + (255,), 5 * s)
    c.line([(x - 52 * s, y - 52 * s), (x - 70 * s, y - 80 * s)], col + (255,), 4 * s)
    c.poly(ell(x - 46 * s, y - 46 * s, 5 * s, 5 * s), (255, 255, 255))


def grass_world():
    """Bodenperspektive: riesige Grashalme (Tavi ist winzig)."""
    c = Canvas()
    c.paste_array(vgrad(H, W, (150, 210, 250), (230, 245, 220)))
    for i in range(26):
        x = (i * 97) % (W + 200) - 100
        h = 900 + (i * 131) % 600
        c.poly([(x - 40, H), (x + 40, H), (x + 10 + (i % 3 - 1) * 60, H - h)], (80 + (i * 17) % 50, 160 + (i * 7) % 40, 80))
    c.poly([(0, 1640), (W, 1640), (W, H), (0, H)], (120, 90, 60))
    for i in range(40):
        c.poly(ell((i * 53) % W, 1680 + (i * 37) % 200, 14, 9), (150, 118, 84))
    return c.final()
