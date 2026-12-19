"""Schlichte Block-Gesichter (klassischer Avatar-Stil, eigene Zeichnung) als PNG mit Transparenz."""
from PIL import Image, ImageDraw

def face(path, mood="smile", glasses=False, S=1024, moustache=None, **_):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def E(cx, cy, rx, ry, **k): d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], **k)
    K = "#141414"; ey = S * 0.44
    for sx in (-1, 1):
        cx = S / 2 + sx * S * 0.13
        if mood == "closed":
            d.line([(cx - 40, ey), (cx + 40, ey)], fill=K, width=20)
        elif mood == "schock":
            E(cx, ey, 72, 80, fill="#FFFFFF", outline=K, width=12); E(cx, ey + 6, 18, 20, fill=K)
        else:
            E(cx, ey, 30, 52, fill=K); E(cx - 8, ey - 22, 9, 12, fill="#FFFFFF")
        if mood == "worried":
            d.line([(cx - 55 * -sx, ey - 105), (cx + 55 * -sx, ey - 75)], fill=K, width=18)
        if mood in ("schock",):
            d.line([(cx - 55, ey - 130), (cx + 55, ey - 140 + 20 * sx)], fill=K, width=18)
        if glasses:
            d.rounded_rectangle([cx - 95, ey - 80, cx + 95, ey + 75], radius=30, outline=K, width=12)
    if glasses:
        d.line([(S / 2 - 40, ey - 10), (S / 2 + 40, ey - 10)], fill=K, width=12)
    my = S * 0.66
    if moustache:
        d.rounded_rectangle([S / 2 - 110, my - 60, S / 2 + 110, my - 20], radius=20, fill=moustache)
    if mood == "smile":
        d.arc([S / 2 - 120, my - 110, S / 2 + 120, my + 40], 25, 155, fill=K, width=20)
    elif mood == "grin":
        d.chord([S / 2 - 130, my - 90, S / 2 + 130, my + 70], 0, 180, fill=K)
        d.chord([S / 2 - 110, my - 70, S / 2 + 110, my + 10], 0, 180, fill="#FFFFFF")
    elif mood == "o":
        E(S / 2, my, 48, 58, fill=K)
    elif mood == "worried":
        d.arc([S / 2 - 90, my - 10, S / 2 + 90, my + 90], 205, 335, fill=K, width=20)
    elif mood == "schock":
        E(S / 2, my + 30, 110, 140, fill=K); E(S / 2, my + 120, 60, 36, fill="#D8505A")
    elif mood == "closed":
        d.arc([S / 2 - 110, my - 100, S / 2 + 110, my + 40], 25, 155, fill=K, width=20)
    bb = int(S * 0.12)
    im.crop((bb, bb, S - bb, S - bb)).resize((S, S)).save(path)

if __name__ == "__main__":
    for m in ("smile", "grin", "o", "worried", "closed", "schock"):
        face(f"face_eli_{m}.png", m, glasses=True)
        face(f"face_bo_{m}.png", m)
        face(f"face_mayor_{m}.png", m, moustache="#8A8A90")
        face(f"face_granny_{m}.png", m, glasses=True)
        face(f"face_baker_{m}.png", m, moustache="#5A3A22")
        face(f"face_kid1_{m}.png", m)
        face(f"face_kid2_{m}.png", m)
        face(f"face_lily_{m}.png", m)
        face(f"face_mailman_{m}.png", m, moustache="#3A2A1E")
    print("ok")
