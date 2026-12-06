# RLR · AURELIA-300 — cortes técnicos de los motores (SVG)
# Ricardo López Reyero · python3 herramientas/motores_svg.py
# motor-aire.svg · motor-fusion.svg · perla.svg · motores-instalacion.svg
# Las líneas de campo del anillo se calculan con Biot–Savart, no se dibujan a ojo.
import os, sys, json, math
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, "blender"))
import forma as F

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

IMG = os.path.join(RAIZ, "sitio", "img")
D = json.load(open(os.path.join(RAIZ, "sitio", "datos", "motores.json")))

C = dict(linea="#ebe8e1", tenue="#a9acb2", fondo="#0a0b0d", casco="#1a1c20", casco2="#24272c",
         h2="#5b8cff", he="#c9a24a", aire="#d8dde6", lox="#9fe8ff", fuego="#ffb36b",
         plasma="#ff8fb8", violeta="#a98bff", campo="#1fb5a8", agua="#3a6fd8", tungsteno="#6d6f73",
         champan="#d9c7a0", laser="#7cf2c8")
FUENTE = 'font-family="Jost, Futura, Avenir Next, system-ui, sans-serif"'


def f(x):
    return f"{x:.1f}".rstrip("0").rstrip(".")


def es(n):
    """Número con coma de miles y punto decimal (como en el resto de la página)."""
    return f"{n:,.0f}"


class Svg:
    def __init__(self, w, h, titulo):
        self.w, self.h, self.p = w, h, []
        self.titulo = titulo
        self.defs = []

    def add(self, s):
        self.p.append(s)

    def linea(self, pts, color, ancho=1.5, extra=""):
        d = "M" + " ".join(f"{f(x)},{f(y)}" for x, y in pts)
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{ancho}" stroke-linejoin="round" stroke-linecap="round" {extra}/>')

    def poli(self, pts, relleno, borde="none", ancho=1.0, extra=""):
        d = "M" + " ".join(f"{f(x)},{f(y)}" for x, y in pts) + "Z"
        self.add(f'<path d="{d}" fill="{relleno}" stroke="{borde}" stroke-width="{ancho}" stroke-linejoin="round" {extra}/>')

    def texto(self, x, y, t, tam=13, color=None, ancla="start", peso=400, extra=""):
        color = color or C["tenue"]
        self.add(f'<text x="{f(x)}" y="{f(y)}" font-size="{tam}" fill="{color}" text-anchor="{ancla}" font-weight="{peso}" {extra}>{t}</text>')

    def num(self, x, y, n, color=None):
        color = color or C["linea"]
        self.add(f'<g class="num" data-n="{n}"><circle cx="{f(x)}" cy="{f(y)}" r="10.5" fill="{C["fondo"]}" stroke="{color}" stroke-width="1.2"/>'
                 f'<text x="{f(x)}" y="{f(y + 4.3)}" font-size="12" fill="{color}" text-anchor="middle" font-weight="500">{n}</text></g>')

    def flecha(self, pts, color, ancho=2.0, extra=""):
        self.linea(pts, color, ancho, f'marker-end="url(#fl-{color[1:]})" {extra}')
        if f'id="fl-{color[1:]}"' not in "".join(self.defs):
            self.defs.append(f'<marker id="fl-{color[1:]}" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
                             f'<path d="M0,1 L9,5 L0,9 z" fill="{color}"/></marker>')

    def guardar(self, nombre, etiqueta):
        cab = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{etiqueta}" '
               f'data-author="RLR" data-rev="181218" {FUENTE}>\n<title>{self.titulo}</title>\n<!-- RLR · Ricardo López Reyero -->\n')
        defs = "<defs>" + "".join(self.defs) + "</defs>\n" if self.defs else ""
        with open(os.path.join(IMG, nombre), "w") as fh:
            fh.write(cab + defs + "\n".join(self.p) + "\n</svg>\n")
        print("SVG", nombre)


# ============================================================================ motor de aire
def motor_aire():
    A = D["aire"]
    s = Svg(1200, 600, "Motor de aire preenfriado de AURELIA-300 (corte esquemático)")
    s.defs.append('<pattern id="tanque" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                  f'<line x1="0" y1="0" x2="0" y2="8" stroke="{C["h2"]}" stroke-width="1" opacity=".35"/></pattern>')
    s.defs.append(f'<linearGradient id="llama" x1="0" x2="1"><stop offset="0" stop-color="{C["fuego"]}" stop-opacity=".9"/>'
                  f'<stop offset=".35" stop-color="#9fb6ff" stop-opacity=".55"/><stop offset="1" stop-color="#9fb6ff" stop-opacity="0"/></linearGradient>')
    y0, y1 = 150.0, 360.0          # piel de la góndola (arriba: casco)
    # casco encima (el vientre de la nave) y góndola
    s.poli([(20, 60), (1180, 60), (1180, y0 - 6), (20, y0 - 6)], C["casco"])
    s.texto(34, 86, "VIENTRE DE LA NAVE (cerámica negra)", 11, C["tenue"], peso=500, extra='letter-spacing="1.5"')
    piel = [(70, y0), (1030, y0), (1050, y0 + 18), (1050, y1 - 18), (1030, y1), (110, y1), (70, y0 + 64)]
    s.poli(piel, C["casco2"], C["tenue"], 1.2)
    # --- 1 toma 2D con rampas móviles y choques oblicuos
    rampa = [(30, y0 - 6), (95, y0 + 10), (150, y0 + 34), (205, y0 + 62)]
    s.linea(rampa, C["linea"], 2.4)
    s.poli([(70, y0 + 64), (205, y0 + 64), (205, y1 - 8), (110, y1 - 8)], C["fondo"])
    for (xa, ya) in rampa[:-1]:
        s.linea([(xa, ya), (108, y0 + 66)], C["tenue"], 0.8, 'stroke-dasharray="3 4"')
    s.linea([(70, y0 + 64), (205, y0 + 74)], C["linea"], 2.2)          # labio inferior
    for k in range(5):
        yy = y0 + 92 + k * 22
        s.flecha([(26, yy), (90, yy), (205, y0 + 100 + k * 9)], C["aire"], 1.6, 'opacity=".8"')
    s.num(118, 118, 1)
    s.num(66, y1 + 26, 13)
    s.texto(84, y1 + 31, "compuerta: cierra la toma en modo cohete", 11)
    # --- 2 preenfriador (helio en miles de tubos de 1 mm)
    for k in range(16):
        x = 212 + k * 4.2
        s.linea([(x, y0 + 70), (x, y1 - 14)], C["he"], 1.3, 'opacity=".9"')
    s.num(244, y0 + 50, 2)
    s.texto(212, y1 + 52, "1,000 °C → −150 °C en 1/20 de segundo", 12, C["he"], peso=500)
    # --- 3 compresor de aire
    comp = [(300, y0 + 80), (370, y0 + 104), (370, y1 - 40), (300, y1 - 18)]
    s.poli(comp, C["casco"], C["aire"], 1.4)
    for k in range(6):
        x = 306 + k * 11
        s.linea([(x, y0 + 86 + k * 4), (x + 6, y1 - 22 - k * 4)], C["aire"], 1.0)
    s.num(335, y0 + 62, 3)
    # --- 4 turbina de helio (mueve el compresor) en el mismo eje
    tur = [(380, y0 + 104), (430, y0 + 92), (430, y1 - 28), (380, y1 - 40)]
    s.poli(tur, C["casco"], C["he"], 1.4)
    s.linea([(370, (y0 + y1) / 2 + 4), (380, (y0 + y1) / 2 + 4)], C["linea"], 3)
    s.num(405, y0 + 62, 4)
    # --- 5 prequemador + intercambiador de helio
    s.poli([(450, y0 + 30), (520, y0 + 30), (520, y0 + 92), (450, y0 + 92)], C["casco"], C["fuego"], 1.4)
    s.add(f'<ellipse cx="485" cy="{f(y0 + 61)}" rx="20" ry="13" fill="{C["fuego"]}" opacity=".35"/>')
    s.num(485, y0 + 14, 5)
    # --- 6 intercambiador helio-hidrógeno y 7 bomba de hidrógeno
    s.poli([(450, y1 - 92), (520, y1 - 92), (520, y1 - 34), (450, y1 - 34)], C["casco"], C["h2"], 1.4)
    for k in range(5):
        s.linea([(456 + k * 13, y1 - 86), (456 + k * 13, y1 - 40)], C["h2"], 1.0)
    s.num(485, y1 - 108, 6)
    s.add(f'<circle cx="560" cy="{f(y1 - 62)}" r="17" fill="{C["casco"]}" stroke="{C["h2"]}" stroke-width="1.4"/>')
    s.linea([(549, y1 - 62), (571, y1 - 62)], C["h2"], 1.2)
    s.linea([(560, y1 - 73), (560, y1 - 51)], C["h2"], 1.2)
    s.num(560, y1 - 94, 7)
    # bucle de helio (cerrado): preenfriador → prequemador → turbina → intercambiador H2 → preenfriador
    s.flecha([(240, y0 + 70), (240, y0 + 44), (450, y0 + 44)], C["he"], 2.0)
    s.flecha([(520, y0 + 76), (540, y0 + 76), (540, y0 + 118), (432, y0 + 118)], C["he"], 2.0)
    s.flecha([(430, y1 - 46), (450, y1 - 46)], C["he"], 2.0)
    s.flecha([(450, y1 - 70), (440, y1 - 70), (440, y1 - 6), (226, y1 - 6), (226, y1 - 16)], C["he"], 2.0)
    # --- 8 tanque de hidrógeno (con corte de largo)
    tq = [(600, y0 + 16), (900, y0 + 16), (900, y1 - 16), (600, y1 - 16)]
    s.poli(tq, "url(#tanque)", C["h2"], 1.4)
    for xb in (700, 712):
        s.linea([(xb, y0 + 10), (xb + 8, y0 + 40), (xb - 4, y0 + 80), (xb + 6, y1 - 60), (xb - 2, y1 - 10)], C["fondo"], 5)
    s.num(780, y0 + 64, 8)
    s.texto(750, y0 + 92, "20 m de tanque · −253 °C", 12, C["h2"], "middle", 500)
    # hidrógeno: tanque → bomba → intercambiador → prequemador y cámaras
    s.flecha([(600, y1 - 62), (577, y1 - 62)], C["h2"], 2.0)
    s.flecha([(543, y1 - 62), (520, y1 - 62)], C["h2"], 2.0)
    s.flecha([(500, y1 - 92), (500, y0 + 92)], C["h2"], 1.6)
    s.flecha([(520, y1 - 52), (590, y1 - 52), (590, y1 - 26), (930, y1 - 26), (930, (y0 + y1) / 2 + 10)], C["h2"], 2.0)
    # --- 9 conducto de aire a 140 bar por encima del tanque
    s.flecha([(370, y0 + 96), (370, y0 + 22), (930, y0 + 22), (930, (y0 + y1) / 2 - 18)], C["aire"], 3.0)
    s.num(640, y0 + 6, 9)
    # --- 10 cámaras de combustión y 11 toberas ED con tapón
    cam = [(915, (y0 + y1) / 2 - 34), (985, (y0 + y1) / 2 - 34), (1005, (y0 + y1) / 2 - 22), (1005, (y0 + y1) / 2 + 22),
           (985, (y0 + y1) / 2 + 34), (915, (y0 + y1) / 2 + 34)]
    s.poli(cam, C["casco"], C["fuego"], 1.6)
    s.add(f'<ellipse cx="955" cy="{f((y0 + y1) / 2)}" rx="30" ry="20" fill="{C["fuego"]}" opacity=".45"/>')
    s.num(955, y0 + 52, 10)
    yc = (y0 + y1) / 2
    campana_a = [(1005, yc - 22), (1040, yc - 40), (1080, yc - 56), (1110, yc - 62)]
    campana_b = [(x, 2 * yc - y) for x, y in campana_a]
    s.linea(campana_a, C["linea"], 2.4)
    s.linea(campana_b, C["linea"], 2.4)
    s.poli([(1010, yc), (1040, yc - 14), (1066, yc - 6), (1072, yc), (1066, yc + 6), (1040, yc + 14)], C["tungsteno"], C["linea"], 1.0)
    s.poli([(1072, yc - 58), (1190, yc - 70), (1190, yc + 70), (1072, yc + 58)], "url(#llama)")
    for k, xx in enumerate((1112, 1138, 1162)):
        s.add(f'<path d="M{xx - 9},{f(yc)} L{xx},{f(yc - 12 + k * 2)} L{xx + 9},{f(yc)} L{xx},{f(yc + 12 - k * 2)}Z" fill="#fff3e0" opacity="{0.55 - k * 0.15:.2f}"/>')
    s.num(1088, yc - 80, 11)
    # --- 12 oxígeno líquido (modo cohete) desde la popa
    s.flecha([(1000, y1 + 22), (960, y1 + 22), (960, yc + 34)], C["lox"], 2.0)
    s.num(1020, y1 + 22, 12)
    s.texto(1036, y1 + 27, "O₂ líquido (popa)", 11, C["lox"])
    # leyenda de flujos
    xl = 420
    for i, (col, t) in enumerate([(C["aire"], "aire"), (C["he"], "helio (circuito cerrado)"), (C["h2"], "hidrógeno"), (C["lox"], "oxígeno"), (C["fuego"], "combustión")]):
        x = xl + [0, 70, 250, 360, 450][i]
        s.linea([(x, y1 + 47), (x + 22, y1 + 47)], col, 3)
        s.texto(x + 28, y1 + 51, t, 11.5, C["tenue"])
    # --- franja de modos
    yb = 470
    s.linea([(20, yb - 26), (1180, yb - 26)], "#2a2d33", 1)
    modos = [
        ("Pista", f"{A['empuje_sl_mn']:.1f} MN por motor · Isp {es(A['isp_sl'])} s", "aire entra, helio a toda máquina, sin oxígeno a bordo"),
        ("Mach 5.5 · 26 km", f"{A['empuje_m55_mn']:.1f} MN por motor · Isp {es(A['isp_m55'])} s", "el preenfriador al límite: el aire llega a 1,000 °C"),
        ("Modo cohete", f"{A['empuje_cohete_mn']:.1f} MN por motor · Isp {es(A['isp_cohete'])} s", "toma cerrada, entra O₂ líquido: aterrizaje en Marte"),
    ]
    for i, (t, a, b) in enumerate(modos):
        x = 30 + i * 390
        s.texto(x, yb, t.upper(), 12, C["linea"], peso=600, extra='letter-spacing="1.6"')
        s.texto(x, yb + 22, a, 13, C["linea"])
        s.texto(x, yb + 42, b, 12, C["tenue"])
    s.texto(30, 580, "Corte esquemático de una góndola (dos motores por góndola, cuatro en total). Largo comprimido; alturas a escala aproximada.", 11, C["tenue"])
    s.guardar("motor-aire.svg", "Corte del motor de aire preenfriado: toma, preenfriador, compresor, bucle de helio, tanque de hidrógeno, cámaras y toberas")


# ============================================================================ motor de fusión
def campo_anillo(R=2.3, n=360):
    """B en el plano meridiano (z a lo largo del eje, r radial) de una espira de radio R."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    dl = np.stack([-np.sin(t), np.cos(t), np.zeros_like(t)], 1) * (2 * np.pi * R / n)
    P = np.stack([R * np.cos(t), R * np.sin(t), np.zeros_like(t)], 1)

    def B(z, r):
        x = np.array([r, 0.0, z])
        d = x - P
        q = np.linalg.norm(d, axis=1)[:, None] ** 3
        b = np.cross(dl, d) / q
        b = b.sum(0)
        return np.array([b[2], b[0]])          # (Bz, Br)
    return B


def linea_campo(B, z0, r0, paso=0.03, nmax=2400, caja=(-6, 13, -6.5, 6.5), sentido=1):
    pts = [(z0, r0)]
    z, r = z0, r0
    for _ in range(nmax):
        def u(z, r):
            b = B(z, r) * sentido
            return b / (np.linalg.norm(b) + 1e-12)
        k1 = u(z, r); k2 = u(z + k1[0] * paso / 2, r + k1[1] * paso / 2)
        k3 = u(z + k2[0] * paso / 2, r + k2[1] * paso / 2); k4 = u(z + k3[0] * paso, r + k3[1] * paso)
        dz, dr = (k1 + 2 * k2 + 2 * k3 + k4) / 6 * paso
        z, r = z + dz, r + dr
        pts.append((z, r))
        if not (caja[0] < z < caja[1] and caja[2] < r < caja[3]):
            break
        if len(pts) > 40 and math.hypot(z - z0, r - r0) < paso * 0.9:
            break
    return pts


def motor_fusion():
    P = D["perlas"]
    s = Svg(1200, 640, "Motor de fusión de pulsos de AURELIA-300 (corte a escala)")
    s.defs.append(f'<radialGradient id="foco"><stop offset="0" stop-color="#ffffff"/><stop offset=".25" stop-color="#f3ecff"/>'
                  f'<stop offset=".6" stop-color="{C["violeta"]}" stop-opacity=".55"/><stop offset="1" stop-color="{C["violeta"]}" stop-opacity="0"/></radialGradient>')
    s.defs.append(f'<linearGradient id="chorro" x1="0" x2="1"><stop offset="0" stop-color="{C["plasma"]}" stop-opacity=".55"/>'
                  f'<stop offset="1" stop-color="{C["violeta"]}" stop-opacity="0"/></linearGradient>')
    s.defs.append('<pattern id="agua" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1" fill="#3a6fd8" opacity=".5"/></pattern>')
    s.defs.append('<pattern id="escudo" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">'
                  '<line x1="0" y1="0" x2="0" y2="7" stroke="#a9acb2" stroke-width="1.2" opacity=".55"/></pattern>')
    E = 46.0                        # px por metro
    sA = F.FUSION["s_anillo"]
    sF = F.FUSION["s_foco"]
    R = F.FUSION["R"]
    X = lambda s_: 70 + (s_ - 104.0) * E          # s → x
    yc = 330.0                                     # eje del anillo
    zc = 0.85                                      # altura del eje del anillo sobre el vientre (m)
    Y = lambda z: yc - (z - zc) * E                # z → y
    # casco en el plano del anillo (y = 4 m): lomo y vientre
    ss = np.linspace(104.0, 120.0, 80)
    top = [(X(v), Y(float(F.superficie(v, 4.0, True)))) for v in ss]
    bot = [(X(v), Y(float(F.superficie(v, 4.0, False)))) for v in ss[::-1]]
    s.poli(top + bot, C["casco2"], C["tenue"], 1.2)
    s.texto(X(104.4), Y(0.0) + 34, "POPA DE LA NAVE · s 104–120 m", 11, C["tenue"], peso=500, extra='letter-spacing="1.4"')
    # 1 escudo de sombra: cuña en la popa, dentro del cono que ve el foco
    sh = [(X(113.2), Y(4.15)), (X(115.0), Y(3.15)), (X(115.0), Y(0.20)), (X(113.2), Y(0.24))]
    s.poli(sh, "url(#escudo)", C["tenue"], 1.0)
    s.num(X(114.1), Y(4.15) - 16, 1)
    # 2 fábrica de perlas, 3 cañón; 4 láseres y condensadores; agua del chaleco
    s.poli([(X(105.0), Y(3.9)), (X(108.6), Y(3.9)), (X(108.6), Y(2.5)), (X(105.0), Y(2.5))], C["casco"], C["he"], 1.2)
    s.num(X(106.8), Y(3.2), 2)
    s.linea([(X(108.6), Y(zc)), (X(119.9), Y(zc))], C["he"], 3.0)
    s.linea([(X(106.8), Y(2.5)), (X(106.8), Y(zc)), (X(108.6), Y(zc))], C["he"], 1.6)
    s.num(X(110.6), Y(zc) + 17, 3)
    s.poli([(X(105.0), Y(2.1)), (X(112.6), Y(2.1)), (X(112.6), Y(1.25)), (X(105.0), Y(1.25))], C["casco"], C["laser"], 1.2)
    s.num(X(108.8), Y(1.68), 4)
    sj = np.linspace(104.0, 111.6, 40)
    ja = [(X(v), Y(float(F.superficie(v, 4.0, True)) - 0.25)) for v in sj]
    jb = [(X(v), Y(float(F.superficie(v, 4.0, True)) - 1.15)) for v in sj[::-1]]
    s.poli(ja + jb, "url(#agua)", C["agua"], 1.0)
    s.texto(X(104.5), Y(float(F.superficie(104.5, 4.0, True)) - 1.15) + 18, "chaleco de agua (también es escudo)", 11, C["agua"])
    # 5 ventanas de los láseres en la ranura del borde de salida
    s.linea([(X(119.85), Y(1.5)), (X(119.85), Y(0.25))], C["laser"], 4.0)
    s.num(X(119.85) + 2, Y(1.5) - 16, 5)
    # cono de sombra que protege la nave desde el foco
    for sg in (1, -1):
        s.linea([(X(sF), yc), (X(110.5), yc - sg * 4.6 * E)], C["tenue"], 0.8, 'stroke-dasharray="2 5" opacity=".7"')
    # líneas de campo calculadas (espira en z = 0, eje = eje del anillo; z positivo hacia popa)
    B = campo_anillo(R)
    Zs = lambda z: X(sA + z)
    Rs = lambda r: yc - r * E
    S_MIN = 116.5                                  # aguas arriba el campo cruza el casco: no se dibuja
    def trazar(pts, op, ancho):
        tramo = []
        for z, r in pts:
            if sA + z >= S_MIN and r >= 0:
                tramo.append((Zs(z), Rs(r)))
            elif tramo:
                break
        for sg in (1, -1):
            s.linea([(x, yc + sg * (y - yc)) for x, y in tramo], C["campo"], ancho, f'opacity="{op}"')
    caja = (S_MIN - sA - 0.1, 135.0 - sA, -0.01, 6.6)
    for r0 in (0.25, 0.7, 1.15, 1.55, 1.9, 2.12):
        trazar(linea_campo(B, 0.0, r0, caja=caja), ".7", 1.0)
        trazar(linea_campo(B, 0.0, r0, caja=caja, sentido=-1), ".7", 1.0)
    for r0 in (2.55, 2.85):
        trazar(linea_campo(B, 0.0, r0, caja=caja), ".45", 0.9)
        trazar(linea_campo(B, 0.0, r0, caja=caja, sentido=-1), ".45", 0.9)
    # 6 pilones, 7 anillo (sección), 8 coraza, 9 lentes
    for sg in (1, -1):
        cy = yc - sg * R * E
        s.linea([(X(116.0), Y(zc + sg * 0.6)), (X(sA) - 6, cy + sg * 6)], C["tenue"], 5.0, 'opacity=".9"')
        s.add(f'<circle cx="{f(X(sA))}" cy="{f(cy)}" r="{f(F.FUSION["r_rad"] * E)}" fill="{C["champan"]}" stroke="{C["linea"]}" stroke-width="1"/>')
        # coraza: media luna hacia el foco
        r = F.FUSION["r_ax"] * E
        a0, a1 = (-math.pi / 2, math.pi / 2)
        arco = [(X(sA) + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(a0, a1, 24)]
        s.linea(arco, C["tungsteno"], 7.0)
        # lente final apuntando al foco
        lx, ly = X(sA) + 0.2 * E, cy + sg * 0.62 * E
        ang = math.degrees(math.atan2(yc - ly, X(sF) - lx))
        s.add(f'<rect x="{f(lx - 3)}" y="{f(ly - 9)}" width="6" height="18" rx="2" fill="{C["laser"]}" opacity=".9" transform="rotate({ang:.1f} {f(lx)} {f(ly)})"/>')
        s.linea([(lx, ly), (X(sF), yc)], C["laser"], 1.0, 'opacity=".75" stroke-dasharray="6 3"')
    s.num(X(117.4), Y(zc + 2.2), 6)
    s.num(X(sA) - 30, yc - R * E - 26, 7)
    s.num(X(sA) + 28, yc - R * E - 26, 8)
    s.num(X(sA) + 40, yc - R * E + 46, 9)
    # 10 foco, 11 copa (plasma que se expande), 13 chorro
    s.poli([(X(sF) + 10, yc - 24), (X(134.5), yc - 92), (X(134.5), yc + 92), (X(sF) + 10, yc + 24)], "url(#chorro)")
    for rr, op in ((1.55, .5), (1.05, .7)):
        s.add(f'<circle cx="{f(X(sF))}" cy="{f(yc)}" r="{f(rr * E)}" fill="none" stroke="{C["plasma"]}" stroke-width="1.4" stroke-dasharray="4 4" opacity="{op}"/>')
    s.add(f'<circle cx="{f(X(sF))}" cy="{f(yc)}" r="{f(0.85 * E)}" fill="url(#foco)"/>')
    s.add(f'<circle cx="{f(X(sF))}" cy="{f(yc)}" r="4" fill="#fff"/>')
    s.num(X(sF), yc + 64, 10)
    s.num(X(sF) + 92, yc - 118, 11)
    s.num(X(133.0), yc + 70, 13)
    # 12 bobina de recuperación (en el anillo)
    for sg in (1, -1):
        s.add(f'<circle cx="{f(X(sA))}" cy="{f(yc - sg * R * E)}" r="{f(F.FUSION["r_rad"] * E * 0.45)}" fill="none" stroke="{C["he"]}" stroke-width="1.6"/>')
    s.num(X(sA) - 40, yc + R * E + 30, 12)
    # cotas
    yq = yc + R * E + 76
    s.linea([(X(sA), yq), (X(sF), yq)], C["tenue"], 1.0)
    for xq in (X(sA), X(sF)):
        s.linea([(xq, yq - 6), (xq, yq + 6)], C["tenue"], 1.0)
    s.texto((X(sA) + X(sF)) / 2, yq - 8, "2.6 m", 12, C["linea"], "middle", 500)
    s.linea([(X(sA) + 150, yc - R * E), (X(sA) + 150, yc + R * E)], C["tenue"], 0.8, 'stroke-dasharray="2 3"')
    s.texto(X(sA) + 156, yc + R * E - 8, "Ø 4.6 m", 12, C["linea"], peso=500)
    # escala
    s.linea([(70, 612), (70 + 5 * E, 612)], C["linea"], 2.0)
    for k in range(6):
        s.linea([(70 + k * E, 606), (70 + k * E, 618)], C["linea"], 1.0)
    s.texto(70 + 5 * E + 10, 616, "5 m · corte por el eje de un anillo (a 4 m del centro de la nave); el otro es su espejo", 11)
    # datos por modo
    xs = 760
    s.add(f'<rect x="{xs - 14}" y="30" width="460" height="132" rx="8" fill="{C["fondo"]}" opacity=".88"/>')
    s.texto(xs, 52, "CADA PULSO", 12, C["linea"], peso=600, extra='letter-spacing="1.6"')
    filas = [("Salida", P["salida"]), ("Traslado", P["traslado"]), ("Crucero 1 g", P["crucero"])]
    for i, (nom, p) in enumerate(filas):
        y = 78 + i * 22
        s.texto(xs, y, nom, 12.5, C["linea"])
        s.texto(xs + 100, y, f"{p['e_pulso_gj']:.2f} GJ × {es(p['hz'])} por segundo · {p['empuje_mn']:.0f} MN entre los dos", 12.5, C["tenue"])
    s.guardar("motor-fusion.svg", "Corte a escala del motor de fusión de pulsos: escudo de sombra, fábrica y cañón de perlas, láseres, anillo superconductor con coraza, foco, copa magnética y chorro")


# ============================================================================ perla
def perla():
    P = D["perlas"]
    s = Svg(1200, 500, "Las perlas de combustible: el mismo núcleo con más o menos hielo")
    s.defs.append(f'<radialGradient id="hielo" cx=".38" cy=".34"><stop offset="0" stop-color="#eaf6ff" stop-opacity=".65"/>'
                  f'<stop offset=".7" stop-color="#7fb2e8" stop-opacity=".28"/><stop offset="1" stop-color="#3a6fd8" stop-opacity=".45"/></radialGradient>')
    s.defs.append(f'<radialGradient id="nucleo" cx=".4" cy=".35"><stop offset="0" stop-color="#f3e3b5"/><stop offset=".6" stop-color="{C["he"]}"/>'
                  f'<stop offset="1" stop-color="#6b5320"/></radialGradient>')
    K = 7.0                          # px por mm
    orden = [("salida", "Salida", "rosa: mucho hielo, chorro lento y denso"),
             ("traslado", "Traslado al muelle", "poco hielo"),
             ("crucero", "Crucero a 1 g", "casi desnuda: chorro rapidísimo")]
    xs = [240, 610, 920]
    base = 360
    for (k, nom, nota), x in zip(orden, xs):
        p = P[k]
        Rr = p["diam_mm"] / 2 * K
        rn = (p["nucleo_mg"] / 1000.0 * 6 / math.pi) ** (1 / 3) / 2 * 10 * K      # núcleo ~1 g/cm³ (mm)
        cy = base - Rr
        s.add(f'<circle cx="{x}" cy="{f(cy)}" r="{f(Rr)}" fill="url(#hielo)" stroke="#9cc4ef" stroke-width="1"/>')
        s.add(f'<circle cx="{x}" cy="{f(cy)}" r="{f(rn)}" fill="url(#nucleo)"/>')
        s.texto(x, base + 34, nom.upper(), 12, C["linea"], "middle", 600, 'letter-spacing="1.4"')
        s.texto(x, base + 56, (f"Ø {p['diam_mm']:.1f} mm" if p['diam_mm'] < 10 else f"Ø {p['diam_mm']:.0f} mm") + f" · núcleo {p['nucleo_mg']:.0f} mg · hielo {p['hielo_g']:.2f} g".replace("hielo 0.10 g", "hielo 0.1 g"), 12.5, C["linea"], "middle")
        s.texto(x, base + 76, f"chorro a {es(p['ve'])} km/s · {es(p['hz'])} perlas por segundo", 12.5, C["tenue"], "middle")
        s.texto(x, base + 96, nota, 12, C["tenue"], "middle", extra='font-style="italic"')
    s.texto(60, 40, "LA PERILLA ES EL HIELO", 13, C["linea"], peso=600, extra='letter-spacing="1.8"')
    s.texto(60, 62, "La nave guarda núcleos de combustible y agua por separado. Un instante antes de disparar, la fábrica cubre cada núcleo", 12.5, C["tenue"])
    s.texto(60, 80, "con la capa exacta de hielo: más hielo da más empuje y menos velocidad; menos hielo, lo contrario. Dibujadas a la misma escala.", 12.5, C["tenue"])
    s.linea([(1060, 170), (1060 + 10 * K, 170)], C["linea"], 2)
    s.texto(1060 + 5 * K, 160, "10 mm", 12, C["linea"], "middle")
    s.add(f'<circle cx="1066" cy="210" r="7" fill="url(#nucleo)"/>')
    s.texto(1080, 215, "núcleo protón-boro", 12, C["tenue"])
    s.add(f'<circle cx="1066" cy="236" r="7" fill="url(#hielo)" stroke="#9cc4ef"/>')
    s.texto(1080, 241, "hielo (agua)", 12, C["tenue"])
    s.guardar("perla.svg", "Tres perlas de combustible a escala: salida de 35 mm, traslado de 11 mm y crucero de 7.5 mm; el núcleo es el mismo, cambia el hielo")


# ============================================================================ instalación
def instalacion():
    V = D["volumenes"]
    s = Svg(1200, 980, "Dónde va cada pieza del sistema de motores en AURELIA-300")
    s.defs.append('<pattern id="h2i" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                  f'<line x1="0" y1="0" x2="0" y2="7" stroke="{C["h2"]}" stroke-width="1.3" opacity=".6"/></pattern>')
    s.defs.append('<pattern id="aguai" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.1" fill="#3a6fd8" opacity=".75"/></pattern>')
    E = 7.4
    X = lambda s_: 70 + s_ * E
    # ---------------- planta (mitad superior)
    yp = 268.0
    Yp = lambda y: yp - y * E
    ss = np.linspace(0, F.S_PUNTA, 160)
    borde = [(float(v), float(F.b_le(v))) for v in ss]
    ys = np.linspace(F.SEMI, 0, 80)
    salida = [(float(F.s_te(y)), float(y)) for y in ys]
    medio = borde + salida
    contorno = [(X(a), Yp(b)) for a, b in medio] + [(X(a), Yp(-b)) for a, b in medio[::-1]]
    s.poli(contorno, C["casco2"], C["tenue"], 1.2)
    # zona de cubiertas (cuerpo sustentador) y chaleco de agua alrededor
    sc = np.linspace(8, 106, 120)
    cu = [(X(v), Yp(float(F.ancho_cuerpo(v)) * 0.82)) for v in sc]
    cl = [(X(v), Yp(-float(F.ancho_cuerpo(v)) * 0.82)) for v in sc[::-1]]
    s.poli(cu + cl, "none", C["agua"], 5.0, 'stroke-opacity=".55"')
    s.poli(cu + cl, "#121826", "none")
    s.texto(X(52), yp + 5, "22 CUBIERTAS", 12, C["tenue"], "middle", 600, 'letter-spacing="2"')
    # tanques de hidrógeno en las orillas (cuerpo demasiado bajo para gente)
    for sg in (1, -1):
        so = np.linspace(40, 104, 60)
        a = [(X(v), Yp(sg * float(F.ancho_cuerpo(v)) * 0.86)) for v in so]
        b = [(X(v), Yp(sg * min(float(F.b_le(v)) - 1.2, float(F.ancho_cuerpo(v)) * 0.86 + 4.2))) for v in so[::-1]]
        s.poli(a + b, "url(#h2i)", C["h2"], 0.8)
    # góndolas con sus tanques
    G = F.GONDOLA
    for sg in (1, -1):
        s.poli([(X(G["s0"]), Yp(sg * G["y0"])), (X(G["s1"]), Yp(sg * G["y0"])), (X(G["s1"]), Yp(sg * G["y1"])), (X(G["s0"]), Yp(sg * G["y1"]))],
               "none", C["linea"], 1.4, 'stroke-dasharray="5 3"')
        s.poli([(X(84), Yp(sg * (G["y0"] + 0.6))), (X(104), Yp(sg * (G["y0"] + 0.6))), (X(104), Yp(sg * (G["y1"] - 0.6))), (X(84), Yp(sg * (G["y1"] - 0.6)))], "url(#h2i)", C["h2"], 1.0)
        s.poli([(X(78), Yp(sg * (G["y0"] + 0.4))), (X(84), Yp(sg * (G["y0"] + 0.4))), (X(84), Yp(sg * (G["y1"] - 0.4))), (X(78), Yp(sg * (G["y1"] - 0.4)))], C["casco"], C["he"], 1.0)
        s.poli([(X(105), Yp(sg * (G["y0"] + 0.4))), (X(117.2), Yp(sg * (G["y0"] + 0.4))), (X(117.2), Yp(sg * (G["y1"] - 0.4))), (X(105), Yp(sg * (G["y1"] - 0.4)))], C["casco"], C["fuego"], 1.0)
        for yy in (G["y0"] + 2.25, G["y1"] - 2.25):
            s.add(f'<circle cx="{f(X(118.4))}" cy="{f(Yp(sg * yy))}" r="{f(1.2 * E)}" fill="none" stroke="{C["linea"]}" stroke-width="1"/>')
        # anillo de fusión (en planta se ve de canto) y foco
        s.linea([(X(121.6), Yp(sg * 4 - 2.3)), (X(121.6), Yp(sg * 4 + 2.3))], C["champan"], 4.0)
        s.add(f'<circle cx="{f(X(124.2))}" cy="{f(Yp(sg * 4))}" r="3.2" fill="#fff"/>')
    # popa
    s.poli([(X(106), Yp(-18)), (X(106), Yp(18)), (X(float(F.s_te(18))), Yp(18)), (X(120), Yp(0)), (X(float(F.s_te(18))), Yp(-18))], "none", C["laser"], 1.2, 'stroke-dasharray="3 3"')
    # puerto dorsal
    s.add(f'<circle cx="{f(X(F.PUERTO["s"]))}" cy="{f(yp)}" r="{f(F.PUERTO["r"] * E)}" fill="none" stroke="{C["linea"]}" stroke-width="1.2"/>')
    s.texto(X(1), 34, "PLANTA", 12, C["linea"], peso=600, extra='letter-spacing="2"')
    # llamadas en planta
    s.num(X(81), Yp(G["y1"]) - 18, 1); s.num(X(94), Yp(G["y1"]) - 18, 2); s.num(X(111), Yp(G["y1"]) - 18, 3)
    s.num(X(124.2) + 18, Yp(4) - 16, 4)
    s.num(X(72), Yp(float(F.ancho_cuerpo(72)) * 0.86 + 2.1), 5)
    s.num(X(30), Yp(float(F.ancho_cuerpo(30)) * 0.82) - 16, 6)
    s.num(X(113), yp + 22, 7)
    s.num(X(F.PUERTO["s"]), yp - 26, 8)
    # ---------------- perfil (mitad inferior, alturas ×2 para que se lea)
    yb = 700.0
    K = 2.0
    Yb = lambda z: yb - z * E * K
    sp = np.linspace(0, 120, 240)
    top = [(X(float(v)), Yb(float(F.superficie(v, 0.0, True)))) for v in sp]
    bot = [(X(float(v)), Yb(float(F.superficie(v, 0.0, False)))) for v in sp[::-1]]
    s.poli(top + bot, C["casco2"], C["tenue"], 1.2)
    # cubiertas y chaleco
    sd = np.linspace(8, 106, 100)
    t2 = [(X(float(v)), Yb(float(F.superficie(v, 0.0, True)) - 0.55)) for v in sd]
    b2 = [(X(float(v)), Yb(0.75)) for v in sd[::-1]]
    s.poli(t2 + b2, "#121826", C["agua"], 4.0, 'stroke-opacity=".55"')
    # góndola bajo el vientre
    s.poli([(X(G["s0"]), Yb(0.3)), (X(G["s1"]), Yb(0.2)), (X(G["s1"]), Yb(-G["prof"] + 0.3)), (X(G["s0"] + 4), Yb(-G["prof"] + 0.3)), (X(G["s0"]), Yb(-0.9))],
           C["casco"], C["linea"], 1.2)
    s.poli([(X(84), Yb(0.0)), (X(104), Yb(0.0)), (X(104), Yb(-G["prof"] + 0.65)), (X(84), Yb(-G["prof"] + 0.65))], "url(#h2i)", C["h2"], 0.8)
    # popa: escudo, cargadores, LOX, láseres
    s.poli([(X(106), Yb(5.6)), (X(112.5), Yb(4.2)), (X(112.5), Yb(2.6)), (X(106), Yb(2.6))], "url(#h2i)", C["h2"], 0.8)
    s.poli([(X(106), Yb(2.4)), (X(110), Yb(2.4)), (X(110), Yb(0.5)), (X(106), Yb(0.5))], C["casco"], C["he"], 1.0)
    s.poli([(X(110.3), Yb(2.4)), (X(113), Yb(2.4)), (X(113), Yb(0.5)), (X(110.3), Yb(0.5))], C["casco"], C["lox"], 1.0)
    s.poli([(X(113.3), Yb(3.6)), (X(115), Yb(2.9)), (X(115), Yb(0.3)), (X(113.3), Yb(0.3))], C["tungsteno"], C["tenue"], 0.8)
    s.linea([(X(121.6), Yb(0.85 - 2.3)), (X(121.6), Yb(0.85 + 2.3))], C["champan"], 4.0)
    s.add(f'<circle cx="{f(X(124.2))}" cy="{f(Yb(0.85))}" r="3" fill="#fff"/>')
    s.texto(X(1), yb - 210, "PERFIL (alturas al doble)", 12, C["linea"], peso=600, extra='letter-spacing="2"')
    s.num(X(108), Yb(1.45), 9); s.num(X(111.6), Yb(1.45) + 0, 10); s.num(X(114.2), Yb(4.4) - 6, 11)
    s.num(X(109), Yb(5.0) - 20, 12)
    # leyenda con volúmenes
    filas = [
        (C["he"], "1", "Toma y preenfriador"), (C["h2"], "2", f"Tanques de hidrógeno de las góndolas · {es(V['lh2']['gondolas'])} m³"),
        (C["fuego"], "3", "Turbomáquinas, cámaras y toberas (2 por góndola)"), (C["champan"], "4", "Anillos de fusión y sus focos, detrás del borde de salida"),
        (C["h2"], "5", f"Hidrógeno en las orillas del cuerpo, donde no cabe gente · {es(V['lh2']['orillas'])} m³"),
        (C["agua"], "6", f"Chaleco de agua alrededor de las cubiertas · {es(V['chaleco_agua_m3'])} m³"),
        (C["laser"], "7", f"Popa: {es(V['popa_total'])} m³ para todo lo de la fusión"), (C["linea"], "8", "Puerto dorsal: aquí se acopla el muelle de agua"),
    ]
    x0, y0 = 70, 812
    s.texto(x0, y0 - 12, "DÓNDE VA CADA COSA", 12, C["linea"], peso=600, extra='letter-spacing="1.8"')
    popa = {p["nombre"]: p["m3"] for p in V["popa"]}
    filas2 = [("9", C["he"], f"Cargadores de núcleos · {es(popa['Cargadores de núcleos'])} m³"),
              ("10", C["lox"], f"Oxígeno líquido para Marte · {es(popa['Oxígeno líquido para Marte'])} m³"),
              ("11", C["tenue"], f"Escudo de sombra · {es(popa['Escudo de sombra'])} m³"),
              ("12", C["h2"], f"Hidrógeno de popa · {es(popa['Hidrógeno líquido'])} m³ (láseres {es(popa['Láseres y condensadores'])} m³)")]
    todas = [(n, col, t) for col, n, t in filas] + filas2
    for i, (n, col, t) in enumerate(todas):
        x = x0 + (i // 6) * 540
        y = y0 + 14 + (i % 6) * 24
        s.num(x + 10, y - 4, n, col)
        s.texto(x + 28, y, t, 12.5, C["tenue"])
    s.linea([(1030, 40), (1030 + 10 * E, 40)], C["linea"], 2.0)
    s.texto(1030 + 10 * E + 10, 44, "10 m", 11)
    s.guardar("motores-instalacion.svg", "Planta y perfil de AURELIA-300 con la instalación de los motores: góndolas, tanques, anillos de fusión, chaleco de agua y popa")


if __name__ == "__main__":
    motor_aire()
    motor_fusion()
    perla()
    instalacion()
