"""Schnitt: Clips + Stimme + Musik + Schrift -> fertiger Film. python schnitt.py film.json clips/ stimme.wav worte.json aus.mp4"""
import json, sys, subprocess, os, re, numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve, butter, sosfilt
plan = json.load(open(sys.argv[1])); clips, stimme, worte, aus = sys.argv[2:6]; W = json.load(open(worte)); R = 48000; FPS = 24; B, H = 1080, 1920
HIER = os.path.dirname(os.path.abspath(__file__)); FONT = os.path.join(HIER, "../fonts")
def lauf(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)
VOR = 0.5
norm = lambda s: re.sub(r"[^a-zäöüß0-9]", "", s.lower())
# Schnittpunkte: jede Szene beginnt kurz vor ihrem ersten Wort (Zuordnung über Wortanteile im Text)
text = " ".join(s["text"] for s in plan["szenen"]); soll = text.split(); n = len(soll)
import difflib
m = difflib.SequenceMatcher(None, [norm(w) for w in soll], [norm(w["w"]) for w in W], autojunk=False); zeit = [None] * n
for a, b, k in m.get_matching_blocks():
    for i in range(k): zeit[a + i] = (W[b + i]["von"], W[b + i]["bis"])
bek = [i for i in range(n) if zeit[i]]; xs = np.interp(range(n), bek, [zeit[i][0] for i in bek]); xe = np.interp(range(n), bek, [zeit[i][1] for i in bek])
von = [(zeit[i][0] if zeit[i] else xs[i]) + VOR for i in range(n)]; bis = [(zeit[i][1] if zeit[i] else xe[i]) + VOR for i in range(n)]
r, x = wavfile.read(stimme); x = x / 32768 if x.dtype.kind == 'i' else x; x = x.mean(1) if x.ndim > 1 else x
st = np.interp(np.arange(0, len(x) / r, 1 / R), np.arange(len(x)) / r, x); ende = VOR + len(st) / R + 2.6
start, k = [], 0
for i, s in enumerate(plan["szenen"]): start.append(0.0 if i == 0 else max(start[-1] + 1.2, von[k] - 0.18)); k += len(s["text"].split())
start = [round(t * FPS) / FPS for t in start]; grenzen = start + [round(ende * FPS) / FPS]
teile = []
for i, s in enumerate(plan["szenen"]):
    d = grenzen[i + 1] - grenzen[i]; q = os.path.join(clips, s["name"] + ".mp4"); z = f"teil{i}.mp4"
    if s.get("bis"): lauf("-i", q, "-t", s["bis"], "-an", "-c:v", "libx264", "-crf", 12, f"kurz{i}.mp4"); q = f"kurz{i}.mp4"  # fehlerhaftes Ende weglassen
    l = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", q])); voll = d / l > 1.95
    if voll: lauf("-i", q, "-filter_complex", "[0:v]split[a][b];[b]reverse,trim=start_frame=1,setpts=PTS-STARTPTS[r];[a][r]concat=n=2:v=1[v]", "-map", "[v]", "-c:v", "libx264", "-crf", 12, f"hin{i}.mp4"); q = f"hin{i}.mp4"; l = l * 2  # vor und zurück statt Standbild
    dehn = max(1.0, min(2.4, d / l * 1.01)); z = f"teil{i}.mp4"; bilder = round(d * FPS)
    zoom = 1.0 + 0.045 * d / 4; richt = (i % 2 == 0)
    f = f"setpts={dehn}*PTS," + (f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1," if dehn > 1.05 else f"fps={FPS},") + f"tpad=stop_mode=clone:stop_duration=4,scale={B*2}:{H*2}:force_original_aspect_ratio=increase:flags=lanczos,crop={B*2}:{H*2}," + f"zoompan=z='{'1+' if richt else f'{zoom}-'}{zoom-1}*on/{bilder}':x='iw/2-(iw/zoom/2)':y='ih*0.45-(ih/zoom*0.45)':d=1:s={B}x{H}:fps={FPS},unsharp=5:5:0.5,eq=contrast=1.04:saturation=1.06,noise=alls=4:allf=t,trim=end_frame={bilder},setpts=PTS-STARTPTS,format=yuv420p"
    lauf("-i", q, "-vf", f, "-an", "-c:v", "libx264", "-preset", "fast", "-crf", 15, z); teile.append(z); print(s["name"], round(d, 2), "s, gedehnt x", round(dehn, 2), flush=True)
# Musik: warmes Klavier, Flächen, leichte Besen
N = int(ende * R); mu = np.zeros((N + R * 3, 2)); hz = lambda n: 440 * 2 ** ((n - 69) / 12); rng = np.random.default_rng(4); bpm = plan.get("tempo", 92); b = 60 / bpm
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
h = int(.02 * R); env = np.sqrt(np.convolve(v ** 2, np.ones(h) / h, "same")); spricht = np.convolve((env > .012).astype(float), np.ones(int(.45 * R)) / int(.45 * R), "same"); duck = 1 - 0.62 * np.clip(spricht * 2, 0, 1); mu = mu / (np.abs(mu).max() + 1e-9) * 0.42 * duck[:, None]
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
Style: U,Poppins,88,&H00FFFFFF,&H00FFFFFF,&H30000000,&H60000000,-1,0,0,0,100,100,-1,0,1,3,4,2,70,70,400,1
Style: N,Poppins,132,&H00FFFFFF,&H00FFFFFF,&H30000000,&H60000000,-1,0,0,0,100,100,-2,0,1,0,3,5,80,80,0,1
Style: K,Poppins,62,&H00FFFFFF,&H00FFFFFF,&H30000000,&H60000000,-1,0,0,0,100,100,0,0,1,0,2,5,80,80,0,1
Style: H,Poppins,36,&H50FFFFFF,&H50FFFFFF,&H30000000,&H60000000,-1,0,0,0,100,100,0,0,1,0,1,3,40,40,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
schluss = grenzen[-2]; c = []; k = 0
def blk(c): return f"Dialogue: 0,{z(von[c[0]]-.05)},{z(min(schluss - .05, bis[c[-1]] + .25, von[c[-1] + 1] - .06))},U,,0,0,0,,{{\\fad(120,100)}}{' '.join(soll[i] for i in c)}\n"
letzte = len(soll) - len(plan["szenen"][-1]["text"].split())
for i in range(letzte):
    c.append(i); l = len(" ".join(soll[j] for j in c))
    if re.search(r"[.!?,]$", soll[i]) and l > 7 or l >= 17 and letzte - 1 - i != 1 or i == letzte - 1 or von[i + 1] - bis[i] > .4: ass += blk(c); c = []
e = z(ende); name = plan["name"]; y = 1180
wn = name.split(); zeilen = name if len(name) <= 13 else "\\N".join([" ".join(wn[:max(1, len(wn) // 2)]), " ".join(wn[max(1, len(wn) // 2):])]).strip()
ass += f"Dialogue: 1,{z(schluss+.35)},{e},N,,0,0,0,,{{\\pos(540,{y})\\fad(350,0)\\fscx94\\fscy94\\t(0,900,\\fscx100\\fscy100)}}{zeilen}\n"
ass += f"Dialogue: 1,{z(schluss+.9)},{e},K,,0,0,0,,{{\\pos(540,{y+230})\\fad(400,0)}}{plan['ort']}\\N{plan['kontakt']}\n"
ass += f"Dialogue: 1,{z(0)},{e},H,,0,0,0,,Mit KI erstellt\n"
open("schrift.ass", "w").write(ass); open("liste.txt", "w").write("".join(f"file '{t}'\n" for t in teile))
dunkel = f"colorchannelmixer=rr=.52:gg=.5:bb=.5:enable='gte(t,{schluss+.3})'"
lauf("-f", "concat", "-i", "liste.txt", "-i", "ton.wav", "-vf", f"{dunkel},ass=schrift.ass:fontsdir={FONT},fade=t=in:d=0.35,fade=t=out:st={ende-.5}:d=0.5", "-af", "loudnorm=I=-15:TP=-1.5:LRA=9", "-ar", 48000, "-c:v", "libx264", "-preset", "medium", "-crf", 19, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-metadata", "comment=KI-generiert", "-movflags", "+faststart", "-t", ende, aus)
print("Film", round(ende, 1), "s")
