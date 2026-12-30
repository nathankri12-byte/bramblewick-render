"""Clip säubern und hochskalieren: helle Einzelbild-Pünktchen raus, Helligkeit beruhigen, Real-ESRGAN auf 1080 Breite. python fein.py ein.avi aus.mp4 [breite hoehe]"""
import sys, subprocess, time, os, urllib.request, numpy as np, cv2
ein, aus = sys.argv[1:3]; B, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1080, 1920); t0 = time.time()
c = cv2.VideoCapture(ein); fps = c.get(5) or 24; F = []
while True:
    ok, f = c.read()
    if not ok: break
    F.append(f)
F = np.stack(F); n = len(F)
def entflimmern(F):
    A = F.copy(); weg = 0
    for i in range(n):
        v, h = F[max(0, i - 1)], F[min(n - 1, i + 1)]
        if i in (0, n - 1): v = h = F[1 if i == 0 else n - 2]
        g = F[i].astype(np.int16).max(2); u = np.maximum(v.astype(np.int16).max(2), h.astype(np.int16).max(2))
        klein = cv2.morphologyEx(F[i].max(2), cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))  # nur kleine helle Flecken
        m = ((g - u > 16) & (klein > 18)).astype(np.uint8); m = cv2.dilate(m, np.ones((5, 5), np.uint8)); weg += int(m.sum())
        if m.any():
            w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.6)[..., None].clip(0, 1); e = cv2.medianBlur(np.minimum(F[i], np.maximum(v, h)), 5); A[i] = (F[i] * (1 - w) + e * w).astype(np.uint8)
    return A, weg / n
F, w1 = entflimmern(F); F, w2 = entflimmern(F); print("Pünktchen je Bild", round(w1), "->", round(w2), flush=True)
m = F.reshape(n, -1).mean(1); z = np.convolve(np.pad(m, 3, "edge"), np.ones(7) / 7, "valid"); F = np.stack([np.clip(f * float(np.clip(a / b, .96, 1.04)), 0, 255).astype(np.uint8) for f, a, b in zip(F, z, m)])
try:
    import torch; from spandrel import ModelLoader
    p = os.path.expanduser("~/x4.pth"); os.path.exists(p) or urllib.request.urlretrieve("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth", p)
    net = ModelLoader(device="cpu").load_from_file(p).model.eval(); torch.set_num_threads(os.cpu_count())
except Exception as e: net = None; print("ohne Real-ESRGAN:", e)
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{B}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "13", "-preset", "medium", "-pix_fmt", "yuv420p", aus], stdin=subprocess.PIPE)
for f in F:
    h, b = f.shape[:2]; k = max(B / b, H / h); ziel = (round(b * k), round(h * k)); gl = cv2.resize(f, ziel, interpolation=cv2.INTER_LANCZOS4)
    if net is not None:
        with torch.inference_mode(): y = net(torch.from_numpy(f[..., ::-1].copy()).permute(2, 0, 1)[None].float() / 255)[0].permute(1, 2, 0).clamp(0, 1).numpy()[..., ::-1]
        y = cv2.resize((y * 255).astype(np.uint8), ziel, interpolation=cv2.INTER_AREA); f = cv2.addWeighted(y, .8, gl, .2, 0)  # etwas Original gegen Wachsgesichter
    else: f = gl
    x0, y0 = (ziel[0] - B) // 2, (ziel[1] - H) // 2; ff.stdin.write(f[y0:y0 + H, x0:x0 + B].tobytes())
ff.stdin.close(); ff.wait(); print("fein", n, "Bilder", round(time.time() - t0), "s")
