"""render3d/NN/####.png (540x960) -> bilder/NN/####.png (1080x1920), Farbe kräftiger + wärmer, leichter Glow für Szene 1."""
import os, sys, glob, math, cv2, numpy as np
H_ = os.path.dirname(os.path.abspath(__file__))
SAT = np.clip(np.arange(256) * 1.25, 0, 255).astype(np.uint8)
CON = np.clip((np.arange(256) - 128) * 1.08 + 132, 0, 255).astype(np.uint8)
WARM = [np.clip(np.arange(256) * f, 0, 255).astype(np.uint8) for f in (1.0, 1.0, 1.04)]  # BGR: R leicht hoch
def vign(h, w, s):
    y, x = np.ogrid[:h, :w]; r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
    return (1 - s * np.clip(r - 0.4, 0, 1) ** 1.6).astype(np.float32)
V = {0.3: vign(1920, 1080, 0.3), 0.4: vign(1920, 1080, 0.4)}
for d in sorted(glob.glob(os.path.join(H_, "render3d", "[0-9][0-9]"))):
    nr = int(os.path.basename(d)); out = os.path.join(H_, "bilder", f"{nr:02d}"); os.makedirs(out, exist_ok=True)
    v = V[0.4 if nr in (19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29) else 0.3]
    for f in sorted(glob.glob(os.path.join(d, "*.png"))):
        o = os.path.join(out, os.path.basename(f))
        if os.path.exists(o) and os.path.getmtime(o) > os.path.getmtime(f): continue
        im = cv2.resize(cv2.imread(f), (1080, 1920), interpolation=cv2.INTER_CUBIC)
        hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); hsv[:, :, 1] = cv2.LUT(hsv[:, :, 1], SAT)
        im = cv2.LUT(cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR), CON)
        b, g, r = cv2.split(im); im = cv2.merge([b, g, cv2.LUT(r, WARM[2])])
        im = (im.astype(np.float32) * v[:, :, None]).astype(np.uint8)
        if False:
            k = int(os.path.basename(f)[:4]); a = 0.5 + 0.5 * math.sin(k / 30 * 6)
            glow = np.zeros_like(im); cv2.circle(glow, (540, 1010), 330, (80, 90, 255), -1)
            glow = cv2.GaussianBlur(glow, (0, 0), 120); im = cv2.addWeighted(im, 1.0, glow, 0.18 + 0.18 * a, 0)
        cv2.imwrite(o, im, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    print("Szene", nr, flush=True)
