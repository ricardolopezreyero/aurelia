# RLR · AURELIA-300 — compara el VALOR de las cifras en japonés y chino contra el español · Ricardo López Reyero
#   python3 herramientas/verificar_cifras.py      (lista las piezas donde falta un valor del español)
import json, os, re, html
AQUI = os.path.dirname(os.path.abspath(__file__))
_RLR = "Ricardo López Reyero"
SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")


def limpio(t):
    return html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\u00a0", " ").replace("\u202f", " ")


def num(x):
    return float(x.replace(",", ""))


def valores_es(t):
    t, v = limpio(t), []
    for m in re.finditer(r"(\d[\d,]*(?:\.\d+)?)(\s*(?:mil millones|millones|millón|mil\b|M\b))?", t):
        k = (m.group(2) or "").strip()
        v.append(num(m.group(1).rstrip(",")) * {"": 1, "mil millones": 1e9, "millones": 1e6, "millón": 1e6, "mil": 1e3, "M": 1e6}[k])
    return v


def valores_cjk(t):
    t, v = limpio(t), []
    U = {"億": 1e8, "亿": 1e8, "百万": 1e6, "千万": 1e7, "万": 1e4, "千": 1e3, "兆": 1e12}
    for m in re.finditer(r"(?:\d[\d,]*(?:\.\d+)?\s*(?:億|亿|百万|千万|万|千|兆)?)+", t):
        total, partes = 0.0, re.findall(r"(\d[\d,]*(?:\.\d+)?)\s*(億|亿|百万|千万|万|千|兆)?", m.group(0))
        for n, u in partes:
            x = num(n.rstrip(",")) * U.get(u, 1)
            v += [x, num(n.rstrip(","))]
            total += x
        v.append(total)
    return v


def main():
    lotes = json.load(open(os.path.join(AQUI, "i18n", "fuente.json"), encoding="utf-8"))["lotes"]
    for lang in ("ja", "zh"):
        P = json.load(open(os.path.join(AQUI, "i18n", lang + ".json"), encoding="utf-8"))["piezas"]
        vistos, malas = set(), []
        for l in lotes:
            for p in l["piezas"]:
                if p["k"] in vistos:
                    continue
                vistos.add(p["k"])
                t = P.get(p["k"], {}).get("c3")
                if not t:
                    continue
                b = valores_cjk(t)
                falta = [x for x in valores_es(p["es"]) if not any(abs(x - y) <= 1e-6 * max(1, abs(x)) for y in b)]
                if falta:
                    malas.append((l["lote"], p["k"], falta, limpio(p["es"])[:150], limpio(t)[:120]))
        print(f"== {lang}: {len(malas)} por revisar de {len(vistos)}")
        for m in malas:
            print(" ", *m, sep=" | ")


if __name__ == "__main__":
    main()
