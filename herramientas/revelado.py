# RLR · AURELIA-300 — revelado de los renders para la web
# Ricardo López Reyero · python3 herramientas/revelado.py
# Viñeta suave, aberración cromática lateral mínima y grano fino, como una foto real;
# salidas WebP responsivas, JPG de descarga, panorama del visor y tarjeta para WhatsApp.
import os, sys, json, shutil, datetime
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
REN = os.path.join(RAIZ, "renders")
IMG = os.path.join(RAIZ, "sitio", "img")
MOD = os.path.join(RAIZ, "sitio", "modelo")
os.makedirs(IMG, exist_ok=True)
FUENTE = os.path.join(AQUI, "fuentes", "Jost.ttf")

TOMAS = {
    "portada": ("AURELIA-300 en órbita baja", True),
    "heroe": ("Órbita baja sobre el golfo de California", True),
    "noche": ("Amanecer orbital", True),
    "marte": ("Llegada a Marte", True),
    "nariz": ("Nariz tallada como gema", True),
    "domo": ("Domo Estelar", True),
    "cola": ("Anillos de fusión y ranura de los láseres", True),
    "motor-pista": ("Despegue: los cuatro motores de aire sobre el mar", True, "motor_pista"),
    "motor-hipersonico": ("Mach 5.5 a 26 km", True, "motor_hipersonico"),
    "motor-salida": ("Salida: la fusión enciende de noche", True, "motor_salida"),
    "motor-crucero": ("Crucero a 1 g: el hilo violeta", True, "motor_crucero"),
    "motor-cerca": ("La cola de cerca: toberas, pilones y anillos", True, "motor_cerca"),
    "puerto": ("El nombre, el emblema y el puerto", True),
    "escala": ("En tierra: tren, escalinata y una persona para la escala", True),
    "maqueta": ("La maqueta impresa a escala 1:500", True, "maqueta_maqueta"),
    "maqueta-cerca": ("Maqueta: nombre, emblema y puerto grabados", True, "maqueta_cerca"),
    "maqueta-motores": ("Maqueta: góndolas, toberas y anillos de fusión", True, "maqueta_motores"),
    "planta": ("Planta superior", False),
    "perfil": ("Perfil lateral", False),
    "vientre": ("Vientre", False),
}


def fuente(px, peso=b"Light"):
    f = ImageFont.truetype(FUENTE, px)
    try:
        f.set_variation_by_name(peso)
    except Exception:
        pass
    return f


def revelar(im, semilla=181218):
    """Viñeta, aberración cromática lateral y grano (en lineal aproximado)."""
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255.0
    h, w, _ = a.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (w - 1) / 2, (h - 1) / 2
    rn = np.sqrt(((xx - cx) / (w / 2)) ** 2 + ((yy - cy) / (w / 2)) ** 2)
    # aberración cromática: rojo un poco hacia fuera, azul hacia dentro (≤ 0.6 px en la esquina)
    k = 0.6 / (w / 2)
    def escalar(canal, f):
        xs = cx + (xx - cx) * f; ys = cy + (yy - cy) * f
        x0 = np.clip(np.floor(xs).astype(int), 0, w - 2); y0 = np.clip(np.floor(ys).astype(int), 0, h - 2)
        fx = xs - x0; fy = ys - y0
        c = canal
        return (c[y0, x0] * (1 - fx) * (1 - fy) + c[y0, x0 + 1] * fx * (1 - fy) + c[y0 + 1, x0] * (1 - fx) * fy + c[y0 + 1, x0 + 1] * fx * fy)
    a[..., 0] = escalar(a[..., 0], 1 + k * 1.0)
    a[..., 2] = escalar(a[..., 2], 1 - k * 1.0)
    # viñeta muy suave
    a *= (1.0 - 0.16 * np.clip(rn, 0, 1.6) ** 2.4)[..., None]
    # grano fino, más en los medios tonos
    rng = np.random.default_rng(semilla)
    g = rng.normal(0, 1, (h, w)).astype(np.float32)
    g = np.asarray(Image.fromarray(((g * 0.25 + 0.5) * 255).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.45))).astype(np.float32) / 255.0 - 0.5
    lum = a.mean(-1, keepdims=True)
    a += g[..., None] * 0.030 * (4 * lum * (1 - lum) + 0.15)
    return Image.fromarray((a.clip(0, 1) * 255 + 0.5).astype(np.uint8))


def guardar_responsivo(im, nombre, anchos, alfa=False):
    hechos = []
    if im.width < max(anchos):
        anchos = [a for a in anchos if a < im.width] + [im.width]
    for wpx in anchos:
        if wpx > im.width:
            continue
        r = im.resize((wpx, round(im.height * wpx / im.width)), Image.LANCZOS) if wpx != im.width else im
        r.save(os.path.join(IMG, f"{nombre}-{wpx}.webp"), "WEBP", quality=90 if not alfa else 92, method=6)
        hechos.append(wpx)
    return hechos


def tarjeta(heroe):
    """Tarjeta de 1200×630 para WhatsApp y redes."""
    W, H = 1200, 630
    im = heroe.copy()
    esc = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * esc), round(im.height * esc)), Image.LANCZOS)
    x0 = (im.width - W) // 2; y0 = (im.height - H) // 3
    im = im.crop((x0, y0, x0 + W, y0 + H)).convert("RGB")
    sombra = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(sombra)
    for i in range(W):
        d.line([(i, 0), (i, H)], fill=int(200 * max(0, 1 - i / (W * 0.55)) ** 1.6))
    negro = Image.new("RGB", (W, H), (3, 4, 6))
    im = Image.composite(negro, im, sombra)
    d = ImageDraw.Draw(im)
    d.text((60, 58), "AURELIA-300", font=fuente(80, b"Light"), fill=(242, 240, 234))
    d.text((64, 156), "La aeronave interplanetaria Tierra–Marte", font=fuente(32, b"Light"), fill=(214, 210, 200))
    d.text((64, 206), "300 pasajeros · 2 a 5 días · 1 g todo el trayecto", font=fuente(24, b"Regular"), fill=(201, 162, 74))
    im.save(os.path.join(IMG, "tarjeta.jpg"), "JPEG", quality=90, optimize=True, progressive=True)


def main():
    # con nombres en la línea de comandos, solo esas tomas (el resto del manifiesto se conserva)
    solo = set(sys.argv[1:])
    manifiesto = {}
    if solo and os.path.exists(os.path.join(IMG, "renders.json")):
        manifiesto = json.load(open(os.path.join(IMG, "renders.json")))
    for nombre, t in TOMAS.items():
        if solo and nombre not in solo:
            continue
        titulo, foto = t[0], t[1]
        src = os.path.join(REN, f"{t[2] if len(t) > 2 else nombre}.png")
        if not os.path.exists(src):
            print("falta", nombre)
            continue
        im = Image.open(src)
        alfa = im.mode in ("RGBA", "LA") or (im.mode == "I;16" and False)
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA" if alfa else "RGB")
        cuando = datetime.datetime.fromtimestamp(os.path.getmtime(src))
        if foto:
            im = revelar(im)
            im.save(os.path.join(IMG, f"{nombre}-full.jpg"), "JPEG", quality=92, optimize=True, progressive=True, subsampling=0)
            anchos = guardar_responsivo(im, nombre, [960, 1600, 2560])
        else:
            im = im.convert("RGBA")
            im.save(os.path.join(IMG, f"{nombre}-full.png"), optimize=True)
            anchos = guardar_responsivo(im, nombre, [960, 1600, 2560], alfa=True)
        full = os.path.join(IMG, f"{nombre}-full.{'jpg' if foto else 'png'}")
        manifiesto[nombre] = {"titulo": titulo, "w": im.width, "h": im.height, "anchos": anchos,
                              "mb": round(os.path.getsize(full) / 1e6, 1),
                              "fecha": cuando.strftime("%Y-%m-%d %Hh%M"), "foto": foto}
        print("listo", nombre, im.size)
        if nombre == "heroe" and not os.path.exists(os.path.join(REN, "tarjeta.png")):
            tarjeta(im)
    # tarjeta para WhatsApp: toma propia con la nave a la derecha y el texto sobre el espacio
    tj = os.path.join(REN, "tarjeta.png")
    if os.path.exists(tj) and (not solo or "tarjeta" in solo):
        tarjeta(revelar(Image.open(tj).convert("RGB")))
        print("tarjeta lista")
    with open(os.path.join(IMG, "renders.json"), "w") as fh:
        json.dump(manifiesto, fh, ensure_ascii=False, indent=1)
    # panorama del visor
    pl = os.path.join(REN, "pano_lineal.png")
    if os.path.exists(pl) and not solo:
        p = Image.open(pl).convert("RGB")
        p.save(os.path.join(MOD, "cielo-8k.jpg"), "JPEG", quality=88, optimize=True, progressive=True)
        p.resize((4096, 2048), Image.LANCZOS).save(os.path.join(MOD, "cielo-4k.jpg"), "JPEG", quality=88, optimize=True, progressive=True)
        print("panorama listo")
    ph = os.path.join(REN, "pano.hdr")
    if os.path.exists(ph) and not solo:
        shutil.copy(ph, os.path.join(MOD, "cielo.hdr"))
        print("cielo hdr listo")


if __name__ == "__main__":
    main()
