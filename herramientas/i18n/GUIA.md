# RLR · AURELIA-300 · guía para la versión en inglés (Ricardo López Reyero)

## Páginas y ligas
| Español | Inglés (URL) | Archivo inglés |
|---|---|---|
| / | /en/ | sitio/en/index.html |
| /nave | /en/ship | sitio/en/ship.html |
| /mision | /en/mission | sitio/en/mission.html |
| /motores | /en/engines | sitio/en/engines.html |
| /motor | /en/engine | sitio/en/engine.html |
| /interior | /en/interior | sitio/en/interior.html |
| /a-bordo | /en/on-board | sitio/en/on-board.html |
| /galeria | /en/gallery | sitio/en/gallery.html |
| /renders | /en/inside | sitio/en/inside.html |
| /maqueta | /en/model | sitio/en/model.html |
| /notas | /en/notes | sitio/en/notes.html |

Toda liga interna a una página se cambia a su URL en inglés, conservando el #ancla (los id no cambian: `/motores#propulsion` → `/en/engines#propulsion`, `/#trailer` → `/en/#trailer`).
Las ligas a archivos NO cambian (/img/…, /imprimir/…, /datos/…, /modelo/…, /AURELIA-300.pdf, /fuentes/…), salvo el video del tráiler:
`/video/aurelia-trailer.mp4?v=2` → `/video/aurelia-trailer-en.mp4` y el póster `/video/aurelia-trailer.jpg` → `/video/aurelia-trailer-en.jpg`.

## Qué NO tocar
- Etiquetas, clases, id, atributos data-*, estructura, scripts, comentarios `<!-- RLR … -->`, `data-rev`, `meta name="rev"`, `meta name="author"`.
- Los bloques marcadores `<!--barra-->…<!--/barra-->`, `<!--pie-->…<!--/pie-->`, `<!--alternos-->…<!--/alternos-->`, `<!--siguiente-->…<!--/siguiente-->`: déjalos VACÍOS, así: `<!--barra--><!--/barra-->` (un script los llena).
- Las rutas `data-svg="/img/…svg"` y `data-datos` se quedan igual (el JavaScript cambia solo a la versión en inglés).
- Cifras, unidades y su formato (1,350 t · 2.1 días → 2.1 days · 180 km/h · 1&nbsp;g). Sistema métrico. «t» = toneladas métricas.
- Los prompts que ya están en inglés dentro de `<pre>`.

## Qué SÍ traducir
- Todo el texto visible, `alt`, `aria-label`, `title`, `<title>`, meta description, og:title/description/image:alt, twitter:*, JSON-LD (`name`, `inLanguage` → "en").
- `<html lang="es-MX">` → `<html lang="en">`; `og:locale` → `en_US`; `canonical` y `og:url` → la URL inglesa (https://aurelia.capitaltorreon.com/en/…).
- Nombres de descarga `download="…"`: en inglés, conservando la fecha y el formato «Título · AAAA-MM-DD HHhMM.ext» (p. ej. «AURELIA-300 · Trailer · 2026-12-07 08h47.mp4»). El PDF original está en español: dilo («Original document, in Spanish»).

## Estilo
Inglés estadounidense, claro y llano, frases cortas, sin exagerar ni adornar (si el español es sobrio, el inglés también). Traduce el sentido, no palabra por palabra. Nada de «schools». Las comillas «…» pasan a “…”.

## Glosario (úsalo igual en todas las páginas)
ala volante = flying wing · la nave = the ship · Domo Estelar = Star Dome · Santuario = Sanctuary · Termas = Thermal Baths · Mirador = Lookout · miradores privados = private lookouts · El Volteo = The Flip · asientos-cuna = cradle seats · línea aurora = aurora line · muelle de agua = water dock · perla(s) = pellet(s) · motor(es) de aire = air-breathing engine(s) · fusión de pulsos = pulsed fusion · anillo(s) de fusión = fusion ring(s) · foco = focus · góndola(s) = nacelle(s) · cohetes del vientre = belly rockets · modo cohete = rocket mode · cubierta = deck · Rampa marciana = Mars ramp · ventana favorable = favorable window · puente de mando = bridge · El saludo = The Greeting · Cotas = Dimensions · Winglets a 25° = Winglets at 25° · vistas: Tres cuartos / Planta / Perfil / Vientre / Nariz / Domo / Cola = Three-quarter / Top / Side / Belly / Nose / Dome / Tail · modos: Apagados / Pista / Mach 5.5 / Salida / Crucero 1 g / Desde Marte = Off / Runway / Mach 5.5 / Departure / Cruise 1 g / Leaving Mars · La nave = The Ship · Misión = Mission · Motores = Engines · El motor a fondo = The Engine in Depth · Interior = Interior · A bordo = On Board · Galería = Gallery · Adentro = Inside · Imprímela = Print It · maqueta = scale model · Notas y prompts = Notes and Prompts · Tráiler = Trailer · Visor 3D = 3D viewer · regolito sinterizado = sintered regolith · empuje entre peso = thrust-to-weight · Plan B que planea = A Plan B that glides · ping pong = ping-pong
