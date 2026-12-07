# RLR · AURELIA-300 — Ricardo López Reyero
# Escenas interiores: de renders/interior/<id>.jpg a sitio/img/interior-<id>-{960,1600,1920}.webp,
# la descarga en JPG y sitio/img/interiores.json para la caja de luz de /renders.
import json, os, sys, time
from PIL import Image, ImageFilter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTE = os.path.join(RAIZ, "renders", "interior")
IMG = os.path.join(RAIZ, "sitio", "img")
ANCHOS = (960, 1600, 1920)

ESCENAS = [
    ("domo-salida", "Domo Estelar: la Tierra al salir"),
    ("domo-nino", "Domo Estelar: la primera vez"),
    ("domo-volteo", "Domo Estelar: El Volteo, diez minutos sin peso"),
    ("domo-pareja", "Domo Estelar: la Vía Láctea en crucero"),
    ("domo-bar", "El bar del Domo de noche"),
    ("domo-llegada", "Domo Estelar: Marte al llegar"),
    ("mirador-marte", "Mirador privado para dos"),
    ("mirador-lectura", "Mirador privado: leer frente a las estrellas"),
    ("santuario", "Santuario bajo el óculo"),
    ("puente", "Puente de mando"),
    ("suite-tina-tierra", "Suite: tina para dos frente a la Tierra"),
    ("suite-tina-marte", "Suite: la tina y Marte en la mañana"),
    ("principal-bano", "Cabina Principal: baño con tina y vapor"),
    ("termas", "Las Termas"),
    ("suite-recamara", "Suite: despertar con la Vía Láctea"),
    ("cabina-familia", "Cabina doble: la familia y la ventana"),
    ("cabina-individual", "Cabina individual: escribir en el espacio"),
    ("asientos-cuna", "Asientos-cuna durante el ascenso"),
    ("comedor", "El comedor"),
    ("ping-pong", "Ping pong en la cubierta 17"),
]


def main(solo):
    ruta_json = os.path.join(IMG, "interiores.json")
    datos = json.load(open(ruta_json)) if os.path.exists(ruta_json) else {}
    fecha = time.strftime("%Y-%m-%d %Hh%M")
    orden = {}
    for slug, titulo in ESCENAS:
        clave = "interior-" + slug
        if solo and slug not in solo:
            if clave in datos:
                orden[clave] = datos[clave]
            continue
        im = Image.open(os.path.join(FUENTE, slug + ".jpg")).convert("RGB")
        im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=35, threshold=2))
        w, h = im.size
        for a in ANCHOS:
            r = im if a >= w else im.resize((a, round(h * a / w)), Image.LANCZOS)
            r.save(os.path.join(IMG, f"{clave}-{a}.webp"), "WEBP", quality=84, method=6)
        full = os.path.join(IMG, f"{clave}-full.jpg")
        im.save(full, "JPEG", quality=93, optimize=True, progressive=True)
        orden[clave] = {"titulo": titulo, "w": w, "h": h, "anchos": [a for a in ANCHOS if a <= w],
                        "mb": round(os.path.getsize(full) / 1e6, 1), "fecha": fecha, "foto": True}
        print("listo", slug, (w, h))
    if not solo or "domo-salida" in solo:
        im = Image.open(os.path.join(FUENTE, "domo-salida.jpg")).convert("RGB")
        w, h = im.size
        alto = round(w * 630 / 1200)
        im.crop((0, (h - alto) // 2, w, (h - alto) // 2 + alto)).resize((1200, 630), Image.LANCZOS) \
          .save(os.path.join(IMG, "tarjeta-interiores.jpg"), "JPEG", quality=88, optimize=True)
    with open(ruta_json, "w") as fh:
        json.dump(orden, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(set(sys.argv[1:]))
