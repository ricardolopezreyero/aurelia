# RLR · AURELIA-300 — disposición de los sistemas sobre la piel · Ricardo López Reyero
# Un solo plano para todo lo que se abre, se ve o se toca: compuertas del tren y de los
# cohetes del vientre, escalinata, accesos de tamaño humano, ópticas, antenas, tapas de
# servicio y paneles de radiador. Lo leen construir.py (geometría), materiales.py
# (juntas), texturas.py (venas y tabla de radiadores), escena_trailer.py (tren y
# cohetes) y el visor web (sistemas.json). No depende de Blender.
#
# Coordenadas de la ficha: s = metros desde la nariz, y = envergadura (izquierda +).
import math
import numpy as np
import forma as F

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

# ------------------------------------------------------------------ tren triciclo
# Nariz: pata que se pliega hacia adelante, acostada en un pozo de 7 m (3.4 m de espesor).
# Principales: dentro del cuerpo, entre las góndolas, donde hay 10 m de espesor; un
# bogie de 2 × 2 ruedas de 1.56 m sube vertical. Vía de 10.4 m. Afuera de las góndolas
# (y = 19) sólo quedan 0.35 m de piel a piel: ahí no cabe.
# Cada pata gira en un muñón (s_piv, alto sobre el vientre) y se acorta al subir
# (encoge, m). Nariz: se pliega hacia adelante. Principales: hacia atrás, acostadas en
# un pozo de 9.8 × 1.9 m. Las compuertas salen de esta cinemática, no al revés.
TREN = {
    "nariz": dict(s=28.0, y=0.0, rueda_r=0.635, ancho=0.36, ruedas=2, bogie=False,
                  s_piv=31.4, alto_piv=1.0, encoge=1.4, pozo=(3.85, 0.85, 2.0)),
    "principal": dict(s=86.0, y=5.2, rueda_r=0.78, ancho=0.42, ruedas=4, bogie=True,
                      s_piv=80.8, alto_piv=1.5, encoge=1.5, pozo=(4.9, 0.95, 2.6)),
}
ALTURA_VIENTRE = 6.6     # m del suelo al vientre en s = 86 con la nave nivelada:
                         # deja tocar a 6° de cabeceo sin que toberas ni anillos peguen

# ------------------------------------------------------------------ cohetes del vientre
# Dos filas de tres alrededor del centro de masa (s ≈ 78). Mismo lugar que el tráiler.
COHETES = [(64.0, -7.0), (64.0, 0.0), (64.0, 7.0), (92.0, -4.0), (92.0, 0.0), (92.0, 4.0)]
COHETE = dict(boca_r=1.12, garganta_r=0.55, largo=1.5, tapa_r=1.30, hundido=0.35)

# ------------------------------------------------------------------ escalinata
ESCALERA = dict(s=72.0, y=0.0, largo=8.4, ancho=2.5)

# ------------------------------------------------------------------ compuertas (juntas sobre la piel)
# tipo rect: (s, y) centro, hs/hy medias medidas, rc radio de esquina; parte: None | "s" | "y"
# es la línea entre hojas ("y": corre a lo largo de s por el centro, las hojas abren a los
# lados; "s": cruza en s = centro); tipo circ: r. cara: "abajo" | "arriba".
def _espejo(lista):
    out = []
    for d in lista:
        out.append(d)
        if d.get("y", 0.0) != 0.0 and d.get("espejo", True):
            e = dict(d); e["y"] = -d["y"]; e["nombre"] = d["nombre"].replace("_I", "_D")
            out.append(e)
    return out


COMPUERTAS = _espejo([
    # vientre: tren y escalinata
    dict(nombre="Tren_Nariz", tipo="rect", s=28.0, y=0.0, hs=3.85, hy=0.85, rc=0.22, parte="y", cara="abajo"),
    dict(nombre="Tren_Principal_I", tipo="rect", s=85.2, y=TREN["principal"]["y"], hs=4.9, hy=0.95, rc=0.22, parte="y", cara="abajo"),
    dict(nombre="Escalinata", tipo="rect", s=ESCALERA["s"], y=0.0, hs=ESCALERA["largo"] / 2, hy=ESCALERA["ancho"] / 2, rc=0.18, parte=None, cara="abajo"),
    # vientre: tapas de los seis cohetes (dos hojas cada una)
    *[dict(nombre=f"Cohete_{k + 1}", tipo="circ", s=s, y=y, r=COHETE["tapa_r"], parte="y", cara="abajo", espejo=False)
      for k, (s, y) in enumerate(COHETES)],
    # vientre: tapas de servicio en tierra (agua, energía, datos, nitrógeno)
    dict(nombre="Servicio_Agua_I", tipo="rect", s=40.0, y=2.6, hs=0.32, hy=0.22, rc=0.04, parte=None, cara="abajo"),
    dict(nombre="Servicio_Energia_I", tipo="rect", s=56.0, y=6.4, hs=0.40, hy=0.26, rc=0.04, parte=None, cara="abajo"),
    dict(nombre="Servicio_Datos_I", tipo="rect", s=96.0, y=3.0, hs=0.26, hy=0.20, rc=0.04, parte=None, cara="abajo"),
    # lomo: dos accesos de tamaño humano (1.1 × 2.0 m de luz libre) sobre los hombros
    dict(nombre="Acceso_I", tipo="rect", s=72.0, y=14.0, hs=1.0, hy=0.55, rc=0.14, parte=None, cara="arriba", acceso=True),
    # lomo: dos tapas de servicio distintas junto al puerto: carga (grande) y datos
    dict(nombre="Puerto_Carga", tipo="rect", s=105.5, y=2.6, hs=0.30, hy=0.22, rc=0.05, parte=None, cara="arriba", espejo=False),
    dict(nombre="Puerto_Datos", tipo="circ", s=105.5, y=-2.45, r=0.13, parte=None, cara="arriba", espejo=False),
])

# antenas conformales: parches dieléctricos ras de piel en paños fríos de los hombros
ANTENAS = _espejo([
    dict(nombre="Antena_Banda_I", s=60.0, y=10.6, hs=0.70, hy=0.34),
    dict(nombre="Antena_Enlace_I", s=96.0, y=17.5, hs=0.45, hy=0.45),
])

# ópticas de la nariz: dos ojos detrás de la ranura de ALON (sensores, no pilotos)
OPTICAS = [dict(s=9.91, y=0.24, r=0.062), dict(s=9.91, y=-0.24, r=0.062)]

# ------------------------------------------------------------------ juntas de la piel (abanico)
DPHI = math.radians(1.25)       # rayos desde la punta de la nariz
DR = 3.2                        # arcos cada 3.2 m
RAYOS_POR_PANEL = 2             # un panel de radiador = 2 rayos × 1 arco (≈ 2.4–3.6 × 3.2 m)


def panel_de(s, y):
    """Índices (i rayo-grupo, j arco) del panel de radiador que contiene (s, y)."""
    s = np.asarray(s, float); y = np.abs(np.asarray(y, float))
    r = np.hypot(s, y)
    q = np.arctan2(y, np.maximum(s, 0.01)) / DPHI
    return np.floor(q / RAYOS_POR_PANEL).astype(int), np.floor(r / DR).astype(int)


def esquinas_panel(i, j):
    """Esquinas (s, y≥0) del panel (i, j) en la planta."""
    out = []
    for qq in (i * RAYOS_POR_PANEL, (i + 1) * RAYOS_POR_PANEL):
        for rr in (j * DR, (j + 1) * DR):
            a = qq * DPHI
            out.append((rr * math.cos(a), rr * math.sin(a)))
    return out


# exclusiones: alrededor de vidrios, puerto, nombre, accesos y la charnela de los winglets
def _excluido(s, y):
    y = abs(y)
    if math.hypot(s - F.OCULO["s"], y) < F.OCULO["r"] + 1.4:
        return True
    if math.hypot(s - F.PUERTO["s"], y) < F.PUERTO["r"] + 1.6:
        return True
    if 72.5 <= s <= 102.5 and y < 3.6:                          # nombre AURELIA y emblema
        return True
    for d in COMPUERTAS:
        if d["cara"] == "arriba" and d.get("acceso"):
            if abs(s - d["s"]) < d["hs"] + 1.2 and abs(y - abs(d["y"])) < d["hy"] + 1.2:
                return True
    for a in ANTENAS:
        if abs(s - a["s"]) < a["hs"] + 0.8 and abs(y - abs(a["y"])) < a["hy"] + 0.8:
            return True
    if abs(y - F.WINGLET_Y) < 0.9:                               # la charnela se mueve: no cruza
        return True
    return False


def region(s, y):
    """Zona útil de radiador sin exclusiones (también la usa el sombreador)."""
    y = abs(y)
    return s >= 51.0 and y >= 3.0 and s <= float(F.s_te(np.array([y]))[0]) - 2.0 and y <= float(F.b_le(s)) - 1.0


def _region(s, y):
    y = abs(y)
    if s < 51.0 or y < 3.0:
        return False
    if s > float(F.s_te(np.array([y]))[0]) - 2.0:
        return False
    if y > float(F.b_le(s)) - 1.0:
        return False
    return not _excluido(s, y)


def fraccion_en_region(i, j, n=6):
    q0, q1 = i * RAYOS_POR_PANEL * DPHI, (i + 1) * RAYOS_POR_PANEL * DPHI
    r0, r1 = j * DR, (j + 1) * DR
    pts = [(r * math.cos(q), r * math.sin(q)) for q in np.linspace(q0, q1, n) for r in np.linspace(r0, r1, n)]
    return sum(_region(s, y) for s, y in pts) / len(pts)


def mascara_radiador(W, H):
    """Máscara en planta (W × H, mismo UV que las venas: u = s/120, v = (y+30)/60) con 1
    donde hay radiador activo: zona útil, sin exclusiones, sólo en paneles activos."""
    s = (np.arange(W) + 0.5) * F.LARGO / W
    y = (np.arange(H) + 0.5) * 2 * F.SEMI / H - F.SEMI
    Sg, Yg = np.meshgrid(s, y)
    A = np.abs(Yg)
    ok = (Sg >= 51.0) & (A >= 3.0) & (Sg <= F.s_te(A) - 2.0) & (A <= F.b_le(Sg) - 1.0)
    ok &= np.hypot(Sg - F.OCULO["s"], A) >= F.OCULO["r"] + 1.4
    ok &= np.hypot(Sg - F.PUERTO["s"], A) >= F.PUERTO["r"] + 1.6
    ok &= ~((Sg >= 72.5) & (Sg <= 102.5) & (A < 3.6))
    for d in COMPUERTAS:
        if d["cara"] == "arriba" and d.get("acceso"):
            ok &= ~((np.abs(Sg - d["s"]) < d["hs"] + 1.2) & (np.abs(A - abs(d["y"])) < d["hy"] + 1.2))
    for a in ANTENAS:
        ok &= ~((np.abs(Sg - a["s"]) < a["hs"] + 0.8) & (np.abs(A - abs(a["y"])) < a["hy"] + 0.8))
    ok &= np.abs(A - F.WINGLET_Y) >= 0.9
    act = np.zeros((64, 20), bool)
    for p in paneles_radiador():
        act[p["j"], p["i"]] = True
    i, j = panel_de(Sg, A)
    i = np.clip(i, 0, 19); j = np.clip(j, 0, 63)
    ok &= act[j, i]
    return ok


def paneles_radiador():
    """Paneles de la zona útil. Los completos van enteros; en el borde de ataque, el
    borde de salida y alrededor de lo que se abre, el panel se recorta (trapecio) si al
    menos 15 % cae dentro. Área = piel real, con la curvatura del lomo. Un lado."""
    out = []
    for i in range(0, 20):
        for j in range(0, 45):
            f = fraccion_en_region(i, j)
            if f <= 0.15:
                continue
            esq = esquinas_panel(i, j)
            cs = sum(p[0] for p in esq) / 4; cy = sum(p[1] for p in esq) / 4
            out.append(dict(i=i, j=j, s=cs, y=cy, completo=f >= 0.999, area=f * _area_panel(i, j, 6)))
    return out


def _area_panel(i, j, n=10):
    """Área de piel del panel (una cara, un lado), integrando la pendiente del lomo."""
    q0, q1 = i * RAYOS_POR_PANEL * DPHI, (i + 1) * RAYOS_POR_PANEL * DPHI
    r0, r1 = j * DR, (j + 1) * DR
    a = 0.0
    for kq in range(n):
        for kr in range(n):
            q = q0 + (kq + 0.5) * (q1 - q0) / n
            r = r0 + (kr + 0.5) * (r1 - r0) / n
            s, y = r * math.cos(q), r * math.sin(q)
            h = 0.02
            zs = (F.superficie(np.array([s + h]), np.array([y]), True)[0] - F.superficie(np.array([s - h]), np.array([y]), True)[0]) / (2 * h)
            zy = (F.superficie(np.array([s]), np.array([y + h]), True)[0] - F.superficie(np.array([s]), np.array([y - h]), True)[0]) / (2 * h)
            a += math.sqrt(1 + zs * zs + zy * zy) * r * (q1 - q0) / n * (r1 - r0) / n
    return a


def tabla_radiador(paneles, ni=16, nj=64):
    """Tabla (nj × ni) con 1 donde el panel (i, j) es radiador activo: la leen los
    sombreadores de Blender y de la web para dibujar cada panel sin cortarlo."""
    t = np.zeros((nj, ni), np.float32)
    for p in paneles:
        if p["i"] < ni and p["j"] < nj:
            t[p["j"], p["i"]] = 1.0
    return t


def resumen():
    P = paneles_radiador()
    a1 = sum(p["area"] for p in P)
    comp = [p for p in P if p["completo"]]
    return dict(paneles=2 * len(P), completos=2 * len(comp), area_lomo_m2=round(2 * a1, 1),
                area_panel_completo_m2=round(sum(p["area"] for p in comp) / max(1, len(comp)), 2))


def a_json():
    """Lo que el visor web necesita para dibujar las mismas juntas."""
    P = paneles_radiador()
    return dict(_autor=_RLR, compuertas=COMPUERTAS, antenas=ANTENAS, opticas=OPTICAS,
                radiador=dict(dphi=DPHI, dr=DR, rayos=RAYOS_POR_PANEL,
                              paneles=[[p["i"], p["j"]] for p in P]),
                tren=TREN, cohetes=COHETES, escalera=ESCALERA)


if __name__ == "__main__":
    print(resumen())
