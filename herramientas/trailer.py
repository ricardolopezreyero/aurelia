# RLR · AURELIA-300 — el tráiler: de la pista a Marte en siete momentos · Ricardo López Reyero
# Arma el video con las tomas animadas (renders/trailer/<toma>/), los renders fijos animados con
# movimiento de cámara y brillo de motores, los títulos y la música de trailer_musica.py.
# Salida: renders/trailer/maestro.mp4 y sitio/video/aurelia-trailer.mp4 (+ póster). Con --en: la versión en inglés (-en).
import glob, math, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trailer_musica as MUS

_RLR = "Ricardo López Reyero"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda *p: os.path.join(RAIZ, *p)
W, H, FPS = 1920, 1080, 24
ORO = (201, 162, 74)
FUENTE = R("herramientas", "fuentes", "Jost.ttf")
PRUEBA = "--prueba" in sys.argv          # baja resolución y sin la versión web
EN = "--en" in sys.argv                  # versión en inglés: mismos cuadros, títulos en inglés
SUF = "-en" if EN else ""

# ------------------------------------------------------------------ el guion
# tipo: seq (cuadros de Blender) · foto (render fijo con movimiento) · negro
# zoom: (inicio, fin) · centro: ((x, y) inicio, (x, y) fin) en fracciones de la imagen · brillo: motores que laten
CLIPS = [
    dict(id="inicio", tipo="negro", dur=1.2),
    dict(id="tierra", tipo="seq", src="renders/trailer/tierra", dur=7.0, entra=1.2),
    dict(id="despegue", tipo="seq", src="renders/trailer/despegue", dur=6.8, entra=0.8),
    dict(id="pista", tipo="seq", src="renders/trailer/pista", dur=4.6, entra=0.7),
    dict(id="hiper", tipo="seq", src="renders/trailer/hiper", dur=4.2, entra=0.7),
    dict(id="cuna", tipo="foto", src="renders/interior/asientos-cuna.jpg", dur=3.2, zoom=(1.0, 1.05), centro=((0.5, 0.5), (0.53, 0.48)), entra=0.7),
    dict(id="arriba", tipo="seq", src="renders/trailer/arriba", dur=5.4, entra=0.8),
    dict(id="fusion", tipo="seq", src="renders/trailer/fusion", dur=5.2, entra=0.6, destello=0.35, destello_t=0.15),
    dict(id="crucero", tipo="seq", src="renders/trailer/crucero", dur=4.8, entra=0.8),
    dict(id="domo_fuera", tipo="seq", src="renders/trailer/domo", dur=4.6, entra=0.8),
    dict(id="domo", tipo="foto", src="renders/interior/domo-salida.jpg", dur=3.2, zoom=(1.0, 1.05), centro=((0.5, 0.5), (0.54, 0.48)), entra=0.8),
    dict(id="pingpong", tipo="foto", src="renders/interior/ping-pong.jpg", dur=2.8, zoom=(1.05, 1.0), centro=((0.46, 0.5), (0.5, 0.5)), entra=0.6),
    dict(id="volteo", tipo="foto", src="renders/interior/domo-volteo.jpg", dur=3.2, zoom=(1.0, 1.05), centro=((0.5, 0.52), (0.5, 0.47)), entra=0.6),
    dict(id="marte", tipo="seq", src="renders/trailer/marte", dur=5.2, entra=0.9),
    dict(id="mirador", tipo="foto", src="renders/interior/mirador-marte.jpg", dur=3.2, zoom=(1.0, 1.05), centro=((0.5, 0.5), (0.5, 0.45)), entra=0.7),
    dict(id="llegada", tipo="foto", src="renders/interior/domo-llegada.jpg", dur=3.0, zoom=(1.05, 1.0), centro=((0.54, 0.46), (0.5, 0.5)), entra=0.6),
    dict(id="entrada", tipo="seq", src="renders/trailer/entrada", dur=5.0, entra=0.7),
    dict(id="aterrizaje", tipo="seq", src="renders/trailer/aterrizaje", dur=6.0, entra=0.6),
    dict(id="final", tipo="congelar", dur=5.8, entra=0.0),
]

# títulos: (desde el clip, hasta el clip, número, título, línea)
TITULOS = [
    ("despegue", "despegue", 1, "Despega de una pista", "Cuatro motores que respiran aire · 350 km/h"),
    ("pista", "hiper", 2, "Acelera", "Hasta Mach 5.5, a 26 km de altura"),
    ("cuna", "fusion", 3, "Sale de la atmósfera", "Sube en arco hasta 119 km y ahí enciende la fusión"),
    ("crucero", "volteo", 4, "Acelera a 1 g", "Dos días con peso como en casa; a la mitad, El Volteo"),
    ("marte", "llegada", 5, "Llega a Marte", "Frena la segunda mitad del camino"),
    ("entrada", "entrada", 6, "Baja", "Entra planeando en el aire de Marte"),
    ("aterrizaje", "aterrizaje", 7, "Aterriza en pista", "Seis cohetes en el vientre la sostienen; toca a 180 km/h"),
]
TITULOS_EN = [
    ("despegue", "despegue", 1, "Takes off from a runway", "Four air-breathing engines · 350 km/h"),
    ("pista", "hiper", 2, "Speeds up", "Up to Mach 5.5, 26 km high"),
    ("cuna", "fusion", 3, "Leaves the atmosphere", "Coasts up to 119 km, then lights the fusion engines"),
    ("crucero", "volteo", 4, "Accelerates at 1 g", "Two days with weight like at home; halfway, The Flip"),
    ("marte", "llegada", 5, "Reaches Mars", "Braking the second half of the way"),
    ("entrada", "entrada", 6, "Descends", "Glides into the Martian air"),
    ("aterrizaje", "aterrizaje", 7, "Lands on a runway", "Six belly rockets hold it up; touchdown at 180 km/h"),
]
TEXTOS = dict(portada=("De la Tierra a Marte, en siete momentos", "From Earth to Mars, in seven moments"),
              cierre=("De la Tierra a Marte en unos dos días, cuando los planetas se acercan", "From Earth to Mars in about two days, when the planets are close"),
              titulo=("AURELIA-300 · tráiler", "AURELIA-300 · trailer"))
if EN:
    TITULOS = TITULOS_EN
TX = {k: v[1 if EN else 0] for k, v in TEXTOS.items()}


# ------------------------------------------------------------------ tiempos
def tiempos():
    t, out = 0.0, {}
    for i, c in enumerate(CLIPS):
        if i:
            t -= c.get("entra", 0.0)
        out[c["id"]] = (t, t + c["dur"])
        t += c["dur"]
    return out, t


T, DUR = tiempos()


def suave(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ fuentes de imagen
_cache = {}


def foto(src):
    if src not in _cache:
        im = Image.open(R(src)).convert("RGB")
        # que cubra el cuadro con margen para el zoom más grande
        esc = max(W * 1.2 / im.width, H * 1.2 / im.height, 1.0)
        if esc > 1.0:
            im = im.resize((round(im.width * esc), round(im.height * esc)), Image.LANCZOS)
        _cache[src] = im
    return _cache[src]


def cuadro_foto(c, u):
    im = foto(c["src"])
    p = u / c["dur"]
    pe = 0.15 * suave(p) + 0.85 * p                  # casi lineal: la cámara no se detiene
    z = c["zoom"][0] + (c["zoom"][1] - c["zoom"][0]) * pe
    (x0, y0), (x1, y1) = c["centro"]
    cx, cy = (x0 + (x1 - x0) * pe) * im.width, (y0 + (y1 - y0) * pe) * im.height
    cubre = max(W / im.width, H / im.height)          # escala que cubre el cuadro a zoom 1
    s = 1.0 / (cubre * z)                             # píxeles de la fuente por píxel de salida
    vw, vh = W * s, H * s
    cx = min(max(cx, vw / 2), im.width - vw / 2)
    cy = min(max(cy, vh / 2), im.height - vh / 2)
    out = im.transform((W, H), Image.AFFINE, (s, 0, cx - vw / 2, 0, s, cy - vh / 2), resample=Image.BICUBIC)
    a = np.asarray(out, dtype=np.float32) / 255.0
    if c.get("brillo"):
        lum = a.mean(axis=2, keepdims=True)
        alto = np.clip((lum - 0.62) / 0.3, 0, 1)
        tt = u * 7.3
        latido = 0.5 * math.sin(tt * 2.1) + 0.3 * math.sin(tt * 5.3 + 1.0) + 0.2 * math.sin(tt * 11.7)
        a = a * (1 + alto * c["brillo"] * latido)
    return a


def cuadros_seq(c):
    if "lista" not in c:
        c["lista"] = sorted(glob.glob(R(c["src"], "c_*.png")))
    return c["lista"]


def cuadro_seq(c, u):
    lista = cuadros_seq(c)
    if not lista:
        return np.zeros((H, W, 3), np.float32)
    i = min(int(u * FPS), len(lista) - 1)
    im = Image.open(lista[i]).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255.0


# ------------------------------------------------------------------ textos
def fuente(px, peso=300):
    f = ImageFont.truetype(FUENTE, px)
    try:
        f.set_variation_by_axes([peso])
    except Exception:
        pass
    return f


def texto_espaciado(d, xy, txt, f, color, esp=0.0):
    x, y = xy
    for ch in txt:
        d.text((x, y), ch, font=f, fill=color)
        x += f.getlength(ch) + esp
    return x


def ancho_espaciado(txt, f, esp):
    return sum(f.getlength(ch) + esp for ch in txt) - esp


def capa_titulo(num, titulo, linea):
    # una sombra suave abajo a la izquierda para leer sobre cielos claros
    y_, x_ = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.clip(1 - np.sqrt(((x_ - 80) / 1250) ** 2 + ((y_ - H) / 420) ** 2), 0, 1) ** 1.4 * 150
    im = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), g.astype(np.uint8)]), "RGBA")
    d = ImageDraw.Draw(im)
    x, y = 120, H - 250
    f_n, f_t, f_l = fuente(26, 500), fuente(70, 300), fuente(30, 400)
    texto_espaciado(d, (x, y), f"{num:02d}", f_n, (*ORO, 255), 6)
    d.line((x + 52, y + 16, x + 118, y + 16), fill=(*ORO, 200), width=2)
    texto_espaciado(d, (x, y + 34), titulo, f_t, (255, 255, 255, 255), 1.5)
    texto_espaciado(d, (x + 2, y + 128), linea, f_l, (235, 235, 235, 235), 0.6)
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.55)))
    return Image.alpha_composite(sombra, im)


def emblema(px):
    ruta = R("renders", "trailer", f"emblema-{px}.png")
    if not os.path.exists(ruta):
        subprocess.run(["rsvg-convert", "-w", str(px), "-h", str(px), R("sitio", "emblema.svg"), "-o", ruta], check=True)
    return Image.open(ruta).convert("RGBA")


def capa_portada(arriba, abajo):
    # Va sobre la nave en tierra: el bloque baja al piso limpio (tercio inferior)
    # para no cruzar el ala ni el tren, con un velo suave abajo y sombra al texto.
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    e = emblema(110)
    im.alpha_composite(e, (W // 2 - 55, 712))
    f_t, f_l = fuente(84, 300), fuente(32, 400)
    a = ancho_espaciado(arriba, f_t, 14)
    texto_espaciado(d, ((W - a) / 2, 836), arriba, f_t, (255, 255, 255, 255), 14)
    a = ancho_espaciado(abajo, f_l, 2)
    texto_espaciado(d, ((W - a) / 2, 950), abajo, f_l, (238, 238, 238, 245), 2)
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.55)))
    y = np.arange(H, dtype=np.float32)
    velo = np.clip((y - 640) / (H - 640), 0, 1) ** 1.6 * 0.42
    v = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    v.putalpha(Image.fromarray(np.repeat((velo * 255).astype(np.uint8)[:, None], W, axis=1)))
    return Image.alpha_composite(Image.alpha_composite(v, sombra), im)


def capa_cierre():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    e = emblema(110)
    im.alpha_composite(e, (W // 2 - 55, H // 2 - 230))
    f_t, f_l, f_u = fuente(84, 300), fuente(32, 400), fuente(30, 500)
    for txt, f, y, col, esp in (("AURELIA-300", f_t, H // 2 - 85, (255, 255, 255, 255), 14),
                                (TX["cierre"], f_l, H // 2 + 32, (230, 230, 230, 240), 1.2),
                                ("aurelia.capitaltorreon.com", f_u, H // 2 + 120, (*ORO, 255), 3)):
        a = ancho_espaciado(txt, f, esp)
        texto_espaciado(d, ((W - a) / 2, y), txt, f, col, esp)
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.6)))
    return Image.alpha_composite(sombra, im)


def sobre(a, capa, alfa, dy=0.0):
    if alfa <= 0:
        return a
    c = np.asarray(capa, dtype=np.float32) / 255.0
    if dy:
        c = np.roll(c, int(round(dy)), axis=0)
    k = c[..., 3:4] * alfa
    return a * (1 - k) + c[..., :3] * k


# ------------------------------------------------------------------ un cuadro
VIÑETA = None


def vineta():
    global VIÑETA
    if VIÑETA is None:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
        VIÑETA = (1 - 0.22 * np.clip(r - 0.55, 0, 1) ** 1.5)[..., None]
    return VIÑETA


def clip_en(c, u):
    if c["tipo"] == "negro":
        return np.zeros((H, W, 3), np.float32)
    if c["tipo"] == "seq":
        return cuadro_seq(c, u)
    if c["tipo"] == "congelar":
        prev = next(x for x in CLIPS if x["id"] == "aterrizaje")
        if "ultimo" not in CAPAS:
            lista = cuadros_seq(prev)
            CAPAS["ultimo"] = Image.open(lista[min(int(prev["dur"] * FPS), len(lista)) - 1]).convert("RGB").resize((W, H), Image.LANCZOS)
        im = CAPAS["ultimo"]
        z = 1.0 + 0.035 * (u / c["dur"])
        s_ = 1.0 / z
        vw, vh = W * s_, H * s_
        im = im.transform((W, H), Image.AFFINE, (s_, 0, (W - vw) / 2, 0, s_, (H - vh) * 0.45), resample=Image.BICUBIC)
        a = np.asarray(im, dtype=np.float32) / 255.0
        return a * (1 - 0.55 * suave(u / 2.4))
    return cuadro_foto(c, u)


CAPAS = {}


def cuadro(t):
    activos = [(c, t - T[c["id"]][0]) for c in CLIPS if T[c["id"]][0] <= t < T[c["id"]][1]]
    a = None
    for c, u in activos:
        img = clip_en(c, u)
        e = c.get("entra", 0.0)
        if a is None or e <= 0:
            a = img
        else:
            k = suave(u / e)
            a = a * (1 - k) + img * k
        if c.get("destello"):
            td = c.get("destello_t", 0.0)
            if td <= u < td + 1.2:
                k = suave((u - td) / 0.12) * (1 - suave((u - td - 0.12) / 1.0))
                a = a + (1 - a) * k * float(c["destello"])
    a = a * vineta()
    # portada
    i0, i1 = T["inicio"][0], T["tierra"][1] - 1.2
    if t < i1 + 0.2:
        u = t - i0
        al = suave((u - 1.4) / 1.1) * (1 - suave((u - (i1 - i0) + 1.2) / 1.0))
        a = sobre(a, CAPAS.setdefault("portada", capa_portada("AURELIA-300", TX["portada"])), al)
    # títulos
    for desde, hasta, num, tit, lin in TITULOS:
        t0, t1 = T[desde][0] + 0.35, T[hasta][1] - 0.35
        if t0 <= t <= t1:
            al = suave((t - t0) / 0.6) * (1 - suave((t - (t1 - 0.6)) / 0.6))
            dy = 10 * (1 - suave((t - t0) / 0.9))
            a = sobre(a, CAPAS.setdefault(num, capa_titulo(num, tit, lin)), al, dy)
    # cierre
    f0, f1 = T["final"]
    if t >= f0:
        u = t - f0
        al = suave((u - 0.6) / 1.0)
        a = sobre(a, CAPAS.setdefault("cierre", capa_cierre()), al)
        a = a * (1 - suave((t - (f1 - 1.2)) / 1.2))
    return np.clip(a, 0, 1)


# ------------------------------------------------------------------ armar
def marcas():
    M = {"inicio": 0.0, "tierra": T["tierra"][0]}
    M["despegue"] = T["despegue"][0]
    M["acelera"] = T["pista"][0]
    M["atmosfera"] = T["cuna"][0]
    M["fusion"] = T["fusion"][0]
    M["crucero"] = T["crucero"][0]
    M["volteo"] = T["volteo"][0]
    M["marte"] = T["marte"][0]
    M["entrada"] = T["entrada"][0]
    M["aterrizaje"] = T["aterrizaje"][0]
    M["toque"] = T["aterrizaje"][1] - 0.4
    M["final"] = T["final"][0]
    return M


def main():
    os.makedirs(R("renders", "trailer"), exist_ok=True)
    os.makedirs(R("sitio", "video"), exist_ok=True)
    wav = R("renders", "trailer", "musica.wav")
    print(f"duración {DUR:.1f} s · {int(DUR * FPS)} cuadros")
    for k, (a, b) in T.items():
        print(f"  {k:<11} {a:6.2f} → {b:6.2f}")
    MUS.generar(marcas(), DUR, wav)
    maestro = R("renders", "trailer", f"maestro{SUF}.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k",
           "-metadata", f"title={TX['titulo']}", "-metadata", f"artist={_RLR}", "-shortest", maestro]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    t0 = time.time()
    poster_t = T["tierra"][0] + 3.6           # la portada sobre la nave en tierra
    for i in range(n):
        t = i / FPS
        a = cuadro(t)
        b = (a * 255 + 0.5).astype(np.uint8)
        pr.stdin.write(b.tobytes())
        if abs(t - poster_t) < 0.5 / FPS:
            Image.fromarray(b).save(R("renders", "trailer", f"poster{SUF}.png"))
        if i % 120 == 0:
            print(f"  cuadro {i}/{n} · {time.time() - t0:.0f} s")
    pr.stdin.close()
    pr.wait()
    print("maestro", maestro)
    if PRUEBA:
        return
    web(maestro)


def web(maestro):
    """Versión para la página: debajo de 24 MB (límite de los archivos del sitio)."""
    dur = DUR
    kbps = int((23.0 * 8 * 1024) / dur) - 140               # lo que cabe, menos el audio
    salida = R("sitio", "video", f"aurelia-trailer{SUF}.mp4")
    pase = R("renders", "trailer", "pase")
    base = ["ffmpeg", "-y", "-loglevel", "error", "-i", maestro, "-c:v", "libx264", "-preset", "slow", "-b:v", f"{kbps}k",
            "-maxrate", f"{int(kbps * 1.6)}k", "-bufsize", f"{kbps * 2}k", "-pix_fmt", "yuv420p", "-profile:v", "high", "-tune", "film",
            "-passlogfile", pase]
    subprocess.run(base + ["-pass", "1", "-an", "-f", "mp4", "/dev/null"], check=True)
    subprocess.run(base + ["-pass", "2", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
                           "-metadata", f"title={TX['titulo']}", "-metadata", f"artist={_RLR}", salida], check=True)
    Image.open(R("renders", "trailer", f"poster{SUF}.png")).convert("RGB").save(R("sitio", "video", f"aurelia-trailer{SUF}.jpg"), quality=86, optimize=True, progressive=True)
    print("web", salida, f"{os.path.getsize(salida) / 1e6:.1f} MB · {kbps} kb/s")


if __name__ == "__main__":
    main()
