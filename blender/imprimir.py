# RLR · AURELIA-300 — maqueta imprimible 1:500 · Ricardo López Reyero
# Uso: blender -b --python imprimir.py
# Sale de las mismas ecuaciones de forma.py. Produce un sólido cerrado (sin huecos,
# normales hacia afuera, sin auto-intersecciones), con pared mínima de 1.2 mm y los
# detalles grabados: juntas en abanico, línea aurora, domo en relieve, óculo, puerto
# de acoplamiento con sus 12 marcas, nombre y emblema, ranura de los láseres en el borde
# de salida, compuertas del vientre, matrícula y el encaje para la base. Y los seis
# motores: dos góndolas con sus tomas y cuatro toberas, y los dos anillos de fusión con
# sus pilones y el cañón de perlas.
import sys, os, math, json, zipfile, struct, datetime
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import forma as F
import malla as M

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

RAIZ = os.path.dirname(AQUI)
SALIDA = os.path.join(RAIZ, "sitio", "imprimir")
FUENTE = os.path.join(RAIZ, "herramientas", "fuentes", "Jost.ttf")
# para grabar: Futura Medium (la geometría de la que nace Jost, con contornos limpios)
FUENTE_GRABADO = "/System/Library/Fonts/Supplemental/Futura.ttc"
os.makedirs(SALIDA, exist_ok=True)

ESCALA = 500
MM = 1000.0 / ESCALA          # 2 mm por metro de nave
TMIN = 0.60                   # 1.2 mm de pared mínima impresa
RB = TMIN / 2                 # radio del borde redondeado
THETA = math.radians(10.0)    # en la base la nariz sube 10°
ENCAJE = dict(s=79.0, r=1.05, prof=4.0)   # 4.2 mm de diámetro, 8 mm de fondo (s se ajusta al centro de masa)
ALTO_BASE = 70.0              # mm del tablero al vientre
LOG = []
OFF = [0.0, 0.0, 0.0]    # desplazamiento a la cama (mm), para volver a coordenadas de la nave


def log(*a):
    t = " ".join(str(x) for x in a)
    LOG.append(t)
    print("·", t, flush=True)


# =============================================================== planta y superficies
SA = F.S
BP = np.where(SA < 5.0, 0.5 * np.sqrt(np.clip(SA / 5.0, 0, None)), F.B)
GP = np.gradient(BP, F.DS)


def bp(s):
    return np.interp(s, SA, BP)


def gp(s):
    return np.interp(s, SA, GP)


def s_le_p(y):
    ay = np.abs(y)
    return np.where(ay <= 0.5, 5.0 * (ay / 0.5) ** 2, F.s_le(ay))


def dist_borde(s, y):
    s = np.asarray(s, float); y = np.asarray(y, float)
    return np.maximum(bp(s) - np.abs(y), 0.0) / np.sqrt(1.0 + gp(s) ** 2)


def superficies(s, y):
    """Arriba y abajo imprimibles: la forma real, con espesor mínimo TMIN y
    borde de ataque redondeado (semicírculo de RB); en la aguja, sección redonda."""
    s = np.asarray(s, float); y = np.asarray(y, float)
    zt = F.superficie(s, y, True); zb = F.superficie(s, y, False)
    zm = 0.5 * (zt + zb); tn = zt - zb
    r = np.minimum(RB, bp(s))
    dd = np.minimum(dist_borde(s, y), r)
    tf = 2.0 * np.sqrt(np.clip(r * r - (r - dd) ** 2, 0, None))
    t = np.maximum(tn, tf)
    return zm + t / 2, zm - t / 2


def xyz(s, y, z):
    return np.stack([60.0 - np.asarray(s, float), np.asarray(y, float), np.asarray(z, float)], -1)


# =============================================================== mallas numpy → Blender
def objeto(nombre, V, Fc):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(np.asarray(V, float).tolist(), [], [list(map(int, f)) for f in Fc])
    me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def juntar(partes):
    V, Fc, n = [], [], 0
    for v, f in partes:
        V.append(np.asarray(v, float)); Fc += [[i + n for i in c] for c in f]; n += len(v)
    return (np.concatenate(V) if V else np.zeros((0, 3))), Fc


def tubo(anillos, cerrado=False):
    """Une anillos (k, m, 3) con caras; tapa los extremos si no es cerrado."""
    A = np.asarray(anillos, float)
    k, m, _ = A.shape
    V = A.reshape(-1, 3)
    Fc = []
    for i in range(k - (0 if cerrado else 1)):
        i2 = (i + 1) % k
        for j in range(m):
            j2 = (j + 1) % m
            Fc.append([i * m + j, i * m + j2, i2 * m + j2, i2 * m + j])
    if not cerrado:
        Fc.append(list(range(m))[::-1])
        Fc.append([(k - 1) * m + j for j in range(m)])
    return V, Fc


def solido_rev(anillos):
    """Sólido de anillos apilados con tapas en abanico (base, columna, perno)."""
    A = [np.asarray(a, float) for a in anillos]
    m = len(A[0])
    V = np.concatenate(A + [A[0].mean(0)[None], A[-1].mean(0)[None]])
    Fc = []
    for i in range(len(A) - 1):
        for j in range(m):
            j2 = (j + 1) % m
            Fc.append([i * m + j, i * m + j2, (i + 1) * m + j2, (i + 1) * m + j])
    c0, c1 = len(V) - 2, len(V) - 1
    L = (len(A) - 1) * m
    for j in range(m):
        j2 = (j + 1) % m
        Fc.append([c0, j2, j]); Fc.append([c1, L + j, L + j2])
    return V, Fc


# =============================================================== casco sólido
def casco_solido(n_lado=150, n_u=300):
    v = np.linspace(0, 1, n_lado + 1)
    y = F.SEMI * (0.35 * v + 0.65 * (0.5 - 0.5 * np.cos(np.pi * v)))
    y[-1] = F.SEMI
    ys = np.concatenate([-y[1:][::-1], [0.0], y[1:]])
    us = M.columnas_u(n_u)
    sle = s_le_p(ys); ste = F.s_te(ys)
    SS = sle[:, None] + us[None, :] * (ste - sle)[:, None]
    YY = np.repeat(ys[:, None], len(us), 1)
    ZT, ZB = superficies(SS, YY)
    cero = np.zeros(SS.shape, bool)
    cero[:, 0] = True; cero[0, :] = True; cero[-1, :] = True
    zm = 0.5 * (ZT + ZB)
    ZT = np.where(cero, zm, ZT); ZB = np.where(cero, zm, ZB)
    ny, nu = SS.shape
    top = xyz(SS, YY, ZT).reshape(-1, 3)
    bot = xyz(SS, YY, ZB).reshape(-1, 3)
    it = np.arange(ny * nu).reshape(ny, nu)
    ib = np.where(cero, it, it + ny * nu)
    a, b, c, d = it[:-1, :-1], it[:-1, 1:], it[1:, 1:], it[1:, :-1]
    tris = [np.stack([a, d, c], -1), np.stack([a, c, b], -1)]
    a, b, c, d = ib[:-1, :-1], ib[:-1, 1:], ib[1:, 1:], ib[1:, :-1]
    tris += [np.stack([a, b, c], -1), np.stack([a, c, d], -1)]
    t0, b0 = it[:, -1], ib[:, -1]
    tris += [np.stack([t0[:-1], t0[1:], b0[1:]], -1), np.stack([t0[:-1], b0[1:], b0[:-1]], -1)]
    T = np.concatenate([x.reshape(-1, 3) for x in tris])
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    V = np.concatenate([top, bot])
    usados = np.unique(T)
    remap = -np.ones(len(V), int); remap[usados] = np.arange(len(usados))
    te = ZT[:, -1] - ZB[:, -1]
    log("casco: filas", ny, "columnas", nu, "· borde de salida", round(float(te.max()), 2), "m al centro")
    return V[usados], remap[T]


# =============================================================== detalles en relieve
def contorno_domo(n=260, off=0.0):
    s0, L = F.DOMO["s0"], F.DOMO["largo"]
    t = np.linspace(0, 1, n // 2 + 1)
    u = (1 - np.cos(np.pi * t)) / 2
    ss = s0 + u * L
    ww = F.domo_semiancho(ss)
    P = np.array([(s, w) for s, w in zip(ss, ww)] + [(s, -w) for s, w in zip(ss[::-1][1:-1], ww[::-1][1:-1])])
    if off:
        Q = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        Nn = np.stack([Q[:, 1], -Q[:, 0]], -1)
        Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12
        sgn = np.sign(((P - P.mean(0)) * Nn).sum(1, keepdims=True))
        P = P + Nn * sgn * off
    return P


def suavizar_cerrada(P, n=420, it=40):
    """Remuestrea una curva cerrada a paso uniforme y la suaviza (redondea puntas)."""
    Q = np.vstack([P, P[:1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n, endpoint=False)
    R = np.stack([np.interp(t, d, Q[:, 0]), np.interp(t, d, Q[:, 1])], -1)
    for _ in range(it):
        R = 0.5 * R + 0.25 * (np.roll(R, 1, 0) + np.roll(R, -1, 0))
    return R


def contorno_domo_fuera(off):
    """Contorno del domo crecido 'off' metros desde su centro, con la cola redondeada."""
    s0, L = F.DOMO["s0"], F.DOMO["largo"]
    P = contorno_domo(260, 0.0)
    c = np.array([s0 + 0.36 * L, 0.0])
    v = P - c
    r = np.linalg.norm(v, axis=1, keepdims=True)
    return suavizar_cerrada(c + v * (1 + off / r))


def domo_solido():
    """Burbuja del Domo Estelar: 0.45 m de abombado (0.9 mm impresos)."""
    s0, L = F.DOMO["s0"], F.DOMO["largo"]
    borde = contorno_domo(260, 0.0)
    c = np.array([s0 + 0.36 * L, 0.0])
    nr = 30
    arriba, abajo = [], []
    for i in range(1, nr + 1):
        f = i / nr
        P = c + (borde - c) * f
        zt, _ = superficies(P[:, 0], P[:, 1])
        bulto = 0.45 * (1 - f ** 2.2) * (1 - 0.35 * np.maximum(0.0, (P[:, 0] - c[0]) / (L * 0.64)))
        arriba.append(xyz(P[:, 0], P[:, 1], zt + 0.025 + bulto))
        abajo.append(xyz(P[:, 0], P[:, 1], zt - 0.35))
    m = len(borde)
    zc, _ = superficies(np.array([c[0]]), np.array([0.0]))
    ct = xyz(c[0], 0.0, zc[0] + 0.025 + 0.45 * 1.0)
    cb = xyz(c[0], 0.0, zc[0] - 0.35)
    V = np.concatenate([np.concatenate(arriba), np.concatenate(abajo), ct[None], cb[None]])
    na = nr * m
    Fc = []
    for i in range(nr - 1):
        for j in range(m):
            j2 = (j + 1) % m
            Fc.append([i * m + j, (i + 1) * m + j, (i + 1) * m + j2, i * m + j2])
            Fc.append([na + i * m + j, na + i * m + j2, na + (i + 1) * m + j2, na + (i + 1) * m + j])
    it, ib = 2 * na, 2 * na + 1
    for j in range(m):
        j2 = (j + 1) % m
        Fc.append([it, j, j2]); Fc.append([ib, na + j2, na + j])
        o = (nr - 1) * m
        Fc.append([o + j, na + o + j, na + o + j2, o + j2])
    return V, Fc


def cinta(P, ancho, prof, arriba=True, alto=0.30, cerrada=False):
    """Surco que sigue la piel: tubo de sección rectangular (ancho × prof bajo la
    superficie y alto por encima, para cortar limpio)."""
    P = np.asarray(P, float)
    if cerrada:
        Tg = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        Tg = np.gradient(P, axis=0)
    Tg /= np.linalg.norm(Tg, axis=1, keepdims=True) + 1e-12
    Nn = np.stack([-Tg[:, 1], Tg[:, 0]], -1)
    w = np.broadcast_to(np.asarray(ancho, float), (len(P),))[:, None]
    Lp, Rp = P + Nn * w / 2, P - Nn * w / 2
    zLt, zLb = superficies(Lp[:, 0], Lp[:, 1])
    zRt, zRb = superficies(Rp[:, 0], Rp[:, 1])
    if arriba:
        hl, ll, hr, lr = zLt + alto, zLt - prof, zRt + alto, zRt - prof
    else:
        hl, ll, hr, lr = zLb + prof, zLb - alto, zRb + prof, zRb - alto
    anillos = np.stack([xyz(Lp[:, 0], Lp[:, 1], hl), xyz(Rp[:, 0], Rp[:, 1], hr),
                        xyz(Rp[:, 0], Rp[:, 1], lr), xyz(Lp[:, 0], Lp[:, 1], ll)], 1)
    return tubo(anillos, cerrada)


def tramos(P, ok, minimo=1.2):
    out, i = [], 0
    n = len(P)
    while i < n:
        if not ok[i]:
            i += 1; continue
        j = i
        while j < n and ok[j]:
            j += 1
        seg = P[i:j]
        if len(seg) >= 3 and np.linalg.norm(np.diff(seg, axis=0), axis=1).sum() >= minimo:
            out.append(seg)
        i = j
    return out


def zona_blanca(s, y, margen=0.28):
    """Donde la piel es blanca (más allá de la línea aurora) y lejos de piezas."""
    d, w = F.linea_aurora(s)
    ok = dist_borde(s, y) > d + 0.10 + margen
    ok &= s < F.s_te(y) - 0.40
    ok &= s > 8.5
    wd = F.domo_semiancho(s)
    s0, L = F.DOMO["s0"], F.DOMO["largo"]
    cerca_domo = (s > s0 - 1.0) & (s < s0 + L + 1.2) & (np.abs(y) < np.maximum(wd, 0.0) + 1.0)
    ok &= ~cerca_domo
    ok &= np.hypot(s - F.OCULO["s"], y) > 2.2
    ok &= np.hypot(s - F.PUERTO["s"], y) > 2.0
    ok &= np.hypot(s - 98.03, y) > 1.6
    return ok


def juntas_rayos():
    partes = []
    r = np.arange(8.0, 126.0, 0.5)
    for k in range(-14, 15):
        ph = math.radians(1.25 * k)
        P = np.stack([r * math.cos(ph), r * math.sin(ph)], -1)
        for seg in tramos(P, zona_blanca(P[:, 0], P[:, 1])):
            partes.append(cinta(seg, 0.16, 0.08))
    return juntar(partes)


def juntas_arcos():
    partes = []
    for m in range(3, 40):
        r = 3.2 * m
        n = int(2 * 0.55 * r / 0.4) + 2
        ph = np.linspace(-0.55, 0.55, n)
        P = np.stack([r * np.cos(ph), r * np.sin(ph)], -1)
        for seg in tramos(P, zona_blanca(P[:, 0], P[:, 1])):
            partes.append(cinta(seg, 0.16, 0.065))
    return juntar(partes)


def anillo_surco(cs, cy, r, ancho, prof=0.08, n=160):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return cinta(np.stack([cs + r * np.cos(a), cy + r * np.sin(a)], -1), ancho, prof, cerrada=True)


def surcos_piezas():
    partes = []
    # línea aurora: la pincelada, convertida en guía para pintar
    s = np.arange(9.0, F.S_PUNTA + 1.0, 0.25)
    d, w = F.linea_aurora(s)
    b, g = bp(s), gp(s)
    nrm = np.sqrt(1 + g * g)
    for sg in (1, -1):
        P = np.stack([s + d * g / nrm, sg * (b - d / nrm)], -1)
        ancho = np.full(len(s), 0.20)
        ancho[-6:] = np.linspace(0.20, 0.10, 6)
        partes.append(cinta(P, ancho, 0.085))
    # charnela de los winglets
    for sg in (1, -1):
        ss = np.arange(F.s_le(F.WINGLET_Y), F.s_te(F.WINGLET_Y) - 0.40, 0.25)
        ok = dist_borde(ss, np.full(len(ss), F.WINGLET_Y)) > 1.30
        P = np.stack([ss, np.full(len(ss), sg * F.WINGLET_Y)], -1)
        for seg in tramos(P, ok):
            partes.append(cinta(seg, 0.14, 0.095))
    # Domo Estelar: filo del vidrio y borde exterior del aro
    for off in (0.06, 0.40):
        partes.append(cinta(contorno_domo_fuera(off), 0.11, 0.09, cerrada=True))
    # óculo del Santuario
    for r in (1.50, 1.76):
        partes.append(anillo_surco(F.OCULO["s"], 0.0, r, 0.11, 0.09))
    # puerto de acoplamiento: escotilla, bisel y 12 marcas
    ps = F.PUERTO["s"]
    partes.append(anillo_surco(ps, 0.0, 1.16, 0.10, 0.09))
    partes.append(anillo_surco(ps, 0.0, 1.57, 0.10, 0.09))
    for k in range(12):
        t = 2 * np.pi * k / 12
        rr = np.linspace(1.31 if k % 3 == 0 else 1.36, 1.47, 6)
        P = np.stack([ps + rr * np.cos(t), rr * np.sin(t)], -1)
        partes.append(cinta(P, 0.10 if k % 3 == 0 else 0.08, 0.07))
    return juntar(partes)


# ---------------------------------------------------------------- letras y emblema
ADV = {'A': 0.636, 'U': 0.606, 'R': 0.523, 'E': 0.534, 'L': 0.442, 'I': 0.219, '-': 0.21,
       '0': 0.58, '1': 0.434, '2': 0.547, '3': 0.548}          # Jost Light (la textura)
ADV_F = {'A': 0.741, 'U': 0.738, 'R': 0.601, 'E': 0.565, 'L': 0.443, 'I': 0.295, '-': 0.218,
         '0': 0.617, '1': 0.617, '2': 0.617, '3': 0.617}        # Futura Medium (el grabado)


def texto_malla(txt, tam, grosor):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.font = bpy.data.fonts.load(FUENTE_GRABADO, check_existing=True)
    cu.body = txt; cu.size = tam; cu.offset = grosor; cu.extrude = 0.5
    cu.resolution_u = 10
    cu.align_x = "LEFT"; cu.align_y = "CENTER"
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    V = np.array([v.co[:] for v in bm.verts]); Fc = [[v.index for v in f.verts] for f in bm.faces]
    malos = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free(); bpy.data.meshes.remove(me)
    return V, Fc, malos


def grabar(V, Fc, mapa, arriba=True, prof=0.10, alto=0.30):
    """Lleva una malla de texto extruida (z = ±0.5) a la piel de la nave."""
    S, Yy = mapa(V[:, 0], V[:, 1])
    zt, zb = superficies(S, Yy)
    sup = V[:, 2] > 0
    if arriba:
        z = np.where(sup, zt + alto, zt - prof)
    else:
        z = np.where(sup, zb + prof, zb - alto)
    return xyz(S, Yy, z), Fc


def letras_y_emblema():
    partes, malos = [], 0
    em = 1.45 * 1.36
    esp = 0.92
    total = sum(ADV[c] for c in "AURELIA") * em + esp * 6
    s_ini = 101.0 - ((27.0 - total) / 2 + 0.06 * 27.0)
    x = 0.0
    for ch in "AURELIA":
        V, Fc, mal = texto_malla(ch, em, 0.0)
        malos += mal
        s_izq = s_ini - x - (ADV[ch] - ADV_F[ch]) * em / 2
        partes.append(grabar(V, Fc, lambda X, Y, s_izq=s_izq: (s_izq - X, Y), True, 0.10))
        x += ADV[ch] * em + esp
    # emblema: anillo + silueta de la nave en planta, con la nariz hacia proa
    se = 98.03
    partes.append(anillo_surco(se, 0.0, 1.25, 0.12, 0.10, 120))
    k = 1.75 / 120.0
    s = np.linspace(0.0, F.S_PUNTA, 60)
    izq = np.stack([s, bp(s)], -1)
    yt = np.linspace(F.SEMI, -F.SEMI, 41)
    te = np.stack([F.s_te(yt), yt], -1)
    der = np.stack([s[::-1], -bp(s[::-1])], -1)
    pol = np.concatenate([izq[1:], te, der[:-1]])
    pol = np.concatenate([[[0.0, 0.0]], pol])
    cen = pol.mean(0)
    Q = np.stack([se - (cen[0] - pol[:, 0]) * k, (pol[:, 1] - cen[1]) * k], -1)
    # prisma en abanico desde el centroide
    c = Q.mean(0)
    n = len(Q)
    zt, _ = superficies(Q[:, 0], Q[:, 1]); zc, _ = superficies(np.array([c[0]]), np.array([c[1]]))
    arriba = xyz(Q[:, 0], Q[:, 1], zt + 0.3); abajo = xyz(Q[:, 0], Q[:, 1], zt - 0.10)
    V = np.concatenate([arriba, abajo, xyz(c[0], c[1], zc[0] + 0.3)[None], xyz(c[0], c[1], zc[0] - 0.10)[None]])
    Fc = []
    for j in range(n):
        j2 = (j + 1) % n
        Fc.append([2 * n, j, j2]); Fc.append([2 * n + 1, n + j2, n + j])
        Fc.append([j, n + j, n + j2, j2])
    partes.append((V, Fc))
    log("letras: aristas abiertas en las letras =", malos)
    return juntar(partes)


# ---------------------------------------------------------------- vientre
def rect_redondo(cs, cy, hs, hy, r=0.35, n=10):
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        c = (cs + sx * (hs - r), cy + sy * (hy - r))
        for a in np.linspace(math.radians(a0), math.radians(a0 + 90), n):
            pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
    return np.array(pts)


def vientre_detalles():
    partes, malos = [], 0
    # tren de nariz, escalinata y escotillas de servicio; las del tren principal quedan bajo las góndolas
    puertas = [(23.0, 0.0, 2.4, 0.75), (72.0, 0.0, 4.2, 1.25), (45.0, 10.5, 1.6, 0.9), (45.0, -10.5, 1.6, 0.9)]
    for p in puertas:
        partes.append(cinta(rect_redondo(*p), 0.12, 0.08, arriba=False, cerrada=True))
    # matrícula AUR-300-01: se lee desde abajo con la nariz a la derecha
    em = 3.2
    txt = "AUR-300-01"
    total = sum(ADV_F[c] for c in txt) * em
    x = 0.0
    for ch in txt:
        V, Fc, mal = texto_malla(ch, em, 0.0)
        malos += mal
        s_izq = 52.0 + total / 2 - x
        partes.append(grabar(V, Fc, lambda X, Y, s_izq=s_izq: (s_izq - X, -Y), False, 0.09))
        x += ADV_F[ch] * em
    log("matrícula: aristas abiertas =", malos)
    return juntar(partes)


def encaje():
    """Hueco para el perno de la base: eje inclinado 10° hacia la nariz."""
    s0 = ENCAJE["s"]
    _, zb = superficies(np.array([s0]), np.array([0.0]))
    pb = np.array([60.0 - s0, 0.0, zb[0]])
    ax = np.array([math.sin(THETA), 0.0, math.cos(THETA)])
    u = np.array([math.cos(THETA), 0.0, -math.sin(THETA)]); v = np.array([0.0, 1.0, 0.0])
    a = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    anillo = lambda c: c + ENCAJE["r"] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v)
    V, Fc = solido_rev([anillo(pb - ax * 1.0), anillo(pb + ax * ENCAJE["prof"])])
    return (V, Fc), pb, ax


def ima_cortes():
    partes = []
    semi = F.RANURA["semi"]
    for y0, y1 in ((-semi, -semi / 2 - 0.15), (-semi / 2 + 0.15, -0.15), (0.15, semi / 2 - 0.15), (semi / 2 + 0.15, semi)):
        ys = np.linspace(y0, y1, max(8, int((y1 - y0) / 0.25)))
        st = F.s_te(ys)
        zt, zb = superficies(st, ys)
        h = zt - zb
        alto = np.minimum(h * 0.36, h - 0.80)
        ok = alto > 0.18
        ys, st, zt, zb, h, alto = ys[ok], st[ok], zt[ok], zb[ok], h[ok], alto[ok]
        if len(ys) < 4:
            continue
        zc = np.clip(zb + 0.47 * h, zb + 0.30 + alto / 2, zt - 0.30 - alto / 2)
        si, so = st - 0.90, st + 0.40
        an = np.stack([xyz(so, ys, zc + alto / 2), xyz(si, ys, zc + alto / 2),
                       xyz(si, ys, zc - alto / 2), xyz(so, ys, zc - alto / 2)], 1)
        partes.append(tubo(an))
        log(f"láseres {y0:+.1f}…{y1:+.1f} m: ranura {alto.min() * MM:.2f}–{alto.max() * MM:.2f} mm, labios ≥ {((h - alto) / 2).min() * MM:.2f} mm")
    return juntar(partes)


# =============================================================== motores
GD, TB, FU = F.GONDOLA, F.TOBERA, F.FUSION


def orientar(V, Fc):
    """Normales hacia afuera: si el volumen con signo sale negativo, voltea todas las caras."""
    V = np.asarray(V, float)
    vol = 0.0
    for c in Fc:
        a = V[c[0]]
        for i in range(1, len(c) - 1):
            vol += np.dot(a, np.cross(V[c[i]], V[c[i + 1]]))
    return V, (Fc if vol > 0 else [list(c)[::-1] for c in Fc])


def z_abajo(s, y):
    return float(F.superficie(np.array([s]), np.array([y]), False)[0])


def g_prof(s):
    u = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(max((x - a) / (b - a), 0.0), 1.0))
    return GD["prof"] - 0.22 * (1 - u(GD["s0"], GD["s0"] + 9, s)) - 0.10 * u(GD["s1"] - 6, GD["s1"], s)


def techo_dentro(s, y):
    """Altura dentro del casco imprimible donde se funde la góndola: 0.45 m o el 40 % del espesor."""
    zt, zb = superficies(np.array([s]), np.array([y]))
    return float(zb[0] + min(0.45, 0.4 * (zt[0] - zb[0])))


def gondolas_solidas():
    """Las dos góndolas: sección de caja redondeada (radio 0.72 m) que sube y se funde en el vientre."""
    partes = []
    for sg in (1, -1):
        yc, W, rc = sg * (GD["y0"] + GD["y1"]) / 2, (GD["y1"] - GD["y0"]) / 2, 0.72
        anillos = []
        for s_ in np.linspace(GD["s0"], GD["s1"], 64):
            zbot = z_abajo(s_, yc) - g_prof(s_)
            yl, yr = yc - W, yc + W
            P = [(yl, techo_dentro(s_, yl))]
            P += [(yl + rc + rc * math.cos(a), zbot + rc + rc * math.sin(a)) for a in np.linspace(math.pi, 1.5 * math.pi, 10)]
            P += [(y, zbot) for y in np.linspace(yl + rc, yr - rc, 16)[1:-1]]
            P += [(yr - rc + rc * math.cos(a), zbot + rc + rc * math.sin(a)) for a in np.linspace(1.5 * math.pi, 2 * math.pi, 10)]
            P += [(y, techo_dentro(s_, y)) for y in np.linspace(yr, yl, 16)[:-1]]
            Y, Z = np.array(P).T
            anillos.append(xyz(np.full(len(Y), s_), Y, Z))
        partes.append(orientar(*solido_rev(anillos)))
        log(f"góndola {'izq' if sg > 0 else 'der'}: {(GD['s1'] - GD['s0']) * MM:.0f} × {2 * W * MM:.0f} × {g_prof(100) * MM:.1f} mm bajo el vientre")
    return juntar(partes)


def tomas_huecas():
    """La boca de cada motor: dos bolsas de 7 mm de fondo con pared, piso y divisor de 1.2 mm."""
    partes = []
    for sg in (1, -1):
        yc, W = sg * (GD["y0"] + GD["y1"]) / 2, (GD["y1"] - GD["y0"]) / 2
        for ya, yb in ((yc - W + TMIN, yc - TMIN / 2), (yc + TMIN / 2, yc + W - TMIN)):
            anillos = []
            for s_ in np.linspace(GD["s0"] - 0.6, GD["s0"] + 3.5, 8):
                zf = z_abajo(s_, yc) - g_prof(max(s_, GD["s0"])) + TMIN
                ys = np.linspace(ya, yb, 10)
                zs = np.array([z_abajo(s_, y) - 0.15 for y in ys])
                Y = np.concatenate([[ya, yb], ys[::-1]]); Z = np.concatenate([[zf, zf], zs[::-1]])
                anillos.append(xyz(np.full(len(Y), s_), Y, Z))
            partes.append(orientar(*solido_rev(anillos)))
    return juntar(partes)


def toberas_solidas():
    partes, copas = [], []
    s1 = GD["s1"]
    for sg in (1, -1):
        yc = sg * (GD["y0"] + GD["y1"]) / 2
        for dy in (-2.25, 2.25):
            yn = yc + dy
            zn = (z_abajo(s1, yn) + (z_abajo(s1, yc) - g_prof(s1))) / 2
            a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
            ss = np.linspace(s1 - 0.35, s1 + TB["largo"], 10)
            r = lambda s_: TB["r0"] + (TB["r"] - TB["r0"]) * (1 - (1 - (s_ - ss[0]) / (ss[-1] - ss[0])) ** 2)
            anillos = [xyz(np.full(72, s_), yn + r(s_) * np.cos(a), zn + r(s_) * np.sin(a)) for s_ in ss]
            partes.append(orientar(*solido_rev(anillos)))
            rc = TB["r"] - TMIN - 0.02
            copas.append(orientar(*solido_rev([xyz(np.full(72, s_), yn + rc * np.cos(a), zn + rc * np.sin(a))
                                               for s_ in (s1 + 0.55, s1 + TB["largo"] + 0.3)])))
    log(f"toberas: Ø {2 * TB['r'] * MM:.1f} mm, copa de {(TB['largo'] - 0.55) * MM:.1f} mm de fondo, pared {(TB['r'] - (TB['r'] - TMIN - 0.02)) * MM:.2f} mm")
    return juntar(partes), juntar(copas)


def zc_fusion():
    st = float(F.s_te(np.array([FU["y"]]))[0])
    zt, zb = superficies(np.array([st - 0.01]), np.array([FU["y"]]))
    return 0.5 * float(zt[0] + zb[0]), st


def anillos_solidos():
    """Toroide de 4.6 m (9.2 mm) con tubo elíptico de 1.44 × 1.68 mm."""
    zc, _ = zc_fusion()
    xA = 60.0 - FU["s_anillo"]
    R, rr, ra = FU["R"], max(FU["r_rad"], TMIN / 2 + 0.06), max(FU["r_ax"], TMIN / 2 + 0.06)
    partes = []
    for sg in (1, -1):
        yc = sg * FU["y"]
        us = np.linspace(0, 2 * np.pi, 160, endpoint=False)
        vs = np.linspace(0, 2 * np.pi, 28, endpoint=False)
        anillos = [np.stack([xA - ra * np.sin(vs), yc + (R + rr * np.cos(vs)) * math.cos(u), zc + (R + rr * np.cos(vs)) * math.sin(u)], -1) for u in us]
        partes.append(orientar(*tubo(anillos, cerrado=True)))
    log(f"anillos: Ø {2 * (R + rr) * MM:.1f} mm por fuera, tubo {2 * rr * MM:.2f} × {2 * ra * MM:.2f} mm")
    return juntar(partes)


def pilones_solidos():
    """Tres pilones por anillo (arriba, abajo-izquierda, abajo-derecha), perfilados y engrosados a 1.24 mm."""
    zc, _ = zc_fusion()
    xA = 60.0 - FU["s_anillo"]
    R, ra = FU["R"], FU["r_ax"]
    s_h = 114.8
    partes = []
    for sg in (1, -1):
        yc = sg * FU["y"]
        for ang in (90, 212, 328):
            u = math.radians(ang)
            A = np.array([xA, yc + R * math.cos(u), zc + R * math.sin(u)])
            yh = yc + 0.55 * (A[1] - yc)
            zt, zb = superficies(np.array([s_h]), np.array([yh]))
            zh = float(zt[0] + zb[0]) / 2
            B = np.array([60.0 - s_h, yh, zh])
            d = (B - A) / np.linalg.norm(B - A)
            px = np.array([1.0, 0, 0]) - d * d[0]
            largo = (np.array([0, 0, 1.0]) - d * d[2]) if np.linalg.norm(px) < 0.3 else px
            largo /= np.linalg.norm(largo); fino = np.cross(d, largo); fino /= np.linalg.norm(fino)
            w = np.linspace(0, 2 * np.pi, 28, endpoint=False)
            anillos = []
            for t in np.linspace(0.0, 1.0, 12):
                q = A + (B - A) * t
                esp = 0.31 + 0.06 * t
                anillos.append(q + np.outer(0.42 * np.cos(w), largo) + np.outer(esp * np.sin(w), fino))
            partes.append(orientar(*solido_rev(anillos)))
            margen = (float(zt[0] - zb[0]) / 2) * MM
    log(f"pilones: 6, sección {0.84 * MM:.2f} × {0.62 * MM:.2f} mm, el extremo hundido {margen:.2f} mm dentro del casco")
    return juntar(partes)


def inyectores_solidos():
    zc, st = zc_fusion()
    partes = []
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    for sg in (1, -1):
        yc = sg * FU["y"]
        perfil = [(st - 0.6, 0.36), (st + 0.4, 0.36), (FU["s_anillo"] - 0.4, 0.33), (FU["s_anillo"] + 0.05, 0.31)]
        partes.append(orientar(*solido_rev([xyz(np.full(40, s_), yc + r * np.cos(a), zc + r * np.sin(a)) for s_, r in perfil])))
    log(f"cañón de perlas: Ø {0.62 * MM:.2f}–{0.72 * MM:.2f} mm, {(FU['s_anillo'] - st) * MM:.1f} mm fuera del borde")
    return juntar(partes)


# =============================================================== booleanos
def booleano(ob, V, Fc, op, nombre):
    if not len(Fc):
        return
    otro = objeto(nombre, V, Fc)
    otro.hide_render = True
    mod = ob.modifiers.new("b", "BOOLEAN")
    mod.operation = op
    mod.object = otro
    try:
        mod.solver = "MANIFOLD"
    except Exception:
        mod.solver = "EXACT"
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.remove(mod)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    bm.to_mesh(me); bm.free()
    viejo = ob.data
    ob.data = me
    bpy.data.meshes.remove(viejo)
    bpy.data.objects.remove(otro)
    log(f"{op.lower():<10} {nombre:<12} → {len(me.polygons):>7} caras")


def limpiar(ob):
    """Triangula y quita las astillas de área cero que dejan los booleanos (sus
    aristas miden micras): colapsa la arista más corta sólo si la malla sigue
    siendo una variedad cerrada."""
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for _ in range(4):
        bm = bmesh.new(); bm.from_mesh(me)
        malas = [f for f in bm.faces if f.calc_area() < 1e-10]
        if not malas:
            bm.free(); break
        cortas = {min(f.edges, key=lambda e: e.calc_length()) for f in malas}
        bmesh.ops.collapse(bm, edges=list(cortas), uvs=False)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        ok = all(e.is_manifold for e in bm.edges) and all(len(e.link_faces) == 2 for e in bm.edges)
        if ok:
            bm.to_mesh(me)
        bm.free()
        if not ok:
            break


def quitar_cruces(ob, vueltas=8):
    """Los booleanos dejan a veces una astilla que atraviesa a su vecina: en cada par que
    se cruza, colapsa la arista más corta del triángulo más chico, sólo si la malla sigue
    cerrada y sin aristas ambiguas."""
    me = ob.data
    for _ in range(vueltas):
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.faces.ensure_lookup_table()
        arbol = BVHTree.FromBMesh(bm, epsilon=0.0)
        malas = set()
        for a, b in arbol.overlap(arbol):
            if a < b:
                fa, fb = bm.faces[a], bm.faces[b]
                if {v.index for v in fa.verts} & {v.index for v in fb.verts}:
                    continue
                malas.add(fa if fa.calc_area() < fb.calc_area() else fb)
        if not malas:
            bm.free(); return
        log(f"cruces: {len(malas)} astillas por colapsar")
        cortas = {min(f.edges, key=lambda e: e.calc_length()) for f in malas}
        bmesh.ops.collapse(bm, edges=list(cortas), uvs=False)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        ok = all(e.is_manifold and len(e.link_faces) == 2 for e in bm.edges)
        if ok:
            bm.to_mesh(me)
        bm.free()
        if not ok:
            log("cruces: el colapso abriría la malla; se deja como está"); return


# =============================================================== verificación
def verificar(ob, nombre, es_nave=True):
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    abiertas = sum(1 for e in bm.edges if e.is_boundary)
    no_var = sum(1 for e in bm.edges if not e.is_manifold)
    invertidas = sum(1 for e in bm.edges if e.is_manifold and not e.is_contiguous)
    degeneradas = sum(1 for f in bm.faces if f.calc_area() < 1e-12)
    vol = bm.calc_volume(signed=True)
    # piezas conectadas
    visto = set(); piezas = 0
    for f in bm.faces:
        if f.index in visto:
            continue
        piezas += 1
        pila = [f]
        visto.add(f.index)
        while pila:
            g = pila.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in visto:
                        visto.add(h.index); pila.append(h)
    arbol = BVHTree.FromBMesh(bm, epsilon=0.0)
    # cruces reales: pares de triángulos que se tocan sin compartir ningún vértice
    # (los que sólo se tocan en un vértice común son vecinos, no cruces)
    cruces = 0; contactos = 0
    for a, b in arbol.overlap(arbol):
        if a < b:
            va = {v.index for v in bm.faces[a].verts}; vb = {v.index for v in bm.faces[b].verts}
            if va & vb:
                contactos += 1
            else:
                cruces += 1
    co = np.array([v.co[:] for v in bm.verts])
    caja = (co.max(0) - co.min(0))
    info = dict(pieza=nombre, triangulos=len(bm.faces), vertices=len(bm.verts),
                aristas_abiertas=abiertas, aristas_no_variedad=no_var, normales_invertidas=invertidas,
                caras_degeneradas=degeneradas, autointersecciones=cruces, piezas=piezas,
                vecinos_en_un_vertice=contactos,
                volumen_cm3=round(abs(vol) / 1000.0, 2), normales_hacia_afuera=vol > 0,
                medidas_mm=[round(float(x), 1) for x in caja])
    if es_nave:
        # espesor de pared en las alas: rayo hacia adentro desde la cara de arriba
        mw = []
        rng = np.random.default_rng(181218)
        caras = [f for f in bm.faces if f.normal.z > 0.85]
        for f in rng.choice(len(caras), min(6000, len(caras)), replace=False):
            fc = caras[f]
            c = fc.calc_center_median()
            s_m, y_m = 60.0 - (c.x - OFF[0]) / MM, c.y / MM
            if abs(y_m) < 16 or dist_borde(np.array([s_m]), np.array([y_m]))[0] < 1.0 \
                    or s_m > F.s_te(np.array([y_m]))[0] - 1.2:
                continue
            hit = arbol.ray_cast(c - fc.normal * 1e-3, -fc.normal)
            if hit[0] is not None and hit[3] > 0.2:
                mw.append(hit[3] + 1e-3)
        mw = np.array(mw)
        info["espesor_alas_mm"] = dict(minimo=round(float(mw.min()), 2), p5=round(float(np.percentile(mw, 5)), 2),
                                       mediana=round(float(np.median(mw)), 2), muestras=int(len(mw)))
    bm.free()
    log(json.dumps(info, ensure_ascii=False))
    return info


# =============================================================== base de exhibición (mm)
def superelipse(a, b, z, n=2.6, m=200):
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    return np.stack([a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n), np.full(m, z)], -1)


def circulo(r, z, m=72, cx=0.0, cy=0.0):
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)
    zz = z(np.cos(t) * r + cx) if callable(z) else np.full(m, z)
    return np.stack([cx + r * np.cos(t), cy + r * np.sin(t), zz], -1)


def base_exhibicion():
    a, b = 55.0, 34.0
    V, Fc = solido_rev([superelipse(a - 0.4, b - 0.4, 0.0), superelipse(a, b, 0.4),
                        superelipse(a, b, 4.8), superelipse(a - 1.2, b - 1.2, 6.0)])
    ob = objeto("Base", V, Fc)
    tg = math.tan(THETA)
    H = ALTO_BASE
    col = solido_rev([circulo(4.0, 4.0), circulo(4.0, lambda x: H + x * tg)])
    booleano(ob, *col, "UNION", "columna")
    perno = solido_rev([circulo(1.9, H - 1.0, 48), circulo(1.9, H + 6.4, 48), circulo(1.45, H + 7.0, 48)])
    booleano(ob, *perno, "UNION", "perno")
    # grabado en la cara superior, del lado de quien mira
    partes = []
    for txt, em, yc, gros in (("AURELIA-300", 6.6, -18.5, 0.0), ("TIERRA – MARTE · 1:500", 4.0, -26.5, 0.0)):
        cu = bpy.data.curves.new("t", "FONT")
        cu.font = bpy.data.fonts.load(FUENTE_GRABADO, check_existing=True)
        cu.body = txt; cu.size = em; cu.offset = gros; cu.extrude = 0.5; cu.resolution_u = 10
        cu.align_x = "CENTER"; cu.align_y = "CENTER"
        cu.space_character = 1.12 if em > 5 else 1.05
        o = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(o)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        Vt = np.array([v.co[:] for v in bm.verts]); Ft = [[v.index for v in f.verts] for f in bm.faces]
        bm.free(); bpy.data.meshes.remove(me)
        Vt[:, 1] += yc
        Vt[:, 2] = np.where(Vt[:, 2] > 0, 7.0, 6.0 - 0.6)
        partes.append((Vt, Ft))
    booleano(ob, *juntar(partes), "DIFFERENCE", "grabado")
    return ob


# =============================================================== exportar
def triangulos(ob, M4=None):
    me = ob.data
    me.calc_loop_triangles()
    V = np.zeros((len(me.vertices), 3)); me.vertices.foreach_get("co", V.ravel())
    T = np.zeros((len(me.loop_triangles), 3), int); me.loop_triangles.foreach_get("vertices", T.ravel())
    if M4 is not None:
        V = V @ np.array(M4)[:3, :3].T + np.array(M4)[:3, 3]
    return V, T


def escribir_stl(ruta, V, T, titulo):
    tri = V[T].astype(np.float32)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-20
    reg = np.zeros(len(T), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    reg["n"] = n; reg["v"] = tri
    cab = (titulo.encode("ascii", "replace") + b" " * 80)[:80]
    with open(ruta, "wb") as fh:
        fh.write(cab); fh.write(struct.pack("<I", len(T))); fh.write(reg.tobytes())


def escribir_3mf(ruta, piezas, fecha):
    """3MF en milímetros, con nombre, color y posición en la cama de cada pieza."""
    res, build = [], []
    mats = "".join(f'<base name="{p["material"]}" displaycolor="{p["color"]}FF"/>' for p in piezas)
    for i, p in enumerate(piezas):
        V, T = p["V"], p["T"]
        vs = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in V)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in T)
        oid = i + 2
        res.append(f'<object id="{oid}" type="model" name="{p["nombre"]}" pid="1" pindex="{i}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
        build.append(f'<item objectid="{oid}"/>')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<model unit="millimeter" xml:lang="es-MX" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
           '<metadata name="Title">AURELIA-300 · maqueta 1:500</metadata>'
           f'<metadata name="Designer">{_RLR}</metadata>'
           '<metadata name="Description">Ala volante interplanetaria AURELIA-300 a escala 1:500 (24 cm), con sus seis motores y su base de exhibición.</metadata>'
           f'<metadata name="CreationDate">{fecha}</metadata>'
           '<metadata name="Application">AURELIA-300 · rev 181218</metadata>'
           f'<resources><basematerials id="1">{mats}</basematerials>{"".join(res)}</resources>'
           f'<build>{"".join(build)}</build></model>')
    tipos = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("[Content_Types].xml", tipos)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", xml)


def centroide(ob):
    V, T = triangulos(ob)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    v6 = np.einsum("ij,ij->i", a, np.cross(b, c))
    vol = v6.sum() / 6.0
    cen = ((a + b + c) * v6[:, None]).sum(0) / (4.0 * v6.sum())
    return vol, cen


# =============================================================== principal
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    V, T = casco_solido()
    nave = objeto("AURELIA_Maqueta", V, T.tolist())
    booleano(nave, *domo_solido(), "UNION", "domo")
    booleano(nave, *juntas_rayos(), "DIFFERENCE", "juntas_r")
    booleano(nave, *juntas_arcos(), "DIFFERENCE", "juntas_a")
    booleano(nave, *surcos_piezas(), "DIFFERENCE", "piezas")
    booleano(nave, *letras_y_emblema(), "DIFFERENCE", "letras")
    booleano(nave, *vientre_detalles(), "DIFFERENCE", "vientre")
    booleano(nave, *ima_cortes(), "DIFFERENCE", "laseres")
    # motores: góndolas, toberas, anillos, pilones y cañones; luego las bocas y las copas
    booleano(nave, *gondolas_solidas(), "UNION", "gondolas")
    tob, copas = toberas_solidas()
    booleano(nave, *tob, "UNION", "toberas")
    booleano(nave, *inyectores_solidos(), "UNION", "inyectores")
    booleano(nave, *pilones_solidos(), "UNION", "pilones")
    booleano(nave, *anillos_solidos(), "UNION", "anillos")
    booleano(nave, *tomas_huecas(), "DIFFERENCE", "tomas")
    booleano(nave, *copas, "DIFFERENCE", "copas")
    # el centro de masa ya con los motores
    vol, cen = centroide(nave)
    s_cg = 60.0 - cen[0]
    _, zb_cg = superficies(np.array([s_cg]), np.array([0.0]))
    ENCAJE["s"] = round(float(s_cg + (cen[2] - zb_cg[0]) * math.tan(THETA)), 2)
    log(f"centro de masa: s = {s_cg:.1f} m, {cen[2] - zb_cg[0]:.1f} m sobre el vientre → encaje en s = {ENCAJE['s']} m")
    hueco, pb, ax = encaje()
    booleano(nave, *hueco, "DIFFERENCE", "encaje")
    # a milímetros, boca abajo sobre la cama (el vientre toca z = 0)
    nave.data.transform(Matrix.Scale(MM, 4))
    Vn, Tn = triangulos(nave)
    off = np.array([-(Vn[:, 0].max() + Vn[:, 0].min()) / 2, 0.0, -Vn[:, 2].min()])
    nave.data.transform(Matrix.Translation(Vector(off)))
    OFF[:] = off.tolist()
    limpiar(nave)
    quitar_cruces(nave)
    sc.render.fps = 24
    info_n = verificar(nave, "nave")
    base = base_exhibicion()
    limpiar(base)
    info_b = verificar(base, "base", es_nave=False)
    # posición para exhibir (render): el encaje sobre el perno, nariz arriba 10°
    pb_mm = pb * MM + off
    rot = Matrix.Rotation(-THETA, 4, "Y")
    exhib = Matrix.Translation(Vector((0, 0, ALTO_BASE))) @ rot @ Matrix.Translation(-Vector(pb_mm))
    nave["exhibir"] = [list(r) for r in exhib]
    fecha = datetime.datetime.now().strftime("%Y-%m-%d")
    Vn, Tn = triangulos(nave)
    Vb, Tb = triangulos(base)
    STL = os.path.join(AQUI, "salida_stl"); os.makedirs(STL, exist_ok=True)
    escribir_stl(os.path.join(STL, "aurelia-300-nave-1-500.stl"), Vn, Tn, "AURELIA-300 nave 1:500 mm - Ricardo Lopez Reyero - rev 181218")
    escribir_stl(os.path.join(STL, "aurelia-300-base.stl"), Vb, Tb, "AURELIA-300 base de exhibicion mm - Ricardo Lopez Reyero - rev 181218")
    with zipfile.ZipFile(os.path.join(SALIDA, "aurelia-300-stl.zip"), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in ("aurelia-300-nave-1-500.stl", "aurelia-300-base.stl"):
            z.write(os.path.join(STL, f), f)
        z.write(os.path.join(AQUI, "LEEME_impresion.txt"), "LEEME.txt")
    # en la cama: la nave al centro, la base adelante
    Vb_cama = Vb + np.array([0.0, -(Vn[:, 1].max() + 6.0 + 34.0), 0.0])
    escribir_3mf(os.path.join(SALIDA, "aurelia-300-1-500.3mf"), [
        dict(nombre="AURELIA-300", material="Blanco perla", color="#F2F0EA", V=Vn, T=Tn),
        dict(nombre="Base de exhibición", material="Grafito", color="#2B2D31", V=Vb_cama, T=Tb)], fecha)
    tam = {f: round(os.path.getsize(os.path.join(SALIDA, f)) / 1e6, 2) for f in os.listdir(SALIDA) if not f.endswith(".json")}
    resumen = dict(escala=f"1:{ESCALA}", fecha=fecha, pared_minima_mm=TMIN * MM, nariz_arriba_grados=10,
                   encaje=dict(diametro_mm=ENCAJE["r"] * 2 * MM, fondo_mm=ENCAJE["prof"] * MM, perno_mm=3.8),
                   nave=info_n, base=info_b, archivos_mb=tam)
    with open(os.path.join(SALIDA, "verificacion.json"), "w") as fh:
        json.dump(resumen, fh, ensure_ascii=False, indent=1)
    sc["autor"] = _RLR
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "aurelia_impresion.blend"), compress=True)
    log("LISTO", tam)


if __name__ == "__main__":
    main()
