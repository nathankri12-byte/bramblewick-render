#!/bin/bash
# Ein Worker = eine kurze Einstellung: Foto erzeugen, bewegen, säubern, auf 1080 hochrechnen. clip.sh plan.json <nr>
set -eo pipefail
P=$1 NR=$(printf %02d $2) T=$(nproc) SD=./sd/sd-cli; mkdir -p erg m; t0=$(date +%s); z() { echo "$(( $(date +%s)-t0 ))s"; }
wert() { python3 -c "import json;p=json.load(open('$P'));print({**p,**p['einstellungen'][int('$NR')]}['$1'])"; }
B=$(wert breite) H=$(wert hoehe) F=$(wert bilder) S=$(wert seed) BILD=$(wert bild) BEW=$(wert bewegung)
FB=$(( B * 13 / 15 / 16 * 16 )) FH=$(( H * 23 / 26 / 16 * 16 )) # kleineres Foto = halbe Zeit, wird danach hochgerechnet
fl() { tr '\r' '\n' | grep --line-buffered -v 'loading tensors\|B/s' | while read -r l; do echo "$(z) $l"; done; }
lscpu | grep Model.name; if [ -x sd/sd-cli-512 ] && lscpu | grep -q avx512_vbmi && lscpu | grep -q avx512_vnni; then SD=./sd/sd-cli-512; else LANGSAM=1; fi; echo "Programm $SD"
[ "${LANGSAM:-}" = 1 ] && [ "$F" -gt 25 ] && F=25 # ältere Prozessoren: etwas kürzerer Clip, damit keiner den ganzen Film aufhält
if [ "${NUR_CLIP:-}" != 1 ]; then
python menschen/lade.py leejet/Z-Image-Turbo-GGUF 'q4_0,q4_k,q4' m/z.gguf; python menschen/lade.py unsloth/Qwen3-4B-Instruct-2507-GGUF 'q4_0,q4_k_m' m/q.gguf; python menschen/lade.py Comfy-Org/z_image_turbo 'vae/ae' m/ae.safetensors
$SD -M img_gen --diffusion-model m/z.gguf --llm m/q.gguf --vae m/ae.safetensors --vae-conv-direct -p "$BILD" --cfg-scale 1 --steps ${BILDSCHRITTE:-5} -W $FB -H $FH -s $S -t $T -o erg/b$NR.png 2>&1 | fl
rm -rf m ~/.cache/huggingface; mkdir m; [ -s erg/b$NR.png ]; mv erg/b$NR.png erg/k.png; python menschen/foto.py erg/k.png erg/b$NR.png ${FOTOMASS:-$B $H}; rm erg/k.png; echo "Foto fertig $(z)"; fi
[ "${NUR_BILD:-}" = 1 ] && exit 0
python menschen/lade.py city96/umt5-xxl-encoder-gguf 'q4_k_m' m/u.gguf; python menschen/lade.py Comfy-Org/Wan_2.2_ComfyUI_Repackaged 'vae/wan2.2_vae' m/v.safetensors; python menschen/lade.py hum-ma/Wan2.2-TI2V-5B-Turbo-GGUF 'q4_0,q4_k_s' m/w.gguf
curl -fsSL --retry 4 -o m/t.safetensors https://github.com/madebyollin/taehv/raw/refs/heads/main/safetensors/taew2_2.safetensors
$SD -M vid_gen --diffusion-model m/w.gguf --t5xxl m/u.gguf --vae m/v.safetensors --vae-conv-direct --tae m/t.safetensors -i erg/b$NR.png -p "$BEW" --cfg-scale 1 --sampling-method euler --steps 4 --flow-shift 5 -W $B -H $H --video-frames $F --fps 24 -s $S -t $T -o erg/c$NR.avi 2>&1 | fl; echo "Bewegung fertig $(z)"
[ "$B" -lt "$H" ] && Z="1080 1920" || Z="1920 1080"; python menschen/fein.py erg/c$NR.avi erg/c$NR.mp4 $Z; rm erg/c$NR.avi; echo "alles fertig $(z)"
