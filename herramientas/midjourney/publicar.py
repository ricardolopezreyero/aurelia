# RLR · AURELIA-300 — Visiones de Midjourney a la galería
# Ricardo López Reyero · python3 herramientas/midjourney/publicar.py
# Toma las 9 imágenes elegidas (renders/midjourney/<id>.png, escaladas a 4K en Midjourney),
# las guarda en WebP responsivo + JPG de descarga y las da de alta en renders.json y renders-en.json.
import os, json, datetime
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SRC = os.path.join(RAIZ, "renders", "midjourney")
IMG = os.path.join(RAIZ, "sitio", "img")
FUENTE = os.path.join(RAIZ, "herramientas", "fuentes", "Jost.ttf")
FIRMA = "aurelia.capitaltorreon.com"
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


def fuente(px, peso=b"Regular"):
    f = ImageFont.truetype(FUENTE, px)
    try:
        f.set_variation_by_name(peso)
    except Exception:
        pass
    return f


def firmar(im):
    """Firma abajo a la izquierda: AURELIA-300 en oro y la liga del proyecto en blanco,
    con una sombra suave para que se lea sobre cielo, pista o planeta."""
    im = im.convert("RGB")
    W, H = im.size
    px = max(12, round(W * 0.0125))
    f1, f2 = fuente(px, b"Medium"), fuente(px, b"Light")
    a, b = "AURELIA-300", FIRMA
    sep = round(px * 0.9)
    w1 = f1.getlength(a)
    x0, y0 = round(W * 0.022), H - round(W * 0.022) - px
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    d.text((x0, y0), a, font=f1, fill=(0, 0, 0, 170))
    d.text((x0 + w1 + sep, y0), b, font=f2, fill=(0, 0, 0, 170))
    sombra = capa.filter(ImageFilter.GaussianBlur(px * 0.35))
    texto = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(texto)
    d.text((x0, y0), a, font=f1, fill=(214, 178, 96, 240))
    d.text((x0 + w1 + sep, y0), b, font=f2, fill=(246, 244, 238, 235))
    out = Image.alpha_composite(Image.alpha_composite(im.convert("RGBA"), sombra), texto)
    return out.convert("RGB")


def responsivo(im, nombre, anchos=(960, 1600, 2560)):
    hechos = []
    for w in anchos:
        if w > im.width:
            continue
        r = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        r.save(os.path.join(IMG, f"{nombre}-{w}.webp"), "WEBP", quality=88, method=6)
        hechos.append(w)
    return hechos


GANADORA = "mj-orbita"  # la imagen de la tarjeta de WhatsApp y redes


def tarjeta(im, nombre, titulo, sub):
    """Tarjeta de 1200×630 para WhatsApp: la ganadora, velo arriba para el título
    y la liga del proyecto abajo a la izquierda, a tamaño legible."""
    W, H = 1200, 630
    esc = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * esc), round(im.height * esc)), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x0, y0, x0 + W, y0 + H)).convert("RGBA")
    velo = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(velo)
    for y in range(H):
        arriba = 170 * max(0, 1 - y / (H * 0.42)) ** 1.5
        abajo = 150 * max(0, (y - H * 0.8) / (H * 0.2)) ** 1.6
        d.line([(0, y), (W, y)], fill=int(max(arriba, abajo)))
    im = Image.composite(Image.new("RGBA", (W, H), (3, 4, 6, 255)), im, velo)
    t = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    d.text((56, 40), "AURELIA-300", font=fuente(70, b"Light"), fill=(244, 242, 236, 255))
    d.text((60, 124), sub, font=fuente(30, b"Light"), fill=(222, 218, 208, 255))
    d.text((60, H - 58), FIRMA, font=fuente(26, b"Regular"), fill=(214, 178, 96, 255))
    im = Image.alpha_composite(im, t).convert("RGB")
    im.save(os.path.join(IMG, nombre), "JPEG", quality=90, optimize=True, progressive=True)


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
        im = firmar(im)
        full = os.path.join(IMG, f"{nombre}-full.jpg")
        im.save(full, "JPEG", quality=90, optimize=True, progressive=True)
        anchos = responsivo(im, nombre)
        cuando = datetime.datetime.fromtimestamp(os.path.getmtime(src)).strftime("%Y-%m-%d %Hh%M")
        base = {"w": im.width, "h": im.height, "anchos": anchos,
                "mb": round(os.path.getsize(full) / 1e6, 1), "fecha": cuando, "foto": True}
        es[nombre] = {"titulo": t["titulo"], **base}
        en[nombre] = {"titulo": t["title"], **base}
        print("listo", nombre, im.size, base["mb"], "MB")
    g = sin_franjas(Image.open(os.path.join(SRC, f"{GANADORA}.png")).convert("RGB"))
    tarjeta(g, "tarjeta-aurelia.jpg", "AURELIA-300", "La aeronave interplanetaria Tierra–Marte")
    tarjeta(g, "tarjeta-aurelia-en.jpg", "AURELIA-300", "The Earth–Mars interplanetary aircraft")
    print("tarjetas listas")
    json.dump(es, open(os.path.join(IMG, "renders.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(en, open(os.path.join(IMG, "renders-en.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
