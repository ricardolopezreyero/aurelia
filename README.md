# AURELIA-300 · La aeronave interplanetaria Tierra–Marte

**Ver en vivo: [aurelia.capitaltorreon.com](https://aurelia.capitaltorreon.com)**

<!-- RLR · Ricardo López Reyero · rev 181218 -->

Ala volante de 120 m para 300 pasajeros que va de la Tierra a Marte en 2 a 10 días: despega de una pista con cuatro motores que respiran aire y cruza con dos motores de fusión de pulsos, a 1 g en la ventana favorable. Este repositorio tiene el modelo 3D completo con sus motores, la física de la propulsión, los renders fotorrealistas, el visor interactivo, la maqueta para imprimir en 3D y la página.

## Qué hay aquí

| Carpeta | Qué es |
| --- | --- |
| `sitio/` | La página publicada tal cual: HTML, estilos, imágenes, visor 3D, documento original y archivos de impresión. |
| `sitio/imprimir/` | Maqueta 1:500 lista para la impresora: `aurelia-300-1-500.3mf` (nave y base acomodadas en la cama) y `aurelia-300-stl.zip` (STL sueltos + guía). `verificacion.json` trae la revisión de la malla. |
| `blender/` | El modelo paramétrico en Python para Blender: forma del casco (`forma.py`), malla (`malla.py`), construcción de piezas (`construir.py`), góndolas, toberas y anillos de fusión (`motores_geo.py`), chorros volumétricos por modo de vuelo (`escapes.py`, `escena_motores.py`), materiales, escenas y cámaras, exportación al visor y la maqueta imprimible (`imprimir.py`). |
| `herramientas/` | La física de los motores (`motores.py`, escribe `sitio/datos/motores.json`), sus diagramas (`motores_svg.py`), la lógica para construir y operar el motor (`motor_logica.py` → `sitio/datos/motor.json`, diagramas en `motor_logica_svg.py`, página `/motor`), las escenas interiores (`interiores.py`), el tráiler (`trailer.py` arma el video con las tomas animadas de `blender/escena_trailer.py`, que se renderizan con `blender/trailer_render.sh`, y la música sintetizada de `trailer_musica.py`), texturas de letras, matrícula y venas (`texturas.py`), corte de cubiertas (`corte.py`) y el revelado de renders para la web (`revelado.py`). |
| `blender/viaje/` | «El viaje», el corto de 2 minutos: `planes.json` tiene las 25 tomas; `viaje.py` rinde las 19 de afuera (`blender -b aurelia_alta.blend --python viaje/viaje.py -- toma ancho muestras carpeta/ [a-b]`) con mapas de la NASA y del USGS (`nubes.py`, `terreno.py`); `interiores.json`, `wan.py` y `subir.py` animan y agrandan las 6 de adentro. `herramientas/viaje_sonido.py` hace los efectos y la mezcla, y `herramientas/viaje_montaje.py` arma el video en los siete idiomas. El guion está en `docs/viaje/`. |
| `web/` | Código fuente del visor 3D (three.js). Se compila a `sitio/js/visor.js`. |
| `docs/` | El documento de diseño original en PDF. |

## Rehacer todo

Necesita Blender 5.2 o más nuevo, Python 3 con Pillow y NumPy, y Node.

```bash
python3 herramientas/motores.py
```

```bash
python3 herramientas/motores_svg.py
python3 herramientas/motor_logica.py
python3 herramientas/motor_logica_svg.py
zsh blender/trailer_render.sh
python3 herramientas/trailer.py
python3 herramientas/trailer.py --en
python3 herramientas/traducir_svg.py
python3 herramientas/paginas.py
```

```bash
python3 herramientas/texturas.py
```

```bash
zsh blender/renders_finales.sh
```

```bash
python3 herramientas/revelado.py
```

```bash
blender -b --python blender/imprimir.py
```

```bash
cd web && npm install && npm run build
```

Las texturas de la Tierra, la Luna, Marte y la Vía Láctea son de la NASA (dominio público) y van en `blender/tex/`; no se suben al repositorio por su tamaño.

## Páginas e idiomas

El sitio son 11 páginas en español (`sitio/*.html`) y las mismas 11 en inglés (`sitio/en/*.html`): inicio, la nave, misión, motores, el motor a fondo, interior, a bordo, galería, adentro, imprímela y notas. El menú lleva seis; lo demás vive en el pie, que es un mapa del sitio.

- `herramientas/paginas.py` llena en todas las páginas la barra, el pie, el «sigue» de abajo y las ligas `hreflang`, y escribe `mapa_idiomas.json` (ruta en español → ruta en inglés). Se corre después de tocar cualquier página.
- `herramientas/traducir_svg.py` saca los diagramas `-en.svg` con el diccionario `herramientas/i18n/svg_en.json`; las cajas de luz leen `interiores-en.json` y `renders-en.json`. `sitio.js` y el visor eligen solos lo `-en` cuando la página está en inglés.
- `herramientas/i18n/GUIA.md` es la guía para traducir: rutas, glosario y lo que no se toca.
- `worker.js` decide el idioma: si el visitante ya escogió con el botón ES/EN (cookie `idioma`), se respeta siempre; si no, quien abre una página en español con el navegador en otro idioma pasa a la versión en inglés. Los robots y las vistas previas de ligas no se mueven.

## Publicar

```bash
env -u CLOUDFLARE_API_TOKEN -u CLOUDFLARE_ACCOUNT_ID npx wrangler deploy
```

---

Diseño conceptual · diciembre de 2026 · Ricardo López Reyero

## La proa en capitaltorreon.com

En el viaje por el Sistema Solar del home de capitaltorreon.com se vuela en AURELIA-300: abajo se ve sólo la punta de la nave.
`blender/proa.py` saca los pases de Cycles desde 1.5 m sobre el casco, delante del Domo (color, reflejo, rugosidad, normales, oclusión y luces propias), y `herramientas/proa.py` los empaca en cuatro PNG que el motor del viaje ilumina con el Sol de verdad:

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b blender/aurelia_alta.blend --python blender/proa.py -- 3600 128 /tmp/proa.exr
python3 herramientas/proa.py /tmp/proa.npz /tmp/proa 3600 1800
```

Las imágenes van a R2 `capitaltorreon-audio/home/proa-*.png`; el motor vive en el repo de CapitalTorreon (`worker-bot/cliente/viaje.js`).
