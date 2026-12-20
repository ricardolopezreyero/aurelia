# RLR · AURELIA-300 — traducción en tres capas a portugués, francés, alemán, japonés y chino · Ricardo López Reyero
#
#   ~/.config/puente-ia/venv/bin/python herramientas/traducir.py            # todo lo que falte
#   … traducir.py --idiomas pt,fr --capas 1,2,3 --lotes nave,mision
#
# Capa 1 · DeepSeek traduce desde el español (con el inglés al lado como referencia).
# Capa 2 · Claude revisa contra el original y corrige.
# Capa 3 · ChatGPT hace la última revisión.
# Antes de las páginas, las tres capas acuerdan un glosario por idioma, que luego se usa en todo.
#
# Las llaves no pasan por aquí: todo va por el puente privado (sl-puente-ia), que las lee de
# la bóveda de Cloudflare. La memoria vive en herramientas/i18n/<idioma>.json, por pieza: si
# el español no cambia, no se vuelve a traducir ni a pagar. Si cambia una frase, solo esa pasa
# otra vez por las tres capas.
import argparse, concurrent.futures as cf, json, os, re, sys, threading, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import segmentos as S
import idiomas as I
import lenguas

_RLR = "Ricardo López Reyero"
RAIZ = os.path.dirname(AQUI)
SITIO = os.path.join(RAIZ, "sitio")
I18N = os.path.join(AQUI, "i18n")
CONF = os.path.expanduser("~/.config/puente-ia")

MODELOS = {1: "deepseek-v4-pro", 2: "claude-opus-5-5", 3: "gpt-6.3-astra"}
NOMBRE_CAPA = {1: "DeepSeek", 2: "Claude", 3: "ChatGPT"}

ESTILO = {
    "pt": "Brazilian Portuguese (pt-BR). Natural Brazilian usage and spelling. Address the reader with «você» only if the Spanish addresses the reader. Decimal comma and thousands dot (2,1 dias · 1.350 t). Quotes “…”.",
    "fr": "French (France). Follow French typography: non-breaking space (U+00A0) before : ; ? ! and inside « … »; decimal comma and thin non-breaking space for thousands (2,1 jours · 1 350 t). Use «vous» when the reader is addressed.",
    "de": "German (Germany). Address the reader with «Sie» when the Spanish addresses the reader; prefer neutral constructions. Decimal comma and thousands dot (2,1 Tage · 1.350 t). Quotes „…“. Correct compound nouns and capitalization.",
    "ja": "Japanese. Polite です/ます style, clear and natural for an educated general reader of a science/engineering concept site (like a good popular-science magazine). Use Japanese punctuation 。、「」, Arabic numerals, metric units as in the source (1 g, km/h, t → トン where it reads better in running text, keep symbols in tables). Katakana for established loanwords only.",
    "zh": "Simplified Chinese (zh-Hans, mainland China). Clear, natural written Chinese for an educated general reader of a science/engineering concept site. Chinese punctuation （，。：“”）, Arabic numerals, metric units as in the source.",
}

REGLAS = """You are translating the website of AURELIA-300, a conceptual design by Ricardo López Reyero (December 2026): a 120 m flying wing that carries 300 passengers and 41 crew from Earth to Mars in about two days, accelerating at 1 g with pulsed fusion engines. The tone is sober, clear and exact: short sentences, no hype, no added adjectives. What is a design target or does not exist yet is said plainly; keep that honesty.

Hard rules for every piece:
1. Translate the MEANING of the Spanish source. The English version is a reviewed reference translation: use it to resolve ambiguity, but translate from the Spanish.
2. Keep every HTML tag exactly as it is (same tags, same order, same attributes). Only translate the human-readable text between tags and the values of title=, alt=, aria-label= and download= attributes. Keep entities such as &nbsp; and &amp;.
3. Keep all numbers and values identical; only adapt the number format, quotes and punctuation to the target language as stated in the style line (Japanese and Chinese may use 万/億/亿 for large numbers when that is the natural way; the value must not change). Keep units (g, km, km/h, t, MW, GW, TW, K, mm…) and product names: AURELIA-300, IMA, Midjourney, NASA, Jost, Blender.
4. Leading/trailing spaces of fragments that are glued to numbers in code are significant: keep a leading or trailing space when the target language needs it there, drop it when it does not (Japanese/Chinese usually do not).
5. For download= file names keep the date and extension exactly («… · 2026-12-13 15h44.mp4»).
6. Never write «schools»; this project is about a spacecraft.
7. Use the glossary terms consistently on every page."""


# ------------------------------------------------------------------ fuentes
def ordenadas(html):
    return [(p[1].strip(), p[2]) for p in S.partir(html) if p[0] == "pieza"]


def lotes_paginas():
    import paginas as P
    lotes = []
    for c in P.ORDEN:
        es = ordenadas(open(os.path.join(SITIO, P.P[c]["f_es"]), encoding="utf-8").read())
        en = ordenadas(open(os.path.join(SITIO, P.P[c]["f_en"]), encoding="utf-8").read())
        par = len(es) == len(en)
        vistos, piezas = set(), []
        for i, (t, tipo) in enumerate(es):
            k = lenguas.clave_en_pagina(c, t, S.clave)
            if k in vistos:
                continue
            vistos.add(k)
            piezas.append(dict(k=k, es=t, en=en[i][0] if par else "", tipo=tipo))
        lotes.append(dict(lote=c, titulo=f'{P.P[c]["n_es"]} / {P.P[c]["n_en"]}', piezas=piezas))
    return lotes


def _pares(a, b, salida, nota):
    """Recorre dos estructuras iguales (es, en) y junta los textos."""
    if isinstance(a, str) and isinstance(b, str):
        if re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ¿]", a) and not a.startswith(("/", "http")) and not re.fullmatch(r"[a-z]{2}", a):
            salida.append((a, b, nota))
    elif isinstance(a, dict) and isinstance(b, dict):
        for k in a:
            if k in b:
                _pares(a[k], b[k], salida, nota)
    elif isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == len(b):
        for x, y in zip(a, b):
            _pares(x, y, salida, nota)


def lote_interfaz():
    """Textos fuera de las páginas: menú y pie, títulos para buscadores, la app, diagramas, imágenes, tráiler."""
    import paginas as P, seo, trailer_textos as TT
    pares = []
    _pares(P.T["es"], P.T["en"], pares, "menu, footer and navigation labels")
    for c in P.ORDEN:
        pares.append((P.P[c]["n_es"], P.P[c]["n_en"], "page name in menus and breadcrumbs"))
    for c, (te, de, ti, di) in seo.SEO.items():
        pares.append((te, ti, "HTML <title> for search engines: keep under ~60 characters, keep « · AURELIA-300» endings"))
        pares.append((de, di, "meta description for search engines: about 140–160 characters"))
    _pares(seo.SITIO_DESC["es"], seo.SITIO_DESC["en"], pares, "site description for search engines (the site is available in several languages: say so naturally, without listing them)")
    _pares(seo.NO_ENCONTRADA["es"], seo.NO_ENCONTRADA["en"], pares, "404 page")
    for ruta, q in (("sitio/sitio.js", '"'), ("sitio/visor.js", '"'), ("web/src/visor.js", "'")):
        cod = open(os.path.join(RAIZ, ruta), encoding="utf-8").read()
        patron = r'T\({q}((?:[^{q}\\]|\\.)*){q},\s*{q}((?:[^{q}\\]|\\.)*){q}\)'.format(q=q)
        for linea in cod.splitlines():
            for m in re.finditer(patron, linea):
                a, b = (json.loads('"' + x.replace("\\'", "'") + '"') for x in (m.group(1), m.group(2)))
                pares.append((a, b, "string inside JavaScript; it is glued to numbers like this: " + linea.strip()[:220]))
    for a, b in json.load(open(os.path.join(I18N, "svg_en.json"), encoding="utf-8")).items():
        pares.append((a, b, "label inside a technical diagram (SVG): must stay as short as the Spanish/English; no line breaks"))
    for nombre in ("renders", "interiores"):
        a = json.load(open(os.path.join(SITIO, "img", nombre + ".json"), encoding="utf-8"))
        b = json.load(open(os.path.join(SITIO, "img", nombre + "-en.json"), encoding="utf-8"))
        for k, v in a.items():
            if isinstance(v, dict) and v.get("titulo") and isinstance(b.get(k), dict):
                pares.append((v["titulo"], b[k]["titulo"], "image title in the gallery viewer"))
    _pares(TT.ES, TT.EN, pares, "on-screen titles of the trailer video: short, punchy, same length or shorter")
    _pares(seo.EXTRA["es"], seo.EXTRA["en"], pares, "short name or subtitle shown on the share card image")
    vistos, piezas = set(), []
    for es, en, nota in pares:
        k = S.clave(es)
        if k in vistos or not es.strip():
            continue
        if (es in P.P and es != "inicio") or re.fullmatch(r"[a-z-]+#[a-z-]+", es) or es.startswith("__"):
            continue                       # claves de página del pie, no textos
        vistos.add(k)
        piezas.append(dict(k=k, es=es.strip(), en=en.strip(), tipo="interfaz", nota=nota))
    return dict(lote="interfaz", titulo="Interface, search-engine texts, app strings, diagram labels, video titles", piezas=piezas)


DOC_MD = os.path.join(I18N, "AURELIA-300-en.md")


def unidades_documento(md):
    """Los textos traducibles del documento (en el orden del texto): título, secciones, párrafos,
    elementos de lista, celdas de tabla, fecha y nota. Los bloques ``` (prompts) se quedan tal cual."""
    out, lineas, i = [], md.splitlines(), 0
    while i < len(lineas):
        l = lineas[i].rstrip()
        if not l.strip() or (l.startswith("<!--") and l.endswith("-->")) or l.startswith("{widths:"):
            i += 1
            continue
        if l.startswith("```"):
            i += 1
            while not lineas[i].startswith("```"):
                i += 1
            i += 1
            continue
        if l.startswith("# ") or l.startswith("## "):
            out.append(l.split(" ", 1)[1])
        elif l.startswith("{meta:"):
            out += [x.strip() for x in l[6:-1].split("|")]
        elif l.startswith("{note:"):
            out.append(l[6:-1].strip())
        elif l.startswith("|"):
            celdas = [c.strip() for c in l.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-{3,}:?", c) for c in celdas):
                out += [c for c in celdas if c]
        elif re.match(r"^(\d+\.|-)\s+", l):
            out.append(re.sub(r"^(\d+\.|-)\s+", "", l))
        else:
            para = [l]
            while i + 1 < len(lineas) and lineas[i + 1].strip() and not re.match(r"^(#|\||-\s|\d+\.\s|```|\{)", lineas[i + 1]):
                i += 1
                para.append(lineas[i].strip())
            out.append(" ".join(para))
        i += 1
    return out


def lote_documento():
    """El documento original (PDF). Se traduce desde su versión en inglés, ya revisada."""
    vistos, piezas = set(), []
    for t in unidades_documento(open(DOC_MD, encoding="utf-8").read()):
        k = S.clave("doc:" + t)
        if k in vistos or not re.search(r"[A-Za-z]", t) or t == "Ricardo López Reyero":
            continue
        vistos.add(k)
        piezas.append(dict(k=k, es=t, en=t, tipo="texto",
                           nota="Source is the reviewed English translation of the original Spanish document (a printed PDF). "
                                "Translate from it. Keep **bold** markers around the same idea. Table cells must stay short."))
    for t in ("Page {n} of {total}", "English translation of the original Spanish document (6 December 2026): concept, mission profile, propulsion, shape, materials, colors, interior, systems and passenger experience of a conceptual Earth–Mars spacecraft.",
              "spacecraft, Mars, flying wing, interplanetary, concept design"):
        piezas.append(dict(k=S.clave("doc:" + t), es=t, en=t, tipo="texto",
                           nota="PDF metadata or page footer; keep {n} and {total} exactly. The PDF is a translation made from the English version."))
    return dict(lote="documento", titulo="AURELIA-300 — the original design document (PDF)", piezas=piezas)


def todos_los_lotes():
    if DOCUMENTO:
        return [lote_documento()]
    return [lote_interfaz()] + lotes_paginas()


# ------------------------------------------------------------------ memoria
_cand = threading.Lock()


DOCUMENTO = "--documento" in sys.argv     # el PDF lleva su propia memoria: i18n/<lang>-documento.json


def _ruta(lang):
    return os.path.join(I18N, lang + ("-documento" if DOCUMENTO else "") + ".json")


def memoria(lang):
    ruta = _ruta(lang)
    if os.path.exists(ruta):
        return json.load(open(ruta, encoding="utf-8"))
    mem = {"_autor": _RLR, "idioma": lang, "glosario": {}, "piezas": {}}
    base = os.path.join(I18N, lang + ".json")
    if DOCUMENTO and os.path.exists(base):        # el mismo glosario que el sitio
        mem["glosario"] = json.load(open(base, encoding="utf-8")).get("glosario", {})
    return mem


def guardar(lang, mem):
    with _cand:
        ruta = _ruta(lang)
        tmp = ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(mem, fh, ensure_ascii=False, indent=1, sort_keys=True)
        os.replace(tmp, ruta)


def final(entrada):
    return entrada.get("c3") or entrada.get("c2") or entrada.get("c1")


# ------------------------------------------------------------------ llamadas
def _puente():
    return open(os.path.join(CONF, "url")).read().strip(), open(os.path.join(CONF, "token")).read().strip()


GASTO = {1: [0, 0], 2: [0, 0], 3: [0, 0]}
PRECIO = {1: (0.6, 2.2), 2: (4.0, 20.0), 3: (8.0, 40.0)}     # USD por millón (entrada, salida); DeepSeek aproximado


def _json(texto):
    texto = texto.strip()
    texto = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto)
    i, j = texto.find("{"), texto.rfind("}")
    return json.loads(texto[i:j + 1])


def llamar(capa, sistema, usuario, intentos=4):
    url, token = _puente()
    for n in range(intentos):
        try:
            if capa == 1:
                from openai import OpenAI
                cli = OpenAI(base_url=url + "/deepseek", api_key="puente", default_headers={"x-puente-token": token}, timeout=900)
                r = cli.chat.completions.create(model=MODELOS[1], response_format={"type": "json_object"},
                                                messages=[{"role": "system", "content": sistema}, {"role": "user", "content": usuario}])
                GASTO[1][0] += r.usage.prompt_tokens; GASTO[1][1] += r.usage.completion_tokens
                return _json(r.choices[0].message.content)
            if capa == 2:
                import anthropic
                cli = anthropic.Anthropic(base_url=url + "/anthropic", api_key="puente", default_headers={"x-puente-token": token},
                                          timeout=1800, max_retries=3)
                with cli.beta.messages.stream(model=MODELOS[2], max_tokens=64000, system=sistema,
                                              thinking={"type": "adaptive"}, output_config={"effort": "high"},
                                              betas=["server-side-fallback-2026-07-01"], extra_body={"fallbacks": "default"},
                                              messages=[{"role": "user", "content": usuario}]) as st:
                    m = st.get_final_message()
                if m.stop_reason == "refusal":
                    raise RuntimeError("Claude se negó: " + str(getattr(m, "stop_details", "")))
                if m.stop_reason == "max_tokens":
                    raise RuntimeError("Claude se quedó sin espacio de salida")
                GASTO[2][0] += m.usage.input_tokens; GASTO[2][1] += m.usage.output_tokens
                return _json("".join(b.text for b in m.content if b.type == "text"))
            from openai import OpenAI
            cli = OpenAI(base_url=url + "/openai/v1", api_key="puente", default_headers={"x-puente-token": token}, timeout=1800)
            r = cli.chat.completions.create(model=MODELOS[3], response_format={"type": "json_object"}, reasoning_effort="high",
                                            messages=[{"role": "system", "content": sistema}, {"role": "user", "content": usuario}])
            GASTO[3][0] += r.usage.prompt_tokens; GASTO[3][1] += r.usage.completion_tokens
            return _json(r.choices[0].message.content)
        except Exception as e:  # noqa: BLE001
            print(f"   · {NOMBRE_CAPA[capa]} intento {n + 1}: {type(e).__name__}: {str(e)[:200]}", flush=True)
            time.sleep(8 * (n + 1))
    raise RuntimeError(f"{NOMBRE_CAPA[capa]} no respondió")


# ------------------------------------------------------------------ validación
ETQ = re.compile(r"<\s*(/?)\s*([a-zA-Z0-9]+)([^>]*)>")
ATR_LIBRES = re.compile(r'\s(title|alt|aria-label|download)="[^"]*"')


def esqueleto(t):
    return [(m.group(1), m.group(2).lower(), ATR_LIBRES.sub("", m.group(3)).strip()) for m in ETQ.finditer(t)]


def valida(es, tr, tipo, lang=""):
    if not isinstance(tr, str) or not tr.strip():
        return "vacía"
    if esqueleto(es) != esqueleto(tr):
        return "cambió las etiquetas"
    if tipo == "atributo" and ('"' in tr or "<" in tr):
        return "comillas o etiquetas en un atributo"
    if lang in ("ja", "zh"):
        return None          # 15亿, 百万分之五…: las cifras se escriben a su manera; las revisan las capas 2 y 3
    num = lambda s: sorted(re.findall(r"\d+", re.sub(r"\d{4}-\d{2}-\d{2} \d{2}h\d{2}", "", re.sub(r"<[^>]+>", "", s))))
    a, b = num(es), num(tr)
    if a != b:
        # Todo número del español tiene que seguir ahí (se vale escribir con cifras lo que el español dice
        # con letra, «seis» → 6). Un cambio de formato (1,350 → 1.350 o 1 350) parte distinto los números:
        # por eso también se comparan las cifras pegadas.
        from collections import Counter
        faltan = Counter(a) - Counter(b)
        if faltan and not (Counter("".join(a)) - Counter("".join(b))) == Counter():
            return f"números distintos {a[:6]} → {b[:6]}"
    return None


# ------------------------------------------------------------------ glosario
def glosario(lang, mem, capas):
    guia = open(os.path.join(I18N, "GUIA.md"), encoding="utf-8").read()
    terminos = guia.split("## Glosario", 1)[1]
    g = mem.setdefault("glosario", {})
    nombre = I.IDIOMAS[lang][0]
    for capa in capas:
        if g.get(f"c{capa}"):
            continue
        previo = g.get(f"c{capa - 1}") if capa > 1 else None
        sis = REGLAS + "\n\nTarget language: " + ESTILO[lang]
        if capa == 1:
            usu = (f"Build the {nombre} glossary for this project. For each Spanish term (with its English equivalent) give the {nombre} term "
                   f"to use consistently on the whole site. Return JSON: {{\"terminos\": {{\"<spanish term>\": \"<{nombre} term>\"}}, "
                   f"\"notas\": \"<short style notes for this language: register, how to address the reader, number format>\"}}.\n\n" + terminos)
        else:
            usu = (f"Review this {nombre} glossary for the project (layer {capa} of 3: you are the {'second' if capa == 2 else 'final'} reviewer). "
                   f"Fix any term that is wrong, unnatural, or inconsistent for a native {nombre} reader of a serious science/engineering site. "
                   f"Return the COMPLETE corrected glossary as JSON with the same shape: {{\"terminos\": {{...}}, \"notas\": \"...\"}}.\n\n"
                   f"Source terms (Spanish = English):\n{terminos}\n\nCurrent glossary:\n" + json.dumps(previo, ensure_ascii=False, indent=1))
        r = llamar(capa, sis, usu)
        if not r.get("terminos"):
            raise RuntimeError("glosario vacío")
        g[f"c{capa}"] = r
        guardar(lang, mem)
        print(f"  {lang} · glosario · capa {capa} ({NOMBRE_CAPA[capa]}) · {len(r['terminos'])} términos", flush=True)
    return g.get("c3") or g.get("c2") or g.get("c1")


# ------------------------------------------------------------------ capas
def trozos(piezas, maximo=9000, max_n=90):
    grupo, n = [], 0
    for p in piezas:
        if grupo and (n + len(p["es"]) > maximo or len(grupo) >= max_n):
            yield grupo
            grupo, n = [], 0
        grupo.append(p)
        n += len(p["es"])
    if grupo:
        yield grupo


def capa_1(lang, lote, mem, glos):
    piezas = mem["piezas"]
    pend = [p for p in lote["piezas"] if not (piezas.get(p["k"], {}).get("c1"))]
    if not pend:
        return 0
    sis = REGLAS + "\n\nTarget language: " + ESTILO[lang] + "\n\nGlossary and notes:\n" + json.dumps(glos, ensure_ascii=False)
    hechas = 0
    for grupo in trozos(pend):
        datos = [dict(id=p["k"], es=p["es"], en=p["en"], **({"note": p["nota"]} if p.get("nota") else {}),
                      **({"kind": "attribute value"} if p["tipo"] == "atributo" else {})) for p in grupo]
        usu = (f"Page: «{lote['titulo']}». Translate each piece into {I.IDIOMAS[lang][0]}. The pieces are in reading order, so use the "
               f"neighbours as context. Return JSON {{\"<id>\": \"<translation>\"}} with every id.\n\n" + json.dumps(datos, ensure_ascii=False, indent=0))
        for intento in range(3):
            r = llamar(1, sis, usu)
            malas = []
            for p in grupo:
                t = r.get(p["k"])
                err = valida(p["es"], t, p["tipo"], lang)
                if err:
                    malas.append((p, err))
                    continue
                piezas.setdefault(p["k"], {})["es"] = p["es"]
                piezas[p["k"]]["c1"] = t
                hechas += 1
            guardar(lang, mem)
            if not malas:
                break
            grupo = [p for p, _ in malas]
            datos = [dict(id=p["k"], es=p["es"], en=p["en"], problem=e) for p, e in malas]
            usu = (f"Page: «{lote['titulo']}». These pieces came back with a problem (see «problem»). Translate them again into "
                   f"{I.IDIOMAS[lang][0]} following the rules exactly. Return JSON {{\"<id>\": \"<translation>\"}}.\n\n" + json.dumps(datos, ensure_ascii=False, indent=0))
        else:
            for p, e in malas:
                print(f"   ! {lang} {lote['lote']} · sin traducir ({e}): {p['es'][:80]}", flush=True)
    return hechas


def capa_revision(capa, lang, lote, mem, glos):
    """Capas 2 y 3: revisan el lote completo y devuelven solo las correcciones."""
    piezas = mem["piezas"]
    previa = f"c{capa - 1}"
    actual = f"c{capa}"
    todas = [p for p in lote["piezas"] if piezas.get(p["k"], {}).get(previa)]
    pend = [p for p in todas if not piezas[p["k"]].get(actual)]
    if not pend:
        return 0, 0
    sis = REGLAS + "\n\nTarget language: " + ESTILO[lang] + "\n\nGlossary and notes:\n" + json.dumps(glos, ensure_ascii=False)
    quien = "second" if capa == 2 else "third and final"
    cambios = 0
    for grupo in trozos(pend, maximo=40000, max_n=400):
        datos = [dict(id=p["k"], es=p["es"], en=p["en"], draft=piezas[p["k"]][previa], **({"note": p["nota"]} if p.get("nota") else {}),
                      **({"kind": "attribute value"} if p["tipo"] == "atributo" else {})) for p in grupo]
        usu = (f"You are the {quien} reviewer of the {I.IDIOMAS[lang][0]} translation of the page «{lote['titulo']}» (layer {capa} of 3). "
               f"Each piece has the Spanish source (es), the English reference (en) and the current {I.IDIOMAS[lang][0]} draft. "
               f"Read the whole page as a native {I.IDIOMAS[lang][0]} editor with technical knowledge. Correct every draft that has a "
               f"mistranslation, a wrong or changed number or unit, an omission or addition, awkward or unnatural phrasing, wrong terminology, "
               f"inconsistency with the glossary or with other pieces, wrong punctuation/number format for the language, or broken HTML. "
               f"Do not change drafts that are already correct and natural just to reword them.\n\n"
               f"Return JSON: {{\"cambios\": {{\"<id>\": \"<corrected full piece>\"}}, \"resumen\": \"<one line: what kinds of things you fixed>\"}}. "
               f"Include only the pieces you change; an empty object if none.\n\n" + json.dumps(datos, ensure_ascii=False, indent=0))
        r = llamar(capa, sis, usu)
        cam = r.get("cambios") or {}
        for p in grupo:
            e = piezas[p["k"]]
            t = cam.get(p["k"])
            if t is not None and t != e[previa]:
                err = valida(p["es"], t, p["tipo"], lang)
                if err:
                    print(f"   ! {lang} {lote['lote']} · capa {capa} rechazada ({err}): {p['es'][:60]}", flush=True)
                    t = None
            if t is not None and t != e[previa]:
                e[actual] = t
                e.setdefault("cambios", []).append(capa)
                cambios += 1
            else:
                e[actual] = e[previa]
        mem.setdefault("resumenes", {}).setdefault(lote["lote"], {})[actual] = r.get("resumen", "")
        guardar(lang, mem)
    return len(pend), cambios


# ------------------------------------------------------------------ capa 2 sin la API (Claude en Claude Code)
# Si la cuenta de la API de Claude no tiene saldo, la misma revisión la hace Claude Opus 5.5 desde Claude Code:
#   traducir.py --exportar 2 DIR   → un archivo por trozo, con las mismas instrucciones que recibiría la API
#   (Claude escribe DIR/<trozo>.respuesta.json con {"cambios": {...}, "resumen": "..."})
#   traducir.py --importar 2 DIR   → valida y guarda igual que capa_revision()
def _instrucciones(capa, lang, lote):
    quien = "second" if capa == 2 else "third and final"
    return (f"You are the {quien} reviewer of the {I.IDIOMAS[lang][0]} translation of the page «{lote['titulo']}» (layer {capa} of 3). "
            f"Each piece has the Spanish source (es), the English reference (en) and the current {I.IDIOMAS[lang][0]} draft. "
            f"Read the whole page as a native {I.IDIOMAS[lang][0]} editor with technical knowledge. Correct every draft that has a "
            f"mistranslation, a wrong or changed number or unit, an omission or addition, awkward or unnatural phrasing, wrong terminology, "
            f"inconsistency with the glossary or with other pieces, wrong punctuation/number format for the language, or broken HTML. "
            f"Do not change drafts that are already correct and natural just to reword them.\n\n"
            f"Return JSON: {{\"cambios\": {{\"<id>\": \"<corrected full piece>\"}}, \"resumen\": \"<one line: what kinds of things you fixed>\"}}. "
            f"Include only the pieces you change; an empty object if none.")


def exportar(capa, lotes, langs, dir_):
    os.makedirs(dir_, exist_ok=True)
    n = 0
    for lang in langs:
        mem = memoria(lang)
        glos = (mem.get("glosario") or {})
        glos = glos.get("c3") or glos.get("c2") or glos.get("c1")
        piezas = mem["piezas"]
        for lote in lotes:
            pend = [p for p in lote["piezas"] if piezas.get(p["k"], {}).get(f"c{capa - 1}") and not piezas[p["k"]].get(f"c{capa}")]
            for i, grupo in enumerate(trozos(pend, maximo=14000, max_n=120)):
                datos = [dict(id=p["k"], es=p["es"], en=p["en"], draft=piezas[p["k"]][f"c{capa - 1}"], **({"note": p["nota"]} if p.get("nota") else {}),
                              **({"kind": "attribute value"} if p["tipo"] == "atributo" else {})) for p in grupo]
                json.dump(dict(idioma=lang, lote=lote["lote"], capa=capa,
                               sistema=REGLAS + "\n\nTarget language: " + ESTILO[lang] + "\n\nGlossary and notes:\n" + json.dumps(glos, ensure_ascii=False),
                               instrucciones=_instrucciones(capa, lang, lote), piezas=datos),
                          open(os.path.join(dir_, f"{lang}-{lote['lote']}-{i + 1:02d}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                n += 1
    print(f"{n} trozos en {dir_}")


def importar(capa, lotes, dir_):
    por_lote = {l["lote"]: {p["k"]: p for p in l["piezas"]} for l in lotes}
    mems, hechos, cambios, faltan = {}, 0, 0, []
    for f in sorted(os.listdir(dir_)):
        if not f.endswith(".json") or f.endswith(".respuesta.json"):
            continue
        t = json.load(open(os.path.join(dir_, f), encoding="utf-8"))
        rf = os.path.join(dir_, f[:-5] + ".respuesta.json")
        if not os.path.exists(rf):
            faltan.append(f)
            continue
        r = json.load(open(rf, encoding="utf-8"))
        lang = t["idioma"]
        mem = mems.setdefault(lang, memoria(lang))
        cam = r.get("cambios") or {}
        for d in t["piezas"]:
            p = por_lote[t["lote"]].get(d["id"])
            e = mem["piezas"].get(d["id"])
            if not p or not e or e.get(f"c{capa}"):
                continue
            previa = e[f"c{capa - 1}"]
            nuevo = cam.get(d["id"])
            if nuevo is not None and nuevo != previa:
                err = valida(p["es"], nuevo, p["tipo"], lang)
                if err:
                    print(f"   ! {lang} {t['lote']} · capa {capa} rechazada ({err}): {p['es'][:60]}")
                    nuevo = None
            if nuevo is not None and nuevo != previa:
                e[f"c{capa}"] = nuevo
                e.setdefault("cambios", []).append(capa)
                cambios += 1
            else:
                e[f"c{capa}"] = previa
            hechos += 1
        mem.setdefault("resumenes", {}).setdefault(t["lote"], {})[f"c{capa}"] = r.get("resumen", "")
    for lang, mem in mems.items():
        guardar(lang, mem)
    print(f"capa {capa}: revisó {hechos} · corrigió {cambios}" + (f" · sin respuesta: {len(faltan)} trozos" if faltan else ""))


def correr(lang, lotes, capas):
    mem = memoria(lang)
    glos = glosario(lang, mem, capas)
    for capa in capas:
        t0 = time.time()
        if capa == 1:
            # las páginas en paralelo (DeepSeek aguanta varias a la vez)
            with cf.ThreadPoolExecutor(6) as ex:
                res = list(ex.map(lambda l: (l["lote"], capa_1(lang, l, mem, glos)), lotes))
            n = sum(x for _, x in res)
            print(f"  {lang} · capa 1 ({NOMBRE_CAPA[1]}) · {n} piezas nuevas · {time.time() - t0:.0f} s", flush=True)
        else:
            with cf.ThreadPoolExecutor(5) as ex:
                res = list(ex.map(lambda l: (l["lote"], capa_revision(capa, lang, l, mem, glos)), lotes))
            rev = sum(x[0] for _, x in res)
            cam = sum(x[1] for _, x in res)
            print(f"  {lang} · capa {capa} ({NOMBRE_CAPA[capa]}) · revisó {rev} · corrigió {cam} · {time.time() - t0:.0f} s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--idiomas", default=",".join(I.NUEVOS))
    ap.add_argument("--capas", default="1,2,3")
    ap.add_argument("--lotes", default="")
    ap.add_argument("--fuente", action="store_true", help="solo escribe i18n/fuente.json")
    ap.add_argument("--documento", action="store_true", help="traduce el documento original (PDF), con su propia memoria")
    ap.add_argument("--exportar", nargs=2, metavar=("CAPA", "DIR"))
    ap.add_argument("--importar", nargs=2, metavar=("CAPA", "DIR"))
    a = ap.parse_args()
    lotes = todos_los_lotes()
    if a.exportar or a.importar:
        capa, dir_ = a.exportar or a.importar
        if a.lotes:
            lotes = [l for l in lotes if l["lote"] in a.lotes.split(",")]
        if a.exportar:
            exportar(int(capa), lotes, a.idiomas.split(","), dir_)
        else:
            importar(int(capa), lotes, dir_)
        return
    if not DOCUMENTO:
        json.dump(dict(_autor=_RLR, lotes=lotes), open(os.path.join(I18N, "fuente.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{sum(len(l['piezas']) for l in lotes)} piezas en {len(lotes)} lotes", flush=True)
    if a.fuente:
        return
    if a.lotes:
        lotes = [l for l in lotes if l["lote"] in a.lotes.split(",")]
    capas = [int(x) for x in a.capas.split(",")]
    langs = a.idiomas.split(",")
    with cf.ThreadPoolExecutor(len(langs)) as ex:
        list(ex.map(lambda L: correr(L, lotes, capas), langs))
    total = 0
    for c, (i, o) in GASTO.items():
        usd = i / 1e6 * PRECIO[c][0] + o / 1e6 * PRECIO[c][1]
        total += usd
        print(f"{NOMBRE_CAPA[c]}: {i:,} tokens de entrada · {o:,} de salida · ≈ US${usd:.2f}")
    print(f"Total ≈ US${total:.2f}")


if __name__ == "__main__":
    main()
