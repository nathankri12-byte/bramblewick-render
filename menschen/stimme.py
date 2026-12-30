"""Spricht das ganze Drehbuch in einem Zug mit einer festen Stimme und misst die Wortzeiten. python stimme.py plan.json
Die Stimmen in stimmen/ sind selbst KI-erzeugt (Qwen3-TTS VoiceDesign), keine echten Personen."""
import json, sys, re, difflib, numpy as np, soundfile as sf, torch, whisper
from qwen_tts import Qwen3TTSModel
p = json.load(open(sys.argv[1])); text = " ".join(p["teile"]); norm = lambda s: re.sub(r"[^a-zäöüß0-9]", "", s.lower())
VOR = f"menschen/stimmen/{p['stimme']}.wav"; h = whisper.load_model("small"); vor = h.transcribe(VOR, language="de", fp16=False)["text"].strip(); print("Vorlage:", vor, flush=True)
sprich = text.replace("&", " und ").replace(".de", " Punkt de").replace("€", " Euro"); m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.float32); best = None
for v in range(3):  # bis zu drei Aufnahmen, die verständlichste gewinnt
    torch.manual_seed(11 + v); w, r = m.generate_voice_clone(text=sprich, language="German", ref_audio=VOR, ref_text=vor); w = np.asarray(w[0], "float32"); sf.write("t.wav", w, r)
    e = h.transcribe("t.wav", language="de", fp16=False, word_timestamps=True); g = difflib.SequenceMatcher(None, norm(text), norm(e["text"]), autojunk=False).ratio(); print(v, round(g, 3), round(len(w) / r, 1), "s", e["text"], flush=True)
    if best is None or g > best[0]: best = (g, w, r, [dict(w=x["word"].strip(), von=float(x["start"]), bis=float(x["end"])) for s in e["segments"] for x in s["words"]])
    if g > .95: break
sf.write("erg/stimme.wav", best[1], best[2], subtype="PCM_16"); json.dump(best[3], open("erg/worte.json", "w"), ensure_ascii=False)
