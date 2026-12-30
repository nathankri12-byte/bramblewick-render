#!/bin/bash
# Dateien als eigenen Zweig ablegen, daraus liest die Website den Fortschritt. ablegen.sh <zweig> <datei...>
Z=$1; shift; D=$(mktemp -d); cp "$@" $D/ 2>/dev/null; cd $D; git init -q -b x; git add -A; git -c user.name=KNUX -c user.email=noreply@users.noreply.github.com commit -q --allow-empty -m "$Z"
for i in 1 2 3 4; do git push -qf "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" "x:$Z" && exit 0; sleep $((i * 5)); done; exit 1
