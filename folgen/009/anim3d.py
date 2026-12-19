"""Folge 9 – 30-fps-Animation in Blender. python3 anim3d.py <teil> <anzahl_teile>
Rendert alle Bilder aller Szenen nach render3d/NN/####.png (halbe Auflösung, 4 Samples)."""
import sys, os, math, json, time
import numpy as np, soundfile as sf
H_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H_, "../../werkzeuge3d"))
from blockwelt import *
FPS = 30
Z = json.load(open(os.path.join(H_, "_stimme/zeiten.json")))

_env = {}
def amp(nr, t):
    """Lautstärke der Sprechzeile nr zur Zeit t (0..1)."""
    if nr not in _env:
        x, sr = sf.read(os.path.join(H_, "_stimme", f"{nr:02d}.wav"))
        if x.ndim > 1: x = x.mean(1)
        hop = sr // FPS
        e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x) - hop, hop)] + [0])
        _env[nr] = (e / (e.max() + 1e-9), FPS)
    e, f = _env[nr]; i = int(t * f)
    return float(e[i]) if 0 <= i < len(e) else 0.0

def mund(nr, t, ruhe="smile", blink_off=0.0):
    if (t + blink_off) % 2.7 < 0.1: return "closed"
    a = amp(nr, t)
    return "o" if a > 0.55 else ("grin" if a > 0.2 else ruhe)

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def tag(sc, warm=False):
    if warm: himmel(sc, oben="#E89A6A", unten="#FFD7A0", stark=0.8); licht_warm(3.2, rot=(70, -20, -50))
    else: himmel(sc); licht_warm(4.0)
def walk(t, f=1.8, amp_=32): return amp_ * math.sin(t * 2 * math.pi * f)

# ---------------- Szenen: f(sc, t, nr)
def s1(sc, t, nr):
    stadt(); tafel(0, 0, hl=2); tag(sc)
    kamera(sc, (0, -6.0 + 0.5 * ease(t / 2.5), 2.5), (0, 0, 2.45), lens=40, fokus=5.8, blende=2.8)

def s2(sc, t, nr):
    stadt(); tafel(0, 1.5); tag(sc)
    sh = 40 * ease(t / 0.4) * (1 - 0.3 * ease((t - 1.0) / 0.4))
    figur("kid1", (-2.2, -0.6, 0), "worried", yaw=20 + 10 * math.sin(t * 2), arm_l=(0, sh, 0), arm_r=(0, -sh, 0))
    figur("granny", (2.3, -0.4, 0), "o", yaw=-20, arm_l=(0, sh * 0.8, 0), arm_r=(0, -sh * 0.8, 0), head_tilt=5 * math.sin(t * 3))
    figur("kid2", (0.2, -1.8, 0), "worried", yaw=180 + 15 * math.sin(t * 2.5))
    kamera(sc, (0.3 - 0.4 * ease(t / 1.6), -10.5, 2.6), (0, 0, 2.2), lens=32, fokus=10.0, blende=4)

def s3(sc, t, nr):   # Bo rennt und erstarrt
    stadt(); tafel(-3.0, 2.0, hl=0); tag(sc)
    run = t < 0.55
    x = -1.2 + min(t, 0.55) * 3.6
    sw = walk(t, 2.6, 40) if run else 0
    fz = 1 if not run else 0
    figur("bo", (x, 0, 0.05 * abs(math.sin(t * 16)) if run else 0), "o" if fz else "smile", yaw=-75,
          arm_l=(sw if run else 45, 0, 0), arm_r=(-sw if run else -45, 0, 0),
          leg_l=(-sw if run else -40, 0, 0), leg_r=(sw if run else 35, 0, 0), head_tilt=8 * fz)
    kamera(sc, (0.6, -6.4, 2.0), (0.3 + x * 0.3, 0, 1.6), lens=40, fokus=6.4, blende=2.2)

def s4(sc, t, nr):   # Bäcker: Hände vor den Mund
    stadt(nacht_an=True); tag(sc, warm=True)
    up = ease((t - 0.3) / 0.35)
    figur("baker", (0, 0, 0), "worried" if up > 0.5 else mund(nr, t), arm_r=(-95 * up, 0, 0), arm_l=(-95 * up, 0, 0))
    kamera(sc, (0, -4.8 + 0.3 * ease(t / 1.8), 2.3), (0, 0, 2.0), lens=45, fokus=4.6, blende=2.0)

def s5(sc, t, nr):   # Eli nah, spricht
    stadt(); tafel(1.2, 3.0, hl=2); tag(sc)
    figur("eli", (-0.4, 0, 0), mund(nr, t, "worried"), yaw=-20 + 8 * ease(t / 1.5), head_tilt=6 * math.sin(t * 2))
    kamera(sc, (-0.6, -3.1 + 0.25 * ease(t / 2), 2.45), (-0.4, 0, 2.3), lens=50, fokus=3.0, blende=1.6)

def s6(sc, t, nr):   # alle folgen den Regeln, steif
    stadt(); tafel(0, 2.6); tag(sc)
    for i, (who, x) in enumerate((("granny", -1.9), ("baker", 0), ("mayor", 1.9))):
        figur(who, (x, -0.2 if who == "baker" else 0, 0), "smile", yaw=(8, 0, -8)[i] + 3 * math.sin(t * 3 + i),
              head_tilt=2 * math.sin(t * 4 + i))
    kamera(sc, (-0.8 + 1.6 * ease(t / 2.3), -8.6, 2.3), (0, 0, 2.0), lens=34, fokus=8.6, blende=3)

def s7(sc, t, nr):   # Eli fragt den Bürgermeister
    stadt(); tag(sc)
    g = -60 - 20 * math.sin(t * 5) * (amp(nr, t) > 0.2)
    figur("eli", (-1.0, 0, 0), mund(nr, t), yaw=-55, arm_r=(g, 0, 0))
    figur("mayor", (1.0, 0.2, 0), "o" if t > 1.0 else "smile", yaw=55 - 20 * (1 - ease(t / 0.6)))
    kamera(sc, (0, -6.0 + 0.4 * ease(t / 2), 2.3), (0, 0, 2.0), lens=40, fokus=6.0, blende=2.2)

def s8(sc, t, nr):   # Bürgermeister schüttelt den Kopf
    stadt(); tafel(-1.5, 3.5); tag(sc)
    figur("mayor", (0, 0, 0), "worried", yaw=-10 + 14 * math.sin(t * 9) * (1 - ease((t - 0.8) / 0.5)), head_tilt=-5)
    kamera(sc, (0, -3.0 + 0.2 * ease(t / 1.4), 2.4), (0, 0, 2.3), lens=50, fokus=2.9, blende=1.6)

def s9(sc, t, nr):   # Nacht: zur Rückseite schleichen, Lampe schwenkt
    stadt(nacht_an=True); nacht(sc)
    tafel(0.8, 1.0, back=True)
    w = ease(t / 1.6); sw = walk(t, 1.4, 22) * (1 - w)
    ex, ey = -2.2 + 1.0 * w, 3.6 - 1.0 * w
    figur("eli", (ex, ey, 0), "o", yaw=200, arm_r=(-80, 0, 0), leg_l=(-sw, 0, 0), leg_r=(sw, 0, 0))
    figur("bo", (ex - 1.0, ey + 0.4, 0), "worried", yaw=200, leg_l=(sw, 0, 0), leg_r=(-sw, 0, 0))
    spot((ex + 0.2, ey - 0.4, 1.9), (0.8 + 0.6 * math.sin(t * 2.2), 1.1, 2.4), energy=900, angle=22)
    lampe((-3.0, 5.0, 3.0), 300, color=(0.7, 0.8, 1.0), size=1.0)
    kamera(sc, (-4.0, 7.5, 2.6), (0.0, 1.5, 2.0), lens=36, fokus=6.5, blende=2.4)

def s10(sc, t, nr):  # eingeritzte Schrift, Licht wandert
    nacht(sc)
    box((0, 0, 2.5), (3.0, 0.2, 2.2), "#7A5034", bevel=0.05)
    for tx, z, sz in (("WRITTEN BY", 3.3, 0.2), ("THE KIDS OF", 3.02, 0.2), ("BRAMBLEWICK", 2.7, 0.25), ("1952", 2.36, 0.27)):
        text3d(tx, (0, 0.105, z), sz, "#E8C090", rot=(90, 0, 180), extrude=0.008)
    sx = -0.9 + 1.5 * ease(t / 2.5)
    spot((sx, 2.8, 3.4), (sx * 0.6, 0, 2.8), energy=260, angle=50)
    lampe((-1.5, 2.5, 2.0), 60, color=(0.6, 0.7, 1.0), size=1.0)
    kamera(sc, (0, 3.9 - 0.4 * ease(t / 3), 2.45), (0, 0, 2.45), lens=50, fokus=3.6, blende=2.8)

def s11(sc, t, nr):  # Eli und Bo schauen sich an
    stadt(nacht_an=True); nacht(sc)
    turn = ease((t - 0.3) / 0.4)
    figur("eli", (-0.55, 0, 0), mund(nr, t, "o"), yaw=-25 + 30 * turn)
    figur("bo", (0.6, 0.2, 0), "o", yaw=25 - 30 * turn, head_tilt=-5 * turn)
    spot((0, -2.5, 2.3), (0, 0, 2.3), energy=300, angle=60)
    lampe((1.5, -2.5, 3.5), 250, color=(0.7, 0.8, 1.0), size=1.0)
    kamera(sc, (0, -3.7 + 0.2 * ease(t / 1.4), 2.4), (0, 0, 2.25), lens=45, fokus=3.6, blende=1.8)

def s12(sc, t, nr):  # Eli schreibt Regel 4
    stadt(); tafel(0.6, 0.6, rule4=True); tag(sc)
    figur("eli", (-0.6, -0.4, 0), mund(nr, t, "grin"), yaw=-35, arm_r=(-110 + 8 * math.sin(t * 14), 0, 4 * math.sin(t * 9)))
    kamera(sc, (-1.6, -5.4 + 0.3 * ease(t / 1.6), 2.4), (0.2, 0, 2.2), lens=38, fokus=5.2, blende=2.4)

def s13(sc, t, nr):  # Tafel mit Regel 4
    stadt(); tafel(0, 0, rule4=True, hl=3); tag(sc)
    kamera(sc, (0, -5.9 + 0.5 * ease(t / 1.7), 2.5), (0, 0, 2.45), lens=40, fokus=5.6, blende=2.8)

def s14(sc, t, nr):  # Eli winkt und spricht
    stadt(); tafel(1.8, 2.5, rule4=True); tag(sc)
    wv = ease(t / 0.3)
    figur("eli", (-0.3, 0, 0), mund(nr, t, "grin"), yaw=10, arm_l=(0, 8 + 155 * wv + 12 * math.sin(t * 12) * wv, 0),
          head_tilt=-6 * wv)
    kamera(sc, (-0.1, -5.4 + 0.3 * ease(t / 3), 2.2), (0.0, 0, 1.95), lens=40, fokus=5.2, blende=2.0)

SZ = {i: globals()[f"s{i}"] for i in range(1, 15)}

def jobs():
    J = []
    for i, (nr, a, b, _) in enumerate(Z):
        dur = (b - a) + (0.75 if nr == Z[-1][0] else 0.05)
        n = int(math.ceil(dur * FPS)) + 1
        J += [(nr, k) for k in range(n)]
    return J

if __name__ == "__main__":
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
