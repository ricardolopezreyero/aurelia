# RLR · AURELIA-300 — parte una página en piezas de texto para traducir y la vuelve a armar · Ricardo López Reyero
#
# Una «pieza» es el texto de un bloque (un párrafo, un título, una celda, un pie de
# foto) con sus etiquetas de en medio (<b>, <a>, <span>…) tal cual, o el valor de un
# atributo que se lee (alt, title, aria-label, placeholder, la descripción de una
# imagen en las metas). Las piezas se traducen; las etiquetas y todo lo demás se quedan
# idénticos, así que el HTML traducido tiene exactamente la misma forma que el español.
#
# No se tocan: menú, pie, «sigue», ligas de idioma y datos para buscadores (los escribe
# paginas.py en cada idioma), <script>, <style>, <svg> en línea ni los prompts de <pre>,
# que van en inglés a propósito.
import re, hashlib

_RLR = "Ricardo López Reyero"

FIJOS = ("barra", "pie", "siguiente", "alternos", "datos")
EN_LINEA = {"a", "b", "strong", "i", "em", "span", "small", "sup", "sub", "abbr", "code", "br",
            "mark", "time", "s", "u", "q", "cite", "kbd", "var", "wbr", "bdi", "dfn"}
VACIAS = {"br", "wbr", "img", "input", "meta", "link", "source", "hr", "col", "area", "base", "track", "embed", "param"}
CRUDAS = ("script", "style", "svg", "pre", "textarea", "template")
ATRIBUTOS = ("alt", "title", "aria-label", "placeholder", "data-titulo", "data-pie", "download")
LETRA = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ¿¡]")

FICHAS = re.compile(r"<!--.*?-->|<(script|style|svg|pre|textarea|template)\b[^>]*>.*?</\1\s*>|<[^>]+>|[^<]+", re.S | re.I)
ATR = re.compile(r'(\s)([a-zA-Z:-]+)="([^"]*)"')


def clave(texto):
    return hashlib.sha1(texto.strip().encode("utf-8")).hexdigest()[:12]


def _nombre(ficha):
    m = re.match(r"</?\s*([a-zA-Z0-9:-]+)", ficha)
    return m.group(1).lower() if m else ""


def _tipo(ficha):
    if ficha.startswith("<!--"):
        return "comentario"
    if ficha.startswith("<"):
        n = _nombre(ficha)
        if n in CRUDAS and not ficha.startswith("</"):
            return "crudo"
        return "cierra" if ficha.startswith("</") else "abre"
    return "texto"


def _equilibrada(fichas):
    pila = []
    for f in fichas:
        t = _tipo(f)
        n = _nombre(f)
        if t == "abre" and n not in VACIAS and not f.endswith("/>"):
            pila.append(n)
        elif t == "cierra":
            if not pila or pila[-1] != n:
                return False
            pila.pop()
    return not pila


def partir(html):
    """Devuelve una lista de partes: ("fijo", texto) o ("pieza", texto, tipo).
    Volver a unir todas las partes da el HTML original, letra por letra."""
    partes = []
    fichas = [m.group(0) for m in FICHAS.finditer(html)]
    corrida = []
    fijo_hasta = None          # dentro de <!--barra-->…<!--/barra--> no se toca nada
    en_head = False
    en_title = False

    def soltar():
        if not corrida:
            return
        # Las etiquetas de los extremos se quedan fijas; en medio, texto con sus etiquetas.
        i, j = 0, len(corrida)
        while i < j and (corrida[i].startswith("<") or not corrida[i].strip()):
            i += 1
        while j > i and (corrida[j - 1].startswith("<") or not corrida[j - 1].strip()):
            j -= 1
        cuerpo = corrida[i:j]
        texto = "".join(cuerpo)
        for f in corrida[:i]:
            partes.append(("fijo", f))
        if cuerpo and LETRA.search(re.sub(r"<[^>]+>", "", texto)):
            if _equilibrada(cuerpo):
                partes.append(("pieza", texto, "html"))
            else:                         # etiquetas cruzadas: cada texto suelto va por su lado
                for f in cuerpo:
                    if not f.startswith("<") and LETRA.search(f):
                        partes.append(("pieza", f, "texto"))
                    else:
                        partes.append(("fijo", f))
        else:
            for f in cuerpo:
                partes.append(("fijo", f))
        for f in corrida[j:]:
            partes.append(("fijo", f))
        corrida.clear()

    for f in fichas:
        if fijo_hasta:
            partes.append(("fijo", f))
            if f == fijo_hasta:
                fijo_hasta = None
            continue
        t = _tipo(f)
        if t == "comentario":
            soltar()
            m = re.match(r"<!--(\w+)-->$", f)
            if m and m.group(1) in FIJOS:
                fijo_hasta = f"<!--/{m.group(1)}-->"
            partes.append(("fijo", f))
            continue
        if t == "crudo":
            soltar()
            partes.append(("fijo", f))
            continue
        n = _nombre(f)
        if n == "head":
            en_head = t == "abre"
        if t in ("abre", "cierra") and n == "title":
            en_title = t == "abre"
        if t in ("abre", "cierra") and n in EN_LINEA and not en_head:
            if t == "abre":
                _atributos(f, partes, corrida)
            else:
                corrida.append(f)
            continue
        if t == "texto":
            if en_head and not en_title:
                partes.append(("fijo", f))
            elif en_title:
                partes.append(("fijo", f))      # el <title> lo escribe seo.py en cada idioma
            else:
                corrida.append(f)
            continue
        soltar()
        if t == "abre":
            _atributos(f, partes, None, en_head)
        else:
            partes.append(("fijo", f))
    soltar()
    return partes


def _atributos(ficha, partes, corrida=None, en_head=False):
    """Separa los atributos que se leen para traducirlos aparte."""
    if corrida is not None:
        corrida.append(ficha)
        return
    trozos, ultimo = [], 0
    nombre = _nombre(ficha)
    for m in ATR.finditer(ficha):
        atr, val = m.group(2).lower(), m.group(3)
        traducir = (atr in ATRIBUTOS and LETRA.search(val)) or (
            nombre == "meta" and atr == "content" and re.search(r'(property|name)="[^"]*:alt"', ficha) and LETRA.search(val))
        if traducir:
            trozos.append(("fijo", ficha[ultimo:m.start(3)]))
            trozos.append(("pieza", val, "atributo"))
            ultimo = m.end(3)
    if not trozos:
        partes.append(("fijo", ficha))
        return
    trozos.append(("fijo", ficha[ultimo:]))
    partes.extend(trozos)


def piezas(html):
    """{clave: (texto, tipo)} de una página, en orden."""
    salida = {}
    for p in partir(html):
        if p[0] == "pieza":
            salida.setdefault(clave(p[1]), (p[1].strip(), p[2]))
    return salida


def armar(html, traducido, ajustar=lambda s: s):
    """Vuelve a armar la página con las piezas traducidas. traducido: {clave: texto}.
    ajustar() se aplica a cada pieza traducida (p. ej., para cambiar las ligas de idioma)."""
    salida, falta = [], []

    def tr(texto):
        k = clave(texto)
        if k not in traducido:
            falta.append(texto)
            return texto
        lead = texto[: len(texto) - len(texto.lstrip())]
        tail = texto[len(texto.rstrip()):]
        return lead + ajustar(traducido[k]) + tail

    for p in partir(html):
        if p[0] == "fijo":
            salida.append(p[1])
        else:
            t = tr(p[1])
            if p[2] == "atributo":
                t = t.replace('"', "&quot;")
            salida.append(t)
    return "".join(salida), falta


def unir(html):
    """Prueba: partir y unir sin traducir debe dar el original."""
    return "".join(p[1] for p in partir(html))
