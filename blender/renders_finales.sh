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
W=(motor_pista 2400 motor_hipersonico 2400 motor_salida 2400 motor_crucero 2400 motor_cerca 2400 tarjeta 2400 portada 3200 heroe 3200 noche 3200 marte 3200 nariz 2400 domo 2400 cola 2400 puerto 2400 planta 3200 perfil 3200 vientre 3200 maqueta 2400 cerca 2400 motores 2400 escala 3200)
S=(motor_pista 192 motor_hipersonico 192 motor_salida 160 motor_crucero 192 motor_cerca 128 tarjeta 128 portada 160 heroe 160 noche 160 marte 160 nariz 128 domo 128 cola 128 puerto 128 planta 64 perfil 64 vientre 64 maqueta 128 cerca 128 motores 128 escala 160)
if (( $# )); then TOMAS=($@); else TOMAS=(motor_pista motor_hipersonico motor_salida motor_crucero motor_cerca tarjeta portada heroe nariz domo cola puerto planta perfil vientre maqueta cerca motores noche marte escala pano); fi
for t in $TOMAS; do
  echo "== $t $(date +%H:%M:%S)"
  case $t in
    motor_pista)
      env CAM=-120,-78,-30 OBJ=-60,0,-5 LENTE=30 blender -b aurelia_alta.blend --python escena_motores.py -- pista ${W[$t]} ${S[$t]} $OUT/$t.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    motor_hipersonico)
      env SOLF=1.5 EXPO=-0.8 blender -b aurelia_alta.blend --python escena_motores.py -- hipersonico ${W[$t]} ${S[$t]} $OUT/$t.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    motor_salida|motor_crucero)
      blender -b aurelia_alta.blend --python escena_motores.py -- ${t#motor_} ${W[$t]} ${S[$t]} $OUT/$t.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    motor_cerca)
      env SOL=-0.5,-0.72,-0.38 EXPO=1.2 blender -b aurelia_alta.blend --python escena_motores.py -- cerca ${W[$t]} ${S[$t]} $OUT/$t.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    maqueta|cerca|motores)
      blender -b aurelia_impresion.blend --python maqueta_render.py -- $t ${W[$t]} ${S[$t]} $OUT/maqueta_$t.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    tarjeta)
      env SHIFTX=-0.21 LENTE=36 MARTE=-0.06,0.40 blender -b aurelia_alta.blend --python escena.py -- heroe ${W[$t]} ${S[$t]} $OUT/tarjeta.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    portada)
      env SHIFTX=-0.15 LENTE=44 MARTE=-0.45,0.36 blender -b aurelia_alta.blend --python escena.py -- heroe ${W[$t]} ${S[$t]} $OUT/portada.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    escala)
      blender -b aurelia_alta.blend --python escena_trailer.py -- escala ${W[$t]} ${S[$t]} $OUT/escala.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    pano)
      blender -b aurelia_media.blend --python escena.py -- pano 8192 48 $OUT/pano_lineal.png 2>&1 | grep -E "Error|Traceback|RENDER"
      blender -b aurelia_media.blend --python escena.py -- pano 1024 128 $OUT/pano.hdr 2>&1 | grep -E "Error|Traceback|RENDER" ;;
    *)
      blender -b aurelia_alta.blend --python escena.py -- $t ${W[$t]} ${S[$t]} $OUT/$t.png 2>&1 | grep -E "Error|Traceback|RENDER" ;;
  esac
done
echo "== listo $(date +%H:%M:%S)"
