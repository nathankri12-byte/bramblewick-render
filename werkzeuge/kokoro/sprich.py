"""Kokoro-Stimme: python3 sprich.py <stimme> <text> <out.wav> [tempo]"""
import sys, soundfile as sf, os
from kokoro_onnx import Kokoro
H = os.path.dirname(os.path.abspath(__file__))
_k = None
def k():
    global _k
    if _k is None: _k = Kokoro(os.path.join(H, "kokoro-v1.0.onnx"), os.path.join(H, "voices-v1.0.bin"))
    return _k
def sprich(text, out, stimme="am_puck", tempo=1.1, lang="en-us"):
    s, sr = k().create(text, voice=stimme, speed=tempo, lang=lang)
    sf.write(out, s, sr); return len(s) / sr
if __name__ == "__main__":
    if sys.argv[1] == "list":
        print([v for v in k().get_voices() if v[:2] in ("am", "bm")]); sys.exit()
    print(sprich(sys.argv[2], sys.argv[3], sys.argv[1], float(sys.argv[4]) if len(sys.argv) > 4 else 1.1))
