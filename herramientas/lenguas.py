# RLR · AURELIA-300 — lee las traducciones ya revisadas (herramientas/i18n/<idioma>.json) · Ricardo López Reyero
#
# tr("pt", "Misión") da el texto final (capa 3) de esa pieza; si aún no existe, None.
# Los textos se buscan por su español exacto, así que cualquier frase nueva o cambiada
# queda «pendiente» hasta que traducir.py la pase por las tres capas.
import json, os, re

import segmentos as S

_RLR = "Ricardo López Reyero"
I18N = os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n")
_MEM = {}
PENDIENTES = {}          # idioma → set de textos en español sin traducción


# Textos iguales en español que significan otra cosa en una página: ahí llevan su propia clave.
# «Armado» es el motor listo para disparar en el diagrama y el ensamblado en la maqueta.
AMBIGUAS = {"Armado": ("maqueta",)}


def clave_en_pagina(pagina, es, clave):
    """La clave de una pieza en una página (la general, salvo los textos ambiguos)."""
    return clave(f"{pagina}:{es.strip()}") if pagina in AMBIGUAS.get(es.strip(), ()) else clave(es)


def finales_pagina(lang, pagina, clave):
    """Las traducciones finales para armar una página: las ambiguas con la clave de esa página."""
    fin = finales(lang)
    extra = {clave(es): fin[clave(f"{pagina}:{es}")] for es, pags in AMBIGUAS.items()
             if pagina in pags and clave(f"{pagina}:{es}") in fin}
    if not extra and not any(pagina in pags for pags in AMBIGUAS.values()):
        return fin
    d = dict(fin)
    for es, pags in AMBIGUAS.items():
        if pagina in pags:
            d.pop(clave(es), None)      # sin su traducción propia, la página queda incompleta (nunca la del otro sentido)
    d.update(extra)
    return d


def finales(lang):
    if lang not in _MEM:
        ruta = os.path.join(I18N, lang + ".json")
        datos = json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else {"piezas": {}}
        # solo cuenta lo que ya pasó por las tres capas
        _MEM[lang] = {k: e["c3"] for k, e in datos.get("piezas", {}).items() if e.get("c3")}
    return _MEM[lang]


def tr(lang, es, respaldo=None):
    """Traducción final de un texto en español. Si falta, lo anota y da el respaldo."""
    if not es or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ¿¡]", es):
        return es
    k = S.clave(es)
    t = finales(lang).get(k)
    if t is None:
        PENDIENTES.setdefault(lang, set()).add(es.strip())
        return respaldo
    lead = es[: len(es) - len(es.lstrip())]
    tail = es[len(es.rstrip()):]
    return lead + t + tail if lang not in ("ja", "zh") else t


def estructura(es, en, lang, saltar=()):
    """Traduce una estructura (dict/list/tuple) igual a la del español; si falta algo, deja el inglés."""
    if isinstance(es, str):
        if es.startswith(("/", "http")) or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ¿]", es):
            return es
        return tr(lang, es, en)
    if isinstance(es, dict):
        return {k: (en.get(k) if k in saltar else estructura(v, en.get(k), lang, saltar)) for k, v in es.items()}
    if isinstance(es, (list, tuple)):
        out = [estructura(a, b, lang, saltar) for a, b in zip(es, en)]
        return tuple(out) if isinstance(es, tuple) else out
    return es
