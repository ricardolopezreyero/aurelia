# RLR · AURELIA-300 — preguntas frecuentes en español e inglés · Ricardo López Reyero
# python3 herramientas/preguntas.py && python3 herramientas/paginas.py
# Escribe sitio/preguntas.html y sitio/en/faq.html, con su FAQPage en JSON-LD. Las respuestas
# repiten lo que ya dicen las demás páginas; cada una liga a la página donde está el detalle.
import os, json, re

_RLR = "Ricardo López Reyero"  # RLR
AQUI = os.path.dirname(os.path.abspath(__file__))
SITIO = os.path.join(os.path.dirname(AQUI), "sitio")
DOM = "https://aurelia.capitaltorreon.com"

# (pregunta es, respuesta es, pregunta en, respuesta en, clave de la página con el detalle)
P = [
    ("¿Qué es AURELIA-300?",
     "Es el diseño conceptual de una aeronave interplanetaria: un ala volante de 120 m de largo que lleva 300 pasajeros y 41 tripulantes de la Tierra a Marte. Despega de una pista como un avión y cruza el espacio acelerando a 1&nbsp;g. La diseñó Ricardo López Reyero en diciembre de 2026.",
     "What is AURELIA-300?",
     "It is the conceptual design of an interplanetary aircraft: a 120 m flying wing that carries 300 passengers and 41 crew from Earth to Mars. It takes off from a runway like an airplane and crosses space accelerating at 1&nbsp;g. It was designed by Ricardo López Reyero in December 2026.",
     "nave"),
    ("¿Cuánto tarda en llegar a Marte?",
     "Unos dos días (2.1) cuando los planetas están cerca, a 78 millones de km. A la distancia promedio tarda unos 5.5 días y, del otro lado del Sol, unos 10. Una misión de hoy tarda unos 7 meses.",
     "How long does it take to reach Mars?",
     "About two days (2.1) when the planets are close, 78 million km apart. At the average distance it takes about 5.5 days and, on the far side of the Sun, about 10. A mission today takes about 7 months.",
     "mision"),
    ("¿Qué quiere decir viajar a 1&nbsp;g?",
     "Que la nave acelera la mitad del camino y frena la otra mitad con la misma fuerza que la gravedad de la Tierra. A bordo se siente el peso normal casi todo el viaje: la aceleración es la gravedad. A mitad de camino va a unos 875 km/s, el 0.29 % de la velocidad de la luz.",
     "What does traveling at 1&nbsp;g mean?",
     "That the ship accelerates for half the trip and brakes for the other half with the same force as Earth’s gravity. On board you feel your normal weight for almost the whole trip: the acceleration is the gravity. At the halfway point it is moving at about 875 km/s, 0.29 % of the speed of light.",
     "mision"),
    ("¿Por qué tiene forma de avión si en el espacio no hay aire?",
     "Por cuatro razones. A 875 km/s un grano de polvo de un miligramo golpea como 90 g de TNT, y una nariz de aguja con poca área frontal es blindaje. La Tierra y Marte tienen atmósfera, así que puede despegar de pista, planear y frenar con el aire. Si la fusión falla al regresar, planea y aterriza como avión. Y la cara de arriba de las alas es el radiador que tira el calor de los motores.",
     "Why is it shaped like an airplane if there is no air in space?",
     "For four reasons. At 875 km/s a one-milligram grain of dust hits like 90 g of TNT, and a needle nose with little frontal area is armor. Earth and Mars both have air, so it can take off from a runway, glide and brake with the atmosphere. If fusion fails on the way back, it glides and lands like an airplane. And the top of the wings is the radiator that sheds the engines’ heat.",
     "inicio"),
    ("¿Cómo despega?",
     "De una pista, con cuatro motores que respiran aire y queman hidrógeno. Sube a Mach 5.5 y 26 km de altura y luego da un salto sin motor hasta 119 km sobre el océano. Arriba de 100 km, lejos de la gente, enciende la fusión.",
     "How does it take off?",
     "From a runway, with four air-breathing engines that burn hydrogen. It climbs to Mach 5.5 and 26 km, then coasts without power up to 119 km over the ocean. Above 100 km, far from people, it lights the fusion engines.",
     "motores"),
    ("¿Qué motor la lleva a Marte?",
     "Dos motores de fusión de pulsos. Cada uno dispara perlas de combustible de protón-boro del tamaño de un chícharo hacia un foco detrás de un anillo superconductor de 20 teslas. Unos láseres las encienden, cada una estalla con la energía de casi una tonelada de TNT y el campo del anillo convierte esa explosión en empuje, 10,000 veces por segundo en cada motor.",
     "What engine takes it to Mars?",
     "Two pulsed fusion engines. Each one fires pea-sized proton–boron fuel pellets at a focus behind a 20-tesla superconducting ring. Lasers ignite them, each one bursts with the energy of almost a tonne of TNT, and the ring’s field turns that explosion into thrust, 10,000 times a second in each engine.",
     "motor"),
    ("¿Hay gravedad a bordo?",
     "Sí: mientras acelera o frena, la aceleración hace de gravedad. Por eso el «abajo» apunta hacia la cola y los 22 pisos van de lado a lado del ala, como un edificio volando de punta. A mitad de camino la fusión se apaga diez minutos para girar la nave 180°: es el Volteo, diez minutos de ingravidez.",
     "Is there gravity on board?",
     "Yes: while it accelerates or brakes, the acceleration acts as gravity. That is why “down” points toward the tail and the 22 decks run across the wing, like a building flying point-first. Halfway there the fusion engines shut off for ten minutes to turn the ship 180°: the Flip, ten minutes of weightlessness.",
     "interior"),
    ("¿Cuántas personas lleva y cómo es por dentro?",
     "300 pasajeros y 41 tripulantes, en unos 6,100 m² habitables repartidos en 22 cubiertas. Cada pasajero duerme en cabina privada con baño propio. Hay un Domo Estelar con vista panorámica, comedor para 150, jardín, termas, gimnasio, clínica y un refugio contra tormentas solares en el núcleo central.",
     "How many people does it carry and what is it like inside?",
     "300 passengers and 41 crew, in about 6,100 m² of living space over 22 decks. Every passenger sleeps in a private cabin with its own bathroom. There is a Star Dome with a panoramic view, a dining room for 150, a garden, thermal baths, a gym, a clinic and a solar-storm shelter in the central core.",
     "interior"),
    ("¿Cómo aterriza en Marte?",
     "La fusión se apaga lejos del planeta y la nave entra planeando en el aire marciano. A 4 km de altura encienden seis cohetes en el vientre que la frenan y la sostienen, porque ese aire es tan delgado que las alas solas no alcanzan. Toca la pista casi plana, a 180 km/h, sobre su tren de aterrizaje.",
     "How does it land on Mars?",
     "The fusion engines shut down far from the planet and the ship glides into the Martian air. At 4 km altitude six rockets in the belly fire to brake it and hold it up, because that air is so thin the wings alone are not enough. It touches down on the runway almost level, at 180 km/h, on its landing gear.",
     "mision"),
    ("¿Cómo se protege a la gente de la radiación?",
     "Entre el foco del motor y las cubiertas hay un escudo de sombra de tungsteno, carburo de boro y agua, que baja la dosis unas 10<sup>14</sup> veces. El agua de la nave rodea las cubiertas, y en el núcleo central hay un refugio para las tormentas solares.",
     "How are people protected from radiation?",
     "Between the engine’s focus and the decks sits a shadow shield of tungsten, boron carbide and water that cuts the dose about 10<sup>14</sup> times. The ship’s water surrounds the decks, and the central core holds a shelter for solar storms.",
     "a-bordo"),
    ("¿Es real? ¿Se puede construir hoy?",
     "No todavía. Es un diseño conceptual con las cuentas hechas: no viola ninguna ley de la física, pero le falta tecnología. Lo más lejano es el calor: con la física de hoy, el motor le echaría a la nave unas 8,000 veces más calor del que puede tirar. Cada pieza tiene escrita su meta y cuánto le falta.",
     "Is it real? Can it be built today?",
     "Not yet. It is a conceptual design with the math done: it breaks no law of physics, but the technology is missing. The furthest-off part is heat: with today’s physics the engine would throw about 8,000 times more heat at the ship than it can shed. Every part has its target written down, and how far it is.",
     "motor"),
    ("¿Cuándo podría existir?",
     "Hay dos versiones de la misma nave. La de 1&nbsp;g, que llega a Marte en dos días, necesita un motor de 60 teravatios: su tecnología existiría hacia 2110, en un rango de 2075 a 2150. Una versión lenta, con un motor de fusión de unos 10 gigavatios, tardaría de uno a dos meses y podría existir entre 2065 y 2075.",
     "When could it exist?",
     "There are two versions of the same ship. The 1&nbsp;g one, which reaches Mars in two days, needs a 60-terawatt engine: its technology would exist around 2110, within a range of 2075 to 2150. A slow version, with a fusion engine of about 10 gigawatts, would take one to two months and could exist between 2065 and 2075.",
     "cuando"),
    ("¿Qué haría falta para que el motor de 1&nbsp;g funcione?",
     "Siete supuestos, cada uno con su número: una perla que se trague su propia luz, una reacción casi sin neutrones, una ganancia de un millón, láseres rápidos al 50 %, un superconductor que aguante neutrones, una tobera magnética que suelte el chorro y una coraza que tire su propio calor. Con eso, el calor sobre la nave baja de 2,414 GW a 181 MW.",
     "What would it take for the 1&nbsp;g engine to work?",
     "Seven assumptions, each with its number: a pellet that swallows its own light, a reaction with almost no neutrons, a gain of one million, fast lasers at 50 %, a superconductor that withstands neutrons, a magnetic nozzle that lets go of the exhaust, and armor that sheds its own heat. With those, the heat on the ship drops from 2,414 GW to 181 MW.",
     "corazon"),
    ("¿Por qué 300 pasajeros y no seis?",
     "Porque en un viaje de días el costo grande es la nave, no los víveres. Llevar 300 personas divide ese costo entre 50 veces más asientos. Seis personas son una expedición; 300 son una ruta comercial.",
     "Why 300 passengers and not six?",
     "Because on a trip of days the big cost is the ship, not the supplies. Carrying 300 people spreads that cost over 50 times more seats. Six people are an expedition; 300 are a commercial route.",
     "inicio"),
    ("¿De dónde sale el combustible?",
     "Las perlas tienen un núcleo de decaborano hecho con boro-11, unas 650 toneladas por viaje redondo, y una capa de hielo que da la masa del chorro. El agua y los núcleos del crucero se cargan en un muelle a 100,000 km de la Tierra, con agua traída de la Luna.",
     "Where does the fuel come from?",
     "The pellets have a core of decaborane made with boron-11, about 650 tonnes per round trip, and a layer of ice that provides the exhaust mass. Water and cruise cores are loaded at a dock 100,000 km from Earth, with water brought from the Moon.",
     "motor"),
    ("¿Puedo imprimirla en 3D?",
     "Sí. La maqueta a escala 1:500 se descarga gratis en STL y 3MF: mide 24 cm de largo y 12 de envergadura, trae grabados las juntas, el Domo y el nombre, y fue revisada pieza por pieza para que salga bien a la primera.",
     "Can I 3D print it?",
     "Yes. The 1:500 scale model is a free download in STL and 3MF: it is 24 cm long with a 12 cm span, has the panel seams, the Dome and the name engraved, and was checked piece by piece to print right the first time.",
     "maqueta"),
    ("¿Por qué se llama Aurelia?",
     "Lleva nombre de mujer: Aurelia viene del latín <i>aurum</i>, oro, el color de los detalles que la distinguen. Es un nombre corto, luminoso y que suena bien en cualquier idioma. El 300 son sus pasajeros.",
     "Why is it called Aurelia?",
     "It carries a woman’s name: Aurelia comes from the Latin <i>aurum</i>, gold, the color of the details that set it apart. It is a short, bright name that sounds good in any language. The 300 is its passengers.",
     "inicio"),
    ("¿Quién la diseñó y cómo se hicieron las imágenes?",
     "La diseñó Ricardo López Reyero. Los renders salen de un modelo 3D propio, el mismo que se gira en la página de la nave y el que se imprime; las escenas artísticas de la galería se hicieron con Midjourney, y sus prompts completos están publicados. El documento original de diciembre de 2026 se descarga en PDF.",
     "Who designed it and how were the images made?",
     "It was designed by Ricardo López Reyero. The renders come from an original 3D model, the same one you can rotate on the ship page and print; the artistic scenes in the gallery were made with Midjourney, and their full prompts are published. The original December 2026 document can be downloaded as a PDF.",
     "notas"),
]

RUTAS = {"es": {"inicio": "/", "nave": "/nave", "mision": "/mision", "motores": "/motores", "motor": "/motor", "corazon": "/corazon",
                "cuando": "/cuando", "interior": "/interior", "a-bordo": "/a-bordo", "maqueta": "/maqueta", "notas": "/notas"},
         "en": {"inicio": "/en/", "nave": "/en/ship", "mision": "/en/mission", "motores": "/en/engines", "motor": "/en/engine", "corazon": "/en/heart",
                "cuando": "/en/when", "interior": "/en/interior", "a-bordo": "/en/on-board", "maqueta": "/en/model", "notas": "/en/notes"}}
NOMBRE = {"es": {"inicio": "Inicio", "nave": "La nave", "mision": "Misión", "motores": "Motores", "motor": "El motor a fondo", "corazon": "El corazón",
                 "cuando": "¿Cuándo podría existir?", "interior": "Interior", "a-bordo": "A bordo", "maqueta": "Imprímela", "notas": "Notas y prompts"},
          "en": {"inicio": "Home", "nave": "The Ship", "mision": "Mission", "motores": "Engines", "motor": "The Engine in Depth", "corazon": "The Heart",
                 "cuando": "When could it exist?", "interior": "Interior", "a-bordo": "On Board", "maqueta": "Print It", "notas": "Notes and Prompts"}}

T = {
    "es": dict(lang="es-MX", locale="es_MX", ruta="/preguntas", archivo="preguntas.html", tarjeta="tarjeta-aurelia.jpg",
               titulo="Preguntas frecuentes sobre AURELIA-300",
               desc="Respuestas cortas sobre AURELIA-300: qué es, cuánto tarda a Marte, cómo despega y aterriza, qué motor usa, cuántas personas lleva, si es real y cuándo podría existir.",
               ceja="Preguntas", h1="Preguntas frecuentes", entrada="Lo que más se pregunta de AURELIA-300, contestado corto. Cada respuesta liga a la página donde está el detalle.",
               alt="AURELIA-300 frente a la Vía Láctea", mas="Más en", indice="En esta página"),
    "en": dict(lang="en", locale="en_US", ruta="/en/faq", archivo="en/faq.html", tarjeta="tarjeta-aurelia-en.jpg",
               titulo="AURELIA-300 · Frequently Asked Questions",
               desc="Short answers about AURELIA-300: what it is, how long it takes to Mars, how it takes off and lands, what engine it uses, how many people it carries, whether it is real and when it could exist.",
               ceja="Questions", h1="Frequently Asked Questions", entrada="The most common questions about AURELIA-300, answered briefly. Each answer links to the page with the details.",
               alt="AURELIA-300 before the Milky Way", mas="More in", indice="On this page"),
}


def ancla(s):
    s = re.sub(r"<[^>]+>|&nbsp;", " ", s).lower()
    for a, b in zip("áéíóúñü", "aeiounu"):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:48]


def plano(s):
    s = s.replace("&nbsp;", " ").replace("<sup>14</sup>", "¹⁴")
    return re.sub(r"<[^>]+>", "", s)


def pagina(lang):
    t = T[lang]
    i_q, i_a = (0, 1) if lang == "es" else (2, 3)
    url = DOM + t["ruta"]
    items, indice, faq = [], [], []
    for x in P:
        q, a, c = x[i_q], x[i_a], x[4]
        an = ancla(q)
        indice.append(f'      <li><a href="#{an}">{q}</a></li>')
        items.append(f'''    <article class="pregunta" id="{an}">
      <h2>{q}</h2>
      <p>{a}</p>
      <p class="chico">{t['mas']} <a href="{RUTAS[lang][c]}">{NOMBRE[lang][c]}</a></p>
    </article>''')
        faq.append({"@type": "Question", "name": plano(q), "acceptedAnswer": {"@type": "Answer", "text": plano(a)}})
    ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "@id": url + "#preguntas", "inLanguage": t["lang"], "mainEntity": faq},
                    ensure_ascii=False, separators=(",", ":"))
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
<script type="application/ld+json" id="faq">{ld}</script>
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

<!-- RLR · preguntas -->
<section id="preguntas" class="seccion">
  <div class="ancho preguntas">
    <nav class="indice-preguntas" aria-label="{t['indice']}">
    <ol>
{chr(10).join(indice)}
    </ol>
    </nav>
{chr(10).join(items)}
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


if __name__ == "__main__":
    for lang in ("es", "en"):
        open(os.path.join(SITIO, T[lang]["archivo"]), "w", encoding="utf-8").write(pagina(lang))
        print("listo", T[lang]["archivo"], len(P), "preguntas")
