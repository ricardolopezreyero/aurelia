#!/bin/zsh
# RLR · AURELIA-300 — cola de tomas animadas del tráiler (Cycles, GPU Metal, una tras otra) · Ricardo López Reyero
# uso: zsh blender/trailer_render.sh [toma ...]
set -o pipefail
cd "$(dirname "$0")"
OUT=../renders/trailer
if (( $# )); then TOMAS=($@); else TOMAS=(despegue entrada aterrizaje); fi
for t in $TOMAS; do
  echo "== $t $(date +%H:%M:%S)"
  mkdir -p $OUT/$t
  blender -b aurelia_alta.blend --python escena_trailer.py -- $t 1920 32 $OUT/$t/ 2>&1 | grep -E "Error|Traceback|RENDER"
done
echo "== listo $(date +%H:%M:%S)"
