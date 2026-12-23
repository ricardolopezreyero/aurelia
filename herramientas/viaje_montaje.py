# AURELIA-300 · El viaje · Montaje · Ricardo López Reyero
"""Arma el corto de 120 s con los cuadros de cada toma, según blender/viaje/planes.json.

    python3 herramientas/viaje_montaje.py CARPETA audio.wav salida.mp4 [ancho] [crf] [idioma]

CARPETA/<toma>/c_####.png (o .jpg). Los cuadros que falten se rellenan con el más
cercano, así el mismo montaje sirve para un ensayo con uno de cada tres cuadros.
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

_RLR = "Ricardo López Reyero"
RAIZ = Path(__file__).resolve().parent.parent
PLANES = json.loads((RAIZ / "blender/viaje/planes.json").read_text())
FUENTE = str(RAIZ / "herramientas/fuentes/Jost.ttf")
FPS, TOTAL = 24, 2880
CJK = {"ja": ("/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", 0), "zh": ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0)}
LANG = "es"
# Los cuatro rótulos del corto en los siete idiomas del sitio (la clave es la toma).
ROTULOS = {
    "en": {"escala": "AURELIA-300\nTHE JOURNEY", "luna": "78 MILLION KM   /   2.1 DAYS", "suspension": "10 MINUTES WEIGHTLESS", "rodaje": "JEZERO   /   MARS\nRicardo López Reyero"},
    "pt": {"escala": "AURELIA-300\nA VIAGEM", "luna": "78 MILHÕES DE KM   /   2,1 DIAS", "suspension": "10 MINUTOS SEM PESO", "rodaje": "JEZERO   /   MARTE\nRicardo López Reyero"},
    "fr": {"escala": "AURELIA-300\nLE VOYAGE", "luna": "78 MILLIONS DE KM   /   2,1 JOURS", "suspension": "10 MINUTES EN APESANTEUR", "rodaje": "JEZERO   /   MARS\nRicardo López Reyero"},
    "de": {"escala": "AURELIA-300\nDIE REISE", "luna": "78 MILLIONEN KM   /   2,1 TAGE", "suspension": "10 MINUTEN SCHWERELOS", "rodaje": "JEZERO   /   MARS\nRicardo López Reyero"},
    "ja": {"escala": "AURELIA-300\n旅", "luna": "7800万 km   /   2.1日", "suspension": "無重力の10分間", "rodaje": "ジェゼロ   /   火星\nRicardo López Reyero"},
    "zh": {"escala": "AURELIA-300\n旅程", "luna": "7800万公里   /   2.1天", "suspension": "失重十分钟", "rodaje": "耶泽罗   /   火星\nRicardo López Reyero"},
}
MARFIL = np.array([244, 238, 226], np.float32) / 255

# Etalonaje por toma: ganancia, contraste, saturación. Sólo iguala el corte; la luz ya viene del render.
LUZ = {"manos": (.93, 1.03, .92), "azul": (.98, 1.03, .95), "noche": (1., 1.02, .95), "suspension": (.95, 1.03, .92),
       "ocre": (.97, 1.03, .95), "puente": (.98, 1.03, .95), "sustentacion": (1.08, 1.07, 1.02), "rodaje": (1.05, 1.05, 1.02),
       "contacto": (.96, 1.06, 1.0), "fusion": (1.0, 1.06, 1.04)}


@lru_cache(None)
def cuadros(carpeta, toma):
    d = {}
    for f in sorted((Path(carpeta) / toma).glob("c_*.*")):
        m = re.fullmatch(r"c_(\d+)\.(png|jpg)", f.name)
        if m:
            d[int(m[1])] = f
    return d


def leer(carpeta, toma, n, W, H):
    d = cuadros(carpeta, toma)
    if not d:
        im = Image.new("RGB", (W, H), (22, 22, 26))
        ImageDraw.Draw(im).text((W // 12, H // 2), toma, fill=(120, 120, 120), font=ImageFont.truetype(FUENTE, H // 14))
    else:
        im = Image.open(d.get(n) or d[min(d, key=lambda k: abs(k - n))]).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
    x = np.asarray(im, np.float32) / 255
    if toma == "contacto":
        # El polvo de los cohetes lava el arranque: se baja el velo y se suelta cuando se apagan.
        velo = .24 * float(np.clip((92 - n) / 26, 0, 1)) + .03
        x = np.clip((x - velo * np.array([1., .93, .88], np.float32)) / (1 - velo), 0, 1)
    g, c, s = LUZ.get(toma, (1., 1., 1.))
    if (g, c, s) != (1., 1., 1.):
        x = np.clip(x * g, 0, 1)
        x = np.clip(x + (c - 1) * 4 * x * (1 - x) * (x - .42), 0, 1)
        y = (x[..., 0] * .2126 + x[..., 1] * .7152 + x[..., 2] * .0722)[..., None]
        x = np.clip(y + (x - y) * s, 0, 1)
    return x


@lru_cache(None)
def rotulo(texto, donde, W, H):
    """Letra marfil con sombra muy suave; primera línea grande y espaciada."""
    m = int(W * .08)
    capa = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(capa)
    lineas = texto.split("\n")
    medidas = []
    for i, l in enumerate(lineas):
        grande = i == 0
        px = int(H * (.052 if grande else .032))
        if LANG in CJK and any(ord(c) > 0x2E80 for c in l):
            f = ImageFont.truetype(CJK[LANG][0], int(px * .86), index=CJK[LANG][1])
        else:
            f = ImageFont.truetype(FUENTE, px)
            f.set_variation_by_axes([400 if grande else 380])
        ancho = sum(f.getlength(c) for c in l) + (len(l) - 1) * f.size * (.16 if grande else .22)
        medidas.append((l, f, ancho, f.size * (.16 if grande else .22)))
    alto = sum(f.size * 1.42 for _, f, _, _ in medidas)
    y = H * .115 if "superior" in donde else H - H * .115 - alto
    for l, f, ancho, esp in medidas:
        x = W - m - ancho if "derecha" in donde else m
        for c in l:
            d.text((x, y), c, font=f, fill=255)
            x += f.getlength(c) + esp
        y += f.size * 1.42
    sombra = capa.filter(ImageFilter.GaussianBlur(H * .012))
    halo = capa.filter(ImageFilter.GaussianBlur(H * .035))
    s = np.asarray(sombra, np.float32) / 255 * .6 + np.minimum(np.asarray(halo, np.float32) / 255 * 2.2, .45)
    return np.asarray(capa, np.float32)[..., None] / 255, np.minimum(s, .8)[..., None]


def cuadro(i, carpeta, W, H):
    k = max(j for j, p in enumerate(PLANES) if p["inicio"] <= i)
    p = PLANES[k]
    n = i - p["inicio"] + 1
    x = leer(carpeta, p["id"], n, W, H)
    if p["entrada"]["tipo"] == "disolvencia" and n <= p["entrada"]["cuadros"]:
        q = PLANES[k - 1]
        a = n / (p["entrada"]["cuadros"] + 1)
        a = a * a * (3 - 2 * a)
        # En luz lineal: así las altas luces cruzan como en óptica y no se agrisan.
        v = leer(carpeta, q["id"], i - q["inicio"] + 1, W, H)
        x = (v ** 2.2 * (1 - a) + x ** 2.2 * a) ** (1 / 2.2)
    for t in p.get("textos") or []:
        if t["desde"] <= n <= t["hasta"]:
            a = min(1., (n - t["desde"] + 1) / 14, (t["hasta"] - n + 1) / 14)
            letra, sombra = rotulo(ROTULOS.get(LANG, {}).get(p["id"], t["texto"]), t["posicion"], W, H)
            x = x * (1 - sombra * a)
            x = x * (1 - letra * a) + MARFIL * letra * a
    # Entrada desde negro y salida a negro.
    x = x * min(1., (i + 1) / 18) * min(1., (TOTAL - i) / 26)
    # Grano fino de cámara: rompe las bandas en cielos y polvo.
    r = np.random.default_rng(7919 * i + 17)
    y = x.mean(2, keepdims=True)
    g = r.normal(0, .0085, (H, W, 1)).astype(np.float32) * (.35 + 2.4 * np.sqrt(np.clip(y, 0, 1)) * (1 - y))
    return (np.clip(x + g, 0, 1) * 255 + .5).astype(np.uint8).tobytes()


def main():
    carpeta, audio, salida = sys.argv[1:4]
    W = int(sys.argv[4]) if len(sys.argv) > 4 else 1920
    H, crf = W * 9 // 16, sys.argv[5] if len(sys.argv) > 5 else "17"
    global LANG
    LANG = sys.argv[6] if len(sys.argv) > 6 else "es"
    faltan = {p["id"]: p["cuadros"] - len(cuadros(carpeta, p["id"])) for p in PLANES}
    print("faltan cuadros:", {k: v for k, v in faltan.items() if v > 0} or "ninguno")
    titulo = ["-metadata", "title=AURELIA-300 · " + ROTULOS.get(LANG, {}).get("escala", "\nEl viaje").split("\n")[1].capitalize(), "-metadata", "artist=" + _RLR]
    color = "out_color_matrix=bt709:out_range=tv,format=yuv420p"

    def sale(v, q, preset, archivo):
        return ["-map", f"[{v}]", "-map", "1:a", "-c:v", "libx264", "-preset", preset, "-crf", str(q), "-colorspace", "bt709", "-color_primaries", "bt709",
                "-color_trc", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "320k", "-t", str(TOTAL / FPS), "-movflags", "+faststart", *titulo, archivo]
    # Más grande que 1080p: de la misma pasada sale también la copia 1080p (…-1440.mp4 → …-1080.mp4).
    chica = re.sub(r"(-1440)?\.mp4$", "-1080.mp4", salida) if W > 1920 else None
    grafo = f"[0:v]split[a][b];[a]scale={color}[g];[b]scale=1920:1080:flags=lanczos:{color}[c]" if chica else f"[0:v]scale={color}[g]"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", audio,
                           "-filter_complex", grafo, *sale("g", crf, "medium" if W > 1000 else "veryfast", salida),
                           *(sale("c", int(crf) - 2, "medium", chica) if chica else [])], stdin=subprocess.PIPE)
    lote = 24 if W > 2000 else 48
    with ThreadPoolExecutor(8) as ex:
        for a in range(0, TOTAL, lote):
            for b in ex.map(lambda i: cuadro(i, carpeta, W, H), range(a, min(TOTAL, a + lote))):
                ff.stdin.write(b)
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg falló")
    print("listo", salida)


if __name__ == "__main__":
    main()
