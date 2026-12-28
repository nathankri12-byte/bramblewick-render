"""Stimmproben mit natürlicheren Modellen. python stimme.py <modell>"""
import sys, time, os, soundfile as sf, numpy as np
os.makedirs("erg", exist_ok=True); art = sys.argv[1]; t0 = time.time()
T = ["Hunger auf richtig gute Pizza? Dann komm vorbei! Bei uns in der Pizzeria Roma wird jeder Teig noch von Hand gemacht.", "Mal ehrlich: Wann hast du das letzte Mal so richtig gut gegessen? Wir freuen uns auf dich, mitten in Köln."]
def ab(n, w, r): w = np.asarray(w).squeeze().astype("float32"); sf.write(f"erg/{n}.wav", w, r); print(n, round(len(w) / r, 1), "s Ton nach", round(time.time() - t0), "s", flush=True)
if art == "qwen":
    import torch; from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
    for n, i in {
        "frau2": "Weiblich, Mitte dreißig, Muttersprachlerin Hochdeutsch. Klingt wie eine echte Person im Gespräch, nicht wie eine Sprecherin: locker, warm, leicht amüsiert, mit wechselndem Tempo, kleinen Atempausen und natürlicher Satzmelodie. Nahes Mikrofon.",
        "frau3": "Weiblich, Ende vierzig, tiefe, samtige, ruhige Stimme, Hochdeutsch. Hochwertiger Kinowerbespot, intim und glaubwürdig, langsam, mit echten Pausen und leisem Lächeln.",
        "mann2": "Männlich, Anfang dreißig, Muttersprachler Hochdeutsch. Klingt wie ein guter Freund, der etwas empfiehlt: spontan, begeistert aber nicht übertrieben, natürliche Betonung, kleine Atempausen. Nahes Mikrofon.",
        "mann3": "Männlich, Mitte fünfzig, tiefe warme rauchige Stimme, Hochdeutsch. Erzähler einer Dokumentation, ruhig, glaubwürdig, mit echten Pausen."}.items():
        w, r = m.generate_voice_design(text=" ".join(T), language="German", instruct=i); ab("qwen-" + n, w[0], r)
elif art == "voxcpm":
    from voxcpm import VoxCPM
    m = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, device="cpu", optimize=False)
    for n, i in {"frau": "Eine junge Frau, warme natürliche Stimme, freundlich und lebendig, spricht locker", "mann": "Ein Mann um die vierzig, sympathische tiefe Stimme, entspannt und nahbar"}.items():
        ab("voxcpm-" + n, m.generate(text=f"({i})" + " ".join(T), cfg_value=2.0, inference_timesteps=10), m.tts_model.sample_rate)
else:
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    for e in (0.5, 0.7): ab(f"chatterbox-{int(e*10)}", m.generate(" ".join(T), language_id="de", exaggeration=e, cfg_weight=0.4).numpy(), m.sr)
