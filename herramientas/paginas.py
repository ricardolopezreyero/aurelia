# RLR · AURELIA-300 — barra, pie, «sigue leyendo» e idiomas de todas las páginas · Ricardo López Reyero
# python3 herramientas/paginas.py
#
# Cada página guarda su contenido; este script llena, en español y en inglés, los
# bloques <!--barra-->, <!--pie-->, <!--siguiente--> y <!--alternos--> para que el
# menú, el pie y las ligas entre idiomas sean idénticos en todo el sitio. También
# escribe mapa_idiomas.json, que el Worker usa para mandar a cada quien a su idioma.
import os, re, json

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SITIO = os.path.join(RAIZ, "sitio")
DOMINIO = "https://aurelia.capitaltorreon.com"

# clave, ruta es, ruta en, archivo es, archivo en, nombre es, nombre en
PAGINAS = [
    ("inicio", "/", "/en/", "index.html", "en/index.html", "Inicio", "Home"),
    ("nave", "/nave", "/en/ship", "nave.html", "en/ship.html", "La nave", "The Ship"),
    ("mision", "/mision", "/en/mission", "mision.html", "en/mission.html", "Misión", "Mission"),
    ("motores", "/motores", "/en/engines", "motores.html", "en/engines.html", "Motores", "Engines"),
    ("motor", "/motor", "/en/engine", "motor.html", "en/engine.html", "El motor a fondo", "The Engine in Depth"),
    ("corazon", "/corazon", "/en/heart", "corazon.html", "en/heart.html", "El corazón · motor de 1 g", "The Heart · 1 g Engine"),
    ("cuando", "/cuando", "/en/when", "cuando.html", "en/when.html", "¿Cuándo existirá?", "When Could It Exist?"),
    ("interior", "/interior", "/en/interior", "interior.html", "en/interior.html", "Interior", "Interior"),
    ("a-bordo", "/a-bordo", "/en/on-board", "a-bordo.html", "en/on-board.html", "A bordo", "On Board"),
    ("galeria", "/galeria", "/en/gallery", "galeria.html", "en/gallery.html", "Galería", "Gallery"),
    ("renders", "/renders", "/en/inside", "renders.html", "en/inside.html", "Adentro", "Inside"),
    ("maqueta", "/maqueta", "/en/model", "maqueta.html", "en/model.html", "Imprímela", "Print It"),
    ("notas", "/notas", "/en/notes", "notas.html", "en/notes.html", "Notas y prompts", "Notes and Prompts"),
    ("preguntas", "/preguntas", "/en/faq", "preguntas.html", "en/faq.html", "Preguntas frecuentes", "FAQ"),
]
P = {p[0]: dict(es=p[1], en=p[2], f_es=p[3], f_en=p[4], n_es=p[5], n_en=p[6]) for p in PAGINAS}
ORDEN = [p[0] for p in PAGINAS]                       # el orden de lectura de «sigue»
MENU = ["nave", "mision", "motores", "interior", "galeria", "maqueta"]

T = {
    "es": dict(inicio="inicio", secciones="Secciones", grupo="Idioma y tamaño del texto", chico="Texto más chico", grande="Texto más grande",
               otro="en", otro_txt="EN", otro_aria="Read this page in English", mapa="Mapa del sitio",
               ant="Anterior", sig="Sigue", seguir="Seguir leyendo", volver="Volver al inicio",
               lema="La aeronave interplanetaria Tierra–Marte · diseño conceptual, diciembre de 2026",
               creditos="Un proyecto de Ricardo López Reyero. Texturas de la Tierra y Marte: NASA. Tipografía Jost (SIL Open Font License).",
               pdf="Documento original (PDF · 0.6 MB)", pdf_nombre="AURELIA-300 · La aeronave interplanetaria Tierra–Marte · 2026-12-06 11h44.pdf",
               idioma="English version",
               cols=[("La nave", [("nave", "La nave"), ("nave#visor", "Visor 3D"), ("galeria", "Galería"), ("renders", "Adentro · 20 escenas")]),
                     ("El viaje", [("inicio#trailer", "Tráiler"), ("mision", "Misión"), ("motores", "Motores"), ("motor", "El motor a fondo"), ("corazon", "El corazón · motor de 1 g"), ("cuando", "¿Cuándo existirá?")]),
                     ("A bordo", [("interior", "Interior"), ("interior#ritmo", "Las 84 horas"), ("a-bordo", "A bordo"), ("a-bordo#cuidado", "Salud y cuidado")]),
                     ("Más", [("maqueta", "Imprímela en 3D"), ("notas", "Notas y prompts"), ("preguntas", "Preguntas frecuentes"), ("__pdf", ""), ("__idioma", "")])],
               notas={"motor": "Las cifras son metas de diseño calculadas; lo que no existe todavía está dicho como tal.",
                      "renders": "Escenas de diseño conceptual: personas, vistas y espacios ilustrativos."}),
    "en": dict(inicio="home", secciones="Sections", grupo="Language and text size", chico="Smaller text", grande="Larger text",
               otro="es", otro_txt="ES", otro_aria="Leer esta página en español", mapa="Site map",
               ant="Previous", sig="Next", seguir="Keep reading", volver="Back to home",
               lema="The Earth–Mars interplanetary aircraft · conceptual design, December 2026",
               creditos="A project by Ricardo López Reyero. Earth and Mars textures: NASA. Jost typeface (SIL Open Font License).",
               pdf="Original document, in Spanish (PDF · 0.6 MB)", pdf_nombre="AURELIA-300 · La aeronave interplanetaria Tierra–Marte · 2026-12-06 11h44.pdf",
               pdf_propio="/AURELIA-300-en.pdf", pdf_propio_nombre="AURELIA-300 · The Earth–Mars Interplanetary Aircraft · 2026-12-06 (English).pdf",
               pdf_propio_txt="Original document, in English (PDF · {mb} MB)",
               idioma="Versión en español",
               cols=[("The Ship", [("nave", "The Ship"), ("nave#visor", "3D Viewer"), ("galeria", "Gallery"), ("renders", "Inside · 20 scenes")]),
                     ("The Trip", [("inicio#trailer", "Trailer"), ("mision", "Mission"), ("motores", "Engines"), ("motor", "The Engine in Depth"), ("corazon", "The Heart · 1 g Engine"), ("cuando", "When Could It Exist?")]),
                     ("On Board", [("interior", "Interior"), ("interior#ritmo", "The 84 hours"), ("a-bordo", "On Board"), ("a-bordo#cuidado", "Health and care")]),
                     ("More", [("maqueta", "Print It in 3D"), ("notas", "Notes and Prompts"), ("preguntas", "FAQ"), ("__pdf", ""), ("__idioma", "")])],
               notas={"motor": "Figures are calculated design targets; what doesn't exist yet is said plainly.",
                      "renders": "Conceptual design scenes: people, views and spaces are illustrative."}),
}


def url(clave, lang):
    base, _, ancla = clave.partition("#")
    r = P[base][lang]
    return r + ("#" + ancla if ancla else "")


def barra(clave, lang):
    t = T[lang]
    otro = t["otro"]
    actual = ' aria-current="page"'
    menu = "\n".join(
        f'    <a href="{url(c, lang)}"{actual if c == clave else ""}>{P[c]["n_" + lang]}</a>' for c in MENU)
    return f'''<header class="barra" data-barra>
  <a class="marca" href="{url("inicio", lang)}" aria-label="AURELIA-300, {t["inicio"]}">
    <img src="/emblema.svg" alt="" width="28" height="28"><span>AURELIA-300</span>
  </a>
  <nav class="menu" aria-label="{t["secciones"]}">
{menu}
  </nav>
  <div class="tam" role="group" aria-label="{t["grupo"]}">
    <a class="idioma" href="{url(clave, otro)}" hreflang="{otro}" lang="{otro}" data-idioma="{otro}" aria-label="{t["otro_aria"]}">{t["otro_txt"]}</a>
    <button type="button" data-tam="-1" aria-label="{t["chico"]}">A−</button>
    <button type="button" data-tam="1" aria-label="{t["grande"]}">A+</button>
  </div>
</header>'''


def pie(clave, lang):
    t = T[lang]
    cols = []
    for titulo, ligas in t["cols"]:
        lis = []
        for c, nombre in ligas:
            if c == "__pdf":
                pdf, nombre, texto = "/AURELIA-300.pdf", t["pdf_nombre"], t["pdf"]
                if t.get("pdf_propio") and os.path.exists(os.path.join(SITIO, t["pdf_propio"].lstrip("/"))):
                    pdf, nombre = t["pdf_propio"], t["pdf_propio_nombre"]
                    texto = t["pdf_propio_txt"].format(mb=round(os.path.getsize(os.path.join(SITIO, pdf.lstrip("/"))) / 1e6, 1))
                lis.append(f'<li><a href="{pdf}" download="{nombre}">{texto}</a></li>')
            elif c == "__idioma":
                otro = t["otro"]
                lis.append(f'<li><a href="{url(clave, otro)}" hreflang="{otro}" lang="{otro}" data-idioma="{otro}">{t["idioma"]}</a></li>')
            else:
                actual = ' aria-current="page"' if c == clave else ""
                lis.append(f'<li><a href="{url(c, lang)}"{actual}>{nombre}</a></li>')
        cols.append(f'      <div><h2>{titulo}</h2><ul>{"".join(lis)}</ul></div>')
    nota = t["notas"].get(clave)
    nota = f"\n    <p>{nota}</p>" if nota else ""
    return f'''<footer class="pie">
  <div class="ancho">
    <div class="pie-marca"><img src="/emblema.svg" alt="" width="40" height="40"><div><b>AURELIA-300</b><span>{t["lema"]}</span></div></div>
    <nav class="pie-mapa" aria-label="{t["mapa"]}">
{chr(10).join(cols)}
    </nav>{nota}
    <p class="pie-creditos">{t["creditos"]} · <a href="https://capitaltorreon.com">capitaltorreon.com</a></p>
  </div>
</footer>'''


def siguiente(clave, lang):
    t = T[lang]
    i = ORDEN.index(clave)
    ant = ORDEN[i - 1] if i > 0 else None
    sig = ORDEN[i + 1] if i + 1 < len(ORDEN) else None
    partes = []
    if ant:
        partes.append(f'<a class="ant" href="{url(ant, lang)}"><span>← {t["ant"]}</span><b>{P[ant]["n_" + lang]}</b></a>')
    if sig:
        partes.append(f'<a class="sig" href="{url(sig, lang)}"><span>{t["sig"]} →</span><b>{P[sig]["n_" + lang]}</b></a>')
    else:
        partes.append(f'<a class="sig" href="{url("inicio", lang)}"><span>{t["volver"]} →</span><b>AURELIA-300</b></a>')
    return f'''<nav class="siguiente" aria-label="{t["seguir"]}">
  <div class="ancho">
    {chr(10).join("    " + x if k else x for k, x in enumerate(partes))}
  </div>
</nav>'''


def alternos(clave):
    es, en = DOMINIO + url(clave, "es"), DOMINIO + url(clave, "en")
    return (f'<link rel="alternate" hreflang="es" href="{es}">\n'
            f'<link rel="alternate" hreflang="en" href="{en}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{es}">')


def poner(html, nombre, contenido):
    patron = re.compile(r"<!--%s-->.*?<!--/%s-->" % (nombre, nombre), re.S)
    if not patron.search(html):
        raise SystemExit(f"falta el bloque <!--{nombre}-->")
    return patron.sub(lambda m: f"<!--{nombre}-->\n{contenido}\n<!--/{nombre}-->", html, count=1)


import seo  # noqa: E402  (usa PAGINAS, P, url y T de este archivo)


def main():
    seo.preparar(globals())
    hechas, faltan = 0, []
    for clave in ORDEN:
        for lang in ("es", "en"):
            ruta = os.path.join(SITIO, P[clave]["f_" + lang])
            if not os.path.exists(ruta):
                faltan.append(ruta)
                continue
            html = open(ruta, encoding="utf-8").read()
            html = poner(html, "barra", barra(clave, lang))
            html = poner(html, "pie", pie(clave, lang))
            html = poner(html, "siguiente", siguiente(clave, lang))
            html = poner(html, "alternos", alternos(clave))
            html = seo.aplicar(html, clave, lang)
            open(ruta, "w", encoding="utf-8").write(html)
            hechas += 1
    mapa = {P[c]["es"]: P[c]["en"] for c in ORDEN}
    with open(os.path.join(RAIZ, "mapa_idiomas.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(_autor=_RLR, es_en=mapa), fh, ensure_ascii=False, indent=1)
    seo.extras()
    print(f"{hechas} páginas listas" + (f" · faltan {len(faltan)}: " + ", ".join(os.path.relpath(f, RAIZ) for f in faltan) if faltan else ""))


if __name__ == "__main__":
    main()
