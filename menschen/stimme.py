"""Spricht das ganze Drehbuch in einem Zug (klingt natürlicher als Satz für Satz) und misst die Wortzeiten. python stimme.py film.json"""
import json, sys, soundfile as sf, numpy as np, torch, re
from qwen_tts import Qwen3TTSModel
import whisper
p = json.load(open(sys.argv[1])); text = " ".join(s["text"] for s in p["szenen"]); norm = lambda s: re.sub(r"[^a-zäöüß]", "", s.lower())
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32); h = whisper.load_model("small"); best = None
import difflib
for v in range(3):   # drei Aufnahmen, die verständlichste gewinnt
    torch.manual_seed(p.get("stimmseed", 7) + v); w, r = m.generate_voice_design(text=text, language="German", instruct=p["stimme"]); w = np.asarray(w[0], "float32")
    sf.write("t.wav", w, r); e = h.transcribe("t.wav", language="de", fp16=False, word_timestamps=True); g = difflib.SequenceMatcher(None, norm(text), norm(e["text"])).ratio(); print(v, round(g, 3), round(len(w) / r, 1), "s", e["text"], flush=True); sf.write(f"erg/stimme-{v}.wav", w, r, subtype="PCM_16")
    if best is None or g > best[0]: best = (g, w, r, [dict(w=x["word"].strip(), von=float(x["start"]), bis=float(x["end"])) for s in e["segments"] for x in s["words"]])
sf.write("erg/stimme.wav", best[1], best[2], subtype="PCM_16"); json.dump(best[3], open("erg/worte.json", "w"), ensure_ascii=False)
