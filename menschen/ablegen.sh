#!/bin/bash
# Zwischenstand einer Szene in einen eigenen Zweig legen
rm -rf /tmp/z; mkdir -p /tmp/z; cp erg/$1.* erg/$1-* /tmp/z/ 2>/dev/null; cd /tmp/z; git init -q -b x; git add -A; git -c user.name=KNUX -c user.email=noreply@users.noreply.github.com commit -qm $1; git push -qf "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" x:f-${1//\*/stimme} || true
