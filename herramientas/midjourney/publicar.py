# RLR · AURELIA-300 — Visiones de Midjourney a la galería
# Ricardo López Reyero · python3 herramientas/midjourney/publicar.py
# Toma las 9 imágenes elegidas (renders/midjourney/<id>.png, escaladas a 4K en Midjourney),
# las guarda en WebP responsivo + JPG de descarga y las da de alta en renders.json y renders-en.json.
import os, json, datetime
import numpy as np
from PIL import Image

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SRC = os.path.join(RAIZ, "renders", "midjourney")
IMG = os.path.join(RAIZ, "sitio", "img")
MAX_FULL = 5888  # descarga en alta: la resolución nativa del escalado 4K de Midjourney


def sin_franjas(im):
    """Quita las franjas negras de cine (arriba y abajo) cuando Midjourney las pone.
    Solo si están en los dos lados y casi parejas: un cielo negro de espacio no se toca."""
    a = np.asarray(im.convert("L"), dtype=np.float32)
    m, s = a.mean(axis=1), a.std(axis=1)
    def corrida(filas):
        c = 0
        for y in filas:
            if m[y] < 5 and s[y] < 4:
                c += 1
            else:
                break
        return c
    arriba, abajo = corrida(range(a.shape[0])), corrida(range(a.shape[0] - 1, -1, -1))
    if min(arriba, abajo) > 80 and abs(arriba - abajo) < 0.25 * max(arriba, abajo):
        return im.crop((0, arriba + 2, im.width, im.height - abajo - 2))
    return im


def responsivo(im, nombre, anchos=(960, 1600, 2560)):
    hechos = []
    for w in anchos:
        if w > im.width:
            continue
        r = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        r.save(os.path.join(IMG, f"{nombre}-{w}.webp"), "WEBP", quality=88, method=6)
        hechos.append(w)
    return hechos


def main():
    d = json.load(open(os.path.join(AQUI, "prompts.json")))
    es = json.load(open(os.path.join(IMG, "renders.json")))
    en = json.load(open(os.path.join(IMG, "renders-en.json")))
    for t in d["tomas"]:
        nombre = t["id"]
        src = os.path.join(SRC, f"{nombre}.png")
        if not os.path.exists(src):
            print("falta", nombre)
            continue
        im = sin_franjas(Image.open(src).convert("RGB"))
        if im.width > MAX_FULL:
            im = im.resize((MAX_FULL, round(im.height * MAX_FULL / im.width)), Image.LANCZOS)
        full = os.path.join(IMG, f"{nombre}-full.jpg")
        im.save(full, "JPEG", quality=90, optimize=True, progressive=True)
        anchos = responsivo(im, nombre)
        cuando = datetime.datetime.fromtimestamp(os.path.getmtime(src)).strftime("%Y-%m-%d %Hh%M")
        base = {"w": im.width, "h": im.height, "anchos": anchos,
                "mb": round(os.path.getsize(full) / 1e6, 1), "fecha": cuando, "foto": True}
        es[nombre] = {"titulo": t["titulo"], **base}
        en[nombre] = {"titulo": t["title"], **base}
        print("listo", nombre, im.size, base["mb"], "MB")
    json.dump(es, open(os.path.join(IMG, "renders.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(en, open(os.path.join(IMG, "renders-en.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
