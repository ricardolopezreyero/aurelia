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
import idiomas as I  # noqa: E402
import lenguas  # noqa: E402
import segmentos as S  # noqa: E402
LANGS = I.ORDEN
for _c in P:
    for _l in I.NUEVOS:
        P[_c][_l] = I.RUTAS[_l][_c]
        P[_c]["f_" + _l] = I.archivo(I.RUTAS[_l][_c])
        P[_c]["n_" + _l] = lenguas.tr(_l, P[_c]["n_es"], P[_c]["n_en"])
ORDEN = [p[0] for p in PAGINAS]                       # el orden de lectura de «sigue»
MENU = ["nave", "mision", "motores", "interior", "galeria", "maqueta"]

T = {
    "es": dict(inicio="inicio", secciones="Secciones", grupo="Idioma y tamaño del texto", chico="Texto más chico", grande="Texto más grande",
               otro="en", otro_txt="EN", otro_aria="Read this page in English", mapa="Mapa del sitio",
               ant="Anterior", sig="Sigue", seguir="Seguir leyendo", volver="Volver al inicio",
               lema="La aeronave interplanetaria Tierra–Marte · diseño conceptual, diciembre de 2026",
               creditos="Un proyecto de Ricardo López Reyero. Texturas de la Tierra y Marte: NASA. Tipografía Jost (SIL Open Font License).",
               pdf="Documento original (PDF · 0.6 MB)", pdf_nombre="AURELIA-300 · La aeronave interplanetaria Tierra–Marte · 2026-12-06 11h44.pdf",
               idioma="English version", elige="Elegir idioma",
               pdf_traducido="Documento original, traducido (PDF · {mb} MB)", pdf_es="Documento original, en español (PDF · {mb} MB)",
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
               idioma="Versión en español", elige="Choose language",
               pdf_traducido="Original document, translated (PDF · {mb} MB)", pdf_es="Original document, in Spanish (PDF · {mb} MB)",
               cols=[("The Ship", [("nave", "The Ship"), ("nave#visor", "3D Viewer"), ("galeria", "Gallery"), ("renders", "Inside · 20 scenes")]),
                     ("The Trip", [("inicio#trailer", "Trailer"), ("mision", "Mission"), ("motores", "Engines"), ("motor", "The Engine in Depth"), ("corazon", "The Heart · 1 g Engine"), ("cuando", "When Could It Exist?")]),
                     ("On Board", [("interior", "Interior"), ("interior#ritmo", "The 84 hours"), ("a-bordo", "On Board"), ("a-bordo#cuidado", "Health and care")]),
                     ("More", [("maqueta", "Print It in 3D"), ("notas", "Notes and Prompts"), ("preguntas", "FAQ"), ("__pdf", ""), ("__idioma", "")])],
               notas={"motor": "Figures are calculated design targets; what doesn't exist yet is said plainly.",
                      "renders": "Conceptual design scenes: people, views and spaces are illustrative."}),
}


SALTAR = {"otro", "otro_txt", "otro_aria", "idioma", "pdf_nombre", "pdf_propio", "pdf_propio_nombre"}
for _l in I.NUEVOS:
    T[_l] = lenguas.estructura(T["es"], T["en"], _l, SALTAR | {"cols"})
    T[_l]["cols"] = [(lenguas.tr(_l, a, b), [(k, lenguas.tr(_l, n, m)) for (k, n), (_k, m) in zip(la, lb)])
                     for (a, la), (b, lb) in zip(T["es"]["cols"], T["en"]["cols"])]
    T[_l]["pdf_propio"] = f"/AURELIA-300-{_l}.pdf"
    T[_l]["pdf_propio_nombre"] = f"AURELIA-300 · {lenguas.tr(_l, 'La aeronave interplanetaria Tierra–Marte', 'The Earth–Mars Interplanetary Aircraft')} · 2026-12-06 ({I.IDIOMAS[_l][0]}).pdf"
    T[_l]["pdf_propio_txt"] = T[_l]["pdf_traducido"]


def decimal(lang, x):
    t = str(x)
    return t.replace(".", ",") if lang in ("pt", "fr", "de") else t


LISTAS = set()      # (clave, idioma) que existen o quedan completas en esta corrida; nunca se liga a otra cosa


def hay(clave, lang):
    return lang in ("es", "en") or (clave.partition("#")[0], lang) in LISTAS


def disponibles(clave):
    return [l for l in LANGS if hay(clave, l)]


def url(clave, lang):
    base, _, ancla = clave.partition("#")
    if not hay(base, lang):
        lang = "en"                    # la página aún no está en ese idioma: la versión en inglés
    r = P[base][lang]
    return r + ("#" + ancla if ancla else "")


def selector(clave, lang):
    """Menú de idiomas: el código del idioma actual y, al abrirlo, los siete con su nombre propio."""
    lis = []
    for l in disponibles(clave):
        nombre, hl = I.IDIOMAS[l][0], I.IDIOMAS[l][3]
        actual = ' aria-current="true"' if l == lang else ""
        lis.append(f'<li><a href="{url(clave, l)}" hreflang="{hl}" lang="{I.IDIOMAS[l][1]}" data-idioma="{l}"{actual}>{nombre}</a></li>')
    return (f'<details class="idiomas"><summary class="idioma" aria-label="{T[lang]["elige"]} · {I.IDIOMAS[lang][0]}">{lang.upper()}</summary>'
            f'<ul>{"".join(lis)}</ul></details>')


def barra(clave, lang):
    t = T[lang]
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
    {selector(clave, lang)}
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
                if lang not in ("es", "en"):
                    texto = t["pdf_es"].format(mb=decimal(lang, 0.6))
                if t.get("pdf_propio") and os.path.exists(os.path.join(SITIO, t["pdf_propio"].lstrip("/"))):
                    pdf, nombre = t["pdf_propio"], t["pdf_propio_nombre"]
                    mb = max(0.1, round(os.path.getsize(os.path.join(SITIO, pdf.lstrip("/"))) / 1e6, 1))
                    texto = t["pdf_propio_txt"].format(mb=decimal(lang, mb))
                lis.append(f'<li><a href="{pdf}" download="{nombre}">{texto}</a></li>')
            elif c == "__idioma":
                ligas = " · ".join(f'<a href="{url(clave, l)}" hreflang="{I.IDIOMAS[l][3]}" lang="{I.IDIOMAS[l][1]}" data-idioma="{l}">{I.IDIOMAS[l][0]}</a>'
                                   for l in disponibles(clave) if l != lang)
                lis.append(f'<li class="pie-idiomas">{ligas}</li>')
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


def alternos(clave, lang="es"):
    x = [f'<link rel="alternate" hreflang="{I.IDIOMAS[l][3]}" href="{DOMINIO + url(clave, l)}">' for l in disponibles(clave)]
    x.append(f'<link rel="alternate" hreflang="x-default" href="{DOMINIO + url(clave, "es")}">')
    if lang not in ("es", "en"):
        x.append(f"<script>window.AURELIA_I18N={json.dumps(DICC_JS.get(lang, {}), ensure_ascii=False, separators=(',', ':'))};</script>")
    return "\n".join(x)


# ------------------------------------------------------------------ la app (JavaScript) en otros idiomas
def _cadenas_js():
    pares = []
    for ruta, patron in (("sitio/sitio.js", r'T\("((?:[^"\\]|\\.)*)",\s*"((?:[^"\\]|\\.)*)"\)'),
                         ("sitio/visor.js", r'T\("((?:[^"\\]|\\.)*)",\s*"((?:[^"\\]|\\.)*)"\)'),
                         ("web/src/visor.js", r"T\('((?:[^'\\]|\\.)*)',\s*'((?:[^'\\]|\\.)*)'\)")):
        cod = open(os.path.join(RAIZ, ruta), encoding="utf-8").read()
        pares += [(json.loads('"' + a.replace("\\'", "'") + '"'), json.loads('"' + b.replace("\\'", "'") + '"')) for a, b in re.findall(patron, cod)]
    return pares


DICC_JS = {}
for _l in I.NUEVOS:
    DICC_JS[_l] = {}
    for _a, _b in _cadenas_js():
        _t = lenguas.tr(_l, _a)
        if _t is not None:
            DICC_JS[_l][_a] = _t


# ------------------------------------------------------------------ páginas de los idiomas nuevos, desde el español
RUTAS_ES = {}


# nombre con que se guarda cada video
DESCARGAS = {"El viaje": dict(pt="A viagem", fr="Le voyage", de="Die Reise", ja="旅", zh="旅程"),
             "Tráiler": dict(pt="Trailer", fr="Bande-annonce", de="Trailer", ja="予告編", zh="预告片")}


def _localizar(html, lang):
    """Ligas internas, idioma del documento y archivos propios del idioma (tráiler, tarjeta)."""
    if not RUTAS_ES:
        for c in ORDEN:
            RUTAS_ES[P[c]["es"]] = c

    def liga(m):
        ruta, ancla = m.group(2), m.group(3) or ""
        c = RUTAS_ES.get(ruta)
        return m.group(1) + (url(c, lang) + ancla if c else ruta + ancla) + '"'
    html = re.sub(r'(href=")(/[^"#?]*)(#[^"]*)?"', liga, html)
    html = re.sub(r'<html lang="[^"]*"', f'<html lang="{I.IDIOMAS[lang][1]}"', html, count=1)
    for viejo, nuevo in (("/video/aurelia-trailer.mp4", f"/video/aurelia-trailer-{lang}.mp4"),
                         ("/video/aurelia-trailer.jpg", f"/video/aurelia-trailer-{lang}.jpg"),
                         ("/img/tarjeta-aurelia.jpg", f"/img/tarjeta-aurelia-{lang}.jpg")):
        if not os.path.exists(os.path.join(SITIO, nuevo.lstrip("/"))):
            nuevo = nuevo.replace(f"-{lang}.", "-en.")
        html = html.replace(viejo, nuevo)
    for es, otros in DESCARGAS.items():
        html = html.replace(f'download="AURELIA-300 · {es} ·', f'download="AURELIA-300 · {otros[lang]} ·')
    return html.replace("/video/viaje/aurelia-viaje-es-", f"/video/viaje/aurelia-viaje-{lang}-")


def traducida(clave, lang, html_es):
    """La página en otro idioma: misma forma que la española, con las piezas ya revisadas."""
    fin = lenguas.finales_pagina(lang, clave, S.clave)
    html, falta = S.armar(html_es, fin)
    if falta:
        lenguas.PENDIENTES.setdefault(lang, set()).update(x.strip() for x in falta)
        return None, len(falta)
    return _localizar(html, lang), 0


def poner(html, nombre, contenido):
    patron = re.compile(r"<!--%s-->.*?<!--/%s-->" % (nombre, nombre), re.S)
    if not patron.search(html):
        raise SystemExit(f"falta el bloque <!--{nombre}-->")
    return patron.sub(lambda m: f"<!--{nombre}-->\n{contenido}\n<!--/{nombre}-->", html, count=1)


import seo  # noqa: E402  (usa PAGINAS, P, url y T de este archivo)


def recursos(lang):
    """Diagramas y títulos de imágenes del idioma (el inglés ya los tiene escritos a mano)."""
    import traducir_svg
    traducir_svg.generar(lang)
    for nombre in ("renders", "interiores"):
        es = json.load(open(os.path.join(SITIO, "img", nombre + ".json"), encoding="utf-8"))
        en = json.load(open(os.path.join(SITIO, "img", nombre + "-en.json"), encoding="utf-8"))
        out, falta = {}, 0
        for k, v in es.items():
            if isinstance(v, dict) and v.get("titulo"):
                t = lenguas.tr(lang, v["titulo"])
                falta += t is None
                out[k] = dict(v, titulo=t if t is not None else (en.get(k) or {}).get("titulo", v["titulo"]))
            else:
                out[k] = v
        if not falta or not os.path.exists(os.path.join(SITIO, "img", f"{nombre}-{lang}.json")):
            json.dump(out, open(os.path.join(SITIO, "img", f"{nombre}-{lang}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    seo.preparar(globals())
    for lang in I.NUEVOS:
        recursos(lang)
    import tarjetas
    tarjetas.main()
    # qué páginas existirán al terminar: las que ya están y las que hoy quedan completas
    LISTAS.clear()
    # un idioma sale sólo si su menú, pie, títulos y textos de la app ya pasaron por las tres capas
    interfaz = next(l for l in json.load(open(os.path.join(AQUI, "i18n", "fuente.json"), encoding="utf-8"))["lotes"] if l["lote"] == "interfaz")
    sin_interfaz = {lang for lang in I.NUEVOS if any(p["k"] not in lenguas.finales(lang) for p in interfaz["piezas"])}
    for lang in sorted(sin_interfaz):
        print(f"  {lang}: falta la interfaz en tres capas; el idioma no se publica todavía")
    for clave in ORDEN:
        es_actual = open(os.path.join(SITIO, P[clave]["f_es"]), encoding="utf-8").read()
        for lang in I.NUEVOS:
            if lang in sin_interfaz:
                continue
            if os.path.exists(os.path.join(SITIO, P[clave]["f_" + lang])) or S.armar(es_actual, lenguas.finales_pagina(lang, clave, S.clave))[1] == []:
                LISTAS.add((clave, lang))
    hechas, faltan, incompletas = 0, [], []
    for clave in ORDEN:
        html_es = None
        for lang in LANGS:
            ruta = os.path.join(SITIO, P[clave]["f_" + lang])
            if lang in ("es", "en"):
                if not os.path.exists(ruta):
                    faltan.append(ruta)
                    continue
                html = open(ruta, encoding="utf-8").read()
            elif not hay(clave, lang):
                incompletas.append(f"{P[clave][lang]}")
                continue
            else:
                html, n = traducida(clave, lang, html_es)
                if html is None:              # nunca una página a medias: se queda la anterior, o no existe
                    incompletas.append(f"{P[clave][lang]} ({n} piezas)")
                    if not os.path.exists(ruta):
                        continue
                    html = open(ruta, encoding="utf-8").read()
            html = poner(html, "barra", barra(clave, lang))
            html = poner(html, "pie", pie(clave, lang))
            html = poner(html, "siguiente", siguiente(clave, lang))
            html = poner(html, "alternos", alternos(clave, lang))
            html = seo.aplicar(html, clave, lang)
            os.makedirs(os.path.dirname(ruta), exist_ok=True)
            open(ruta, "w", encoding="utf-8").write(html)
            if lang == "es":
                html_es = html
            hechas += 1
    mapa = {c: {l: P[c][l] for l in LANGS if hay(c, l)} for c in ORDEN}
    with open(os.path.join(RAIZ, "mapa_idiomas.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(_autor=_RLR, idiomas={l: I.IDIOMAS[l][1] for l in LANGS}, paginas=mapa), fh, ensure_ascii=False, indent=1)
    seo.extras()
    print(f"{hechas} páginas listas" + (f" · faltan {len(faltan)}: " + ", ".join(os.path.relpath(f, RAIZ) for f in faltan) if faltan else ""))
    pend = {l: len(v) for l, v in lenguas.PENDIENTES.items() if v}
    if incompletas or pend:
        print("Sin traducción completa (corre herramientas/traducir.py): " + ", ".join(incompletas[:12]) +
              (" …" if len(incompletas) > 12 else "") + (f" · textos pendientes {pend}" if pend else ""))


if __name__ == "__main__":
    main()
