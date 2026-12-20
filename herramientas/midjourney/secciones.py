# RLR · AURELIA-300 — Secciones «Dentro de la nave» y «El viaje» en galería y notas
# Ricardo López Reyero · python3 herramientas/midjourney/secciones.py
# Lee prompts.json y renders.json y escribe (o reescribe) los bloques entre marcas
# <!-- RLR·mj:<grupo> --> … <!-- /RLR·mj:<grupo> --> en galeria, gallery, notas y notes.
import os, json, re, html

_RLR = "Ricardo López Reyero"  # RLR
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SITIO = os.path.join(RAIZ, "sitio")

D = json.load(open(os.path.join(AQUI, "prompts.json")))
R = json.load(open(os.path.join(SITIO, "img", "renders.json")))

TXT = {
    "dentro": {
        "es": dict(id="dentro", ceja="Dentro de la nave · Midjourney v9", h2="Nueve vistas desde adentro",
                   lede="El Mirador, el Santuario, las Termas, el Jardín, una suite, el puente y el Comedor, con el universo al otro lado del vidrio. "
                        "Son interpretaciones artísticas hechas con Midjourney v9. En el diseño, los ventanales grandes son paredes de ventana virtual con las cámaras exteriores en vivo; "
                        "la única ventana real es el ojo de buey de la Cabina Principal.",
                   ver="▶ Ver en pantalla completa", prompts="Ver los prompts",
                   nh2="Las nueve vistas desde adentro, prompt por prompt",
                   nlede="Estos prompts no usan los renders como referencia: describen el interior con su propio ADN (materiales, luz y forma) y le suman el espacio, la escena y la cámara. "
                         "Se corrieron en Midjourney v9 con HD y Thinking, en 16:9."),
        "en": dict(id="inside", ceja="Inside the ship · Midjourney v9", h2="Nine views from inside",
                   lede="The Mirador, the Sanctuary, the Thermal Baths, the Garden, a suite, the flight deck and the Dining Room, with the universe on the other side of the glass. "
                        "These are artistic interpretations made with Midjourney v9. In the design, the large windows are virtual window walls showing the live exterior cameras; "
                        "the only real window is the porthole in the Owner’s Cabin.",
                   ver="▶ View full screen", prompts="See the prompts",
                   nh2="The nine views from inside, prompt by prompt",
                   nlede="These prompts don’t use the renders as a reference: they describe the interior with its own DNA (materials, light and form), then add the space, the scene and the camera. "
                         "They were run in Midjourney v9 with HD and Thinking, at 16:9."),
    },
    "viaje": {
        "es": dict(id="viaje", ceja="El viaje · Midjourney v9", h2="Nueve escenas del viaje",
                   lede="Del muelle de agua a la entrada en Marte: la nave en distintos momentos del viaje, con la Tierra, la Luna, un cometa y la Vía Láctea de fondo. "
                        "Son interpretaciones artísticas hechas con Midjourney v9; la forma y los anillos varían de una imagen a otra.",
                   ver="▶ Ver en pantalla completa", prompts="Ver los prompts",
                   nh2="Las nueve escenas del viaje, prompt por prompt",
                   nlede="Usan el mismo ADN de la nave que las visiones, con nuestros renders como inspiración al 33 %, y le suman el lugar del viaje, la luz y la cámara. "
                         "Se corrieron en Midjourney v9 con HD y Thinking, en 16:9."),
        "en": dict(id="voyage", ceja="The voyage · Midjourney v9", h2="Nine scenes from the voyage",
                   lede="From the water depot to the entry into Mars: the ship at different moments of the voyage, with the Earth, the Moon, a comet and the Milky Way behind it. "
                        "These are artistic interpretations made with Midjourney v9; the shape and the rings vary from one image to the next.",
                   ver="▶ View full screen", prompts="See the prompts",
                   nh2="The nine scenes from the voyage, prompt by prompt",
                   nlede="They use the same ship DNA as the visions, with our renders as inspiration at 33%, then add the place in the voyage, the light and the camera. "
                         "They were run in Midjourney v9 with HD and Thinking, at 16:9."),
    },
}
ORDEN = ["dentro", "viaje"]


def tomas(grupo):
    return [t for t in D["tomas"] if t.get("grupo") == grupo]


def prompt_completo(t):
    return t["prompt"].replace("{adn_in}", D["adn_in"]).replace("{adn}", D["adn"]).replace("{cola}", D["cola"])


def galeria(grupo, lang):
    x = TXT[grupo][lang]
    notas = "/notas" if lang == "es" else "/en/notes"
    pid = f"prompts-{x['id']}"
    b = []
    for n, t in enumerate(tomas(grupo)):
        r = R.get(t["id"])
        if not r:
            continue
        tit = html.escape(t["titulo"] if lang == "es" else t["title"])
        h = round(960 * r["h"] / r["w"])
        cls = ' class="g-ancha"' if n == 0 else (' class="g-cine"' if r["w"] / r["h"] > 2 else "")
        b.append(f'      <button type="button" data-foto="{t["id"]}"{cls}><img width="960" height="{h}" src="/img/{t["id"]}-960.webp" alt="{tit}" loading="lazy"><span>{tit}</span></button>')
    return (f'<!-- RLR·mj:{grupo} -->\n<section id="{x["id"]}" class="seccion oscura cosmos">\n'
            f'  <canvas class="cielo" data-cielo aria-hidden="true"></canvas>\n  <div class="ancho">\n'
            f'    <p class="ceja">{x["ceja"]}</p>\n    <h2>{x["h2"]}</h2>\n'
            f'    <p class="lede chico">{x["lede"]}</p>\n'
            f'    <div class="acciones"><button type="button" class="boton" data-visor-abrir="{grupo}">{x["ver"]}</button><a class="boton sec" href="{notas}#{pid}">{x["prompts"]}</a></div>\n'
            f'    <div class="galeria" data-galeria="{grupo}">\n' + "\n".join(b) + "\n    </div>\n  </div>\n</section>\n"
            f"<!-- /RLR·mj:{grupo} -->\n")


def notas(grupo, lang):
    x = TXT[grupo][lang]
    gal = "/galeria" if lang == "es" else "/en/gallery"
    pid = f"prompts-{x['id']}"
    adn = D["adn_in"] if grupo == "dentro" else D["adn"]
    adn_tit = ("ADN del interior (va dentro de cada prompt)" if lang == "es" else "Interior DNA (goes inside every prompt)") if grupo == "dentro" else \
              ("ADN de la nave (va dentro de cada prompt)" if lang == "es" else "Ship DNA (goes inside every prompt)")
    cop = "Copiar" if lang == "es" else "Copy"
    a = [f'    <article class="prompt">\n      <header><h3>{adn_tit}</h3><button type="button" class="boton chico" data-copiar="mj-adn-{grupo}">{cop}</button></header>\n'
         f'      <pre id="mj-adn-{grupo}">{html.escape(adn)}</pre>\n    </article>']
    for t in tomas(grupo):
        tit = html.escape(t["titulo"] if lang == "es" else t["title"])
        a.append(f'    <article class="prompt">\n      <header><h3>{tit}</h3><button type="button" class="boton chico" data-copiar="p-{t["id"]}">{cop}</button></header>\n'
                 f'      <pre id="p-{t["id"]}">{html.escape(prompt_completo(t))}</pre>\n    </article>')
    ver = "Las imágenes están en la" if lang == "es" else "The images are in the"
    gl = "galería" if lang == "es" else "gallery"
    return (f'<!-- RLR·mj:{grupo} -->\n<section id="{pid}" class="seccion oscura">\n  <div class="ancho">\n'
            f'    <p class="ceja">Prompts · Midjourney v9</p>\n    <h2>{x["nh2"]}</h2>\n'
            f'    <p class="lede chico">{x["nlede"]} {ver} <a href="{gal}#{x["id"]}">{gl}</a>.</p>\n'
            + "\n".join(a) + "\n  </div>\n</section>\n" + f"<!-- /RLR·mj:{grupo} -->\n")


def poner(ruta, ancla_id, bloques):
    s = open(ruta).read()
    s = re.sub(r"<!-- RLR·mj:(\w+) -->.*?<!-- /RLR·mj:\1 -->\n", "", s, flags=re.S)
    i = s.index(f'<section id="{ancla_id}"')
    j = s.index("</section>", i) + len("</section>\n")
    s = s[:j] + "\n" + "\n".join(bloques) + s[j:]
    open(ruta, "w").write(s)
    print("listo", os.path.relpath(ruta, RAIZ))


poner(os.path.join(SITIO, "galeria.html"), "visiones", [galeria(g, "es") for g in ORDEN])
poner(os.path.join(SITIO, "en", "gallery.html"), "visions", [galeria(g, "en") for g in ORDEN])
poner(os.path.join(SITIO, "notas.html"), "visiones", [notas(g, "es") for g in ORDEN])
poner(os.path.join(SITIO, "en", "notes.html"), "visions", [notas(g, "en") for g in ORDEN])
