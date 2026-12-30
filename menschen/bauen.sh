#!/bin/bash
# Rechenprogramm stable-diffusion.cpp in zwei Fassungen bauen -> sd/
set -e
git clone -q --depth 1 --recursive --shallow-submodules https://github.com/leejet/stable-diffusion.cpp q
O="-DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON -DSD_WEBP=OFF -DSD_WEBM=OFF -DBUILD_SHARED_LIBS=OFF"; mkdir -p sd
cmake -S q -B b $O >/dev/null && cmake --build b -j4 --target sd-cli 2>&1 | tail -1; cp b/bin/sd-cli sd/
# Zweite Fassung für neuere Prozessoren, rund 12 % schneller
cmake -S q -B c $O -DGGML_AVX512=ON -DGGML_AVX512_VBMI=ON -DGGML_AVX512_VNNI=ON >/dev/null && cmake --build c -j4 --target sd-cli 2>&1 | tail -1; cp c/bin/sd-cli sd/sd-cli-512 || true
strip sd/*
