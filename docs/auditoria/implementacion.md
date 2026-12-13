# AURELIA-300 · Implementación de la auditoría de realismo

Esta bitácora sigue punto por punto a `auditoria-realismo-astra.md`, que tiene 24 puntos. Para cada punto dice qué se hizo y en qué archivo quedó. El plan de sistemas vive en un solo lugar, `blender/sistemas.py`, y de ahí lo leen Blender, las texturas y el visor (vía `sitio/modelo/sistemas.json`).

Ricardo López Reyero · diciembre de 2026

## A. Modelo de Blender

| # | Punto | Qué se hizo | Dónde |
|---|---|---|---|
| 03 | Luces que se mueven con el ala | Las luces de navegación y los cristales de punta están emparentados con su winglet. Los cristales se metieron dentro del espesor local, en y = ±29.25. En la web siguen al winglet por jerarquía, sin una segunda rotación. | `construir.py: puntas_cristal()` |
| 06 | Un solo plano de compuertas | Hay una sola lista con las compuertas del tren (nariz y principales), la escalinata, las seis tapas de cohete, las tapas de servicio, los accesos y las tapas del puerto. Con ella se dibujan los sellos dobles, la línea entre hojas y el marco donde se corta la lechada, y se arman las hojas reales del tren. | `sistemas.py: COMPUERTAS`, `materiales.py`, `tren_geo.py` |
| 10 | Puertas humanas, ojos y antenas | Dos accesos de 1.1 × 2.0 m sobre los hombros, en (72, ±14), con umbral, visor, cierre hundido y rótulo «ACCESO →». Detrás de la ranura de ALON hay dos ópticas, y dos pares de antenas conformales van en paños fríos. | `sistemas.py`, `materiales.py` |
| 11 | Radiadores identificables | 226 paneles: 112 completos más los recortados en los bordes, con 2,510 m² de piel. Cada panel tiene su hoja de venas, y hay dos colectores, cortes de aislamiento y una franja sin radiador alrededor del vidrio, el puerto, los accesos y las antenas. En la bisagra del winglet la rama se corta y la cruza un enlace flexible protegido. | `sistemas.py`, `herramientas/texturas.py: radiadores(), venas()` |
| 15 | Puntos de apoyo en la cola | Los pilones tienen zapata ensanchada en el casco y collar en el anillo. Las lentes van en alojamientos sustituibles. La ranura de los láseres tiene pasos opacos de 0.84 m para los inyectores en y = ±4, y hay una fila de malla fija en ±20. | `motores_geo.py`, `construir.py: ranura_ima()`, `malla.py` |
| 16 | Góndolas integradas | Un hombro tangente une góndola y vientre (filete de 28 cm adelante y 15 cm atrás). Una rampa articulada abre en atmósfera y sella en el espacio y con el cohete marciano. Las toberas tienen asiento anular, y hay registros de preenfriador y de cámaras. | `motores_geo.py: perfil(), rampa(), tomas()` |
| 17 | Contorno del Domo construible | La última fila del casco se cose contra el contorno exacto del domo y del óculo, sin dientes. El vidrio es macizo (5 y 4 cm) y se apoya en un asiento oscuro con pared. | `construir.py: coser_hueco(), espesor_vidrio(), asiento()` |
| 19 | Puerto como escotilla | Cara de acople plana sobre un pedestal de transición, tapa central hundida 5 cm, junta concéntrica, tres guías y dos tapas de servicio distintas (carga y datos). Alrededor queda una zona sin radiador. | `construir.py: escotilla()` |
| 21 | Remate térmico | La punta termina en un casquete reemplazable de 6 cm de radio, en lugar de un vértice ideal. En las puntas de ala, el cierre es medio redondo. La ficha ahora dice «~30 cm en la bisagra de los winglets». | `construir.py: gema()`, `malla.py` |
| 22 | Control sin bisagras expuestas | Un labio flexible cubre la charnela y se curva con el winglet (forma clave «plegado»). Hay elevones por deformación de los últimos 2.6 m de cuerda (forma clave «alabeo»), sin rendijas. | `construir.py: labio_charnela(), elevones()` |
| 24 | El tren cabe y la nave se apoya | Tren triciclo dentro del cuerpo. La pata de nariz se pliega hacia adelante. Las principales, con bogie de 4 ruedas, se pliegan hacia atrás entre las góndolas, donde hay 10 m de espesor. Cada pata tiene amortiguador telescópico, tijera de torsión, compuertas con reverso, pozos y la escalinata con peldaños a nivel. Las seis campanas van hundidas 35 cm. El vientre queda a 6.6 m del suelo: a 6° de cabeceo hay ~0.35 m bajo las góndolas y ~0.5 m bajo las toberas. Es una maqueta cinemática; no dimensiona cargas. | `tren_geo.py`, `sistemas.py: TREN` |

## B. Materiales

| # | Punto | Qué se hizo |
|---|---|---|
| 02 | Dos caras del casco | Los índices del puerto viven solo en el lomo, y las compuertas tienen su propia máscara por cara. |
| 05 | Reflejo por conjuntos | Juntas de 0.8 mm dentro del panel y de 1.6 mm entre paneles, más un reborde de 6 mm que solo afecta el sombreado. El acabado va por lotes de 6 × 2 paneles, con rugosidad ±0.025 alrededor de 0.31 en el radiador y 0.37 en la estructura. Cada panel tiene una almohadilla leve. Hay un panel sustituido más limpio. |
| 07 | Un solo escudo térmico | Las góndolas usan la misma retícula hexagonal métrica de 20 cm que el vientre: en planta abajo y en alzado en los flancos. La junta es de 3 mm, con el mismo signo de relieve y lotes de reparación. El relieve se apaga con la distancia. |
| 12 | Historial de uso | La pátina va por tramos de 7.5 m y es solo color y brillo; la película delgada queda para la aurora. El vidriado de reentrada está en las escamas de la nariz, el temple solo en el filo de los labios y el polvo de Marte junto a pozos y tapas (`POLVO`). |
| 18 | Espesor del vidrio | Casi neutro de frente. El oro crece con el ángulo y el ámbar sale de la absorción en volumen. El interior tiene sillones, marcos y pasamanos a escala. Las tomas exteriores solo apagan los bañadores del Mirador. |

## C. Render, cámara y luz

| # | Punto | Qué se hizo |
|---|---|---|
| 04 | Volumen | El Sol se giró 20° (`GIRO_SOL`). El resplandor quedó a la mitad de fuerza y con un umbral más alto. `Luz_Tierra` ahora sí ilumina desde abajo. |
| 08 | Escape y bruma | Menos disco y menos halo en el escape. Bruma del mar y del horizonte según la distancia, costa lejana a ~24 km, mar menos espejo y fondo estelar más tenue en crucero. |
| 13 | Cámara y escala | Marte se ve de tres cuartos trasero, a 90 mm y desde 420 km. Hay una toma nueva, `escala`: en tierra, cámara a 1.65 m, tren y escalinata abajo con el umbral encendido, dos figuras neutras de 1.75 m, un vehículo de servicio, calzas, plataforma de losas y la pista con balizas. |

## D. Visor web

| # | Punto | Qué se hizo |
|---|---|---|
| 01 | Conos | Los radios estaban invertidos; ya se corrigieron. |
| 09 | Encuadre | La cámara se ajusta a la silueta proyectada dentro del área libre entre botones, con 6 % de margen. Respeta el zoom manual. El fondo y el entorno giran juntos. |
| 14 | Sombras | Mapa de 2048 px en móvil y 4096 px en escritorio. Se congela y solo se rehace al cargar, al cambiar la luz o el LOD y en cada cuadro del pliegue. La caja de sombra se ciñe a la nave. |
| 20 | Relieve | Relieve por derivadas de pantalla en el casco (juntas, lechada, almohadilla, compuertas) y en la cerámica hexagonal de las góndolas. Se desvanece cuando un píxel cubre más de ~1.5 cm. La oclusión ambiental está horneada por vértice en góndolas, labios, toberas, pilones y anillos. |
| 23 | LOD y estados | `aurelia-cerca.glb` carga anillos, corazas, pilones y toberas de alto detalle cuando el anillo pasa de 100 px y los retira por debajo de 75 px. Cielo 4K en móvil. Las animaciones van por canal, el plegado dura 8 s en los dos casos y la toma hipersónica tiene los winglets a 25°, igual que el visor. El labio de la charnela se curva con los winglets y las rampas se mueven con el modo. |

## Lo que queda abierto

- El relieve web no usa mapas normales horneados con UV. Las derivadas y la oclusión por vértice dan el efecto sin un atlas de texturas.
- El tráiler conserva sus tomas ya renderizadas. Sus escenas ya usan el tren nuevo (`tren_geo`) para cuando se vuelvan a renderizar.
- Nada de esto prueba la aerotermia ni las cargas. Sirve para que lo que se ve sea coherente con lo que haría falta.
