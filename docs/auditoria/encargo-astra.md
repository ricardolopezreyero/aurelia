# Encargo: auditoría de realismo del modelo 3D de AURELIA-300

Estás en el repositorio de AURELIA-300 (`~/Code/aurelia`): un ala volante de 120 m para 300 pasajeros que va de la Tierra a Marte. Despega y aterriza en pista; lleva 4 motores de aire preenfriados (tipo SABRE) en 2 góndolas bajo el vientre, 2 motores de fusión de pulsos en la cola y 6 cohetes en el vientre para aterrizar en Marte. Lee `README.md` y las páginas `sitio/nave.html`, `sitio/motores.html` y `sitio/motor.html` para entender el diseño.

## La meta
El dueño quiere que el modelo 3D se vea **mucho más realista**: que un ingeniero aeroespacial o un estudio de efectos visuales lo vea y piense «esto se puede construir». Hoy se ve limpio pero demasiado liso, como un juguete pulido. Te pido una **auditoría**: qué le falta y qué cambiarías, en orden de impacto.

## Qué hay
- Modelo paramétrico en Python para Blender 5.2: `blender/forma.py` (casco), `malla.py`, `construir.py`, `motores_geo.py`, `materiales.py`, `escena.py` (cámaras, luz, tomas), `escapes.py`, `escena_motores.py`, `exportar_web.py`. Texturas en `herramientas/texturas.py`.
- Visor web en three.js: `web/src/visor.js` (se compila a `sitio/js/visor.js`).
- Imágenes adjuntas: renders finales de Cycles (heroe, perfil, planta, vientre, nariz, cola, domo, motor-cerca, motor-pista, motor-crucero, noche, puerto, marte) y una captura del visor web (visor.jpg).

## Qué quiero que revises
1. **Forma y proporciones**: ¿la silueta, el espesor, los bordes, la transición casco-góndolas, las winglets, la cabina y el domo son creíbles para algo de 120 m que vuela de Mach 0 a hipersónico y reentra?
2. **Lo que una nave real tendría y esta no**: escotillas y puertas de acceso, compuertas del tren y de los cohetes del vientre, juntas de paneles y de losetas térmicas, tomas y salidas, antenas, sensores, luces de navegación, puertos de servicio, radiadores (el diseño los necesita), marcas, escalas humanas (puertas de 2 m, ventanas), desgaste y manchas por calor.
3. **Materiales y superficie**: losetas del vientre, metal de los bordes de ataque, vidrio, variación de rugosidad, imperfecciones, mapas de detalle, cómo se ve a 2 m y a 500 m.
4. **Luz, cámara y render**: escala aparente (lentes, profundidad de campo, atmósfera, bruma), exposición, color, lo que delata que es CG.
5. **Visor web**: qué se puede subir de calidad sin matar la velocidad (texturas, normales horneadas, LOD, sombras, entorno).

## Lo que entregas
Escribe **un solo archivo**: `docs/auditoria/auditoria-realismo-astra.md`, en español, con:
- Un diagnóstico corto: las 5 cosas que más delatan que es CG hoy, cada una señalando en qué imagen se ve.
- Una lista de mejoras **en orden de impacto visual por esfuerzo**. Por cada una: qué cambia, por qué se verá más real, en qué archivo y función tocaría (con nombres reales que leíste), esfuerzo (horas aproximadas) y cómo comprobar que quedó (qué render o vista mirar).
- Separa claramente: (a) cambios al modelo de Blender, (b) materiales y texturas, (c) render y cámara, (d) visor web.
- Si algo del diseño es físicamente dudoso y eso hace que se vea falso (por ejemplo, dónde irían los radiadores o el escudo térmico), dilo.
- Al final, un plan de 3 fases: lo que haría en un día, en una semana y en un mes.

## Límites
- **No modifiques ningún archivo** salvo el reporte. No corras Blender (no abre dentro de tu caja). Puedes leer todo el código y ejecutar Python de solo lectura.
- Sé concreto: nada de «añadir más detalle» sin decir cuál, dónde y con qué.
- No inventes funciones o archivos: cita lo que de verdad existe.
