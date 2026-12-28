#!/bin/bash
# Eine Szene auf einem eigenen Rechner: Foto erzeugen (oder vorhandenes nehmen), dann Bewegung. szene.sh <film> <name>
set -e
FILM=$1 N=$2 W=480 H=832 F=${BILDER:-49} T=$(nproc) SD=./sd/sd-cli; mkdir -p erg m; t0=$(date +%s); zeit() { echo "$(( $(date +%s)-t0 ))s"; }
wert() { python3 -c "import json,sys; print(next(s for s in json.load(open('menschen/filme/$FILM.json'))['szenen'] if s['name']=='$N').get('$1',''))"; }
BILD=$(wert bild) BEW=$(wert bewegung) S=$(wert seed)
filter() { tr '\r' '\n' | grep --line-buffered -v 'loading tensors\|B/s' | while read -r l; do echo "$(zeit) $l"; done; }
if [ -f menschen/filme/$FILM/$N.png ]; then cp menschen/filme/$FILM/$N.png erg/; else
  python menschen/lade.py leejet/Z-Image-Turbo-GGUF 'q5_k,q4_k,q4' m/zimage.gguf; python menschen/lade.py unsloth/Qwen3-4B-Instruct-2507-GGUF 'q4_k_m' m/qwen.gguf; python menschen/lade.py Comfy-Org/z_image_turbo 'vae/ae' m/ae.safetensors
  $SD -M img_gen --diffusion-model m/zimage.gguf --llm m/qwen.gguf --vae m/ae.safetensors -p "Photo. $BILD" --cfg-scale 1 --steps 8 -W $W -H $H -s $S -t $T -o erg/$N.png 2>&1 | filter
  rm -rf m ~/.cache/huggingface; [ -s erg/$N.png ] || exit 1; fi
menschen/ablegen.sh $N; ( while sleep 200; do menschen/ablegen.sh $N; done ) & HB=$!
python menschen/lade.py hum-ma/Wan2.2-TI2V-5B-Turbo-GGUF 'q4_0,q4_k_s' m/wan.gguf; python menschen/lade.py city96/umt5-xxl-encoder-gguf 'q5_k_m,q4_k_m' m/umt5.gguf; python menschen/lade.py Comfy-Org/Wan_2.2_ComfyUI_Repackaged 'vae/wan2.2_vae' m/vae.safetensors
curl -sSL -o m/tae.safetensors https://github.com/madebyollin/taehv/raw/refs/heads/main/safetensors/taew2_2.safetensors
$SD -M vid_gen --diffusion-model m/wan.gguf --t5xxl m/umt5.gguf --vae m/vae.safetensors --tae m/tae.safetensors -i erg/$N.png -p "$BEW" --cfg-scale 1 --sampling-method euler --steps 4 --flow-shift 5 -W $W -H $H --video-frames $F --fps 24 -s $S -t $T -o erg/$N.avi 2>&1 | filter
ffmpeg -v error -y -i erg/$N.avi -c:v libx264 -crf 12 -pix_fmt yuv420p erg/$N.mp4; rm erg/$N.avi; echo "Szene fertig $(zeit)"; kill $HB || true
