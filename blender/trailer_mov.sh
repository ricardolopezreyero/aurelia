#!/bin/zsh
# RLR · AURELIA-300 — tráiler v3: todas las tomas de la nave animadas en 3D (Cycles, GPU Metal, en fila) · Ricardo López Reyero
# uso: caffeinate -i zsh blender/trailer_mov.sh [toma ...]
set -o pipefail
cd "$(dirname "$0")"
OUT=../renders/trailer
M=${MUESTRAS:-40}
if (( $# )); then TOMAS=($@); else TOMAS=(tierra despegue pista hiper arriba fusion crucero domo marte entrada aterrizaje); fi
for t in $TOMAS; do
  echo "== $t $(date +%H:%M:%S)"
  case $t in
    despegue|entrada|aterrizaje)
      [[ -d $OUT/$t && ! -d $OUT/${t}_v2 ]] && mv $OUT/$t $OUT/${t}_v2
      mkdir -p $OUT/$t
      env SEG=$([[ $t == despegue ]] && echo 7.0 || ([[ $t == entrada ]] && echo 5.0 || echo 6.0)) \
        blender -b aurelia_alta.blend --python escena_trailer.py -- $t 1920 $M $OUT/$t/ 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    *)
      mkdir -p $OUT/$t
      blender -b aurelia_alta.blend --python escena_mov.py -- $t 1920 $M $OUT/$t/ 2>&1 | grep -E "Error|Traceback|RENDER" ;;
  esac
  echo "   $(ls $OUT/$t | wc -l | tr -d ' ') cuadros"
done
echo "== listo $(date +%H:%M:%S)"
