#!/bin/zsh
# RLR · AURELIA-300 — cola de renders finales (Cycles, GPU Metal) · Ricardo López Reyero
# uso: zsh blender/renders_finales.sh [toma ...]
set -o pipefail
cd "$(dirname "$0")"
OUT=../renders
mkdir -p $OUT
[[ -f aurelia_alta.blend ]] || blender -b --python construir.py -- --res alta
[[ -f aurelia_impresion.blend ]] || blender -b --python imprimir.py
typeset -A W S
W=(tarjeta 2400 portada 3200 heroe 3200 noche 3200 marte 3200 nariz 2400 domo 2400 cola 2400 puerto 2400 planta 3200 perfil 3200 vientre 3200 maqueta 2400 cerca 2400 ima 2400)
S=(tarjeta 128 portada 160 heroe 160 noche 160 marte 160 nariz 128 domo 128 cola 128 puerto 128 planta 64 perfil 64 vientre 64 maqueta 128 cerca 128 ima 128)
if (( $# )); then TOMAS=($@); else TOMAS=(tarjeta portada heroe nariz domo cola puerto planta perfil vientre maqueta cerca ima noche marte pano); fi
for t in $TOMAS; do
  echo "== $t $(date +%H:%M:%S)"
  case $t in
    maqueta|cerca|ima)
      blender -b aurelia_impresion.blend --python maqueta_render.py -- $t ${W[$t]} ${S[$t]} $OUT/maqueta_$t.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    tarjeta)
      env SHIFTX=-0.21 LENTE=36 MARTE=-0.06,0.40 blender -b aurelia_alta.blend --python escena.py -- heroe ${W[$t]} ${S[$t]} $OUT/tarjeta.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    portada)
      env SHIFTX=-0.15 LENTE=44 MARTE=-0.45,0.36 blender -b aurelia_alta.blend --python escena.py -- heroe ${W[$t]} ${S[$t]} $OUT/portada.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    pano)
      blender -b aurelia_media.blend --python escena.py -- pano 8192 48 $OUT/pano_lineal.png 2>&1 | grep -E "Error|Traceback|RENDER"
      blender -b aurelia_media.blend --python escena.py -- pano 1024 128 $OUT/pano.hdr 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    *)
      blender -b aurelia_alta.blend --python escena.py -- $t ${W[$t]} ${S[$t]} $OUT/$t.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
  esac
done
echo "== listo $(date +%H:%M:%S)"
