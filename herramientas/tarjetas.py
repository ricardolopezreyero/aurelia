# RLR · AURELIA-300 — la imagen que sale al compartir una liga, en cada idioma · Ricardo López Reyero
#   python3 herramientas/tarjetas.py      (lo llama paginas.py; solo escribe las que faltan o cambiaron)
import os, sys, json

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "midjourney"))
from PIL import Image, ImageDraw, ImageFont
import publicar as PUB
import idiomas as I
import lenguas
import seo

_RLR = "Ricardo López Reyero"
CJK = {"ja": ("/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", 0), "zh": ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0)}
HECHAS = os.path.join(AQUI, "i18n", "tarjetas.json")


def fuente_sub(lang, px):
    if lang in CJK:
        ruta, i = CJK[lang]
        return ImageFont.truetype(ruta, px, index=i)
    return PUB.fuente(px, b"Light")


def tarjeta(im, nombre, sub, lang):
    """La misma tarjeta de publicar.py (1200×630), con la fuente que necesita cada idioma."""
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
    d.text((56, 40), "AURELIA-300", font=PUB.fuente(70, b"Light"), fill=(244, 242, 236, 255))
    d.text((60, 124 + (4 if lang in CJK else 0)), sub, font=fuente_sub(lang, 30 if lang not in CJK else 28), fill=(222, 218, 208, 255))
    d.text((60, H - 58), PUB.FIRMA, font=PUB.fuente(26, b"Regular"), fill=(214, 178, 96, 255))
    Image.alpha_composite(im, t).convert("RGB").save(os.path.join(PUB.IMG, nombre), "JPEG", quality=90, optimize=True, progressive=True)


def main():
    hechas = json.load(open(HECHAS, encoding="utf-8")) if os.path.exists(HECHAS) else {}
    base = None
    for lang in I.NUEVOS:
        sub = lenguas.tr(lang, seo.EXTRA["es"]["tarjeta"])
        nombre = f"tarjeta-aurelia-{lang}.jpg"
        if sub is None or (hechas.get(lang) == sub and os.path.exists(os.path.join(PUB.IMG, nombre))):
            continue
        if base is None:
            base = PUB.sin_franjas(Image.open(os.path.join(PUB.SRC, f"{PUB.GANADORA}.png")).convert("RGB"))
        tarjeta(base, nombre, sub, lang)
        hechas[lang] = sub
        print("tarjeta", nombre, sub)
    json.dump(hechas, open(HECHAS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
