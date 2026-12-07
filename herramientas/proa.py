# RLR · AURELIA-300 — empaca la proa (blender/proa.py) en 4 PNG para el viaje de capitaltorreon.com
# python3 herramientas/proa.py <proa.npz> <carpeta_salida> [anchos…]   (por omisión 3600 y 1800)
#
#   proa-color-<w>.png   RGB = color difuso (sRGB)          A = cobertura
#   proa-brillo-<w>.png  RGB = color del reflejo (sRGB)      A = rugosidad
#   proa-normal-<w>.png  RGB = normal en el marco de la cámara (derecha, arriba, adelante) · 0.5 + 0.5
#                        A = oclusión ambiental
#   proa-luz-<w>.png     RGB = luces propias (sRGB), escaladas por «luz_max» de proa.json
# Los pases de Cycles vienen premultiplicados por la cobertura en los bordes: aquí se dividen
# y se extienden hacia afuera para que el filtrado de la tarjeta no traiga orillas negras.
import sys, os, json
import numpy as np
from PIL import Image

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x < 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def extiende(img, valido, pasos=24):
    """Rellena lo transparente con el promedio de los vecinos válidos (anillo por anillo)."""
    img = img.copy(); v = valido.astype(np.float32)
    for _ in range(pasos):
        if v.min() > 0:
            break
        s = np.zeros_like(img); n = np.zeros(v.shape, np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                vv = np.roll(np.roll(v, dy, 0), dx, 1)
                s += np.roll(np.roll(img, dy, 0), dx, 1) * vv[..., None]
                n += vv
        nuevo = (v == 0) & (n > 0)
        img[nuevo] = s[nuevo] / n[nuevo][:, None]
        v = np.where(nuevo, 1.0, v)
    return img


def u8(x):
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


def main():
    z = np.load(sys.argv[1]); dest = sys.argv[2]
    anchos = [int(a) for a in sys.argv[3:]] or [3600, 1800]
    os.makedirs(dest, exist_ok=True)
    a = np.clip(z["alfa"], 0, 1)
    k = np.where(a > 1e-3, 1 / np.maximum(a, 1e-3), 0)[..., None]
    valido = a > 0.02
    dif = extiende(z["dif"] * k, valido)
    bri = extiende(z["bri"] * k, valido)
    nw = z["nor"] * k
    nc = np.stack([-nw[..., 1], nw[..., 2], nw[..., 0]], -1)          # mundo (X adelante, Z arriba) → cámara
    nc = extiende(nc, valido)
    nc /= np.maximum(np.linalg.norm(nc, axis=-1, keepdims=True), 1e-6)
    ao = extiende((z["ao"] * k[..., 0])[..., None], valido)[..., 0]
    rugo = extiende((z["rugo"] * k[..., 0])[..., None], valido)[..., 0]
    emi = z["emi"]                                                  # la luz propia se queda premultiplicada
    luz_max = float(max(emi.max(), 1e-6))
    meta = json.loads(str(z["meta"]))
    capas = {
        "color": np.dstack([u8(srgb(dif)), u8(a)]),
        "brillo": np.dstack([u8(srgb(bri)), u8(rugo)]),
        "normal": np.dstack([u8(nc * 0.5 + 0.5), u8(ao)]),
        "luz": u8(srgb(emi / luz_max)),
    }
    h0, w0 = a.shape
    for w in anchos:
        h = round(h0 * w / w0)
        for nombre, arr in capas.items():
            im = Image.fromarray(arr)
            if w != w0:
                im = im.resize((w, h), Image.LANCZOS)
            im.save(os.path.join(dest, f"proa-{nombre}-{w}.png"), optimize=True)
    meta.update({"luz_max": luz_max, "anchos": anchos, "alto_por_ancho": h0 / w0})
    with open(os.path.join(dest, "proa.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print("listo", dest, meta)


if __name__ == "__main__":
    main()
