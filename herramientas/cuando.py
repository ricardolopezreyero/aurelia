# RLR · AURELIA-300 — página «¿Cuándo podría existir?» en español e inglés
# Ricardo López Reyero · python3 herramientas/cuando.py && python3 herramientas/paginas.py
# Escribe sitio/cuando.html y sitio/en/when.html. La barra, el pie y «sigue» los llena paginas.py.
import os

_RLR = "Ricardo López Reyero"  # RLR
AQUI = os.path.dirname(os.path.abspath(__file__))
SITIO = os.path.join(os.path.dirname(AQUI), "sitio")
DOM = "https://aurelia.capitaltorreon.com"

# línea de tiempo: x = 40 + (año − 2026) × 920 / 124
def x(a):
    return round(40 + (a - 2026) * 920 / 124, 1)


def calendario(t):
    marcas = "".join(f'<line x1="{x(a)}" y1="40" x2="{x(a)}" y2="214" class="cal-red"/><text x="{x(a)}" y="236" class="cal-ano">{a}</text>'
                     for a in (2026, 2050, 2075, 2100, 2125, 2150))
    return f'''<svg viewBox="0 0 1000 250" role="img" aria-label="{t['cal_aria']}">
  {marcas}
  <line x1="{x(2026)}" y1="30" x2="{x(2026)}" y2="214" class="cal-hoy"/><text x="{x(2026) + 6}" y="26" class="cal-et">{t['hoy']}</text>
  <text x="{x(2026) + 6}" y="74" class="cal-nom">{t['v2_corto']}</text>
  <rect x="{x(2065)}" y="58" width="{x(2075) - x(2065)}" height="26" rx="13" class="cal-lenta"/>
  <text x="{x(2075) + 12}" y="77" class="cal-et">2065–2075</text>
  <text x="{x(2026) + 6}" y="150" class="cal-nom">{t['v1_corto']}</text>
  <rect x="{x(2075)}" y="134" width="{x(2150) - x(2075)}" height="26" rx="13" class="cal-1g"/>
  <circle cx="{x(2110)}" cy="147" r="9" class="cal-centro"/>
  <text x="{x(2110)}" y="190" class="cal-et cal-medio">{t['centro']}</text>
</svg>'''


ES = dict(
    lang="es-MX", locale="es_MX", ruta="/cuando", archivo="cuando.html", tarjeta="tarjeta-aurelia.jpg",
    titulo="¿Cuándo podría existir? · AURELIA-300",
    desc="Estimación del año en que existiría toda la tecnología para construir AURELIA-300, en sus dos versiones: la de 1 g, que llega a Marte en dos días, y la lenta, que tarda uno o dos meses.",
    alt="La nave frente a la Vía Láctea", ceja="Calendario", h1="¿Cuándo podría existir?",
    entrada="En qué año existiría toda la tecnología para construir AURELIA-300. Hay dos versiones de la misma nave, y cada una tiene su fecha.",
    v_ceja="Dos versiones", v_h2="La misma nave, dos motores",
    v_lede="El ala, la cabina, el despegue de avión y el aterrizaje en pista en Marte son iguales en las dos. Lo que cambia es el motor de fusión, y con él cuánto dura el viaje, cuánto pesa uno a bordo y cuándo se podría construir.",
    v1_etiqueta="La de este sitio", v1_h3="Versión 1 g", v1_corto="Versión 1 g",
    v1=[("A Marte", "2 días", "en la ventana favorable; hasta 10 días en la peor"),
        ("Peso a bordo", "1 g", "como en la Tierra casi todo el viaje: la aceleración es la gravedad"),
        ("Motor de fusión", "60 TW", "protón-boro, 10,000 explosiones por segundo en cada motor"),
        ("Velocidad máxima", "875 km/s", "a mitad del camino"),
        ("Toda la tecnología", "hacia 2110", "rango de 2075 a 2150: faltan unos 85 años")],
    v2_etiqueta="La que llega antes", v2_h3="Versión lenta", v2_corto="Versión lenta",
    v2=[("A Marte", "1 a 2 meses", "31 días en la ventana favorable, 52 a la distancia promedio"),
        ("Peso a bordo", "casi nada", "0.005 g: se vive en ingravidez, o con una sección que gire"),
        ("Motor de fusión", "10 GW", "unas 6,000 veces menos potencia que la versión 1 g"),
        ("Velocidad máxima", "60 km/s", "a mitad del camino"),
        ("Toda la tecnología", "2065–2075", "faltan unos 40 a 50 años")],
    escala_h3="¿Por qué tanta diferencia en potencia?",
    escala="Ir unas 15 veces más lento pide unas 225 veces menos aceleración (la aceleración baja con el cuadrado del tiempo). Y como el chorro puede salir 27 veces más lento, la potencia baja unas 6,000 veces: de 60 teravatios a 10 gigavatios. Por eso la versión lenta no necesita el motor más difícil, y por eso llega décadas antes.",
    cal_ceja="Línea de tiempo", cal_h2="Cuándo existiría la tecnología de cada versión",
    cal_lede="La barra es el rango; el punto es la estimación central.", cal_aria="Línea de tiempo de 2026 a 2150: versión lenta entre 2065 y 2075; versión 1 g entre 2075 y 2150, con estimación central en 2110",
    hoy="Hoy · 2026", centro="2110 · estimación central",
    p_ceja="Pieza por pieza", p_h2="Lo que hace lejana a la versión 1 g no es el avión: es el motor",
    p_lede="Las primeras cuatro piezas sirven a las dos versiones; la quinta es el motor de la versión lenta. Las últimas tres son solo de la versión 1 g, y son las que la mandan al próximo siglo.",
    th=("Pieza", "Dónde estamos hoy", "Cuándo existiría", "Para"),
    ambas="Las dos", solo1="Solo 1 g", sololenta="Solo lenta",
    piezas=[("Ala volante de 120 m con escudo cerámico", "Ingeniería conocida; falta hacerla de ese tamaño", "2040–2050", "a"),
            ("Motores de aire hasta Mach 5.5 (tipo SABRE)", "El enfriador de aire se probó; el motor completo nunca se construyó", "2045–2060", "a"),
            ("Pista y base en Marte", "Ningún humano ha llegado a Marte", "2050–2070", "a"),
            ("Fusión que da electricidad", "El láser NIF ya saca 4 veces la energía que le mete al combustible (2025); el reactor SPARC busca encender en 2027", "2035–2045", "a"),
            ("Motor de fusión de ~10 GW que vuele en el espacio", "Ningún motor de fusión ha volado todavía", "2060–2075", "l"),
            ("Fusión protón-boro con ganancia de 1,000", "Lo mejor medido está unos diez mil millones de veces abajo de lo útil", "2070–2100", "1"),
            ("10,000 explosiones por segundo en cada motor", "El NIF dispara del orden de una vez al día", "2080–2110", "1"),
            ("60 teravatios en una nave sin que se queme", "Sin solución conocida; el propio proyecto calcula que el calor rebasa a los radiadores 8,072 veces", "2090–2150", "1")],
    r_ceja="El ritmo", r_h2="Lo que dicen los últimos cinco años",
    r=["La fusión por láser pasó de ganancia 1.5 (diciembre de 2022) a 4.1 (abril de 2025): se duplica más o menos cada año y medio.",
       "Si ese ritmo siguiera, la ganancia de 1,000 llegaría hacia 2038. Pero eso es con el combustible fácil (deuterio y tritio). El protón-boro que usa AURELIA necesita unas diez veces más temperatura.",
       "Además hay que pasar de un disparo al día a 10,000 por segundo, y manejar 60 TW: tres veces toda la energía que consume hoy la humanidad, dentro de una nave."],
    ia_h3="Lo que aportan la inteligencia artificial y los robots",
    ia=["La IA ya ayuda a controlar plasma y a descubrir materiales.",
        "Los robots harían posible fabricar en órbita y en Marte, por ejemplo las 650 toneladas de combustible de boro por viaje redondo.",
        "Pero los cuellos de botella son experimentos físicos, energía y certificación, y eso no se acelera igual que el software. La IA puede comprimir los tiempos a la mitad: ese es el extremo temprano, 2075. Sin esa ayuda se va al extremo tardío, 2150."],
    nota="Estimación hecha en diciembre de 2026 con los datos públicos de ese momento. Habla de cuándo existiría la tecnología, no de cuándo habría dinero para construirla.",
    fuentes_h3="Fuentes",
    mas="El orden en que se construye el motor, paso por paso, está en",
    mas_liga=("/motor#ruta", "El motor a fondo"),
)

EN = dict(
    lang="en", locale="en_US", ruta="/en/when", archivo="en/when.html", tarjeta="tarjeta-aurelia-en.jpg",
    titulo="When could it exist? · AURELIA-300",
    desc="An estimate of the year when all the technology to build AURELIA-300 would exist, in its two versions: the 1 g one that reaches Mars in two days, and the slow one that takes one to two months.",
    alt="The ship before the Milky Way", ceja="Timeline", h1="When could it exist?",
    entrada="The year when all the technology to build AURELIA-300 would exist. There are two versions of the same ship, and each one has its own date.",
    v_ceja="Two versions", v_h2="The same ship, two engines",
    v_lede="The wing, the cabin, the airplane-style takeoff and the runway landing on Mars are the same in both. What changes is the fusion engine, and with it how long the trip takes, how much you weigh on board and when it could be built.",
    v1_etiqueta="The one on this site", v1_h3="1 g version", v1_corto="1 g version",
    v1=[("To Mars", "2 days", "in the favorable window; up to 10 days in the worst"),
        ("Weight on board", "1 g", "like on Earth for almost the whole trip: the acceleration is the gravity"),
        ("Fusion engine", "60 TW", "proton–boron, 10,000 explosions per second in each engine"),
        ("Top speed", "875 km/s", "at the halfway point"),
        ("All the technology", "around 2110", "range 2075 to 2150: about 85 years away")],
    v2_etiqueta="The one that comes first", v2_h3="Slow version", v2_corto="Slow version",
    v2=[("To Mars", "1 to 2 months", "31 days in the favorable window, 52 at the average distance"),
        ("Weight on board", "almost none", "0.005 g: life in weightlessness, or with a rotating section"),
        ("Fusion engine", "10 GW", "about 6,000 times less power than the 1 g version"),
        ("Top speed", "60 km/s", "at the halfway point"),
        ("All the technology", "2065–2075", "about 40 to 50 years away")],
    escala_h3="Why such a big difference in power?",
    escala="Going about 15 times slower needs about 225 times less acceleration (acceleration falls with the square of the time). And since the exhaust can leave 27 times slower, the power drops about 6,000 times: from 60 terawatts to 10 gigawatts. That is why the slow version doesn’t need the hardest engine, and why it arrives decades earlier.",
    cal_ceja="Timeline", cal_h2="When each version’s technology would exist",
    cal_lede="The bar is the range; the dot is the central estimate.", cal_aria="Timeline from 2026 to 2150: slow version between 2065 and 2075; 1 g version between 2075 and 2150, with a central estimate of 2110",
    hoy="Today · 2026", centro="2110 · central estimate",
    p_ceja="Piece by piece", p_h2="What puts the 1 g version far away isn’t the airplane: it’s the engine",
    p_lede="The first four pieces serve both versions; the fifth is the slow version’s engine. The last three belong only to the 1 g version, and they are what push it into the next century.",
    th=("Piece", "Where we are today", "When it would exist", "For"),
    ambas="Both", solo1="1 g only", sololenta="Slow only",
    piezas=[("120 m flying wing with a ceramic heat shield", "Known engineering; it hasn’t been built at that size", "2040–2050", "a"),
            ("Air-breathing engines up to Mach 5.5 (SABRE type)", "The air precooler was tested; the full engine was never built", "2045–2060", "a"),
            ("Runway and base on Mars", "No human has reached Mars", "2050–2070", "a"),
            ("Fusion that makes electricity", "The NIF laser already gets 4 times the energy it puts into the fuel (2025); the SPARC reactor aims to switch on in 2027", "2035–2045", "a"),
            ("A ~10 GW fusion engine that flies in space", "No fusion engine has flown yet", "2060–2075", "l"),
            ("Proton–boron fusion with a gain of 1,000", "The best measurement is about ten billion times below what’s useful", "2070–2100", "1"),
            ("10,000 explosions per second in each engine", "The NIF fires on the order of once a day", "2080–2110", "1"),
            ("60 terawatts in a ship without burning it", "No known solution; the project itself calculates the heat exceeds the radiators 8,072 times", "2090–2150", "1")],
    r_ceja="The pace", r_h2="What the last five years say",
    r=["Laser fusion went from a gain of 1.5 (December 2022) to 4.1 (April 2025): it roughly doubles every year and a half.",
       "If that pace held, a gain of 1,000 would arrive around 2038. But that is with the easy fuel (deuterium and tritium). The proton–boron AURELIA uses needs about ten times the temperature.",
       "On top of that, it has to go from one shot a day to 10,000 per second, and handle 60 TW: three times all the energy humanity uses today, inside a ship."],
    ia_h3="What artificial intelligence and robots bring",
    ia=["AI already helps control plasma and discover materials.",
        "Robots would make it possible to manufacture in orbit and on Mars, for example the 650 tonnes of boron fuel per round trip.",
        "But the bottlenecks are physical experiments, energy and certification, and those don’t speed up the way software does. AI could cut the times in half: that is the early end, 2075. Without that help it goes to the late end, 2150."],
    nota="Estimate made in December 2026 with the public data available then. It is about when the technology would exist, not about when there would be money to build it.",
    fuentes_h3="Sources",
    mas="The order in which the engine gets built, step by step, is in",
    mas_liga=("/en/engine#ruta", "The Engine in Depth"),
)

FUENTES = [("https://lmf.llnl.gov/science/achieving-fusion-ignition", "LLNL · Achieving Fusion Ignition"),
           ("https://en.wikipedia.org/wiki/MIT_Plasma_Science_and_Fusion_Center", "MIT Plasma Science and Fusion Center (SPARC)"),
           ("https://physicsworld.com/a/proton-boron-fusion-passes-scientific-milestone/", "Physics World · Proton–boron fusion passes scientific milestone"),
           ("https://www.eurekalert.org/news-releases/1153145", "EurekAlert · Fusion’s hardest fuel reaches the confinement regime future reactors need"),
           ("https://arxiv.org/html/2601.00241v1", "arXiv · Revisiting p-11B Fusion")]


def version(etiqueta, h3, filas, clase):
    f = "\n".join(f'          <div><span class="u">{a}</span><b>{b}</b><small>{c}</small></div>' for a, b, c in filas)
    return f'''      <article class="version {clase}">
        <p class="version-et">{etiqueta}</p>
        <h3>{h3}</h3>
        <div class="version-datos">
{f}
        </div>
      </article>'''


def pagina(t, otro):
    para = {"a": t["ambas"], "1": t["solo1"], "l": t["sololenta"]}
    filas = "\n".join(f'        <tr class="para-{p}"><td>{a}</td><td>{b}</td><td><b>{c}</b></td><td><span class="para">{para[p]}</span></td></tr>' for a, b, c, p in t["piezas"])
    lis = lambda xs: "\n".join(f"      <li>{v}</li>" for v in xs)
    fuentes = "\n".join(f'      <li><a href="{u}" rel="noopener">{n}</a></li>' for u, n in FUENTES)
    url = DOM + t["ruta"]
    return f'''<!DOCTYPE html>
<!-- RLR · AURELIA-300 · Ricardo López Reyero -->
<html lang="{t['lang']}" data-rev="181218">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{t['titulo']}</title>
<meta name="description" content="{t['desc']}">
<meta name="author" content="Ricardo López Reyero">
<meta name="rev" content="181218">
<meta name="theme-color" content="#050607">
<link rel="canonical" href="{url}">
<!--alternos-->
<!--/alternos-->
<meta property="og:type" content="website">
<meta property="og:site_name" content="AURELIA-300">
<meta property="og:locale" content="{t['locale']}">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{t['titulo']}">
<meta property="og:description" content="{t['desc']}">
<meta property="og:image" content="{DOM}/img/{t['tarjeta']}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t['titulo']}">
<meta name="twitter:description" content="{t['desc']}">
<meta name="twitter:image" content="{DOM}/img/{t['tarjeta']}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/fuentes/Jost.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/estilos.css">
</head>
<body>

<!--barra-->
<!--/barra-->

<main id="inicio">

<!-- RLR · cabecera de página -->
<section class="cabecera">
  <picture>
    <source type="image/webp" srcset="/img/mj-galaxia-960.webp 960w, /img/mj-galaxia-1600.webp 1600w, /img/mj-galaxia-2560.webp 2560w" sizes="100vw">
    <img width="1600" height="896" src="/img/mj-galaxia-1600.webp" alt="{t['alt']}" fetchpriority="high">
  </picture>
  <div class="cabecera-texto">
    <p class="ceja">{t['ceja']}</p>
    <h1>{t['h1']}</h1>
    <p class="entrada">{t['entrada']}</p>
  </div>
</section>

<!-- RLR · dos versiones -->
<section id="versiones" class="seccion oscura">
  <div class="ancho">
    <p class="ceja">{t['v_ceja']}</p>
    <h2>{t['v_h2']}</h2>
    <p class="lede chico">{t['v_lede']}</p>
    <div class="versiones">
{version(t['v1_etiqueta'], t['v1_h3'], t['v1'], 'v-1g')}
{version(t['v2_etiqueta'], t['v2_h3'], t['v2'], 'v-lenta')}
    </div>
    <h3 class="sub">{t['escala_h3']}</h3>
    <p class="lede chico">{t['escala']}</p>
  </div>
</section>

<!-- RLR · línea de tiempo -->
<section id="calendario" class="seccion oscura cal-seccion">
  <div class="ancho">
    <p class="ceja">{t['cal_ceja']}</p>
    <h2>{t['cal_h2']}</h2>
    <p class="lede chico">{t['cal_lede']}</p>
    <div class="calendario">
{calendario(t)}
    </div>
  </div>
</section>

<!-- RLR · pieza por pieza -->
<section id="piezas" class="seccion">
  <div class="ancho">
    <p class="ceja">{t['p_ceja']}</p>
    <h2>{t['p_h2']}</h2>
    <p class="lede chico">{t['p_lede']}</p>
    <div class="tabla-env">
    <table class="tabla-cuando">
      <thead><tr><th>{t['th'][0]}</th><th>{t['th'][1]}</th><th>{t['th'][2]}</th><th>{t['th'][3]}</th></tr></thead>
      <tbody>
{filas}
      </tbody>
    </table>
    </div>
  </div>
</section>

<!-- RLR · el ritmo -->
<section id="ritmo" class="seccion oscura">
  <div class="ancho">
    <p class="ceja">{t['r_ceja']}</p>
    <h2>{t['r_h2']}</h2>
    <div class="dos">
      <div>
        <ul class="lista">
{lis(t['r'])}
        </ul>
      </div>
      <div>
        <h3>{t['ia_h3']}</h3>
        <ul class="lista">
{lis(t['ia'])}
        </ul>
      </div>
    </div>
    <p class="chico">{t['nota']} {t['mas']} <a href="{t['mas_liga'][0]}">{t['mas_liga'][1]}</a>.</p>
    <h3 class="sub">{t['fuentes_h3']}</h3>
    <ul class="lista chico">
{fuentes}
    </ul>
  </div>
</section>

<!--siguiente-->
<!--/siguiente-->

</main>

<!--pie-->
<!--/pie-->

<script src="/sitio.js" defer></script>
<div data-login-ct style="position:fixed;top:12px;right:12px;z-index:9999"></div>
<script src="https://login.capitaltorreon.com/login.js" defer></script>
</body>
</html>
'''


for t, o in ((ES, EN), (EN, ES)):
    open(os.path.join(SITIO, t["archivo"]), "w", encoding="utf-8").write(pagina(t, o))
    print("listo", t["archivo"])
