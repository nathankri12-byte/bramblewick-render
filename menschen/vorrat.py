"""Clip-Vorrat: fertige Einstellungen je Branche, Stil und Format im Zweig vorrat-<branche>-<stil>-<hoch|quer>, damit ein neuer Film sie nicht noch einmal rechnen muss.
python vorrat.py liste auftrag.json da.json | hole plan.json erg | lege plan.json erg"""
import json, sys, os, subprocess, tempfile, shutil, glob, time
def git(*a, **k): return subprocess.run(["git", *a], capture_output=True, text=True, **k)
def zweig(p): return f"vorrat-{p['branche']}-{p['stil']}-{'hoch' if p['format'] == '9:16' else 'quer'}"
def lade(z, ordner):
    if git("fetch", "-q", "--depth", "1", "origin", z).returncode: return False
    os.makedirs(ordner, exist_ok=True); subprocess.run(f"git archive FETCH_HEAD | tar -x -C '{ordner}'", shell=True, check=True); return True
was, d, ziel = sys.argv[1:4]; p = json.load(open(d))
if was == "liste":
    da = []
    if not p.get("frisch") and not git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", zweig(p)).returncode:
        da = [x[:-4] for x in git("ls-tree", "--name-only", "FETCH_HEAD").stdout.split() if x.endswith(".mp4")]
    json.dump(da, open(ziel, "w")); print(len(da), "Clips im Vorrat", zweig(p))
elif was == "hole":
    os.makedirs(ziel, exist_ok=True); e = [x for x in p["einstellungen"] if x["vorrat"]]
    if e:
        o = tempfile.mkdtemp(); assert lade(zweig(p), o), "Vorrat fehlt"
        for x in e: shutil.copy(f"{o}/{x['schluessel']}.mp4", f"{ziel}/c{x['nr']:02d}.mp4")
    print(len(e), "Clips aus dem Vorrat")
elif was == "lege":
    neu = [x for x in p["einstellungen"] if not x["vorrat"] and os.path.exists(f"{ziel}/c{x['nr']:02d}.mp4")]
    if p.get("frisch") or not neu: sys.exit(print("nichts abzulegen"))
    o = tempfile.mkdtemp(); lade(zweig(p), o)
    for x in neu: shutil.copy(f"{ziel}/c{x['nr']:02d}.mp4", f"{o}/{x['schluessel']}.mp4")
    c = sorted(os.path.basename(f)[:-4] for f in glob.glob(o + "/*.mp4")); json.dump(c, open(o + "/liste.json", "w"))
    subprocess.run(["bash", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ablegen.sh"), zweig(p), *glob.glob(o + "/*")], check=True); print(len(neu), "neu,", len(c), "im Vorrat")
