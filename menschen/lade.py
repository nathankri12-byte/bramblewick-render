"""Lädt Modelldateien von Hugging Face. python lade.py repo muster[,muster2] ziel"""
import sys, re, os, shutil
from huggingface_hub import HfApi, hf_hub_download
repo, muster, ziel = sys.argv[1:4]
dateien = [d for d in HfApi().list_repo_files(repo) if d.endswith(('.gguf', '.safetensors'))]
for m in muster.split(","):
    t = [d for d in dateien if re.search(m, d, re.I)]
    if t:
        p = hf_hub_download(repo, sorted(t, key=len)[0]); os.makedirs(os.path.dirname(ziel) or ".", exist_ok=True)
        os.symlink(os.path.realpath(p), ziel); print(repo, sorted(t, key=len)[0], round(os.path.getsize(p) / 1e9, 2), "GB"); break
else: sys.exit(f"nichts gefunden in {repo}: {muster}\n" + "\n".join(dateien[:60]))
