"""Produktionsstraße für eine Folge.

Aufruf: python3 werkzeuge/pipeline.py folgen/002 [stimme|bilder|ton|schnitt|alles]
Die Folge braucht eine plan.py mit: TITEL_FOLGE, ZEILEN, SZENEN, ANIMIERT, KAMERA, TITEL, SCHLUESSEL, SFX, MUSIK.
"""
import importlib.util
import json
import math
import os
import subprocess
import sys
import wave

import cv2
import numpy as np

WZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, WZ)
from zeichner import title, W, H  # noqa

SR = 44100
FPS = 30
FPS_ANIM = 15
STIMME = os.path.join(WZ, "stimmen/en_US-joe-medium.onnx")


def lade_plan(ordner):
    spec = importlib.util.spec_from_file_location("plan", os.path.join(ordner, "plan.py"))
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, ordner)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- Stimme
def stimme(ordner, plan):
    d = os.path.join(ordner, "_stimme")
    os.makedirs(d, exist_ok=True)
    t, out = 0.0, []
    for i, z in enumerate(plan.ZEILEN, 1):
        f = os.path.join(d, f"{i:02d}.wav")
        sprech = z.replace("Mr.", "Mister")
        kv = getattr(plan, "STIMME", None)
        if kv and kv.startswith("kokoro:"):
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "kokoro"))
            from sprich import sprich
            sprich(sprech, f, kv.split(":")[1], getattr(plan, "TEMPO", 1.05))
            su = getattr(plan, "SPEEDUP", 1.0)
            if su != 1.0:
                tmp = f + ".su.wav"
                os.replace(f, tmp)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"asetrate=24000*{su},aresample=24000", f], check=True)
                os.remove(tmp)
            ph = getattr(plan, "PITCH", 1.0)
            if ph != 1.0:
                tmp = f + ".tmp.wav"
                os.replace(f, tmp)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"rubberband=pitch={ph}:formant=preserved", f], check=True)
                os.remove(tmp)
        else:
            subprocess.run(["python3", "-m", "piper", "-m", STIMME, "-f", f], input=sprech.encode(), capture_output=True, check=True)
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
        pause = getattr(plan, "PAUSEN", {}).get(i, 0.25)
        out.append((i, round(t, 2), round(t + dur + pause, 2), z))
        t += dur + pause
    json.dump(out, open(os.path.join(d, "zeiten.json"), "w"))
    print("Stimme:", round(t, 1), "s")
    return out


def zeiten(ordner):
    return json.load(open(os.path.join(ordner, "_stimme/zeiten.json")))


# ---------------------------------------------------------------- Bilder
def bilder(ordner, plan, nur=None):
    Z = zeiten(ordner)
    B = os.path.join(ordner, "bilder")
    os.makedirs(B, exist_ok=True)
    for nr, fn in plan.SZENEN.items():
        if nur and nr not in nur:
            continue
        a, b = Z[nr - 1][1], Z[nr - 1][2]
        if nr in plan.ANIMIERT:
            d = os.path.join(B, f"{nr:02d}")
            os.makedirs(d, exist_ok=True)
            n = int(math.ceil((b - a + 0.8) * FPS_ANIM)) + 1
            for i in range(n):
                img = fn(i / FPS_ANIM)
                cv2.imwrite(os.path.join(d, f"{i:04d}.png"), cv2.cvtColor(img[:, :, :3], cv2.COLOR_RGB2BGR),
                            [cv2.IMWRITE_PNG_COMPRESSION, 1])
        else:
            img = fn(0.0)
            cv2.imwrite(os.path.join(B, f"{nr:02d}.png"), cv2.cvtColor(img[:, :, :3], cv2.COLOR_RGB2BGR),
                        [cv2.IMWRITE_PNG_COMPRESSION, 1])
        print("Bild", nr, flush=True)


def kontaktbogen(ordner, plan):
    tiles = []
    for nr, fn in plan.SZENEN.items():
        img = fn(0.6)
        small = cv2.resize(img[:, :, :3], (270, 480), interpolation=cv2.INTER_AREA)
        cv2.putText(small, f"{nr:02d}", (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
        tiles.append(small)
    while len(tiles) % 6:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)]
    os.makedirs(os.path.join(ordner, "vorschau"), exist_ok=True)
    p = os.path.join(ordner, "vorschau/kontakt.png")
    cv2.imwrite(p, cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
    return p


# ---------------------------------------------------------------- Ton
rng = np.random.default_rng(7)


def _wav(pfad):
    raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", pfad, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"])
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def _schreibe(pfad, x):
    x = np.clip(x, -1, 1)
    with wave.open(pfad, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def _put(dst, x, t0):
    i = int(t0 * SR)
    if 0 <= i < len(dst):
        x = x[:len(dst) - i]
        dst[i:i + len(x)] += x


def nh(n):
    return 440 * 2 ** ((n - 69) / 12)


def pluck(freq, dur, amp=0.3):
    n = int(dur * SR)
    p = max(2, int(SR / freq))
    buf = rng.uniform(-1, 1, p).astype(np.float32)
    out = np.zeros(n, np.float32)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.996 * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    return out * amp


def glock(freq, dur, amp=0.18):
    t = np.arange(int(dur * SR)) / SR
    return amp * np.exp(-t * 6) * (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2.76 * t) * np.exp(-t * 10))


def bass(freq, dur, amp=0.35):
    t = np.arange(int(dur * SR)) / SR
    return amp * np.minimum(1, t * 60) * np.exp(-t * 3.5) * (np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(4 * np.pi * freq * t))


def pad(freqs, dur, amp=0.06):
    t = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, t / 0.8) * np.minimum(1, (dur - t) / 0.8)
    x = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.2 * t)) for f in freqs)
    return amp * env * x / len(freqs)


def tick(amp=0.05):
    t = np.arange(int(0.05 * SR)) / SR
    return amp * rng.uniform(-1, 1, len(t)).astype(np.float32) * np.exp(-t * 90)


def musik(ende, modus):
    N = int(ende * SR)
    m = np.zeros(N, np.float32)
    cache = {}
    if modus == "witzig":
        bpm, akk = 112, [(48, [60, 64, 67, 72]), (45, [57, 60, 64, 69]), (41, [53, 57, 60, 65]), (43, [55, 59, 62, 67])]
        mel = [72, 74, 76, 79, 76, 74, 72, None, 69, 72, 76, 74, 72, 69, None, 67,
               65, 69, 72, 74, 72, 69, 65, None, 67, 71, 74, 79, 77, 74, 71, None]
    else:  # mystery: a-Moll, langsam, Spieluhr
        bpm, akk = 84, [(45, [57, 60, 64, 69]), (41, [53, 57, 60, 65]), (48, [55, 60, 64, 67]), (40, [52, 56, 59, 64])]
        mel = [76, None, 72, None, 69, None, 72, 74, 77, None, 76, None, 72, None, None, None,
               76, None, 79, None, 76, 74, 72, None, 71, None, 68, None, 71, None, None, None]
    beat = 60 / bpm
    t, takt = 0.0, 0
    while t < ende:
        root, chord = akk[takt % 4]
        if modus == "witzig":
            _put(m, bass(nh(root), beat * 1.8), t)
            _put(m, bass(nh(root + 7), beat * 1.8, 0.25), t + 2 * beat)
            for k in range(8):
                n = chord[[0, 2, 1, 3, 2, 1, 3, 2][k]]
                if n not in cache:
                    cache[n] = pluck(nh(n), 0.45, 0.16)
                _put(m, cache[n], t + k * beat / 2)
                _put(m, tick(0.035 if k % 2 else 0.02), t + k * beat / 2)
        else:
            _put(m, pad([nh(x) for x in chord[:3]], 4 * beat + 0.8, 0.09), t)
            _put(m, bass(nh(root - 12), beat * 3.5, 0.3), t)
            for k in (0, 2):
                _put(m, tick(0.02), t + k * beat)
        for k in range(8):
            n = mel[(takt % 4) * 8 + k]
            if n is not None and (takt % 8 >= 4 or modus != "witzig"):
                _put(m, glock(nh(n), 0.9 if modus != "witzig" else 0.6, 0.16), t + k * beat / 2)
        t += 4 * beat
        takt += 1
    return m


def swoosh(d=0.35, amp=0.25):
    n = int(d * SR)
    x = np.convolve(rng.uniform(-1, 1, n).astype(np.float32), np.ones(25) / 25, "same")
    return amp * x * np.sin(np.linspace(0, np.pi, n)) ** 2 * 4


def boing(amp=0.3):
    t = np.arange(int(0.45 * SR)) / SR
    f = 180 + 260 * np.exp(-t * 6) * (1 + 0.3 * np.sin(2 * np.pi * 18 * t))
    return amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)


def pling(amp=0.25):
    return glock(nh(88), 0.8, amp) + glock(nh(95), 0.8, amp * 0.5)


def klick(amp=0.35):
    t = np.arange(int(0.08 * SR)) / SR
    return amp * (rng.uniform(-1, 1, len(t)) * np.exp(-t * 120) + np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 80)).astype(np.float32)


def quietsch(amp=0.28):
    t = np.arange(int(0.32 * SR)) / SR
    f = 1400 + 900 * np.sin(np.pi * t / 0.32) + 120 * np.sin(2 * np.pi * 30 * t)
    return amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.32) ** 0.5


def tapsen(amp=0.25):
    out = np.zeros(int(1.2 * SR), np.float32)
    for k in range(6):
        t = np.arange(int(0.06 * SR)) / SR
        s = amp * np.sin(2 * np.pi * 220 * t) * np.exp(-t * 60)
        i = int(k * 0.2 * SR)
        out[i:i + len(s)] += s
    return out


def schnarch(amp=0.18):
    t = np.arange(int(0.9 * SR)) / SR
    x = np.convolve(rng.uniform(-1, 1, len(t)).astype(np.float32), np.ones(60) / 60, "same") * 6
    return amp * x * np.sin(np.pi * t / 0.9) * (0.6 + 0.4 * np.sin(2 * np.pi * 28 * t))


def stampf(amp=0.5):
    t = np.arange(int(0.35 * SR)) / SR
    f = 70 * np.exp(-t * 4) + 35
    return amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def bell(amp=0.3):
    t = np.arange(int(2.5 * SR)) / SR
    return amp * np.exp(-t * 1.6) * (np.sin(2 * np.pi * 330 * t) + 0.5 * np.sin(2 * np.pi * 660 * 1.01 * t) +
                                     0.3 * np.sin(2 * np.pi * 990 * 0.99 * t))


EFFEKTE = dict(swoosh=swoosh, boing=boing, pling=pling, klick=klick, quietsch=quietsch, tapsen=tapsen,
               schnarch=schnarch, stampf=stampf, glocke=bell)


def ton(ordner, plan):
    Z = zeiten(ordner)
    ende = Z[-1][2] + 0.7
    N = int(ende * SR)
    st = np.zeros(N, np.float32)
    sprechdauer = []
    for nr, a, b, _ in Z:
        s = _wav(os.path.join(ordner, f"_stimme/{nr:02d}.wav"))
        _put(st, s, a)
        sprechdauer.append(len(s) / SR)
    mus = musik(ende, plan.MUSIK["modus"])
    tt = np.arange(N) / SR
    lv = np.ones(N, np.float32)
    zz = {nr: (a, b) for nr, a, b, _ in Z}
    for nr, art in plan.MUSIK.get("ereignisse", []):
        a, b = zz[nr]
        v = {"stopp": 0.0, "leise": 0.45, "still": 0.08, "normal": 1.0}[art]
        lv[(tt >= a) & (tt < b)] = v
    k = int(0.25 * SR)
    lv = np.convolve(lv, np.ones(k) / k, "same")
    lv[:int(0.4 * SR)] *= np.linspace(0, 1, int(0.4 * SR))
    lv[-int(1.2 * SR):] *= np.linspace(1, 0, int(1.2 * SR))
    mus *= lv
    fx = np.zeros(N, np.float32)
    for nr, off, art, amp in plan.SFX:
        _put(fx, EFFEKTE[art](amp), zz[nr][0] + off)
    d = os.path.join(ordner, "_ton")
    os.makedirs(d, exist_ok=True)
    _schreibe(os.path.join(d, "stimme.wav"), st)
    _schreibe(os.path.join(d, "musik.wav"), mus * 0.55)
    _schreibe(os.path.join(d, "sfx.wav"), fx)
    _untertitel(ordner, plan, Z, sprechdauer)
    print("Ton fertig:", round(ende, 1), "s")


def _zeit(s):
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def _bloecke(text):
    w = text.upper().split()
    out, cur = [], []
    for wd in w:
        cur.append(wd)
        if wd == "MR.":
            continue
        if len(" ".join(cur)) >= 9 or wd[-1] in ".?,!" or len(cur) == 3:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def _untertitel(ordner, plan, Z, sprechdauer):
    ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 2", "",
           "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
           "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
           "MarginR, MarginV, Encoding",
           "Style: Sub,Poppins,118,&H00FFFFFF,&H00FFFFFF,&H00201418,&H64000000,-1,0,0,0,100,100,0,0,1,10,4,2,50,50,470,1",
           "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for (nr, a, b, text), sd in zip(Z, sprechdauer):
        bl = _bloecke(text)
        lg = [len(" ".join(x)) + 2 for x in bl]
        t0 = a + 0.05
        key = plan.SCHLUESSEL.get(nr, "").strip(".,?!").upper()
        for x, l in zip(bl, lg):
            ende = min(t0 + sd * l / sum(lg), b)
            worte = [("{\\c&H3BD4FF&}" + wd + "{\\c&HFFFFFF&}") if key and wd.strip(".,?!") == key else wd for wd in x]
            ass.append(f"Dialogue: 0,{_zeit(t0)},{_zeit(ende)},Sub,,0,0,0,,"
                       "{\\fad(40,0)\\t(0,90,\\fscx108\\fscy108)\\t(90,160,\\fscx100\\fscy100)}" + " ".join(worte))
            t0 = ende
    open(os.path.join(ordner, "_ton/untertitel.ass"), "w").write("\n".join(ass) + "\n")


# ---------------------------------------------------------------- Schnitt
def schnitt(ordner, plan, ausgabe="folge.mp4"):
    Z = zeiten(ordner)
    ende = Z[-1][2] + 0.7
    B = os.path.join(ordner, "bilder")
    cache = {}

    def bild(nr, t):
        d = os.path.join(B, f"{nr:02d}")
        if os.path.isdir(d):
            n = len(os.listdir(d))
            p = os.path.join(d, f"{min(n - 1, int(t * getattr(plan, 'FPS_ANIM', FPS_ANIM))):04d}.png")
        else:
            p = os.path.join(B, f"{nr:02d}.png")
        if p not in cache:
            if len(cache) > 40:
                cache.clear()
            cache[p] = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)
        return cache[p]

    def ease(x):
        return 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, x)))

    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", "_ton/stimme.wav", "-i", "_ton/musik.wav", "-i", "_ton/sfx.wav",
           "-filter_complex",
           "[1:a]volume=1.0[v];[2:a]volume=0.55[m];[3:a]volume=0.8[s];"
           "[v][m][s]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,volume=3dB,alimiter=limit=0.85,"
           "aresample=44100,aformat=channel_layouts=stereo[a];"
           "[0:v]ass=_ton/untertitel.ass:fontsdir=" + os.path.join(os.path.dirname(WZ), "fonts") + "[vid]",
           "-map", "[vid]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", ausgabe]
    if not getattr(plan, "MUSIK_AN", True):
        cmd = [c.replace("[2:a]volume=0.55[m]", "[2:a]volume=0[m]") if isinstance(c, str) else c for c in cmd]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=ordner)
    for f in range(int(round(ende * FPS))):
        T = f / FPS
        nr = next((z[0] for z in Z if z[1] <= T < z[2]), Z[-1][0])
        a, b = Z[nr - 1][1], Z[nr - 1][2]
        if nr == Z[-1][0]:
            b = ende
        t = T - a
        u = t / (b - a)
        z0, z1, dx0, dx1, wk = plan.KAMERA.get(nr, (1.0, 1.05, 0, 0, 0))
        e = ease(u) if not (z1 - z0 > 0.1) else ease(min(1, t / 0.35))
        z = z0 + (z1 - z0) * e
        dx = dx0 + (dx1 - dx0) * e
        ox = wk * math.sin(t * 2 * math.pi * 7) if wk else 0
        oy = wk * 0.6 * math.cos(t * 2 * math.pi * 6) if wk else 0
        M = np.array([[z, 0, (1 - z) * W / 2 - dx * z + ox], [0, z, (1 - z) * 1000 + oy]], np.float32)
        img = cv2.warpAffine(bild(nr, t), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        for text, y, size, acc in plan.TITEL.get(nr, []):
            sc = min(1.0, 0.6 + t / 0.25 * 0.4) if t < 0.25 else 1.0
            img = title(img, text, y, size=size, accent=acc, scale=sc)[:, :, :3]
        p.stdin.write(np.ascontiguousarray(img[:, :, :3]).tobytes())
    p.stdin.close()
    p.wait()
    print("Video:", os.path.join(ordner, ausgabe))


def pruefbogen(ordner, video="folge.mp4"):
    Z = zeiten(ordner)
    ende = Z[-1][2] + 0.7
    ts = np.linspace(0.3, ende - 0.3, 20)
    ims = []
    for t in ts:
        raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", os.path.join(ordner, video),
                                       "-frames:v", "1", "-vf", "scale=216:384", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"])
        im = np.frombuffer(raw, np.uint8).reshape(384, 216, 3).copy()
        cv2.putText(im, f"{t:.1f}", (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        ims.append(im)
    sheet = np.vstack([np.hstack(ims[i:i + 10]) for i in (0, 10)])
    os.makedirs(os.path.join(ordner, "_pruefung"), exist_ok=True)
    pth = os.path.join(ordner, "_pruefung/sheet.jpg")
    cv2.imwrite(pth, sheet)
    lu = subprocess.run(["ffmpeg", "-hide_banner", "-i", os.path.join(ordner, video), "-af", "loudnorm=print_format=summary",
                         "-f", "null", "-"], capture_output=True, text=True).stderr
    li = [l for l in lu.splitlines() if "Input Integrated" in l or "Input True Peak" in l]
    print("\n".join(li))
    return pth


if __name__ == "__main__":
    ordner = os.path.abspath(sys.argv[1])
    schritt = sys.argv[2] if len(sys.argv) > 2 else "alles"
    plan = lade_plan(ordner)
    if schritt in ("stimme", "alles"):
        stimme(ordner, plan)
    if schritt == "kontakt":
        print(kontaktbogen(ordner, plan))
    if schritt in ("bilder", "alles"):
        bilder(ordner, plan, [int(x) for x in sys.argv[3:]] or None)
    if schritt in ("ton", "alles"):
        ton(ordner, plan)
    if schritt in ("schnitt", "alles"):
        schnitt(ordner, plan)
        print(pruefbogen(ordner))
