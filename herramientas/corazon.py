# RLR · AURELIA-300 — «El corazón»: el motor de fusión de 1 g, con sus supuestos · Ricardo López Reyero
# python3 herramientas/corazon.py && python3 herramientas/paginas.py
# Escribe sitio/corazon.html, sitio/en/heart.html y docs/corazon-motor-1g.md desde una sola fuente.
# Si ya existen las imágenes sitio/img/mj-corazon-*-960.webp, la página las muestra con el visor.
import os, json

_RLR = "Ricardo López Reyero"  # RLR
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SITIO = os.path.join(RAIZ, "sitio")
DOM = "https://aurelia.capitaltorreon.com"

# ── La cuenta (dos motores, crucero a 1 g con 2,250 t) ─────────────────────────────────────────────
# empuje 2,250 t × 9.81 = 22.1 MN · chorro a 5,400 km/s → 59.6 TW · la copa manda 91 % al chorro → 65.5 TW de fusión
# 20,000 pulsos/s → 3.27 GJ por pulso · luz que escapa 5 ppm = 327 MW · neutrones 5 ppm = 327 MW
# la nave ve 15 % de eso: 98 MW · cada anillo ve 7.9 % de su motor: 26 MW, 2.2 MW/m² en la cara, 1,660 K en 60 m² de aletas
# ganancia 1,000,000 → 3.3 kJ de luz por pulso, 65 MW de luz, 131 MW de red, 65 MW de calor · bobina 168 MW, pierde 17 MW
# total a los radiadores 181 MW de 299 MW · neutrones en el anillo 4×10¹⁹/cm² por viaje, 4×10¹⁸ tras la coraza
SEIS = ["crucero", "eje", "hangar", "detalle", "pareja", "salida"]

ES = dict(
    lang="es-MX", locale="es_MX", ruta="/corazon", archivo="corazon.html", tarjeta="tarjeta-aurelia.jpg",
    titulo="El corazón · el motor de 1 g · AURELIA-300",
    desc="Cómo tendría que ser el motor de fusión de AURELIA-300 para acelerar a 1 g dos días seguidos sin quemar la nave: siete supuestos, la cuenta de calor que sí cierra y el motor descrito pieza por pieza.",
    alt="Los anillos de fusión encendidos sobre la Tierra de noche", ceja="El motor de 1 g", h1="El corazón",
    entrada="Cómo tendría que ser el motor de fusión para que AURELIA-300 acelere a 1&nbsp;g dos días seguidos sin quemarse. Aquí no importa si hoy se puede: suponemos lo que haga falta, lo decimos con número y describimos el motor que resulta.",
    pide_ceja="Lo que se le pide", pide_h2="Empujar 2,250 toneladas a 1&nbsp;g, dos días, sin calentar la nave",
    pide_lede="El motor de <a href=\"/motor\">El motor a fondo</a> cumple con el empuje y con la electricidad, pero le echa a la nave 8,072 veces más calor del que puede tirar. El corazón es el mismo motor, con siete supuestos que cierran esa cuenta.",
    pide=[("22 MN", "de empuje entre los dos", "11 MN cada motor: 2,250 t a 1 g"),
          ("60 TW", "de chorro", "a 5,400 km/s, 4.1 kg de perlas por segundo"),
          ("≤ 299 MW", "de calor sobre la nave", "lo que tiran los radiadores del lomo"),
          ("~1,500 millones", "de pulsos por motor", "hasta 10,000 por segundo, durante 2.1 días")],
    sup_ceja="Los siete supuestos", sup_h2="Lo que damos por hecho para que funcione",
    sup_lede="Cada supuesto tiene un número. La columna de la derecha dice qué tan lejos está de lo que existe hoy.",
    sup_th=("Supuesto", "Qué suponemos", "Hoy", "Salto"),
    sup=[("La perla que se traga su luz", "Sólo 5 por millón de la energía sale como luz y rayos X. El resto lo absorbe un manto de la propia perla y se vuelve chorro.", "~19 %", "~38,000×"),
         ("Reacción limpia", "Sólo 5 por millón de la energía en neutrones: boro-11 ultrapuro y una quema tan rápida que los núcleos de helio no alcanzan a chocar con el boro.", "~0.1 %", "~200×"),
         ("Encendido en cascada", "Ganancia de un millón: una chispa diminuta en el centro de la perla enciende el resto como una ola.", "Récord ~4, con deuterio-tritio (2025)", "~250,000×"),
         ("Láseres chicos y rápidos", "3.3 kJ por disparo, 10,000 por segundo, y la mitad de la electricidad convertida en luz.", "~100 J a 10 por segundo; 10–20 %", "33× energía, 1,000× ritmo, 3× eficiencia"),
         ("Superconductor que aguanta neutrones", "La cinta del anillo soporta 4 × 10²⁰ neutrones por cm².", "~3 × 10¹⁸", "~130×"),
         ("La copa suelta el chorro", "91 % de la energía sale hacia atrás, en línea. El 9 % restante sale en un cono más abierto, lejos de la nave.", "Toberas magnéticas pequeñas", "Escala"),
         ("Coraza caliente con aletas", "La cara del anillo trabaja a 1,660 K y tira su propio calor al espacio por 60 m² de aletas.", "Tungsteno y carbono-carbono ya aguantan esas temperaturas", "Ingeniería")],
    cuenta_ceja="La cuenta", cuenta_h2="El calor, ahora sí, cabe",
    cuenta_lede="Con los dos motores en crucero. La misma cuenta de <a href=\"/motor#cuenta\">El motor a fondo</a>, con los supuestos puestos.",
    cuenta_th=("De dónde viene el calor", "El motor a fondo", "El corazón"),
    cuenta=[("Luz y rayos X sobre la nave", "2,115 GW", "49 MW"),
            ("Neutrones sobre la nave", "~11 GW (no estaba en la suma)", "49 MW"),
            ("Lo que pierden los láseres", "224 GW", "65 MW"),
            ("Lo que pierde la bobina", "75 GW", "17 MW")],
    cuenta_total=("Total a los radiadores", "2,414 GW", "181 MW"),
    cuenta_res=("Los radiadores tiran 299 MW", "Sobra 8,072 veces", "Usa el 60 %"),
    cifras=[("65 TW", "de fusión entre los dos", "3.27 GJ por pulso: 780 kg de TNT"),
            ("26 MW", "sobre cada anillo", "2.2 MW/m² en su cara; el límite es 10"),
            ("100 viajes", "dura la cinta del anillo", "4 × 10¹⁸ neutrones por cm² en cada viaje, tras la coraza")],
    pz_ceja="Cómo es", pz_h2="El motor, pieza por pieza",
    pz_lede="Lo que se vería si estuvieras flotando junto a él. Cada motor mide unos 9 m desde la raíz de los pilones hasta el foco y 7 m de ancho con las aletas. Pesa unas 170 toneladas (estimado).",
    piezas=[("El anillo", "4.6 m de diámetro, tubo de 0.84 m, 20 teslas. Por fuera, oro pulido como espejo: no es adorno, refleja el calor. Por dentro, la cara que ve al foco es un mosaico hexagonal de tejas de tungsteno gris grafito, con carburo de boro debajo: 25 cm de coraza. Unas 63 t."),
            ("La corona de aletas", "48 aletas radiales en la mitad de atrás del anillo, de 1.2 m, de carbono-carbono con tubos de metal líquido. Apagadas son grafito mate; encendidas brillan rojo cereza, casi naranja, como un girasol de brasas alrededor del oro."),
            ("La bobina de recuperación", "Un anillo de cobre pulido, más delgado (25 cm), concéntrico por fuera del anillo y separado un palmo. Toma 84 MW de cada motor para los láseres y la nave."),
            ("Las ocho ópticas", "Ocho tubos plateados y cónicos de 3 m, montados alrededor del anillo cada 45° e inclinados hacia adentro: convergen en el foco como las varillas de un paraguas al revés. En la punta, un espejo de metal detrás de una persiana negra que se abre un instante en cada pulso."),
            ("La aguja", "El cañón de perlas: un tubo de 12 cm que corre por el eje y atraviesa el centro del anillo. La perla, de 7.5 mm, sale a 2 km/s y recorre 2.7 m hasta el foco."),
            ("El escudo de sombra", "Un cono negro facetado de 2 m, en el eje delante del anillo, con la punta hacia el foco: tungsteno, carburo de boro y agua. La cola de la nave vive a su sombra."),
            ("El foco", "Un punto en el eje, 2.7 m detrás del anillo. Encendido es una estrella blanca con un borde violeta: 10,000 destellos por segundo que el ojo ve continuos. De ella sale el chorro, un hilo violeta perfectamente recto."),
            ("Pilones y cerebro", "Tres pilones de titanio en Y, con amortiguadores cilíndricos sintonizados, llevan el empuje a la cola. En su raíz, una bóveda blindada con la electrónica que decide cada pulso.")],
    veo_ceja="Cómo lo veo", veo_h2="Tres momentos del mismo motor",
    veo=[("Apagado, en el muelle", "Es una joya grande. El oro del anillo refleja la Tierra; las aletas son una corona oscura y mate; las ocho ópticas brillan plateadas apuntando a un punto vacío detrás. Una persona a su lado le llega a la altura del tubo: el anillo mide dos pisos y medio."),
             ("Al encender", "Primero el destello de los láseres, invisible. Luego una estrella aparece en el foco y no se apaga. Las aletas pasan de negro a rojo oscuro en unos minutos y se quedan ahí, en cereza. No hay humo ni llamas: sólo una luz blanca fija y un hilo violeta que se pierde atrás."),
             ("En crucero, desde lejos", "Dos estrellas gemelas en la cola de un ala blanca, cada una dentro de un aro de oro con su halo naranja. El chorro casi no se ve; lo que se ve es la nave iluminada por detrás, como si llevara el Sol enganchado.")],
    seis_ceja="Seis vistas", seis_h2="El mismo motor, desde seis ángulos",
    seis_lede="Imágenes hechas con Midjourney v9 a partir de esta descripción. Son interpretaciones artísticas: el motor de cada imagen sigue la misma receta, pero los detalles pueden variar.",
    seis_plan="Las seis vistas que se van a generar con Midjourney a partir de esta descripción:",
    seis=[("Tres cuartos trasero, en crucero", "Encendido, con la Vía Láctea detrás."),
          ("Por el eje", "Apagado: el aro perfecto, las ocho ópticas convergiendo y la aguja al centro."),
          ("De perfil, en el hangar orbital", "Apagado, con dos personas de espaldas para dar la escala."),
          ("De cerca", "Las tejas de la coraza y una óptica con la persiana abierta."),
          ("Desde arriba, la pareja", "Los dos motores en la cola, encendidos, rumbo a Marte."),
          ("Desde abajo, en la salida", "Perlas con hielo: plasma rosa sobre la Tierra de noche.")],
    ver_todo="▶ Ver en pantalla completa", prompts="Ver los prompts", prompts_url="/notas#prompts-corazon",
    nota="Es un diseño supuesto: los siete supuestos están lejos de lo que existe hoy, y por eso esta versión es la de 2110 en <a href=\"/cuando\">¿Cuándo podría existir?</a>. Las demás cifras salen de las de <a href=\"/motor\">El motor a fondo</a>.",
)

EN = dict(
    lang="en", locale="en_US", ruta="/en/heart", archivo="en/heart.html", tarjeta="tarjeta-aurelia-en.jpg",
    titulo="The Heart · the 1 g engine · AURELIA-300",
    desc="What AURELIA-300's fusion engine would have to be like to accelerate at 1 g for two straight days without burning the ship: seven assumptions, a heat budget that closes, and the engine described piece by piece.",
    alt="The fusion rings firing over the night side of Earth", ceja="The 1 g engine", h1="The Heart",
    entrada="What the fusion engine would have to be like for AURELIA-300 to accelerate at 1&nbsp;g for two straight days without burning up. Whether it can be done today doesn’t matter here: we assume what it takes, say it with a number, and describe the engine that results.",
    pide_ceja="What it has to do", pide_h2="Push 2,250 tonnes at 1&nbsp;g for two days without heating the ship",
    pide_lede="The engine in <a href=\"/en/engine\">The Engine in Depth</a> delivers the thrust and the electricity, but it throws 8,072 times more heat at the ship than the ship can shed. The Heart is the same engine, with seven assumptions that close that budget.",
    pide=[("22 MN", "of thrust from the pair", "11 MN per engine: 2,250 t at 1 g"),
          ("60 TW", "of exhaust", "at 5,400 km/s, 4.1 kg of pellets per second"),
          ("≤ 299 MW", "of heat on the ship", "what the radiators on the back can shed"),
          ("~1.5 billion", "pulses per engine", "up to 10,000 per second, for 2.1 days")],
    sup_ceja="The seven assumptions", sup_h2="What we take as given for it to work",
    sup_lede="Every assumption has a number. The right-hand column says how far it is from what exists today.",
    sup_th=("Assumption", "What we assume", "Today", "Leap"),
    sup=[("The pellet that swallows its light", "Only 5 parts per million of the energy leave as light and X-rays. The rest is absorbed by a mantle on the pellet itself and becomes exhaust.", "~19 %", "~38,000×"),
         ("A clean reaction", "Only 5 parts per million of the energy in neutrons: ultra-pure boron-11 and a burn so fast the helium nuclei don’t have time to hit boron.", "~0.1 %", "~200×"),
         ("Cascade ignition", "A gain of one million: a tiny spark at the center of the pellet lights the rest like a wave.", "Record ~4, with deuterium–tritium (2025)", "~250,000×"),
         ("Small, fast lasers", "3.3 kJ per shot, 10,000 per second, and half of the electricity turned into light.", "~100 J at 10 per second; 10–20 %", "33× energy, 1,000× rate, 3× efficiency"),
         ("A superconductor that withstands neutrons", "The ring’s tape tolerates 4 × 10²⁰ neutrons per cm².", "~3 × 10¹⁸", "~130×"),
         ("The cup lets go of the exhaust", "91 % of the energy leaves backward, in a line. The other 9 % leaves in a wider cone, away from the ship.", "Small magnetic nozzles", "Scale"),
         ("Hot armor with fins", "The ring’s face runs at 1,660 K and sheds its own heat to space through 60 m² of fins.", "Tungsten and carbon–carbon already handle those temperatures", "Engineering")],
    cuenta_ceja="The budget", cuenta_h2="The heat, now, fits",
    cuenta_lede="With both engines in cruise. The same budget as in <a href=\"/en/engine#cuenta\">The Engine in Depth</a>, with the assumptions applied.",
    cuenta_th=("Where the heat comes from", "The Engine in Depth", "The Heart"),
    cuenta=[("Light and X-rays on the ship", "2,115 GW", "49 MW"),
            ("Neutrons on the ship", "~11 GW (wasn’t in the sum)", "49 MW"),
            ("Lost by the lasers", "224 GW", "65 MW"),
            ("Lost by the coil", "75 GW", "17 MW")],
    cuenta_total=("Total to the radiators", "2,414 GW", "181 MW"),
    cuenta_res=("The radiators shed 299 MW", "8,072 times too much", "Uses 60 %"),
    cifras=[("65 TW", "of fusion from the pair", "3.27 GJ per pulse: 780 kg of TNT"),
            ("26 MW", "on each ring", "2.2 MW/m² on its face; the limit is 10"),
            ("100 trips", "is the life of the ring’s tape", "4 × 10¹⁸ neutrons per cm² each trip, behind the armor")],
    pz_ceja="What it looks like", pz_h2="The engine, piece by piece",
    pz_lede="What you would see floating next to it. Each engine is about 9 m from the root of the pylons to the focus and 7 m across with the fins. It weighs about 170 tonnes (estimate).",
    piezas=[("The ring", "4.6 m across, a 0.84 m tube, 20 tesla. Outside, mirror-polished gold: not decoration, it reflects heat. Inside, the face that looks at the focus is a hexagonal mosaic of graphite-grey tungsten tiles with boron carbide beneath: 25 cm of armor. About 63 t."),
            ("The crown of fins", "48 radial fins on the back half of the ring, 1.2 m long, carbon–carbon with liquid-metal tubes. Off, they are matte graphite; on, they glow cherry red, almost orange, like a sunflower of embers around the gold."),
            ("The recovery coil", "A thinner polished copper ring (25 cm), concentric outside the main ring, a hand’s width away. It takes 84 MW from each engine for the lasers and the ship."),
            ("The eight optics", "Eight conical silver tubes, 3 m long, mounted around the ring every 45° and tilted inward: they converge on the focus like the ribs of an inside-out umbrella. At each tip, a metal mirror behind a black shutter that opens for an instant every pulse."),
            ("The needle", "The pellet gun: a 12 cm tube that runs along the axis and through the center of the ring. The 7.5 mm pellet leaves at 2 km/s and travels 2.7 m to the focus."),
            ("The shadow shield", "A faceted black cone 2 m long, on the axis in front of the ring, its tip toward the focus: tungsten, boron carbide and water. The ship’s tail lives in its shadow."),
            ("The focus", "A point on the axis, 2.7 m behind the ring. Running, it is a white star with a violet edge: 10,000 flashes a second that the eye sees as steady. Out of it comes the exhaust, a perfectly straight violet thread."),
            ("Pylons and brain", "Three Y-shaped titanium pylons with tuned cylindrical dampers carry the thrust to the tail. At their root, an armored vault with the electronics that decide every pulse.")],
    veo_ceja="How I see it", veo_h2="Three moments of the same engine",
    veo=[("Off, at the dock", "It is a big jewel. The ring’s gold reflects the Earth; the fins are a dark matte crown; the eight optics shine silver, aimed at an empty point behind. A person beside it reaches the height of the tube: the ring is two and a half stories tall."),
         ("At ignition", "First the laser flash, invisible. Then a star appears at the focus and stays. Within minutes the fins go from black to dark red and hold there, cherry. No smoke, no flames: just a steady white light and a violet thread fading behind."),
         ("In cruise, from afar", "Twin stars at the tail of a white wing, each inside a gold hoop with its orange halo. The exhaust is barely visible; what you see is the ship lit from behind, as if it were towing the Sun.")],
    seis_ceja="Six views", seis_h2="The same engine, from six angles",
    seis_lede="Images made with Midjourney v9 from this description. They are artistic interpretations: the engine in each image follows the same recipe, but details may vary.",
    seis_plan="The six views to be generated with Midjourney from this description:",
    seis=[("Rear three-quarter, in cruise", "Firing, with the Milky Way behind."),
          ("Down the axis", "Off: the perfect hoop, the eight optics converging and the needle at the center."),
          ("In profile, in the orbital hangar", "Off, with two people seen from behind for scale."),
          ("Close up", "The armor tiles and one optic with its shutter open."),
          ("From above, the pair", "Both engines at the tail, firing, bound for Mars."),
          ("From below, at departure", "Ice-heavy pellets: pink plasma over the night side of Earth.")],
    ver_todo="▶ View full screen", prompts="See the prompts", prompts_url="/en/notes#prompts-heart",
    nota="This is an assumed design: the seven assumptions are far from what exists today, which is why this version is the 2110 one in <a href=\"/en/when\">When could it exist?</a>. The other figures come from <a href=\"/en/engine\">The Engine in Depth</a>.",
)


def hay_fotos():
    return all(os.path.exists(os.path.join(SITIO, "img", f"mj-corazon-{s}-960.webp")) for s in SEIS)


def seis_html(t, lang):
    if not hay_fotos():
        lis = "\n".join(f"      <li><h3>{i + 1} · {a}</h3><p>{b}</p></li>" for i, (a, b) in enumerate(t["seis"]))
        return f'''    <p class="lede chico">{t['seis_plan']}</p>
    <ol class="tarjetas seis">
{lis}
    </ol>'''
    datos = json.load(open(os.path.join(SITIO, "img", "renders.json" if lang == "es" else "renders-en.json"), encoding="utf-8"))
    tit = {k: v.get("titulo") for k, v in datos.items() if isinstance(v, dict)}
    botones = []
    for i, s in enumerate(SEIS):
        k = f"mj-corazon-{s}"
        nombre = tit.get(k) or t["seis"][i][0]
        ancha = ' class="g-ancha"' if i == 0 else ""
        botones.append(f'      <button type="button" data-foto="{k}"{ancha}><img width="960" height="537" src="/img/{k}-960.webp" alt="{nombre}" loading="lazy"><span>{nombre}</span></button>')
    return f'''    <p class="lede chico">{t['seis_lede']}</p>
    <div class="acciones"><button type="button" class="boton" data-visor-abrir="corazon">{t['ver_todo']}</button><a class="boton sec" href="{t['prompts_url']}">{t['prompts']}</a></div>
    <div class="galeria" data-galeria="corazon">
{chr(10).join(botones)}
    </div>'''


def pagina(t, lang):
    url = DOM + t["ruta"]
    cifra = lambda xs: "\n".join(f'      <div><b>{a}</b><span class="u">{b}</span><small>{c}</small></div>' for a, b, c in xs)
    sup = "\n".join(f"        <tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td><b>{d}</b></td></tr>" for a, b, c, d in t["sup"])
    cta = "\n".join(f"        <tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in t["cuenta"])
    tot, res = t["cuenta_total"], t["cuenta_res"]
    piezas = "\n".join(f"      <div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in t["piezas"])
    veo = "\n".join(f"      <li><h3>{a}</h3><p>{b}</p></li>" for a, b in t["veo"])
    hero = "mj-corazon-crucero" if hay_fotos() else "mj-fusion"
    visor = '\n<script src="/visor.js" defer></script>' if hay_fotos() else ""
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
    <source type="image/webp" srcset="/img/{hero}-960.webp 960w, /img/{hero}-1600.webp 1600w, /img/{hero}-2560.webp 2560w" sizes="100vw">
    <img width="1600" height="896" src="/img/{hero}-1600.webp" alt="{t['alt']}" fetchpriority="high">
  </picture>
  <div class="cabecera-texto">
    <p class="ceja">{t['ceja']}</p>
    <h1>{t['h1']}</h1>
    <p class="entrada">{t['entrada']}</p>
  </div>
</section>

<!-- RLR · lo que se le pide -->
<section id="pide" class="seccion">
  <div class="ancho">
    <p class="ceja">{t['pide_ceja']}</p>
    <h2>{t['pide_h2']}</h2>
    <p class="lede chico">{t['pide_lede']}</p>
    <div class="cifras cuatro">
{cifra(t['pide'])}
    </div>
  </div>
</section>

<!-- RLR · los siete supuestos -->
<section id="supuestos" class="seccion oscura">
  <div class="ancho">
    <p class="ceja">{t['sup_ceja']}</p>
    <h2>{t['sup_h2']}</h2>
    <p class="lede chico">{t['sup_lede']}</p>
    <div class="tabla-env">
    <table class="tabla-supuestos">
      <thead><tr>{"".join(f"<th>{x}</th>" for x in t['sup_th'])}</tr></thead>
      <tbody>
{sup}
      </tbody>
    </table>
    </div>
  </div>
</section>

<!-- RLR · la cuenta -->
<section id="cuenta" class="seccion">
  <div class="ancho">
    <p class="ceja">{t['cuenta_ceja']}</p>
    <h2>{t['cuenta_h2']}</h2>
    <p class="lede chico">{t['cuenta_lede']}</p>
    <div class="tabla-env">
    <table class="tabla-cuenta">
      <thead><tr>{"".join(f"<th>{x}</th>" for x in t['cuenta_th'])}</tr></thead>
      <tbody>
{cta}
        <tr class="total"><td><b>{tot[0]}</b></td><td><b>{tot[1]}</b></td><td><b>{tot[2]}</b></td></tr>
        <tr class="resultado"><td>{res[0]}</td><td class="mal">{res[1]}</td><td class="bien">{res[2]}</td></tr>
      </tbody>
    </table>
    </div>
    <div class="cifras">
{cifra(t['cifras'])}
    </div>
  </div>
</section>

<!-- RLR · pieza por pieza -->
<section id="piezas" class="seccion oscura">
  <div class="ancho">
    <p class="ceja">{t['pz_ceja']}</p>
    <h2>{t['pz_h2']}</h2>
    <p class="lede chico">{t['pz_lede']}</p>
    <dl class="piezas">
{piezas}
    </dl>
  </div>
</section>

<!-- RLR · cómo lo veo -->
<section id="veo" class="seccion">
  <div class="ancho">
    <p class="ceja">{t['veo_ceja']}</p>
    <h2>{t['veo_h2']}</h2>
    <ul class="tarjetas tres">
{veo}
    </ul>
  </div>
</section>

<!-- RLR · seis vistas -->
<section id="vistas" class="seccion oscura">
  <div class="ancho">
    <p class="ceja">{t['seis_ceja']}</p>
    <h2>{t['seis_h2']}</h2>
{seis_html(t, lang)}
    <p class="chico">{t['nota']}</p>
  </div>
</section>

<!--siguiente-->
<!--/siguiente-->

</main>

<!--pie-->
<!--/pie-->

<script src="/sitio.js" defer></script>{visor}
<div data-login-ct style="position:fixed;top:12px;right:12px;z-index:9999"></div>
<script src="https://login.capitaltorreon.com/login.js" defer></script>
</body>
</html>
'''


def documento():
    """La descripción completa en markdown, para el repositorio, con la receta de Midjourney."""
    t = ES
    limpia = lambda s: s.replace("&nbsp;", " ").replace('<a href="', "[").replace('">', "](").replace("</a>", ")")
    import re
    limpia2 = lambda s: re.sub(r"\[(/[^\]]*)\]\(([^)]*)\)", lambda m: f"[{m.group(2)}]({DOM}{m.group(1)})", limpia(s))
    P = json.load(open(os.path.join(AQUI, "midjourney", "prompts.json"), encoding="utf-8"))
    tomas = [x for x in P["tomas"] if x.get("grupo") == "corazon"]
    L = [f"# El corazón · el motor de fusión de 1 g de AURELIA-300",
         "", f"Página: {DOM}/corazon · English: {DOM}/en/heart · Ricardo López Reyero, diciembre de 2026", "",
         limpia2(t["entrada"]), "", "## Lo que se le pide", "", limpia2(t["pide_lede"]), ""]
    L += [f"- **{a}** {b}: {c}" for a, b, c in t["pide"]]
    L += ["", "## Los siete supuestos", "", "| Supuesto | Qué suponemos | Hoy | Salto |", "|---|---|---|---|"]
    L += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in t["sup"]]
    L += ["", "## La cuenta del calor (dos motores en crucero)", "", "| De dónde viene | El motor a fondo | El corazón |", "|---|---|---|"]
    L += [f"| {a} | {b} | {c} |" for a, b, c in t["cuenta"] + [t["cuenta_total"], t["cuenta_res"]]]
    L += [""] + [f"- **{a}** {b}: {c}" for a, b, c in t["cifras"]]
    L += ["", "Cómo sale cada número: empuje 2,250 t × 9.81 m/s² = 22.1 MN. Chorro a 5,400 km/s → 59.6 TW. La copa manda 91 % al chorro → 65.5 TW de fusión, 3.27 GJ por pulso con 20,000 pulsos por segundo. Luz que escapa y neutrones, 5 por millón cada uno: 327 MW cada uno. La nave ve el 15 % (98 MW); cada anillo ve el 7.9 % de su motor (26 MW, 2.2 MW/m² en 12 m² de cara; con 60 m² de aletas radia a 1,660 K). Ganancia de un millón → 3.3 kJ de luz por pulso, 65 MW de luz, 131 MW de red con láseres al 50 %, 65 MW de calor. La bobina toma 168 MW (láseres y 20 MW para la nave) y pierde 17 MW. Total a los radiadores: 181 MW de 299 MW. Neutrones en el anillo: 9 × 10²¹ por cm² por viaje × (327 MW ÷ 74.6 GW) = 4 × 10¹⁹; la coraza los baja 10× → 4 × 10¹⁸; con cinta de 4 × 10²⁰ dura unos 100 viajes.",
          "", "## El motor, pieza por pieza", "", t["pz_lede"], ""]
    L += [f"- **{a}.** {b}" for a, b in t["piezas"]]
    L += ["", "## Cómo lo veo", ""] + [f"- **{a}.** {b}" for a, b in t["veo"]]
    L += ["", "## Seis vistas en Midjourney", "", "Receta del motor (se repite en los seis prompts para que sea el mismo motor):", "", "```", P.get("adn_corazon", ""), "```", ""]
    for x in tomas:
        p = x["prompt"].replace("{adn_corazon}", P["adn_corazon"]).replace("{adn}", P["adn"]).replace("{cola}", P["cola"])
        L += [f"### {x['titulo']}", "", "```", p, "```", ""]
    L += [limpia2(t["nota"]), ""]
    os.makedirs(os.path.join(RAIZ, "docs"), exist_ok=True)
    open(os.path.join(RAIZ, "docs", "corazon-motor-1g.md"), "w", encoding="utf-8").write("\n".join(L))


if __name__ == "__main__":
    for t, lang in ((ES, "es"), (EN, "en")):
        open(os.path.join(SITIO, t["archivo"]), "w", encoding="utf-8").write(pagina(t, lang))
        print("listo", t["archivo"])
    documento()
    print("listo docs/corazon-motor-1g.md", "· con fotos" if hay_fotos() else "· sin fotos todavía")
