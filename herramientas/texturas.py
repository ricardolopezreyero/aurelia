# RLR · AURELIA-300 — texturas propias: venas de hoja, letras, emblema, matrícula, perfil
# Ricardo López Reyero · python3 herramientas/texturas.py
import os, sys, json, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, "blender"))
import forma as F

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

TEX = os.path.join(RAIZ, "blender", "tex")
WEB = os.path.join(RAIZ, "sitio", "modelo")
os.makedirs(TEX, exist_ok=True)
os.makedirs(WEB, exist_ok=True)
FUENTE = os.path.join(AQUI, "fuentes", "Jost.ttf")


def fuente(px, peso=b"ExtraLight"):
    f = ImageFont.truetype(FUENTE, px)
    f.set_variation_by_name(peso)
    return f


# ---------------------------------------------------------------- perfil (para shaders)
def perfil(n=2048):
    s = np.linspace(0, F.LARGO, n)
    b = F.b_le(s)
    d, w = F.linea_aurora(s)
    m = np.interp(s, F.S, np.gradient(F.B, F.DS))
    k = 1.0 / np.sqrt(1 + m * m)
    datos = np.stack([b, d, w, k], -1).astype(np.float32)
    np.save(os.path.join(TEX, "perfil.npy"), datos)
    # para la web: Float16 empaquetado en JSON compacto (1024 muestras)
    s2 = np.linspace(0, F.LARGO, 1024)
    b2 = F.b_le(s2); d2, w2 = F.linea_aurora(s2)
    m2 = np.interp(s2, F.S, np.gradient(F.B, F.DS)); k2 = 1 / np.sqrt(1 + m2 * m2)
    with open(os.path.join(WEB, "perfil.json"), "w") as fh:
        json.dump({"n": 1024, "largo": F.LARGO, "b": np.round(b2, 4).tolist(), "d": np.round(d2, 4).tolist(),
                   "w": np.round(w2, 5).tolist(), "k": np.round(k2, 4).tolist(),
                   "domo": F.DOMO, "oculo": F.OCULO, "puerto": F.PUERTO, "_a": "RLR"}, fh, separators=(",", ":"))
    print("perfil listo")


# ---------------------------------------------------------------- venas de hoja
def venas(W=16384, H=8192, salida_w=8192):
    """Conductos de calor bajo los radiadores, ramificados como las venas de una hoja:
    el pecíolo en los reactores (popa, al centro) y el nervio central por la espina."""
    rnd = random.Random(181218)
    img = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(img)
    pxm = W / F.LARGO  # px por metro

    def P(s, y):
        return (s * pxm, (F.SEMI - y) * pxm)

    def limite(s, y):
        b = float(F.b_le(s)); d, _ = F.linea_aurora(np.array([s]))
        return abs(y) < b - float(d[0]) - 0.35 and s < float(F.s_te(np.array([y]))[0]) - 0.6

    def trazo(pts, w0, w1):
        n = len(pts)
        for i in range(n - 1):
            w = w0 + (w1 - w0) * i / max(1, n - 2)
            dr.line([P(*pts[i]), P(*pts[i + 1])], fill=255, width=max(1, int(round(w * pxm))))

    # nervio central
    mid = [(s, 0.0) for s in np.linspace(116, 52, 200)]
    trazo(mid, 0.07, 0.035)
    for lado in (1,):
        for s0 in np.arange(55.0, 114.0, 4.4):
            # vena secundaria: sale hacia adelante y se curva hacia el borde
            ang = math.radians(48 + 10 * (s0 - 55) / 60 + rnd.uniform(-3, 3))
            s, y = s0, 0.0
            pts = [(s, y)]
            paso = 0.35
            dirx, diry = -math.cos(ang), math.sin(ang) * lado
            largo = 0
            while limite(s, y) and largo < 60:
                s += dirx * paso; y += diry * paso; largo += paso
                # se va abriendo hacia el borde
                a = math.atan2(diry, dirx) - lado * 0.0045
                dirx, diry = math.cos(a), math.sin(a)
                pts.append((s, y))
            if len(pts) > 3:
                trazo(pts, 0.035, 0.012)
                # terciarias alternadas
                for j in range(8, len(pts) - 4, 7):
                    if rnd.random() < 0.85:
                        bs, by = pts[j]
                        sub = rnd.choice((1, -1))
                        a = math.atan2(diry, dirx) + sub * math.radians(rnd.uniform(32, 52))
                        tx, ty = math.cos(math.atan2(pts[j + 1][1] - by, pts[j + 1][0] - bs) + sub * math.radians(rnd.uniform(32, 52))), \
                                 math.sin(math.atan2(pts[j + 1][1] - by, pts[j + 1][0] - bs) + sub * math.radians(rnd.uniform(32, 52)))
                        q = [(bs, by)]
                        L = rnd.uniform(1.6, 4.2)
                        for k in range(int(L / 0.3)):
                            bs += tx * 0.3; by += ty * 0.3
                            if not limite(bs, by):
                                break
                            q.append((bs, by))
                        if len(q) > 2:
                            trazo(q, 0.012, 0.005)
    # simetría perfecta: un lado se dibuja y el otro es su espejo
    from PIL import ImageChops
    img = ImageChops.lighter(img, img.transpose(Image.FLIP_TOP_BOTTOM))
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    img = img.resize((salida_w, salida_w // 2), Image.LANCZOS)
    img.save(os.path.join(TEX, "venas.png"))
    img.resize((4096, 2048), Image.LANCZOS).save(os.path.join(WEB, "venas.png"))
    print("venas listas")


# ---------------------------------------------------------------- silueta y emblema
def silueta_planta(n=400):
    s = np.linspace(0, F.LARGO, n)
    b = np.minimum(F.b_le(s), F.SEMI)
    te = F.s_te(b)
    pts = [(si, bi) for si, bi, ti in zip(s, b, te) if si <= ti]
    ys = np.linspace(F.SEMI, -F.SEMI, 120)
    cola = [(float(F.s_te(np.array([y]))[0]), y) for y in ys]
    abajo = [(si, -bi) for si, bi in pts[::-1]]
    return pts + cola + abajo


def emblema_svg(tam=512, trazo=10, color="#C9A24A", fondo=None):
    """La A: la silueta de la nave vista desde arriba (nariz arriba) dentro de un anillo fino."""
    sil = silueta_planta()
    c = tam / 2
    R = tam * 0.46
    esc = (R * 1.32) / F.LARGO
    pts = []
    for s, y in sil:
        X = c + y * esc
        Y = c - R * 0.70 + s * esc
        pts.append(f"{X:.2f},{Y:.2f}")
    poli = " ".join(pts)
    bg = f'<rect width="{tam}" height="{tam}" rx="{tam*0.22:.0f}" fill="{fondo}"/>' if fondo else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {tam} {tam}" data-author="RLR">{bg}'
            f'<circle cx="{c}" cy="{c}" r="{R:.1f}" fill="none" stroke="{color}" stroke-width="{trazo}"/>'
            f'<polygon points="{poli}" fill="{color}"/>'
            f'<rect x="{c - R*0.5:.1f}" y="{c + R*0.10:.1f}" width="{R*1.0:.1f}" height="{max(2, trazo*1.1):.1f}" fill="{fondo or "#05070a"}"/></svg>')


def dibujar_emblema(dr, cx, cy, R, color=255, grosor=4):
    sil = silueta_planta()
    esc = (R * 1.32) / F.LARGO
    pts = [(cx + y * esc, cy - R * 0.70 + s * esc) for s, y in sil]
    dr.ellipse([cx - R, cy - R, cx + R, cy + R], outline=color, width=grosor)
    dr.polygon(pts, fill=color)
    # la ranura del IMA como travesaño de la A
    dr.rectangle([cx - R * 0.5, cy + R * 0.10, cx + R * 0.5, cy + R * 0.10 + grosor * 1.1], fill=0)


# ---------------------------------------------------------------- letras sobre el lomo
LETRAS = dict(s0=74.0, s1=101.0, y0=-3.0, y1=3.0)   # rectángulo del calco (m)
MATRICULA = dict(s0=36.0, s1=68.0, y0=-4.0, y1=4.0)   # delante de la escalinata


def letras():
    """AURELIA en titanio champagne, letras finas y muy espaciadas, más el emblema."""
    L = LETRAS
    W = 8192
    pxm = W / (L["s1"] - L["s0"])
    H = int(round((L["y1"] - L["y0"]) * pxm))
    img = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(img)
    alto = 1.45 * pxm                      # letras de 1.45 m
    f = fuente(int(alto * 1.36), b"Light")
    texto = "AURELIA"
    esp = 0.92 * pxm                       # muy espaciadas
    anchos = [dr.textlength(ch, font=f) for ch in texto]
    total = sum(anchos) + esp * (len(texto) - 1)
    # el texto se lee de cola a nariz desde estribor: x de imagen = hacia la nariz
    # imagen: columna 0 = s1 (popa) … W = s0 (proa)
    x = (W - total) / 2 + 0.06 * W
    yb = H / 2
    for ch, a in zip(texto, anchos):
        dr.text((x, yb), ch, font=f, fill=255, anchor="lm")
        x += a + esp
    # emblema a popa del nombre
    dibujar_emblema(dr, int(0.11 * W), int(H / 2), int(1.25 * pxm), 255, max(3, int(0.06 * pxm)))
    img.save(os.path.join(TEX, "letras.png"))
    img.resize((4096, H * 4096 // W), Image.LANCZOS).save(os.path.join(WEB, "letras.png"))
    print("letras listas", W, H)


def matricula():
    M = MATRICULA
    W = 4096
    pxm = W / (M["s1"] - M["s0"])
    H = int(round((M["y1"] - M["y0"]) * pxm))
    img = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(img)
    f = fuente(int(3.2 * pxm), b"Light")
    # vista desde abajo: se lee con la nariz a la derecha mirando hacia arriba
    dr.text((W / 2, H / 2), "AUR-300-01", font=f, fill=255, anchor="mm")
    img = img.transpose(Image.FLIP_TOP_BOTTOM)
    img.save(os.path.join(TEX, "matricula.png"))
    img.resize((2048, H * 2048 // W), Image.LANCZOS).save(os.path.join(WEB, "matricula.png"))
    print("matrícula lista")


if __name__ == "__main__":
    perfil()
    letras()
    matricula()
    venas()
    with open(os.path.join(RAIZ, "sitio", "emblema.svg"), "w") as fh:
        fh.write(emblema_svg(512, 12, "#C9A24A"))
    print("emblema listo")
