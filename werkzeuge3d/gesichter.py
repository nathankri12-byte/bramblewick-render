"""Anime-Gesichter als PNG (transparent) für die Blockfiguren."""
from PIL import Image, ImageDraw
import sys

def face(path, mood="smile", glasses=True, eyes="#3A2416", blush=True, S=1024, moustache=None, old=False):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def E(cx, cy, rx, ry, **k): d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], **k)
    ey = S * 0.47
    for sx in (-1, 1):
        cx = S / 2 + sx * S * 0.17
        if mood == "schock":
            E(cx, ey - 6, 80, 104, fill="#FFFFFF")
            E(cx, ey + 4, 24, 30, fill="#160C06")
            E(cx - 8, ey - 6, 7, 8, fill="#FFFFFF")
            d.arc([cx - 60, ey - 190, cx + 60, ey - 120], 200, 340, fill="#4A2C1A", width=16)
            if glasses:
                d.rounded_rectangle([cx - 110, ey - 115, cx + 110, ey + 105], radius=70, outline="#1A1A22", width=18)
            continue
        if mood == "closed":
            d.arc([cx - 70, ey - 40, cx + 70, ey + 40], 200, 340, fill="#2A1A10", width=16)
        else:
            E(cx, ey, 62, 84, fill="#FFFFFF")
            E(cx, ey + 8, 54, 74, fill=eyes)
            E(cx, ey + 22, 34, 46, fill="#160C06")
            E(cx - 18, ey - 18, 18, 22, fill="#FFFFFF")
            E(cx + 20, ey + 32, 8, 9, fill="#FFFFFF")
            d.arc([cx - 66, ey - 92, cx + 66, ey + 20], 205, 335, fill="#160C06", width=14)  # Lid-Strich
        by = ey - 140 if mood != "worried" else ey - 130
        if mood == "worried":
            d.line([(cx - 50 * sx * -1, by + 10), (cx + 50 * sx * -1, by - 18)], fill="#4A2C1A", width=16)
        else:
            d.arc([cx - 60, by - 10, cx + 60, by + 40], 200, 340, fill="#4A2C1A", width=16)
        if glasses:
            d.rounded_rectangle([cx - 105, ey - 100, cx + 105, ey + 95], radius=70, outline="#1A1A22", width=18)
        if blush:
            E(cx + sx * 40, ey + 140, 62, 26, fill=(255, 140, 150, 150))
    if glasses:
        d.line([(S / 2 - 70, ey - 20), (S / 2 + 70, ey - 20)], fill="#1A1A22", width=16)
    if old:
        for sx in (-1, 1):
            cx = S / 2 + sx * S * 0.17
            d.arc([cx - 70, ey + 60, cx + 70, ey + 110], 200, 340, fill=(160, 110, 90, 160), width=8)
    my = S * 0.70
    if moustache:
        d.chord([S / 2 - 120, my - 80, S / 2 + 120, my + 10], 180, 360, fill=moustache)
    if mood == "smile":
        d.arc([S / 2 - 70, my - 50, S / 2 + 70, my + 40], 20, 160, fill="#3A1A14", width=16)
    elif mood == "grin":
        d.chord([S / 2 - 90, my - 50, S / 2 + 90, my + 70], 0, 180, fill="#5A1E1E")
        d.rectangle([S / 2 - 70, my + 8, S / 2 + 70, my + 26], fill="#FFFFFF")
    elif mood == "schock":
        E(S / 2, my + 30, 95, 125, fill="#4A1414")
        E(S / 2, my + 95, 60, 40, fill="#E0606A")
        d.rectangle([S / 2 - 70, my - 82, S / 2 + 70, my - 62], fill="#FFFFFF")
    elif mood in ("o", "worried"):
        E(S / 2, my + 10, 32, 40, fill="#5A1E1E")
    elif mood == "closed":
        d.arc([S / 2 - 60, my - 40, S / 2 + 60, my + 30], 20, 160, fill="#3A1A14", width=16)
    bb = int(S * 0.16)
    im = im.crop((bb, bb, S - bb, S - bb)).resize((S, S))
    im.save(path)

if __name__ == "__main__":
    for m in ("smile", "grin", "o", "worried", "closed", "schock"):
        face(f"face_lily_{m}.png", m, glasses=False, eyes="#2A5A3A")
        face(f"face_mailman_{m}.png", m, glasses=False, eyes="#2A2A3A", moustache="#3A2A1E", blush=False)
        face(f"face_eli_{m}.png", m, glasses=True)
        face(f"face_bo_{m}.png", m, glasses=False, eyes="#2A3A20")
        face(f"face_mayor_{m}.png", m, glasses=False, eyes="#2A2A3A", moustache="#8A8A90", blush=False)
        face(f"face_granny_{m}.png", m, glasses=True, eyes="#4A3A5A", old=True)
        face(f"face_baker_{m}.png", m, glasses=False, eyes="#3A2416", moustache="#5A3A22")
        face(f"face_kid1_{m}.png", m, glasses=False, eyes="#2A2A50")
        face(f"face_kid2_{m}.png", m, glasses=False, eyes="#4A2A16")
    print("ok")
