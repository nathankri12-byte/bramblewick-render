"""Schnitt: viele kurze Clips + Stimme + Musik + Schrift -> fertiger Film. python schnitt.py plan.json clips/ stimme.wav worte.json aus.mp4"""
import json, sys, subprocess, os, re, difflib, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
plan = json.load(open(sys.argv[1])); clips, stimme, worte, aus = sys.argv[2:6]; W = json.load(open(worte)); R = 48000; FPS = 24; HOCH = plan["format"] == "9:16"; B, H = (1080, 1920) if HOCH else (1920, 1080)
HIER = os.path.dirname(os.path.abspath(__file__)); FONT = os.path.join(HIER, "../fonts")
def lauf(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)
def dauer(q): return float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", q]).split()[0])
VOR = 0.35; KARTE = 2.9  # Vorlauf, Schlusskarte
norm = lambda s: re.sub(r"[^a-zäöüß0-9]", "", s.lower())
soll = " ".join(plan["teile"]).split(); n = len(soll)
m = difflib.SequenceMatcher(None, [norm(w) for w in soll], [norm(w["w"]) for w in W], autojunk=False); zeit = [None] * n
for a, b, k in m.get_matching_blocks():
    for i in range(k): zeit[a + i] = (W[b + i]["von"], W[b + i]["bis"])
bek = [i for i in range(n) if zeit[i]]; xs = np.interp(range(n), bek, [zeit[i][0] for i in bek]); xe = np.interp(range(n), bek, [zeit[i][1] for i in bek])
von = [(zeit[i][0] if zeit[i] else xs[i]) + VOR for i in range(n)]; bis = [(zeit[i][1] if zeit[i] else xe[i]) + VOR for i in range(n)]
r, x = wavfile.read(stimme); x = x / 32768 if x.dtype.kind == "i" else x; x = x.mean(1) if x.ndim > 1 else x
st = np.interp(np.arange(0, len(x) / r, 1 / R), np.arange(len(x)) / r, x); sprechende = VOR + len(st) / R
# Clips da? Fehlt einer, übernehmen die Nachbarn seine Zeit
E = [e for e in plan["einstellungen"] if os.path.exists(f"{clips}/c{e['nr']:02d}.mp4")]; assert len(E) >= max(4, len(plan["einstellungen"]) * .6), "zu viele Clips fehlen"
L = {e["nr"]: dauer(f"{clips}/c{e['nr']:02d}.mp4") for e in E}
# Zeit je Textteil auf seine Einstellungen verteilen, Schnitte liegen möglichst auf Satzanfängen
start, k = [], 0
for i, t in enumerate(plan["teile"]): start.append(0.0 if i == 0 else von[k] - 0.12); k += len(t.split())
bild_ende = max(sprechende - 0.5, start[-1] + 1.0); start.append(bild_ende); schnitte = []
for i in range(len(plan["teile"])):
    g = [e for e in E if e["teil"] == i]
    for j, e in enumerate(g): schnitte.append((e["nr"], start[i] + (start[i + 1] - start[i]) * j / len(g)))
schnitte.sort(key=lambda s: s[1]); schnitte[0] = (schnitte[0][0], 0.0); zeiten = [round(s[1] * FPS) for s in schnitte] + [round(bild_ende * FPS)]
# Ausgleichen: keine Einstellung länger als ihr Clip, wenn die Nachbarn noch Luft haben
for _ in range(400):
    unruhe = False
    for i in range(len(schnitte)):
        z = zeiten[i + 1] - zeiten[i]; mx = int(L[schnitte[i][0]] * FPS)
        if z > mx:
            vor = i > 0 and (zeiten[i] - zeiten[i - 1]) < int(L[schnitte[i - 1][0]] * FPS); nach = i + 2 < len(zeiten) and (zeiten[i + 2] - zeiten[i + 1]) < int(L[schnitte[i + 1][0]] * FPS)
            if nach: zeiten[i + 1] -= 1; unruhe = True
            elif vor: zeiten[i] += 1; unruhe = True
    if not unruhe: break
teile = []; G = plan.get("grade", "null")
for i, (nr, _) in enumerate(schnitte):
    z = max(1, zeiten[i + 1] - zeiten[i]); q = f"{clips}/c{nr:02d}.mp4"; hat = int(L[nr] * FPS); d = max(1.0, z / hat); tempo = f"setpts={d:.4f}*PTS,minterpolate=fps={FPS}:mi_mode=blend," if d > 1.02 else ""
    lauf("-i", q, "-vf", f"{tempo}fps={FPS},scale={B}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={B}:{H},{G},tpad=stop_mode=clone:stop_duration=3,trim=end_frame={z},setpts=PTS-STARTPTS,format=yuv420p", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", 14, f"teil{i}.mp4"); teile.append(f"teil{i}.mp4"); print(nr, round(z / FPS, 2), "s", f"x{d:.2f}", flush=True)
# Schlusskarte: letztes Bild weich gezeichnet, langsam heranfahrend
schluss = zeiten[-1] / FPS; ende = max(schluss + KARTE, sprechende + 1.6); kb = round((ende - schluss) * FPS); ende = schluss + kb / FPS
lauf("-sseof", "-0.2", "-i", teile[-1], "-update", 1, "-frames:v", 1, "letztes.png")
lauf("-loop", 1, "-i", "letztes.png", "-vf", f"scale={B*2}:{H*2},gblur=sigma=34,colorchannelmixer=rr=.5:gg=.48:bb=.48,zoompan=z='1.04+0.05*on/{kb}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={kb}:s={B}x{H}:fps={FPS},format=yuv420p", "-frames:v", kb, "-c:v", "libx264", "-crf", 14, "karte.mp4"); teile.append("karte.mp4")
# Musik: warmes Klavier, Flächen, leichte Besen
N = int(ende * R); mu = np.zeros((N + R * 3, 2)); hz = lambda n: 440 * 2 ** ((n - 69) / 12); rng = np.random.default_rng(4); bpm = {"warm": 92, "schwung": 118}.get(plan["musik"], 92); b = 60 / bpm
def klavier(n, d, a):
    t = np.arange(int(d * R)) / R; f = hz(n); s = sum((0.9 ** k) / (k ** 1.25) * np.sin(2 * np.pi * f * k * (1 + 0.00035 * k * k) * t) * np.exp(-t * (1.1 + 0.55 * k) * (f / 330) ** 0.35) for k in range(1, 9)); an = np.minimum(1, t / 0.004); return a * s * an * np.minimum(1, (d - t) / 0.08)
def rein(s, t, pan=0.0):
    i = int(t * R); e = min(len(mu), i + len(s)); mu[i:e, 0] += s[:e - i] * (1 - pan) ** 0.5; mu[i:e, 1] += s[:e - i] * (1 + pan) ** 0.5
AKK = [(41, [57, 60, 64, 67]), (43, [59, 62, 64, 67]), (45, [57, 60, 64, 71]), (40, [55, 59, 62, 67])]; MEL = [[(0, 76), (1.5, 79), (2.5, 77)], [(0, 74), (2, 71)], [(0, 72), (1, 76), (2.5, 74)], [(0, 71), (2, 67)]]
t, k = 0.0, 0
while t < ende:
    g, a = AKK[k % 4]; rein(klavier(g, 4 * b, 0.16), t, -0.2); rein(klavier(g + 12, 2 * b, 0.07), t + 2 * b, -0.2)
    for j in range(8): rein(klavier(a[[0, 2, 1, 3, 2, 1, 3, 2][j]], 1.6, 0.055 * (1.2 if j % 4 == 0 else 1) * rng.uniform(.85, 1.1)), t + j * b / 2 + rng.uniform(0, .008), 0.25)
    if k > 0:
        for (o, n) in MEL[k % 4]: rein(klavier(n, 2.4, 0.075), t + o * b, 0.1)
    tt = np.arange(int(4.4 * b * R)) / R; fl = sum(np.sin(2 * np.pi * hz(n) * tt + 1.5 * np.sin(tt * 0.9 + n)) for n in a) * 0.012 * np.minimum(1, tt / 0.9) * np.minimum(1, (tt[-1] - tt) / 0.9); rein(fl, t, 0)
    if k > 0:
        for j in range(8):
            h = rng.normal(size=int(.07 * R)) * np.exp(-np.arange(int(.07 * R)) / R * 55) * (0.018 if j % 2 else 0.009); rein(np.diff(h, prepend=0), t + j * b / 2, -0.3)
        for j in (0, 2):
            q = np.arange(int(.28 * R)) / R; rein(0.22 * np.sin(2 * np.pi * (46 * q + 3.2 * (1 - np.exp(-q * 34)))) * np.exp(-q * 13), t + j * b)
    t += 4 * b; k += 1
hall = rng.normal(size=(int(1.9 * R), 2)) * np.exp(-np.arange(int(1.9 * R)) / R * 3.4)[:, None]; hall = sosfilt(butter(2, [250, 5200], "band", fs=R, output="sos"), hall, axis=0); nass = np.stack([fftconvolve(mu[:, c], hall[:, c])[:len(mu)] for c in (0, 1)], 1); mu = (mu + nass * 0.03)[:N]
# Stimme säubern, Musik unter der Stimme absenken
st = sosfilt(butter(2, 70, "high", fs=R, output="sos"), st); st = st / (np.sqrt((st[np.abs(st) > .02] ** 2).mean()) + 1e-9) * 0.12; v = np.zeros(N); i0 = int(VOR * R); v[i0:i0 + len(st)] = st[:N - i0]
h = int(.02 * R); env = np.sqrt(np.convolve(v ** 2, np.ones(h) / h, "same")); spricht = np.convolve((env > .012).astype(float), np.ones(int(.45 * R)) / int(.45 * R), "same"); duck = 1 - 0.62 * np.clip(spricht * 2, 0, 1); mu = mu / (np.abs(mu).max() + 1e-9) * (0 if plan["musik"] == "ohne" else 0.42) * duck[:, None]
blende = np.minimum(1, np.minimum(np.arange(N) / R / .4, (N - np.arange(N)) / R / 1.6)); mix = mu * blende[:, None] + v[:, None]; wavfile.write("ton.wav", R, (np.tanh(mix * 1.05) * 32000).astype(np.int16))
# Schrift
def z(s): s = max(0, s); return f"{int(s//3600)}:{int(s%3600//60):02d}:{s%60:05.2f}"
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {B}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: U,Poppins,{88 if HOCH else 64},&H00FFFFFF,&H00FFFFFF,&H30000000,&H60000000,-1,0,0,0,100,100,-1,0,1,3,4,2,70,70,{400 if HOCH else 90},1
Style: N,Poppins,132,&H00FFFFFF,&H00FFFFFF,&H30000000,&H60000000,-1,0,0,0,100,100,-2,0,1,0,3,5,80,80,0,1
Style: K,Poppins,62,&H00FFFFFF,&H00FFFFFF,&H30000000,&H60000000,-1,0,0,0,100,100,0,0,1,0,2,5,80,80,0,1
Style: H,Poppins,36,&H50FFFFFF,&H50FFFFFF,&H30000000,&H60000000,-1,0,0,0,100,100,0,0,1,0,1,3,40,40,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
c = []; k = 0; n_w = len(soll)
def blk(c): return f"Dialogue: 0,{z(von[c[0]]-.05)},{z(min(schluss, bis[c[-1]] + .25, von[min(n_w - 1, c[-1] + 1)] - .06 if c[-1] + 1 < n_w else 9e9))},U,,0,0,0,,{{\\fad(120,100)}}{' '.join(soll[i] for i in c)}\n"
letzte = len(soll)
for i in range(letzte):
    c.append(i); l = len(" ".join(soll[j] for j in c))
    if re.search(r"[.!?,]$", soll[i]) and l > 7 or l >= 17 and letzte - 1 - i != 1 or i == letzte - 1 or (i + 1 < letzte and von[i + 1] - bis[i] > .4): ass += blk(c); c = []
e = z(ende); name = plan["name"]; y = 860 if HOCH else 470; cx = B // 2
wn = name.split(); zeilen = name if len(name) <= 13 else "\\N".join([" ".join(wn[:max(1, len(wn) // 2)]), " ".join(wn[max(1, len(wn) // 2):])]).strip()
ass += f"Dialogue: 1,{z(schluss+.1)},{e},N,,0,0,0,,{{\\pos({cx},{y})\\fad(350,0)\\fscx94\\fscy94\\t(0,900,\\fscx100\\fscy100)}}{zeilen}\n"
ass += f"Dialogue: 1,{z(schluss+.5)},{e},K,,0,0,0,,{{\\pos({cx},{y+230})\\fad(400,0)}}{(plan['ort'] + chr(92) + 'N') if plan['ort'] else ''}{plan['kontakt']}\n"
ass += f"Dialogue: 1,{z(0)},{e},H,,0,0,0,,Mit KI erstellt\n"
open("schrift.ass", "w").write(ass); open("liste.txt", "w").write("".join(f"file '{t}'\n" for t in teile))
lauf("-f", "concat", "-i", "liste.txt", "-i", "ton.wav", "-vf", f"ass=schrift.ass:fontsdir={FONT},fade=t=in:d=0.35,fade=t=out:st={ende-.5}:d=0.5", "-af", "loudnorm=I=-15:TP=-1.5:LRA=9", "-ar", 48000, "-c:v", "libx264", "-preset", "medium", "-crf", 19, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-metadata", "comment=KI-generiert", "-movflags", "+faststart", "-t", ende, aus)
print("Film", round(ende, 1), "s")
