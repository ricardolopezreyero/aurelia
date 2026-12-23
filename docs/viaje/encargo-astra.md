# Encargo para GPT Astra 6.3 (high): «El viaje», tráiler de 2 minutos de AURELIA-300

Eres el director, el director de fotografía y el programador de efectos de este tráiler. Repo: esta carpeta. Léelo antes de decidir.

## Qué quiere Ricardo (sus palabras, resumidas)
«Un súper mega buen video de esta nave volando: despegando y luego volando en el espacio. Haz como si de verdad fueras a hacer el recorrido, en razonamiento, y escoge los 2 minutos más bonitos de todo el viaje: 30 segundos del despegue, 30 segundos de aterrizaje y 1 minuto en diferentes ubicaciones de donde se esté viajando. Imagina cómo sería el viaje y escoge los mejores lugares. Mezcla tomas de afuera y tomas de adentro, y aviéntate un tráiler cinematográfico, ultra detallado, espectacular.»

El tráiler actual (72 s, `herramientas/trailer.py`, `blender/escena_trailer.py`, `blender/escena_mov.py`) se queda como está: esto es una pieza NUEVA. No modifiques archivos existentes; importa sus funciones.

## Duración exacta
120.0 s a 24 cuadros/s = 2,880 cuadros. Despegue 0–30 s, viaje 30–90 s, aterrizaje 90–120 s. Título y cierre van DENTRO de esos tiempos, sobre imagen.

## Qué tienes
- Modelo completo: `blender/aurelia_alta.blend` (lo abre Blender; tú no puedes abrirlo). Proa en +X, arriba +Z, metros. 120 m de largo. Piezas y materiales: `construir.py`, `materiales.py`, `motores_geo.py`, `tren_geo.py`, `sistemas.py`. Escapes volumétricos: `escapes.py`. Escenas que ya funcionan: `escena.py`, `escena_motores.py`, `escena_trailer.py`, `escena_mov.py`. Son tu punto de partida técnico (lee cómo se resuelven Tierra, Marte, cielos, tren, plasma, polvo).
- Datos del viaje: `sitio/mision.html`, `sitio/motores.html`, `sitio/motor.html`, `sitio/a-bordo.html`, `herramientas/motor_logica.py`. Respétalos: 1 g, ventana de 78 M km, 2.1 días, volteo a la mitad con motores apagados y diez minutos sin peso, fusión arriba de 100 km, muelle de agua a 100,000 km, entrada planeando, seis cohetes en el vientre, toque casi plano a 180 km/h sobre el tren.
- Render en AWS: RTX PRO 6000 Blackwell de 96 GB, Blender 5.2.3 en Linux con OptiX. Puedes pedir geometría pesada, desplazamiento adaptativo, volúmenes, texturas grandes. Meta: menos de 40 s por cuadro en 4K con ruido limpio (denoiser OptiX/OIDN).
- Texturas nuevas en `blender/viaje/tex/` (yo las bajo; si falta alguna, cae a la de `blender/tex/` con un aviso):
  `tierra_dia_21k.jpg` (Blue Marble equirectangular, −180° a la izquierda), `tierra_noche_13k.jpg`, `tierra_nubes_8k.jpg`, `luna_color_16k.tif`, `luna_altura_16.tif` (LOLA, metros sobre el radio 1,737.4 km, equirectangular), `marte_color_23k.jpg` (Viking MDIM 2.1), `marte_altura_23k.tif` (MOLA, metros, int16), `jezero_altura.tif` y `jezero_orto.tif` (DTM y ortofoto CTX/HiRISE del cráter Jezero, con su recorte y resolución en `jezero.json`: {"lado_m":…, "min":…, "max":…}), `estrellas_16k.exr` (NASA Deep Star Maps, coordenadas celestes).
- Interiores: hay fotos fijas en `renders/interior/*.jpg` (1920 px) y `renders/midjourney/mj-dentro-*.png` (2944 px). En la misma máquina corre un modelo abierto de imagen a video (Wan 2.2 14B): cada foto se vuelve un clip con movimiento real de cámara, personas y luz. Elige las mejores y escribe para cada una el prompt de movimiento (en inglés, sobrio: una acción humana creíble, cámara lenta y continua, luz coherente con la toma de afuera de antes y de después).

## Qué entregas en este turno (escribe los archivos)
1. `docs/viaje/direccion.md`: el recorrido razonado (qué se ve por la ventana en cada tramo, dónde está el Sol, por qué ese lugar y no otro) y la tabla de tomas: id, segundos, lugar, cámara/lente, luz, qué se mueve, transición, sonido. Entre 20 y 28 tomas; ritmo que respira: algunas de 7–9 s sostenidas que quiten el aliento, otras de 2–3 s de detalle. Unos tres cuartos afuera y un cuarto adentro. Al menos seis lugares distintos en el minuto del viaje, con continuidad del Sol y del sentido del movimiento.
2. `blender/viaje/planes.json`: lista ordenada con id, tipo ("3d" | "interior"), fuente (función o imagen), cuadros, entrada (corte, disolvencia y cuántos cuadros), textos y marcas de sonido. La suma, contando traslapes, da exactamente 2,880.
3. `blender/viaje/viaje.py` (y los módulos que necesites en `blender/viaje/`): todas las tomas 3D. Uso: `blender -b aurelia_alta.blend --python viaje/viaje.py -- <toma> <ancho> <muestras> <carpeta/> [a-b]` desde `blender/`. PNG de 16 bits `c_####.png`. Dispositivo elegido solo: OPTIX en Linux, METAL en Mac (las funciones viejas fijan METAL: envuélvelas sin tocarlas). `[a-b]` debe rendear esos cuadros idénticos a los de la toma completa, para repartir entre máquinas; también acepta `--paso N` para sacar un cuadro de cada N en pruebas.
4. `blender/viaje/interiores.json`: imagen, prompt de movimiento, prompt negativo, segundos.

## Criterios de aceptación
- La nave es la del modelo: no inventes ni deformes su forma. Los letreros se leen al derecho.
- Movimientos de cámara con intención y peso (helicóptero, seguimiento en tierra, grúa, dron orbital): aceleración suave, sin arranques en seco, nada de giro de videojuego. Paralaje fuerte: siempre algo cerca, algo en medio y algo lejos.
- Escala: que se sienta que mide 120 m (luces de pista, personas, vehículos, nubes, terreno, bruma atmosférica).
- Luz de cine: contraluces, amanecer, terminador planetario, brillo de motores sobre el casco. Exposición por toma, sin quemar el casco blanco ni dejar cuadros negros.
- Luna, Marte y la Tierra se ven con relieve real en el terminador; nubes con sombra; atmósferas finas y a escala.
- Despegue con pista mojada u hora dorada, reflejo, calor de los chorros, vórtices o condensación donde la física los permita; tren que se guarda. Aterrizaje en Jezero con terreno real, tren que baja, polvo que levantan los cohetes, toque de las llantas y rodaje hasta detenerse.
- Física visible correcta: en el vacío no hay estelas de humo; en frenado la nave va de cola; en el volteo los motores están apagados; en crucero las estrellas no se mueven.
- Nada de texto en las escenas 3D; los títulos se ponen en el montaje.
- Código que corra a la primera: revisa cada API contra Blender 5.x (acciones con capas y `channelbags`, `compositing_node_group`, nodos de cielo `MULTIPLE_SCATTERING`, volumen `volume_step_rate`), y usa como referencia lo que ya funciona en el repo. Ojo con precisión de flotantes: planetas a escala 1/100 como en `escena.py`.
- Primera línea de cada archivo con el nombre del proyecto y «Ricardo López Reyero», y `_RLR = "Ricardo López Reyero"`, como en el resto del repo. Comentarios en español.

Corre `python3 -m py_compile` sobre lo que escribas. Yo rendeo, te regreso los cuadros y los criticas y corriges en el siguiente turno. No hagas commits.
