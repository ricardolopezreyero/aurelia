# RLR · AURELIA-300 — forma paramétrica del casco · Ricardo López Reyero
# Cada medida de la ficha técnica es una ecuación aquí. Este módulo no depende de
# Blender: lo usan construir.py (modelo), cubiertas.py (corte) y el visor web.
#
# Coordenadas de la ficha: s = metros desde la punta de la nariz (0) a la cola (120),
# y = envergadura (izquierda +), z = arriba. En Blender: x = 60 - s (nariz hacia +X).
import math
import numpy as np

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

LARGO = 120.0          # m
SEMI = 30.0            # m (envergadura 60 m)
ESPESOR_MAX = 12.0     # m, al 60 % del largo
S_ESPESOR = 72.0
AGUJA = 5.0            # nariz «aguja estelar»
GEMA = 1.2             # últimos metros tallados en 24 facetas
DS = 0.01
S = np.arange(0.0, LARGO + DS / 2, DS)


def _suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


FLARE = [70.0]   # estación donde la flecha empieza a abrirse (se ajusta sola)


def _flecha_grados(s, s0=None):
    """Flecha local del borde de ataque: 74° en la raíz, 58° hacia las puntas."""
    s0 = FLARE[0] if s0 is None else s0
    lam = np.full_like(s, 74.0)
    lam = np.where(s < 46, 78.0 - 4.0 * _suave(6, 46, s), lam)
    lam = np.where(s > s0, 74.0 - 16.0 * _suave(s0, s0 + 34.0, s), lam)
    return lam


def _integrar(s0):
    b = np.zeros_like(S)
    m = S <= AGUJA
    b[m] = 0.5 * (S[m] / AGUJA) ** 0.82
    pend = 1.0 / np.tan(np.radians(_flecha_grados(S, s0)))
    w = _suave(AGUJA - 0.5, 9, S)
    pend = pend * w + 0.082 * (1 - w)
    i5 = int(round(AGUJA / DS))
    i = i5
    for i in range(i5 + 1, len(S)):
        b[i] = b[i - 1] + pend[i] * DS
        if b[i] > SEMI - 0.95:
            break
    i0 = i
    b0, p0 = b[i0], pend[i0]
    resto = SEMI - b0
    L = 2.0 * resto / p0 * 1.25
    for j in range(i0 + 1, len(S)):
        x = (S[j] - S[i0]) / L
        if x >= 1:
            b[j] = SEMI
        else:
            h = resto
            b[j] = b0 + p0 * L * x + (3 * h - 2 * p0 * L) * x * x + (p0 * L - 2 * h) * x ** 3
    return b, float(S[i0] + L)


def _borde_ataque(objetivo=110.5):
    """Semienvergadura b(s) por integración de la flecha; la punta se redondea
    hasta quedar paralela al flujo en y = 30 m, a pocos metros del borde de salida."""
    lo, hi = 46.0, 100.0
    for _ in range(40):
        mid = (lo + hi) / 2
        _, fin = _integrar(mid)
        if fin < objetivo:
            lo = mid
        else:
            hi = mid
    FLARE[0] = (lo + hi) / 2
    return _integrar(FLARE[0])[0]


B = _borde_ataque()
S_PUNTA = float(S[np.argmax(B >= SEMI - 1e-6)])   # donde el borde ya es paralelo


def b_le(s):
    return np.interp(s, S, B)


def s_le(y):
    """Inversa: estación del borde de ataque para una semienvergadura |y|."""
    y = np.abs(y)
    k = int(np.argmax(B >= SEMI - 1e-6))
    return np.interp(y, B[: k + 1], S[: k + 1])


def s_te(y):
    """Borde de salida casi recto: 3 m de adelanto en las puntas, esquina suave."""
    e = np.abs(y) / SEMI
    return LARGO - 3.0 * e ** 2 - 1.6 * _suave(0.93, 1.0, e) ** 2


# --- Espesor -------------------------------------------------------------------
_TC_S = np.array([0, 1.2, 5, 10, 20, 30, 40, 50, 60, 72, 84, 96, 108, 116, 120.0])
_TC_V = np.array([0, 0.12, 0.52, 1.05, 2.15, 3.55, 5.35, 7.55, 9.85, 12.0, 11.6, 9.4, 5.8, 3.0, 1.75])


def _pchip(xs, ys, x):
    """Spline cúbico monótono (Fritsch–Carlson), sin dependencias."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h = np.diff(xs)
    d = np.diff(ys) / h
    m = np.zeros_like(ys)
    for k in range(1, len(xs) - 1):
        if d[k - 1] * d[k] > 0:
            w1, w2 = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
            m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])
    m[0], m[-1] = d[0], d[-1]
    x = np.clip(np.asarray(x, float), xs[0], xs[-1])
    k = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    t = (x - xs[k]) / h[k]
    h00, h10 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t
    h01, h11 = -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return h00 * ys[k] + h10 * h[k] * m[k] + h01 * ys[k + 1] + h11 * h[k] * m[k + 1]


TC = _pchip(_TC_S, _TC_V, S)            # espesor sobre el eje (lomo)


def t_ala(s):
    """Espesor base del ala delgada (radiadores)."""
    return 0.06 + 0.59 * _suave(6, 62, s)


def ancho_cuerpo(s):
    """Semiancho del cuerpo sustentador (donde viven las 22 cubiertas)."""
    bs = b_le(s)
    aft = 18.0 + 3.6 * _suave(72, 120, s)
    return np.where(s < 60, bs, np.minimum(bs, bs * (1 - _suave(60, 80, s)) + aft * _suave(60, 80, s)))


def espesor(s, y):
    s = np.asarray(s, float)
    y = np.abs(np.asarray(y, float))
    bs = np.maximum(b_le(s), 1e-6)
    eta = np.clip(y / bs, 0, 1)
    wb = np.maximum(ancho_cuerpo(s), 1e-6)
    xi = np.clip(y / wb, 0, 1)
    tw = t_ala(s)
    tb = np.maximum(np.interp(s, S, TC) - tw, 0)
    p = 0.6 + 0.75 * _suave(66, 104, s)
    cuerpo = tb * (1 - xi ** 2) ** p
    borde = np.sqrt(np.clip(1 - eta ** 2, 0, 1))
    return (cuerpo + tw) * borde


def lomo(s, y):
    """Espina dorsal: cresta suave de la nariz a la cola."""
    v = _suave(6, 20, s) * (1 - _suave(108, 119.5, s))
    return 0.16 * v * np.exp(-(np.asarray(y) / 4.2) ** 2)


def vientre(s, y):
    """Vientre plano y ligeramente cóncavo (waverider), nariz apenas levantada."""
    s = np.asarray(s, float)
    bs = np.maximum(b_le(s), 1e-6)
    eta = np.clip(np.abs(y) / bs, 0, 1)
    concavo = 0.38 * _suave(10, 40, s) * (1 - _suave(100, 120, s)) * (1 - eta ** 2)
    nariz = 0.34 * (1 - _suave(0, 22, s))
    return concavo + nariz


def superficie(s, y, arriba=True):
    t = espesor(s, y)
    zb = vientre(s, y)
    eta = np.clip(np.abs(y) / np.maximum(b_le(s), 1e-6), 0, 1)
    abajo = 0.16 * eta ** 6 * t           # redondea el borde también por debajo
    if arriba:
        return zb + t * 1.0 + lomo(s, y) - abajo * 0.0
    return zb - abajo


# --- Detalles en planta --------------------------------------------------------
DOMO = dict(s0=27.0, largo=18.0, ancho=8.0)   # Domo Estelar: gota de 18 m al 30 %
OCULO = dict(s=48.6, r=1.5)                   # óculo de 3 m que da luz al Santuario
PUERTO = dict(s=105.5, r=1.55)                # puerto de acoplamiento dorsal
RANURA = dict(semi=20.0)                      # ranura del IMA: 40 m al centro
WINGLET_Y = 26.6                              # charnela de los winglets plegables

# --- Motores (versión con física real; ver herramientas/motores.py) ---------------
# Dos góndolas bajo el vientre, cada una con dos motores de aire (hidrógeno con aire,
# preenfriados; modo cohete con oxígeno para Marte). Toma a 78 m, toberas bajo la cola.
GONDOLA = dict(y0=6.6, y1=15.6, s0=78.0, s1=117.2, prof=2.95, embebe=0.25, barrido=1.2)
TOBERA = dict(r=1.22, r0=1.08, largo=1.6)
# Dos motores de fusión por pulsos: un anillo superconductor detrás del borde de salida;
# la perla estalla en el foco, 2.6 m detrás del anillo, y la copa magnética la empuja.
FUSION = dict(y=4.0, s_anillo=121.6, R=2.3, r_rad=0.36, r_ax=0.42, s_foco=124.2)


def domo_semiancho(s):
    u = (np.asarray(s, float) - DOMO["s0"]) / DOMO["largo"]
    A = DOMO["ancho"] / 2 / 0.3578
    w = A * np.sqrt(np.clip(u, 0, 1)) * np.clip(1 - u, 0, 1) ** 1.2
    return np.where((u > 0) & (u < 1), w, 0.0)


def linea_aurora(s):
    """Distancia (perpendicular, en planta) de la línea aurora al borde de ataque
    y su grosor: hilo de 2 mm en la nariz, 15 cm en la raíz, 2 mm en la punta."""
    s = np.asarray(s, float)
    d = 0.60 + 0.16 * _suave(5.5, 40, s) - 0.50 * _suave(80, S_PUNTA, s)
    w = 0.002 + 0.148 * _suave(5.5, 58, s) * (1 - _suave(64, S_PUNTA + 2, s))
    return d, w


def flecha_local(s):
    """cos de la flecha local del borde (para convertir distancias en planta)."""
    g = np.gradient(B, DS)
    ang = np.arctan2(1.0, np.maximum(np.interp(s, S, g), 1e-6))   # ángulo con el eje y
    return np.abs(np.sin(np.arctan(np.interp(s, S, g))))


def area_planta():
    return float(np.trapezoid(2 * np.minimum(B, SEMI), S)) if hasattr(np, "trapezoid") else float(np.trapz(2 * B, S))


def resumen():
    def flecha_en(s):
        g = np.interp(s, S, np.gradient(B, DS))
        return math.degrees(math.atan2(1, g))
    out = {
        "b(36)": float(b_le(36)), "b(72)": float(b_le(72)), "b(96)": float(b_le(96)),
        "s_punta": S_PUNTA, "area_planta_m2": area_planta(),
        "flecha_30": flecha_en(30), "flecha_50": flecha_en(50), "flecha_70": flecha_en(70),
        "flecha_90": flecha_en(90), "flecha_96": flecha_en(96),
        "espesor_max": float(np.max(TC)), "s_espesor_max": float(S[np.argmax(TC)]),
        "t_punta(110,29)": float(espesor(110, 29.0)), "t_te(0)": float(espesor(119.99, 0)),
        "t_te(20)": float(espesor(s_te(20) - 0.01, 20)), "t_te(25)": float(espesor(s_te(25) - 0.01, 25)),
    }
    return out


if __name__ == "__main__":
    for k, v in resumen().items():
        print(f"{k:>18}: {v:8.3f}")
