# RLR · AURELIA-300 — texturas propias: venas de hoja, letras, emblema, matrícula, perfil
# Ricardo López Reyero · python3 herramientas/texturas.py
import os, sys, json, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, "blender"))
import forma as F
import sistemas as SI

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


# ---------------------------------------------------------------- radiadores: tabla y venas
def radiadores():
    """Tabla de paneles activos (16 × 64, un píxel por panel) para Blender y la web, y
    sistemas.json con compuertas, antenas y paneles para el visor."""
    P = SI.paneles_radiador()
    t = SI.tabla_radiador(P)
    Image.fromarray((t * 255).astype(np.uint8), "L").save(os.path.join(TEX, "radiadores.png"))
    Image.fromarray((t * 255).astype(np.uint8), "L").save(os.path.join(WEB, "radiadores.png"))
    with open(os.path.join(WEB, "sistemas.json"), "w") as fh:
        json.dump(SI.a_json(), fh, ensure_ascii=False, separators=(",", ":"))
    m = np.flipud(SI.mascara_radiador(8192, 4096)).astype(np.uint8) * 255   # fila 0 = y +30 (arriba de la imagen = v 1)
    im = Image.fromarray(m, "L").filter(ImageFilter.GaussianBlur(0.8))
    im.save(os.path.join(TEX, "radiador.png"))
    im.resize((4096, 2048), Image.LANCZOS).save(os.path.join(WEB, "radiador.png"))
    r = SI.resumen()
    print("radiadores", r)
    return P


def venas(W=16384, H=8192, salida_w=8192):
    """Conductos de calor bajo los radiadores. Dos colectores (ida y vuelta) corren por la
    espina desde los reactores; en cada fila de paneles sale un ramal por la junta de arco
    y cada panel lleva su propia hoja: nervio central y venas secundarias que no cruzan
    el borde del panel. Así se puede cambiar un panel sin tocar a sus vecinos. En el
    pliegue de los winglets el ramal se corta y lo cruza un puente flexible protegido."""
    P = SI.paneles_radiador()
    img = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(img)
    pxm = W / F.LARGO

    def Pt(s, y):
        return (s * pxm, (F.SEMI - y) * pxm)

    def linea(pts, w):
        dr.line([Pt(*p) for p in pts], fill=255, width=max(1, int(round(w * pxm))), joint="curve")

    def polar(r, a):
        return (r * math.cos(a), r * math.sin(a))

    dphi, drr, k = SI.DPHI, SI.DR, SI.RAYOS_POR_PANEL
    # colectores: ida y vuelta a 1.7 y 2.3 m del eje, de la popa al primer panel
    s_ini = min(p["s"] for p in P) - 2.0
    for yc, w in ((1.7, 0.10), (2.3, 0.10)):
        linea([(s, yc) for s in np.linspace(116.0, s_ini, 120)], w)
    filas = {}
    alimentadores = []                          # del colector al ramal, por la junta de arco
    for p in P:
        filas.setdefault(p["j"], []).append(p)
    for j, ps in filas.items():
        r = j * drr + 0.30                       # el ramal corre justo dentro de la fila
        a_fin = max((p["i"] + 1) * k * dphi for p in ps) - 0.35 / r
        a0 = math.asin(min(1.0, 2.3 / r))
        alimentadores.append([polar(r, a) for a in np.linspace(math.asin(min(1.0, 1.7 / r)), math.asin(min(1.0, 3.6 / r)), 12)])
        hay_winglet = any(abs(p["y"]) > F.WINGLET_Y for p in ps)
        tramo = []
        for a in np.linspace(a0, a_fin, 200):
            s_, y_ = polar(r, a)
            if abs(y_ - F.WINGLET_Y) < 0.55:     # pliegue: el ramal se interrumpe
                if len(tramo) > 1:
                    linea(tramo, 0.05)
                tramo = []
                continue
            tramo.append((s_, y_))
        if len(tramo) > 1:
            linea(tramo, 0.05)
        if hay_winglet:                          # puente flexible protegido
            a_h = math.asin(min(1.0, F.WINGLET_Y / r))
            linea([polar(r - 0.08, a_h - 0.7 / r), polar(r - 0.08, a_h + 0.7 / r)], 0.018)
            linea([polar(r + 0.08, a_h - 0.7 / r), polar(r + 0.08, a_h + 0.7 / r)], 0.018)
    # la hoja de cada panel
    for p in P:
        i, j = p["i"], p["j"]
        a0, a1 = i * k * dphi, (i + 1) * k * dphi
        r0, r1 = j * drr, (j + 1) * drr
        am = 0.5 * (a0 + a1)
        nerv = [polar(r, am) for r in np.linspace(r0 + 0.30, r1 - 0.35, 30)]
        linea(nerv, 0.026)
        mitad = 0.5 * (a1 - a0)
        for n_, r in enumerate(np.linspace(r0 + 0.65, r1 - 0.75, 5)):
            for sg in (1, -1):
                pts = []
                for t in np.linspace(0, 1, 14):
                    rr = r + 0.55 * t
                    aa = am + sg * t * (mitad - 0.22 / rr)
                    pts.append(polar(rr, aa))
                linea(pts, 0.013 - 0.003 * (n_ / 4))
    from PIL import ImageChops
    # recorte: nada de venas fuera de la zona útil ni sobre lo que se abre (los colectores sí)
    mw, mh = 1200, 600
    m = np.zeros((mh, mw), np.uint8)
    for r_ in range(mh):
        y_ = F.SEMI - (r_ + 0.5) * F.LARGO / mw
        for c_ in range(mw):
            s_ = (c_ + 0.5) * F.LARGO / mw
            if y_ >= 0 and SI._region(s_, y_):
                m[r_, c_] = 255
    mascara = Image.fromarray(m, "L").filter(ImageFilter.MaxFilter(3)).resize((W, H), Image.BILINEAR)
    col = Image.new("L", (W, H), 0)
    dc = ImageDraw.Draw(col)
    for yc in (1.7, 2.3):
        dc.line([Pt(116.0, yc), Pt(s_ini, yc)], fill=255, width=max(1, int(round(0.10 * pxm))))
    for a_ in alimentadores:
        dc.line([Pt(*q) for q in a_], fill=255, width=max(1, int(round(0.05 * pxm))))
    img = ImageChops.lighter(ImageChops.multiply(img, mascara), col)
    img = ImageChops.lighter(img, img.transpose(Image.FLIP_TOP_BOTTOM))     # el otro lado, en espejo
    img = img.filter(ImageFilter.GaussianBlur(1.1))
    img = img.resize((salida_w, salida_w // 2), Image.LANCZOS)
    img.save(os.path.join(TEX, "venas.png"))
    img.resize((4096, 2048), Image.LANCZOS).save(os.path.join(WEB, "venas.png"))
    print("venas listas", len(P), "paneles por lado")


# ---------------------------------------------------------------- rótulos de servicio
ROTULOS = ["ACCESO  \u2192", "COHETE", "TREN", "AGUA", "ENERG\u00cdA 115 V", "DATOS", "NO PISAR", "CARGA"]


def rotulos():
    """Atlas de rótulos de servicio: letras de 4 a 6 cm en grafito que sólo se leen de
    cerca (a 500 m desaparecen). Cada celda es 1024 × 128 px = 0.80 × 0.10 m."""
    n = len(ROTULOS)
    W, H = 1024, 128
    img = Image.new("L", (W, H * n), 0)
    dr = ImageDraw.Draw(img)
    f = fuente(78, b"Medium")
    for k, t in enumerate(ROTULOS):
        dr.text((W / 2, H * k + H / 2), t, font=f, fill=255, anchor="mm")
    img.save(os.path.join(TEX, "rotulos.png"))
    img.save(os.path.join(WEB, "rotulos.png"))
    print("rótulos listos")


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
MATRICULA = dict(s0=33.0, s1=61.0, y0=-4.0, y1=4.0)   # entre el tren de nariz y los cohetes delanteros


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
    radiadores()
    venas()
    rotulos()
    with open(os.path.join(RAIZ, "sitio", "emblema.svg"), "w") as fh:
        fh.write(emblema_svg(512, 12, "#C9A24A"))
    print("emblema listo")
