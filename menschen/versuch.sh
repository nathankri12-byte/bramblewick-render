#!/bin/bash
set -e
N=$1 W=$2 H=$3 F=$4 MOD=$5 DEC=$6 SD=./sd/sd-cli T=$(nproc); mkdir -p erg m; t0=$(date +%s); z() { echo "$(( $(date +%s)-t0 ))s"; }
fl() { tr '\r' '\n' | grep --line-buffered -v 'loading tensors\|B/s' | while read -r l; do echo "$(z) $l"; done; }
lscpu | grep Model.name
if [ "$MOD" = bild ]; then
 python menschen/lade.py leejet/Z-Image-Turbo-GGUF 'q4_0,q4_k,q4' m/z.gguf; python menschen/lade.py unsloth/Qwen3-4B-Instruct-2507-GGUF 'q4_0,q4_k_m' m/q.gguf; python menschen/lade.py Comfy-Org/z_image_turbo 'vae/ae' m/ae.safetensors
 for s in 8 5; do $SD -M img_gen --diffusion-model m/z.gguf --llm m/q.gguf --vae m/ae.safetensors --vae-conv-direct -p "Photo. Close-up of the strong hands of an Italian pizza maker pressing fresh pizza dough on a floured marble table, navy t-shirt, beige linen apron, bright soft daylight from a window, crisp detail, commercial food photography, Sony A7 IV, 50mm f/2" --cfg-scale 1 --steps $s -W $W -H $H -s 5 -t $T -o erg/$N-$s.png 2>&1 | fl | tail -14; echo "bild $s fertig $(z)"; done; exit 0; fi
python menschen/lade.py city96/umt5-xxl-encoder-gguf 'q4_k_m' m/u.gguf; python menschen/lade.py Comfy-Org/Wan_2.2_ComfyUI_Repackaged 'vae/wan2.2_vae' m/v.safetensors
if [ "$MOD" = fast ]; then python menschen/lade.py Green-Sky/FastWan2.2-TI2V-5B-FullAttn-GGUF 'q4_0,q4_k,q4,q5,q8' m/w.gguf; ST="--sampling-method lcm --steps 3 --sigmas 1,0.757,0.522,0"; else python menschen/lade.py hum-ma/Wan2.2-TI2V-5B-Turbo-GGUF 'q4_0,q4_k_s' m/w.gguf; ST="--sampling-method euler --steps 4 --flow-shift 5"; fi
VA="--vae m/v.safetensors --vae-conv-direct"; [ "$DEC" = tae ] && { curl -sSL -o m/t.safetensors https://github.com/madebyollin/taehv/raw/refs/heads/main/safetensors/taew2_2.safetensors; VA="$VA --tae m/t.safetensors"; }; [ "$DEC" = kachel ] && VA="$VA --vae-tiling"
$SD -M vid_gen --diffusion-model m/w.gguf --t5xxl m/u.gguf $VA -i menschen/filme/pizzeria-roma/baecker.png -p "The pizza maker presses the dough with both hands and smiles, calm clean air, steady camera, smooth natural motion, sharp" --cfg-scale 1 $ST -W $W -H $H --video-frames $F --fps 24 -s 7 -t $T -o erg/$N.avi 2>&1 | fl; echo "clip $(z)"
python menschen/fein.py erg/$N.avi erg/$N.mp4; ffmpeg -v error -y -i erg/$N.avi -c:v libx264 -crf 10 -pix_fmt yuv420p erg/$N-roh.mp4; rm erg/$N.avi; echo "alles $(z)"
