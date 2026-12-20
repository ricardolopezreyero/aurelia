# RLR · AURELIA-300 — diagramas en los otros seis idiomas · Ricardo López Reyero
"""Genera sitio/img/<nombre>-<idioma>.svg a partir de los SVG en español.
El inglés sale de i18n/svg_en.json; los demás, de las traducciones de traducir.py
(la misma cadena en español → su versión revisada en tres capas). Lo llama paginas.py.

Uso:  python3 herramientas/traducir_svg.py

Lee el diccionario herramientas/i18n/svg_en.json ({"español": "inglés"}) y
reemplaza, por cadena completa (sin espacios al borde), el texto de los
elementos <text>, <tspan>, <title> y <desc> y los atributos aria-label,
data-nombre, data-texto y title. Todo lo demás del archivo queda igual,
byte por byte. Los SVG originales no se tocan (los regeneran los scripts
de Python).

Si alguna cadena con letras no tiene traducción, la imprime y sale con
código 1 para que se complete el diccionario.
"""
import html
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
IMG = RAIZ / "sitio" / "img"
DICCIONARIO = RAIZ / "herramientas" / "i18n" / "svg_en.json"

ARCHIVOS = [
    "corte.svg",
    "motor-aire.svg",
    "motor-estados.svg",
    "motor-fusion.svg",
    "motores-instalacion.svg",
    "perla.svg",
    "pulso-ciclo.svg",
    "pulso-energia.svg",
]

ELEMENTOS = {"text", "tspan", "title", "desc"}
ATRIBUTOS = ("aria-label", "data-nombre", "data-texto", "title")

# Tokens: comentarios, CDATA, instrucciones, etiquetas y texto entre etiquetas.
TOKEN = re.compile(
    r"<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>|<![^>]*>|<[^>]+>|[^<]+",
    re.S,
)
NOMBRE = re.compile(r"<\s*/?\s*([A-Za-z_][\w:.-]*)")
ATRIBUTO = re.compile(
    r'(\s(?:' + "|".join(re.escape(a) for a in ATRIBUTOS) + r')\s*=\s*)(["\'])(.*?)\2',
    re.S,
)
LETRA = re.compile(r"[A-Za-zÀ-ÿ]")


def escapar(texto, comillas=None):
    texto = texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if comillas == '"':
        texto = texto.replace('"', "&quot;")
    elif comillas == "'":
        texto = texto.replace("'", "&apos;")
    return texto


def traducir(crudo, dic, faltan, origen, comillas=None):
    """Traduce una cadena cruda (con entidades XML) y conserva sus bordes."""
    texto = html.unescape(crudo)
    nucleo = texto.strip()
    if not nucleo or not LETRA.search(nucleo):
        return crudo
    if nucleo not in dic:
        faltan.setdefault(nucleo, set()).add(origen)
        return crudo
    inicio = texto[: len(texto) - len(texto.lstrip())]
    fin = texto[len(texto.rstrip()):]
    return escapar(inicio + dic[nucleo] + fin, comillas)


def procesar(svg, dic, faltan, origen):
    salida = []
    pila = []
    for m in TOKEN.finditer(svg):
        tok = m.group(0)
        if tok.startswith("<!--") or tok.startswith("<![CDATA[") or tok.startswith("<?") or tok.startswith("<!"):
            salida.append(tok)
            continue
        if tok.startswith("<"):
            nombre = NOMBRE.match(tok)
            nombre = nombre.group(1).split(":")[-1] if nombre else ""
            if tok.lstrip("< \t").startswith("/"):
                # Cierre: saca de la pila hasta el elemento que cierra.
                while pila:
                    if pila.pop() == nombre:
                        break
            else:
                tok = ATRIBUTO.sub(
                    lambda a: a.group(1) + a.group(2)
                    + traducir(a.group(3), dic, faltan, origen, a.group(2)) + a.group(2),
                    tok,
                )
                if not tok.rstrip().endswith("/>"):
                    pila.append(nombre)
            salida.append(tok)
            continue
        # Texto entre etiquetas: solo dentro de text/tspan/title/desc.
        if pila and pila[-1] in ELEMENTOS:
            tok = traducir(tok, dic, faltan, origen)
        salida.append(tok)
    return "".join(salida)


def diccionario(lang):
    dic = json.loads(DICCIONARIO.read_text(encoding="utf-8")) if DICCIONARIO.exists() else {}
    dic = {k.strip(): v for k, v in dic.items()}
    if lang == "en":
        return dic
    sys.path.insert(0, str(RAIZ / "herramientas"))
    import lenguas
    otro = {}
    for es in dic:
        t = lenguas.tr(lang, es)
        if t is not None:
            otro[es] = t
    return otro


def generar(lang, avisar=True):
    """Escribe los SVG de un idioma. Si falta alguna cadena, ese idioma no se escribe (nunca a medias)."""
    dic = diccionario(lang)
    faltan, salida = {}, {}
    for nombre in ARCHIVOS:
        fuente = IMG / nombre
        salida[fuente.stem + f"-{lang}.svg"] = procesar(fuente.read_text(encoding="utf-8"), dic, faltan, nombre)
    if faltan and lang != "en":
        if avisar:
            print(f"  diagramas {lang}: faltan {len(faltan)} cadenas; se quedan los anteriores")
        return False
    for n, t in salida.items():
        (IMG / n).write_text(t, encoding="utf-8")
    return not faltan


def main():
    dic = json.loads(DICCIONARIO.read_text(encoding="utf-8")) if DICCIONARIO.exists() else {}
    dic = {k.strip(): v for k, v in dic.items()}
    faltan = {}
    hechos = []
    for nombre in ARCHIVOS:
        fuente = IMG / nombre
        svg = fuente.read_text(encoding="utf-8")
        en = procesar(svg, dic, faltan, nombre)
        destino = IMG / (fuente.stem + "-en.svg")
        destino.write_text(en, encoding="utf-8")
        hechos.append(destino.name)
    print("Generados: " + ", ".join(hechos))
    if faltan:
        print(f"\nFaltan {len(faltan)} cadenas sin traducción en {DICCIONARIO.relative_to(RAIZ)}:")
        for cadena, origenes in sorted(faltan.items()):
            print(f"  [{', '.join(sorted(origenes))}] {json.dumps(cadena, ensure_ascii=False)}")
        sys.exit(1)
    print("Todas las cadenas tienen traducción.")


if __name__ == "__main__":
    main()
