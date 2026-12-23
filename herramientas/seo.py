# RLR · AURELIA-300 — todo lo que leen Google, Bing y los demás buscadores · Ricardo López Reyero
# Lo llama herramientas/paginas.py; no se corre solo.
#
# Por página y por idioma: título y descripción pensados para búsqueda, Open Graph con su idioma
# alterno y un bloque <!--datos--> con JSON-LD (sitio, autor, página, migas, traducción ES↔EN,
# artículo, galería de imágenes, video o modelo 3D según la página).
# Para todo el sitio: sitemap.xml con hreflang e imágenes, robots.txt, llms.txt, la llave de
# IndexNow, las páginas 404 en los dos idiomas y la lista de rutas que pasan por el Worker.
#
# Regla para los próximos 50 años: las rutas publicadas no se cambian nunca. Si una página se
# mueve, la ruta vieja se queda en el Worker como redirección 301 a la nueva.
import os, re, json, html as H, datetime, subprocess
import idiomas as I
import lenguas

_RLR = "Ricardo López Reyero"  # RLR
INDEXNOW = "31bc4bd6ceb99a6e8939e24cfcf063ab"
G = {}


def preparar(g):
    G.update(g)


# clave: (título es, descripción es, título en, descripción en)
SEO = {
    "inicio": ("AURELIA-300 · La aeronave interplanetaria Tierra–Marte",
               "Un ala volante de 120 m que lleva 300 pasajeros de la Tierra a Marte en dos días a 1 g: diseño conceptual completo con tráiler, modelo 3D, motores e interiores.",
               "AURELIA-300 · The Earth–Mars Interplanetary Aircraft",
               "A 120 m flying wing that carries 300 passengers from Earth to Mars in two days at 1 g: a complete conceptual design with trailer, 3D model, engines and interiors."),
    "nave": ("La nave: un ala volante de 120 m, en 3D · AURELIA-300",
             "Forma, medidas, materiales y colores de AURELIA-300, un ala volante interplanetaria de 120 m de largo y 60 m de envergadura, con un modelo 3D que se gira y se enciende.",
             "The Ship: a 120 m Flying Wing, in 3D · AURELIA-300",
             "Shape, dimensions, materials and colors of AURELIA-300, a 120 m long, 60 m span interplanetary flying wing, with a 3D model you can rotate and power up."),
    "mision": ("Misión: de la Tierra a Marte en dos días a 1 g · AURELIA-300",
               "Cómo viaja AURELIA-300 de la Tierra a Marte: acelera a 1 g la mitad del camino y frena la otra mitad. Fases del vuelo, tiempos y una calculadora del viaje.",
               "Mission: Earth to Mars in Two Days at 1 g · AURELIA-300",
               "How AURELIA-300 flies from Earth to Mars: it accelerates at 1 g for half the way and brakes for the other half. Flight phases, travel times and a trip calculator."),
    "motores": ("Motores: aire hasta Mach 5.5 y fusión a 1 g · AURELIA-300",
                "Los seis motores de AURELIA-300: cuatro motores que respiran aire la sacan de la pista hasta Mach 5.5 y dos motores de fusión protón-boro la llevan a Marte.",
                "Engines: Air-Breathing to Mach 5.5, Fusion at 1 g · AURELIA-300",
                "The six engines of AURELIA-300: four air-breathing engines take it from the runway to Mach 5.5 and two proton–boron fusion engines carry it to Mars."),
    "motor": ("El motor de fusión a fondo: piezas, cuentas y ruta · AURELIA-300",
              "El motor de fusión de pulsos de AURELIA-300 pieza por pieza: la cuenta de energía de cada pulso, cómo se construye y se opera, qué falta inventar y en qué orden.",
              "The Fusion Engine in Depth: Parts, Budget, Roadmap · AURELIA-300",
              "AURELIA-300’s pulsed fusion engine piece by piece: the energy budget of each pulse, how it is built and operated, what is left to invent and in what order."),
    "corazon": ("El corazón: el motor de fusión de 1 g · AURELIA-300",
                "Cómo tendría que ser el motor de fusión para acelerar a 1 g dos días sin quemar la nave: siete supuestos, la cuenta de calor que cierra y el motor pieza por pieza.",
                "The Heart: the 1 g Fusion Engine · AURELIA-300",
                "What the fusion engine would need to accelerate at 1 g for two days without burning the ship: seven assumptions, a heat budget that closes, the engine piece by piece."),
    "cuando": ("¿Cuándo podría existir? La tecnología, año por año · AURELIA-300",
               "En qué año existiría la tecnología para construir AURELIA-300: hacia 2110 la versión de 1 g que llega a Marte en dos días, y 2065–2075 una versión lenta de uno a dos meses.",
               "When Could It Exist? The Technology, Year by Year · AURELIA-300",
               "When the technology to build AURELIA-300 would exist: around 2110 for the 1 g version that reaches Mars in two days, and 2065–2075 for a slow one- to two-month version."),
    "interior": ("Interior: 22 cubiertas para 300 pasajeros · AURELIA-300",
                 "Un edificio de 22 pisos dentro del ala: las cubiertas de AURELIA-300, sus cabinas, el Domo Estelar, las Termas y el jardín, y cómo se usan las horas del viaje a Marte.",
                 "Interior: 22 Decks for 300 Passengers · AURELIA-300",
                 "A 22-story building inside the wing: AURELIA-300’s decks, cabins, Star Dome, Thermal Baths and garden, and how the hours of the trip to Mars are spent."),
    "a-bordo": ("A bordo: mando, comida, salud y seguridad · AURELIA-300",
                "La vida a bordo de AURELIA-300: quién decide y cómo, qué se come, cómo se cuida la salud de 341 personas y qué hace la nave si algo falla rumbo a Marte.",
                "On Board: Command, Food, Health and Safety · AURELIA-300",
                "Life aboard AURELIA-300: who decides and how, what people eat, how the health of 341 people is cared for, and what the ship does if something fails on the way to Mars."),
    "galeria": ("Galería: renders y visiones de la nave · AURELIA-300",
                "Galería de AURELIA-300: renders del modelo 3D y escenas hechas con Midjourney de la nave en la pista, en órbita, rumbo a Marte y por dentro, en pantalla completa.",
                "Gallery: Renders and Visions of the Ship · AURELIA-300",
                "AURELIA-300 gallery: renders of the 3D model and Midjourney scenes of the ship on the runway, in orbit, bound for Mars and inside, in full screen."),
    "renders": ("Adentro de AURELIA-300 · 20 escenas del interior",
                "Veinte escenas de la vida a bordo de AURELIA-300: el Domo Estelar, los miradores, el Santuario, las suites con tina, las Termas, las cabinas y el puente de mando.",
                "Inside AURELIA-300 · 20 Interior Scenes",
                "Twenty scenes of life aboard AURELIA-300: the Star Dome, the private lookouts, the Sanctuary, the suites with tubs, the Thermal Baths, the cabins and the bridge."),
    "maqueta": ("Imprímela en 3D: maqueta 1:500 en STL y 3MF · AURELIA-300",
                "Descarga gratis la maqueta 1:500 de AURELIA-300 para impresora 3D: 24 cm de largo, en STL y 3MF, revisada pieza por pieza para que salga bien a la primera.",
                "Print It in 3D: 1:500 Model in STL and 3MF · AURELIA-300",
                "Download the free 1:500 AURELIA-300 model for 3D printing: 24 cm long, in STL and 3MF, checked piece by piece so it prints right the first time."),
    "notas": ("Notas y prompts: cómo se hizo AURELIA-300",
              "Cómo se hizo AURELIA-300: cifras verificadas, ajustes al diseño original y los prompts completos para modelarla y para generar cada imagen de la galería.",
              "Notes and Prompts: How AURELIA-300 Was Made",
              "How AURELIA-300 was made: verified figures, changes to the original design and the full prompts used to model it and to generate every image in the gallery."),
    "preguntas": ("Preguntas frecuentes sobre AURELIA-300",
                  "Respuestas cortas sobre AURELIA-300: qué es, cuánto tarda a Marte, cómo despega y aterriza, qué motor usa, cuántas personas lleva, si es real y cuándo podría existir.",
                  "AURELIA-300 · Frequently Asked Questions",
                  "Short answers about AURELIA-300: what it is, how long it takes to Mars, how it takes off and lands, what engine it uses, how many people it carries, whether it is real and when it could exist."),
}

# tipo del contenido principal de cada página
ARTICULO = {"nave": "TechArticle", "mision": "TechArticle", "motores": "TechArticle", "motor": "TechArticle",
            "corazon": "TechArticle", "cuando": "Article", "interior": "Article", "a-bordo": "Article", "notas": "Article"}
GALERIA = {"galeria", "renders"}
MIGA = {"es": "Inicio", "en": "Home"}
# nombres para buscadores y la imagen que sale al compartir una liga
EXTRA = {"es": dict(trailer="AURELIA-300 · Tráiler", viaje="AURELIA-300 · El viaje en dos minutos", modelo="AURELIA-300 · maqueta 1:500", tarjeta="La aeronave interplanetaria Tierra–Marte"),
         "en": dict(trailer="AURELIA-300 · Trailer", viaje="AURELIA-300 · The trip in two minutes", modelo="AURELIA-300 · 1:500 model", tarjeta="The Earth–Mars interplanetary aircraft")}
LANG = {l: v[1] for l, v in I.IDIOMAS.items()}
LOCALE = {l: v[2] for l, v in I.IDIOMAS.items()}
SITIO_DESC = {"es": "AURELIA-300, la aeronave interplanetaria Tierra–Marte: un diseño conceptual de Ricardo López Reyero, publicado en siete idiomas.",
              "en": "AURELIA-300, the Earth–Mars interplanetary aircraft: a conceptual design by Ricardo López Reyero, published in seven languages."}


def textos(clave, lang):
    """(título, descripción) de una página en cualquier idioma."""
    te, de, ti, di = SEO[clave]
    if lang == "es":
        return te, de
    if lang == "en":
        return ti, di
    return lenguas.tr(lang, te, ti), lenguas.tr(lang, de, di)


def dicc(d, lang):
    """Un dict {es:…, en:…} en cualquier idioma."""
    if lang in d:
        return d[lang]
    return lenguas.estructura(d["es"], d["en"], lang, {"otro_url"})


def dom():
    return G["DOMINIO"]


def abs_url(clave, lang):
    return dom() + G["url"](clave, lang)


def _git(*a):
    try:
        return subprocess.run(["git", *a], cwd=G["RAIZ"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return ""


def _sin_datos(s):
    return re.sub(r"<!--datos-->.*?<!--/datos-->", "", s, flags=re.S)


_FECHAS = {}


def fechas(ruta, html_nuevo):
    """(creada, modificada) de un archivo del sitio, según git; si cambió y aún no se sube, hoy."""
    rel = os.path.relpath(ruta, G["RAIZ"])
    if rel not in _FECHAS:
        creada = (_git("log", "--diff-filter=A", "--follow", "--format=%cs", "--", rel).split() or [None])[-1]
        ultima = (_git("log", "-1", "--format=%cs", "--", rel).split() or [None])[0]
        _FECHAS[rel] = (creada, ultima)
    creada, ultima = _FECHAS[rel]
    hoy = datetime.date.today().isoformat()
    antes = _git("show", f"HEAD:{rel}")
    if not antes or _sin_datos(antes) != _sin_datos(html_nuevo):
        ultima = hoy
    return creada or hoy, ultima or hoy


def _meta(s, attr, nombre, valor):
    v = H.escape(valor, quote=True)
    pat = re.compile(r'(<meta %s="%s" content=")[^"]*(">)' % (attr, re.escape(nombre)))
    if pat.search(s):
        return pat.sub(lambda m: m.group(1) + v + m.group(2), s, count=1)
    return s.replace("</head>", f'<meta {attr}="{nombre}" content="{v}">\n</head>', 1)


def _renders(lang):
    f = os.path.join(G["SITIO"], "img", "renders.json" if lang == "es" else f"renders-{lang}.json")
    try:
        return json.load(open(f, encoding="utf-8"))
    except Exception:
        return {}


def imagenes(s, lang):
    """Imágenes de la página: [(url absoluta, título)], primero las de la galería en grande."""
    R, vistas, out = _renders(lang), set(), []
    for k in re.findall(r'data-foto="([^"]+)"', s):
        full = os.path.join(G["SITIO"], "img", f"{k}-full.jpg")
        u = f"/img/{k}-full.jpg" if os.path.exists(full) else f"/img/{k}-1600.webp"
        if u not in vistas:
            vistas.add(u)
            out.append((dom() + u, (R.get(k) or {}).get("titulo", "")))
    for src, alt in re.findall(r'<img[^>]*?src="(/img/[^"]+)"[^>]*?alt="([^"]*)"', s):
        if src.endswith(".svg") or src in vistas:
            continue
        vistas.add(src)
        out.append((dom() + src, H.unescape(alt)))
    return out


def hay(clave, lang):
    return G["hay"](clave, lang)


def grafo(s, clave, lang, creada, modificada):
    url = abs_url(clave, lang)
    titulo, desc = textos(clave, lang)
    nombre = re.split(r" · AURELIA-300$", titulo)[0]
    og = re.search(r'property="og:image" content="([^"]+)"', s)
    og = og.group(1) if og else dom() + "/img/tarjeta-aurelia.jpg"
    sitio = {"@type": "WebSite", "@id": dom() + "/#sitio", "url": dom() + "/", "name": "AURELIA-300",
             "alternateName": ["AURELIA 300", "Aurelia-300"], "description": dicc(SITIO_DESC, lang),
             "inLanguage": [LANG[l] for l in I.ORDEN], "publisher": {"@id": dom() + "/#ricardo"}}
    persona = {"@type": "Person", "@id": dom() + "/#ricardo", "name": "Ricardo López Reyero", "url": "https://capitaltorreon.com"}
    imagen = {"@type": "ImageObject", "@id": url + "#imagen", "url": og, "contentUrl": og, "width": 1200, "height": 630}
    pagina = {"@type": "ImageGallery" if clave in GALERIA else "WebPage", "@id": url + "#pagina", "url": url, "name": titulo,
              "description": desc, "inLanguage": LANG[lang], "isPartOf": {"@id": sitio["@id"]},
              "primaryImageOfPage": {"@id": imagen["@id"]}, "image": {"@id": imagen["@id"]},
              "author": {"@id": persona["@id"]}, "datePublished": creada, "dateModified": modificada}
    traducciones = [l for l in I.ORDEN if l != "es" and hay(clave, l)]
    if lang == "es":
        pagina["workTranslation"] = [{"@id": abs_url(clave, l) + "#pagina"} for l in traducciones]
    else:
        pagina["translationOfWork"] = {"@id": abs_url(clave, "es") + "#pagina"}
    nodos = [sitio, persona, imagen, pagina]
    if clave != "inicio":
        migas = {"@type": "BreadcrumbList", "@id": url + "#migas", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": dicc(MIGA, lang), "item": abs_url("inicio", lang)},
            {"@type": "ListItem", "position": 2, "name": G["P"][clave]["n_" + lang], "item": url}]}
        pagina["breadcrumb"] = {"@id": migas["@id"]}
        nodos.append(migas)
    if clave in ARTICULO:
        art = {"@type": ARTICULO[clave], "@id": url + "#articulo", "headline": nombre[:110], "description": desc,
               "inLanguage": LANG[lang], "author": {"@id": persona["@id"]}, "publisher": {"@id": persona["@id"]},
               "datePublished": creada, "dateModified": modificada, "image": og,
               "mainEntityOfPage": {"@id": pagina["@id"]}, "isPartOf": {"@id": sitio["@id"]},
               "about": {"@type": "Thing", "name": "AURELIA-300"}}
        if lang == "es":
            art["workTranslation"] = [{"@id": abs_url(clave, l) + "#articulo"} for l in traducciones]
        else:
            art["translationOfWork"] = {"@id": abs_url(clave, "es") + "#articulo"}
        pagina["mainEntity"] = {"@id": art["@id"]}
        nodos.append(art)
    if clave in GALERIA:
        fotos = [{"@type": "ImageObject", "contentUrl": u, "name": n or nombre, "creator": {"@id": persona["@id"]},
                  "creditText": "Ricardo López Reyero · AURELIA-300", "copyrightNotice": "© Ricardo López Reyero"}
                 for u, n in imagenes(s, lang) if "-full.jpg" in u]
        if fotos:
            pagina["associatedMedia"] = fotos
    if clave == "inicio":
        w = re.search(r'<video data-viaje[^>]*poster="([^"]+)"[^>]*aria-label="([^"]+)"', s)
        if w:
            corto = {"@type": "VideoObject", "@id": url + "#viaje", "name": dicc(EXTRA, lang)["viaje"],
                     "description": H.unescape(w.group(2)), "thumbnailUrl": dom() + w.group(1),
                     "contentUrl": dom() + re.search(r'<source src="(/video/viaje/[^"?]+1080\.mp4)', s).group(1),
                     "uploadDate": "2026-12-22", "duration": "PT2M", "inLanguage": LANG[lang],
                     "creator": {"@id": persona["@id"]}, "isPartOf": {"@id": pagina["@id"]}}
            nodos.append(corto)
        v = re.search(r'<video data-trailer[^>]*poster="([^"]+)"[^>]*aria-label="([^"]+)"', s)
        mp4 = re.search(r'<source src="(/video/aurelia-trailer[^"?]+)', s)
        if v and mp4:
            video = {"@type": "VideoObject", "@id": url + "#trailer",
                     "name": dicc(EXTRA, lang)["trailer"],
                     "description": H.unescape(v.group(2)), "thumbnailUrl": dom() + v.group(1), "contentUrl": dom() + mp4.group(1),
                     "uploadDate": "2026-12-13", "duration": "PT1M12S", "inLanguage": LANG[lang],
                     "creator": {"@id": persona["@id"]}, "isPartOf": {"@id": pagina["@id"]}}
            pagina["video"] = [{"@id": corto["@id"]}, {"@id": video["@id"]}] if w else {"@id": video["@id"]}
            nodos.append(video)
        pagina["about"] = {"@type": "Thing", "name": "AURELIA-300", "description": desc}
    if clave == "maqueta":
        nodos.append({"@type": "3DModel", "@id": url + "#maqueta",
                      "name": dicc(EXTRA, lang)["modelo"],
                      "creator": {"@id": persona["@id"]}, "isAccessibleForFree": True, "inLanguage": LANG[lang],
                      "encoding": [{"@type": "MediaObject", "contentUrl": dom() + "/imprimir/aurelia-300-1-500.3mf", "encodingFormat": "model/3mf"},
                                   {"@type": "MediaObject", "contentUrl": dom() + "/imprimir/aurelia-300-stl.zip", "encodingFormat": "application/zip"}]})
        pagina["mainEntity"] = {"@id": url + "#maqueta"}
    if clave == "preguntas":
        pagina["mainEntity"] = {"@id": url + "#preguntas"}
    return {"@context": "https://schema.org", "@graph": nodos}


def aplicar(s, clave, lang):
    titulo, desc = textos(clave, lang)
    s = re.sub(r"<title>.*?</title>", lambda m: f"<title>{H.escape(titulo, quote=False)}</title>", s, count=1, flags=re.S)
    s = _meta(s, "name", "description", desc)
    s = _meta(s, "property", "og:title", titulo)
    s = _meta(s, "property", "og:description", desc)
    s = _meta(s, "name", "twitter:title", titulo)
    s = _meta(s, "name", "twitter:description", desc)
    s = _meta(s, "property", "og:locale", LOCALE[lang])
    s = re.sub(r'<meta property="og:locale:alternate" content="[^"]*">\n?', "", s)
    otros = "".join(f'\n<meta property="og:locale:alternate" content="{LOCALE[l]}">' for l in I.ORDEN if l != lang and hay(clave, l))
    s = re.sub(r'(<meta property="og:locale" content="[^"]*">)', lambda m: m.group(1) + otros, s, count=1)
    s = re.sub(r'(<link rel="canonical" href=")[^"]*(">)', lambda m: m.group(1) + abs_url(clave, lang) + m.group(2), s, count=1)
    s = _meta(s, "property", "og:url", abs_url(clave, lang))
    # el JSON-LD viejo (suelto) se va; el de preguntas (id="faq") se queda
    s = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", s, flags=re.S)
    if "<!--datos-->" not in s:
        s = s.replace("</head>", "<!--datos-->\n<!--/datos-->\n</head>", 1)
    ruta = os.path.join(G["SITIO"], G["P"][clave]["f_" + lang])
    creada, modificada = fechas(ruta, s)
    ld = json.dumps(grafo(s, clave, lang, creada, modificada), ensure_ascii=False, separators=(",", ":"))
    s = re.sub(r"<!--datos-->.*?<!--/datos-->", lambda m: f'<!--datos-->\n<script type="application/ld+json">{ld}</script>\n<!--/datos-->', s, count=1, flags=re.S)
    _PAGINAS_LISTAS[(clave, lang)] = (modificada, imagenes(s, lang))
    return s


_PAGINAS_LISTAS = {}


def sitemap():
    x = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<!-- RLR · AURELIA-300 · Ricardo López Reyero · lo genera herramientas/paginas.py -->',
         '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for clave in G["ORDEN"]:
        hechas = [l for l in I.ORDEN if (clave, l) in _PAGINAS_LISTAS]
        for lang in hechas:
            mod, imgs = _PAGINAS_LISTAS[(clave, lang)]
            x.append("  <url>")
            x.append(f"    <loc>{abs_url(clave, lang)}</loc>")
            x.append(f"    <lastmod>{mod}</lastmod>")
            for l in hechas:
                x.append(f'    <xhtml:link rel="alternate" hreflang="{I.IDIOMAS[l][3]}" href="{abs_url(clave, l)}"/>')
            x.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{abs_url(clave, "es")}"/>')
            for u, _n in imgs[:200]:
                x.append(f"    <image:image><image:loc>{H.escape(u)}</image:loc></image:image>")
            x.append("  </url>")
    x.append("</urlset>")
    open(os.path.join(G["SITIO"], "sitemap.xml"), "w", encoding="utf-8").write("\n".join(x) + "\n")


def robots():
    open(os.path.join(G["SITIO"], "robots.txt"), "w", encoding="utf-8").write(
        "# RLR · AURELIA-300 · Ricardo López Reyero\n"
        "# Todo el sitio, en sus siete idiomas, está abierto a los buscadores.\n"
        "User-agent: *\nAllow: /\n\n"
        f"Sitemap: {dom()}/sitemap.xml\n")


def llms():
    L = ["# AURELIA-300", "",
         "> La aeronave interplanetaria Tierra–Marte · The Earth–Mars interplanetary aircraft. "
         "Diseño conceptual de Ricardo López Reyero (diciembre de 2026), publicado en español, inglés, portugués, francés, alemán, japonés y chino. "
         "A conceptual design by Ricardo López Reyero (December 2026), published in Spanish, English, Portuguese, French, German, Japanese and Chinese.", "",
         "Un ala volante de 120 m que lleva 300 pasajeros y 41 tripulantes de la Tierra a Marte en unos dos días, acelerando a 1 g. "
         "A 120 m flying wing that carries 300 passengers and 41 crew from Earth to Mars in about two days, accelerating at 1 g.", "",
         "## Español", ""]
    for clave in G["ORDEN"]:
        L.append(f"- [{SEO[clave][0]}]({abs_url(clave, 'es')}): {SEO[clave][1]}")
    for lang in I.ORDEN[1:]:
        claves = [c for c in G["ORDEN"] if (c, lang) in _PAGINAS_LISTAS]
        if not claves:
            continue
        L += ["", f"## {I.IDIOMAS[lang][0]}", ""]
        for clave in claves:
            t, d = textos(clave, lang)
            L.append(f"- [{t}]({abs_url(clave, lang)}): {d}")
    L += ["", "## Archivos · Files", "",
          f"- [Documento original (PDF, español)]({dom()}/AURELIA-300.pdf)"]
    for lang in I.ORDEN[1:]:
        if os.path.exists(os.path.join(G["SITIO"], f"AURELIA-300-{lang}.pdf")):
            L.append(f"- [PDF · {I.IDIOMAS[lang][0]}]({dom()}/AURELIA-300-{lang}.pdf)")
    L += [f"- [Maqueta 1:500 · 1:500 model (3MF)]({dom()}/imprimir/aurelia-300-1-500.3mf)",
          f"- [Sitemap]({dom()}/sitemap.xml)", ""]
    open(os.path.join(G["SITIO"], "llms.txt"), "w", encoding="utf-8").write("\n".join(L))


NO_ENCONTRADA = {
    "es": dict(t="Página no encontrada · AURELIA-300", h1="Esta página no existe", p="La liga puede estar mal escrita o la página cambió de lugar. Todo el proyecto sigue aquí:",
               ir="Ir al inicio", mapa="Ver todas las páginas", otro="Read in English", otro_url="/en/"),
    "en": dict(t="Page not found · AURELIA-300", h1="This page doesn’t exist", p="The link may be mistyped or the page may have moved. The whole project is still here:",
               ir="Go to the home page", mapa="See every page", otro="Leer en español", otro_url="/"),
}


def paginas_404():
    for lang in I.ORDEN:
        ruta = "404.html" if lang == "es" else f"{lang}/404.html"
        if lang not in ("es", "en") and not any((c, lang) in _PAGINAS_LISTAS for c in G["ORDEN"]):
            continue
        t = dict(dicc(NO_ENCONTRADA, lang))
        if lang not in ("es", "en"):
            t["otro"], t["otro_url"] = "Español", "/"
        ligas = "\n".join(f'      <li><a href="{G["url"](c, lang)}">{G["P"][c]["n_" + lang]}</a></li>' for c in G["ORDEN"])
        doc = f'''<!DOCTYPE html>
<!-- RLR · AURELIA-300 · Ricardo López Reyero -->
<html lang="{LANG[lang]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{t['t']}</title>
<meta name="robots" content="noindex">
<meta name="theme-color" content="#050607">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/estilos.css">
</head>
<body>
{G["barra"]("inicio", lang)}
<main id="inicio">
<section class="seccion oscura">
  <div class="ancho">
    <p class="ceja">404</p>
    <h1>{t['h1']}</h1>
    <p class="lede chico">{t['p']}</p>
    <p><a class="boton" href="{G["url"]("inicio", lang)}">{t['ir']}</a> <a class="boton sec" href="{t['otro_url']}" hreflang="{"en" if lang == "es" else "es"}">{t['otro']}</a></p>
    <h2 class="sub">{t['mapa']}</h2>
    <ul class="lista">
{ligas}
    </ul>
  </div>
</section>
</main>
{G["pie"]("inicio", lang)}
<script src="/sitio.js" defer></script>
</body>
</html>
'''
        open(os.path.join(G["SITIO"], ruta), "w", encoding="utf-8").write(doc)


def worker_rutas():
    """Las rutas de página pasan primero por el Worker (idioma, 301 a la forma limpia); el resto va directo."""
    # Cloudflare acepta hasta 100 reglas: cada idioma va con un comodín (/pt/*) y el español página por página.
    rutas = ["/video/*"]
    for lang in I.ORDEN[1:]:
        rutas += [f"/{lang}", f"/{lang}/*"]
    for clave in G["ORDEN"]:
        r = G["P"][clave]["es"]
        rutas += [r, "/" + G["P"][clave]["f_es"]] + ([r + "/"] if r != "/" else [])
    f = os.path.join(G["RAIZ"], "wrangler.jsonc")
    s = open(f, encoding="utf-8").read()
    s = re.sub(r'"run_worker_first": \[[^\]]*\]', '"run_worker_first": ' + json.dumps(list(dict.fromkeys(rutas)), ensure_ascii=False), s, count=1)
    s = re.sub(r'"not_found_handling": "[^"]*"', '"not_found_handling": "404-page"', s, count=1)
    open(f, "w", encoding="utf-8").write(s)


def extras():
    sitemap()
    robots()
    llms()
    paginas_404()
    worker_rutas()
    open(os.path.join(G["SITIO"], f"{INDEXNOW}.txt"), "w").write(INDEXNOW)
