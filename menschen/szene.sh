#!/bin/bash
# Eine Szene: fotorealistisches Startbild, daraus ein kurzer Clip. szene.sh <name> <breite> <hoehe> <bilder> <seed> <bildprompt> <bewegung>
set -e
N=$1 W=$2 H=$3 F=$4 S=$5 BILD=$6 BEW=$7 T=$(nproc) SD=./sd/sd-cli; mkdir -p erg; t0=$(date +%s)
python menschen/lade.py leejet/Z-Image-Turbo-GGUF 'q5_k,q4_k,q4' m/zimage.gguf
python menschen/lade.py unsloth/Qwen3-4B-Instruct-2507-GGUF 'q4_k_m' m/qwen.gguf
python menschen/lade.py Comfy-Org/z_image_turbo 'vae/ae' m/ae.safetensors
echo "geladen $(( $(date +%s)-t0 ))s"
$SD -M img_gen --diffusion-model m/zimage.gguf --llm m/qwen.gguf --vae m/ae.safetensors -p "$BILD" --cfg-scale 1 --steps 8 -W $W -H $H -s $S -t $T -o erg/$N.png 2>&1 | tr '\r' '\n' | grep -v '|=' | tail -25
echo "Bild fertig $(( $(date +%s)-t0 ))s"; rm -rf m ~/.cache/huggingface; [ -s erg/$N.png ] || exit 1; menschen/ablegen.sh $N
python menschen/lade.py hum-ma/Wan2.2-TI2V-5B-Turbo-GGUF 'Turbo.*q5_k_m,q5_k_m' m/wan.gguf
python menschen/lade.py city96/umt5-xxl-encoder-gguf 'q5_k_m,q4_k_m' m/umt5.gguf
python menschen/lade.py Comfy-Org/Wan_2.2_ComfyUI_Repackaged 'vae/wan2.2_vae' m/vae.safetensors
$SD -M vid_gen --diffusion-model m/wan.gguf --t5xxl m/umt5.gguf --vae m/vae.safetensors --vae-tiling -i erg/$N.png -p "$BEW" --cfg-scale 1 --sampling-method euler --steps 4 --flow-shift 5 -W $W -H $H --video-frames $F --fps 24 -s $S -t $T -o erg/$N.avi 2>&1 | tr '\r' '\n' | awk '/step|s\/it/{print strftime("%H:%M:%S"),$0;next}1' | grep -v 'loading tensors' | tail -45
ffmpeg -v error -y -i erg/$N.avi -c:v libx264 -crf 14 -pix_fmt yuv420p erg/$N.mp4; rm erg/$N.avi
echo "Szene fertig $(( $(date +%s)-t0 ))s"
