# RLR · AURELIA-300 — geometría de los motores · Ricardo López Reyero
# Góndolas de los cuatro motores de aire bajo el vientre y los dos anillos de fusión
# detrás de la cola. Mismas medidas que forma.py (GONDOLA, TOBERA, FUSION).
import math
import numpy as np
import bpy, bmesh
from mathutils import Vector
import forma as F

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

G, T, FU = F.GONDOLA, F.TOBERA, F.FUSION
FILETE_ADELANTE, FILETE_ATRAS = 0.28, 0.15      # radio del hombro: se desvanece hacia atrás
DETALLE = True                                  # malla fina de anillos y toberas (False = lejos)


def X(s):
    return 60.0 - s


def zb(s, y):
    return float(F.superficie(np.array([s]), np.array([y]), False)[0])


def zt(s, y):
    return float(F.superficie(np.array([s]), np.array([y]), True)[0])


def suave(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def malla(nombre, V, Fc, col, suave_=True, afuera=None):
    """afuera: punto (Blender) respecto al cual las normales deben apuntar lejos."""
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(float(c) for c in v) for v in V], [], [tuple(int(i) for i in f) for f in Fc])
    me.validate(clean_customdata=False)
    me.update()
    if afuera is not None:
        o = Vector(afuera)
        for p in me.polygons:
            if (p.center - o).dot(p.normal) < 0:
                p.flip()
    me.update()
    me.polygons.foreach_set("use_smooth", [suave_] * len(me.polygons))
    ob = bpy.data.objects.new(nombre, me)
    col.objects.link(ob)
    return ob


def tubo(anillos, cerrar_ini=False, cerrar_fin=False):
    """Anillos de igual número de puntos → caras; tapas en abanico opcionales."""
    n = len(anillos[0])
    V = [p for a in anillos for p in a]
    Fc = []
    for i in range(len(anillos) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            Fc.append((a, b, b + n, a + n))
    if cerrar_ini:
        c = len(V); V.append(tuple(np.mean(anillos[0], axis=0)))
        Fc += [(c, (j + 1) % n, j) for j in range(n)]
    if cerrar_fin:
        c = len(V); V.append(tuple(np.mean(anillos[-1], axis=0)))
        b0 = (len(anillos) - 1) * n
        Fc += [(c, b0 + j, b0 + (j + 1) % n) for j in range(n)]
    return V, Fc


# ================================================================== góndolas
def prof(s):
    """Profundidad bajo el vientre: la toma un poco más baja, luego constante."""
    return G["prof"] - 0.22 * (1 - suave(G["s0"], G["s0"] + 9, s)) - 0.10 * suave(G["s1"] - 6, G["s1"], s)


def perfil(s, yc, W, dentro=0.0, abierto=False, n_l=9, n_a=9, n_f=22, n_t=14):
    """Sección (y, z) en sentido horario visto desde atrás: lado izquierdo baja,
    fondo, lado derecho sube y, si no es abierto, cierra por arriba metido en el casco."""
    rc = 0.72 - dentro
    yl, yr = yc - W + dentro, yc + W - dentro
    zbot = zb(s, yc) - prof(s) + dentro
    techo = (lambda y: zb(s, y) + G["embebe"]) if not abierto else (lambda y: zb(s, y))
    filete = dentro == 0.0 and not abierto
    rf = (FILETE_ADELANTE - (FILETE_ADELANTE - FILETE_ATRAS) * suave(96.0, G["s1"], s)) if filete else 0.0
    if filete:
        n_l = 14

    def ensancha(y0, z, sgn):
        """Hombro tangente: el flanco se abre rf metros al llegar al vientre."""
        if rf <= 0:
            return y0
        h = zb(s, y0) - z
        d = rf if h <= 0 else (rf * (1 - h / (2.2 * rf)) ** 2 if h < 2.2 * rf else 0.0)
        return y0 + sgn * d
    P = []
    for k in range(n_l):
        t = (k / n_l) ** (1.7 if filete else 1.0)
        z = techo(yl) * (1 - t) + (zbot + rc) * t
        P.append((ensancha(yl, z, -1), z))
    for k in range(n_a):
        a = math.pi + k / n_a * math.pi / 2
        P.append((yl + rc + rc * math.cos(a), zbot + rc + rc * math.sin(a)))
    for k in range(n_f):
        t = k / n_f
        y = (yl + rc) * (1 - t) + (yr - rc) * t
        u = (y - yc) / max(W - rc, 1e-6)
        P.append((y, zbot - 0.05 * (1 - u * u)))
    for k in range(n_a):
        a = 1.5 * math.pi + k / n_a * math.pi / 2
        P.append((yr - rc + rc * math.cos(a), zbot + rc + rc * math.sin(a)))
    for k in range(n_l + (1 if abierto else 0)):
        t = 1 - (1 - k / n_l) ** (1.7 if filete else 1.0)
        z = (zbot + rc) * (1 - t) + techo(yr) * t
        P.append((ensancha(yr, z, 1), z))
    if not abierto:
        for k in range(1, n_t):
            t = k / n_t
            y = yr * (1 - t) + yl * t
            P.append((y, techo(y)))
    return P, zbot


def a3d(s, P, zbot, sweep):
    """Lleva la sección a Blender; el labio de la toma va barrido (arriba adelante)."""
    out = []
    for y, z in P:
        top = zb(s, y)
        rel = min(max((z - zbot) / max(top - zbot, 1e-6), 0.0), 1.0)
        out.append((X(s - sweep * rel), y, z))
    return out


def estaciones():
    s0, s1 = G["s0"], G["s1"]
    u = np.linspace(0, 1, 90)
    return s0 + (s1 - s0) * (u - 0.5 * np.sin(2 * np.pi * u) / (2 * np.pi) * 0.9)


def gondola(col, lado):
    sg = 1 if lado == "Izq" else -1
    y0, y1 = G["y0"], G["y1"]
    yc, W = sg * (y0 + y1) / 2, (y1 - y0) / 2
    obs = {}
    # ---- piel exterior (tubo cerrado por arriba dentro del casco; atrás, tapa)
    anillos = []
    for s in estaciones():
        P, zbot = perfil(s, yc, W)
        if sg < 0:
            P = P[::-1]
        sw = G["barrido"] * (1 - suave(G["s0"], G["s0"] + 3.0, s))
        anillos.append(a3d(s, P, zbot, sw))
    V, Fc = tubo(anillos, cerrar_fin=True)
    centro = (X((G["s0"] + G["s1"]) / 2), yc, zb(100, yc) - 1.4)
    obs["piel"] = malla(f"Gondola_{lado}", V, Fc, col, True, afuera=centro)
    # ---- ducto de la toma (laterales y piso, 4 m hasta el preenfriador)
    an2 = []
    for s in np.linspace(G["s0"], G["s0"] + 4.0, 14):
        P, zbot = perfil(s, yc, W, dentro=0.11, abierto=True)
        if sg < 0:
            P = P[::-1]
        sw = G["barrido"] * (1 - suave(G["s0"], G["s0"] + 3.0, s))
        an2.append(a3d(s, P, zbot, sw))
    n = len(an2[0])
    V2 = [p for a in an2 for p in a]
    F2 = []
    for i in range(len(an2) - 1):
        for j in range(n - 1):
            a, b = i * n + j, i * n + j + 1
            F2.append((a, a + n, b + n, b))
    eje = (X(G["s0"] + 2), yc, zb(G["s0"], yc) - 1.2)
    ob = malla(f"Toma_{lado}", V2, F2, col, True)
    for p in ob.data.polygons:                       # normales hacia el eje del ducto
        if (Vector(eje) - p.center).dot(p.normal) < 0:
            p.flip()
    obs["toma"] = ob
    # ---- labio: une el borde exterior con el del ducto
    ext, inn = anillos[0], an2[0]
    m = len(ext)
    # índices del contorno exterior que no son techo (lados y fondo)
    k_ext = [i for i in range(m) if ext[i][2] < zb(G["s0"], ext[i][1]) + 0.01]
    lip_V, lip_F = [], []
    ia = np.linspace(0, len(k_ext) - 1, n).round().astype(int)
    for j in range(n):
        e = np.array(ext[k_ext[ia[j]]]); i_ = np.array(inn[j])
        mid = (e + i_) / 2 + np.array([0.05, 0, 0])
        lip_V += [tuple(e), tuple(mid), tuple(i_)]
    for j in range(n - 1):
        a = 3 * j
        lip_F += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)]
    obs["labio"] = malla(f"Labio_{lado}", lip_V, lip_F, col, True, afuera=(X(G["s0"]) + 3, yc, zb(G["s0"], yc) - 1.4))
    # ---- preenfriador: la cara oscura del banco de tubos al fondo del ducto
    s_p = G["s0"] + 4.0
    P, zbot = perfil(s_p, yc, W, dentro=0.11, abierto=True)
    Vp = [(X(s_p), y, z) for y, z in P] + [(X(s_p), P[-1][0], zb(s_p, P[-1][0]) + 0.02), (X(s_p), P[0][0], zb(s_p, P[0][0]) + 0.02)]
    c = tuple(np.mean(Vp, axis=0))
    Vp.append(c)
    k = len(Vp) - 1
    Fp = [(k, i, (i + 1) % (k)) for i in range(k)]
    obs["pre"] = malla(f"Preenfriador_{lado}", Vp, Fp, col, False, afuera=(X(s_p) - 5, yc, c[2]))
    # ---- rampa de la toma: abierta pegada al techo del ducto, cerrada sella la entrada
    obs["rampa"] = rampa(col, lado, yc, W)
    # ---- divisor entre los dos motores
    zb0 = zb(G["s0"], yc)
    zf = zb0 - prof(G["s0"]) + 0.11
    e = 0.06
    Vd = []
    for s_, ancho in ((G["s0"] - 0.9, 0.0), (G["s0"] + 0.6, e), (s_p + 0.05, e)):
        for z in (zf, zb(s_, yc) + 0.05):
            for d in (-ancho, ancho):
                Vd.append((X(s_), yc + d, z))
    Fd = [(0, 4, 6, 2), (1, 3, 7, 5), (4, 8, 10, 6), (5, 7, 11, 9), (0, 1, 5, 4), (4, 5, 9, 8),
          (2, 6, 7, 3), (6, 10, 11, 7)]
    obs["div"] = malla(f"Divisor_{lado}", Vd, Fd, col, False, afuera=(X(s_p), yc + 5, zf - 3))
    return obs


def toberas(col, lado):
    """Dos toberas de expansión-deflexión por góndola: campana con su tapón central."""
    sg = 1 if lado == "Izq" else -1
    y0, y1 = G["y0"], G["y1"]
    yc, W = sg * (y0 + y1) / 2, (y1 - y0) / 2
    s1 = G["s1"]
    obs = []
    for j, dy in enumerate((-2.25, 2.25)):
        yn = yc + dy
        zn = (zb(s1, yn) + (zb(s1, yc) - prof(s1))) / 2
        nseg = 96 if DETALLE else 40
        a = np.linspace(0, 2 * np.pi, nseg, endpoint=False)
        ss = np.linspace(s1 - 0.35, s1 + T["largo"], 18)
        def r_ext(s):
            t = (s - ss[0]) / (ss[-1] - ss[0])
            return T["r0"] + (T["r"] - T["r0"]) * (1 - (1 - t) ** 2)
        ext = [[(X(s), yn + r_ext(s) * math.cos(t), zn + r_ext(s) * math.sin(t)) for t in a] for s in ss]
        inn = [[(X(s), yn + (r_ext(s) - 0.06) * math.cos(t), zn + (r_ext(s) - 0.06) * math.sin(t)) for t in a] for s in ss[::-1]]
        # campana: exterior → labio → interior (un solo tubo continuo)
        V, Fc = tubo(ext + inn)
        nombre = f"Tobera_{lado}_{j + 1}"
        ob = malla(nombre, V, Fc, col, True)
        # normales: exterior hacia afuera del eje; interior hacia el eje
        for p in ob.data.polygons:
            r = Vector((0, p.center.y - yn, p.center.z - zn))
            radial = Vector((0, p.normal.y, p.normal.z))
            rr = math.hypot(p.center.y - yn, p.center.z - zn)
            exterior = rr > r_ext(60 - p.center.x) - 0.03
            if (radial.dot(r) < 0) == exterior:
                p.flip()
        obs.append(ob)
        # fondo de la garganta y tapón (ojiva) de deflexión
        prof_ = [(s1 - 0.30, 0.0), (s1 - 0.30, 1.0), (s1 - 0.1, 0.70), (s1 + 0.25, 0.60),
                 (s1 + 0.6, 0.45), (s1 + 0.85, 0.26), (s1 + 1.0, 0.07), (s1 + 1.02, 0.0)]
        anillos = [[(X(s), yn + r * math.cos(t), zn + r * math.sin(t)) for t in np.linspace(0, 2 * np.pi, 64, endpoint=False)] for s, r in prof_]
        V2, F2 = tubo(anillos)
        obs.append(malla(f"Tapon_{lado}_{j + 1}", V2, F2, col, True, afuera=(X(s1 + 0.3), yn, zn)))
        # asiento anular de la campana: collar de titanio donde se atornilla a la góndola
        sa = s1 - 0.33
        ra0 = r_ext(sa)
        perfil_a = [(sa - 0.05, ra0 - 0.01), (sa - 0.05, ra0 + 0.07), (sa + 0.10, ra0 + 0.08), (sa + 0.16, ra0 + 0.02), (sa + 0.16, ra0 - 0.01)]
        an_a = [[(X(ss_), yn + rr_ * math.cos(t), zn + rr_ * math.sin(t)) for t in a] for ss_, rr_ in perfil_a]
        V3, F3 = tubo(an_a)
        obs.append(malla(f"Tobera_Asiento_{lado}_{j + 1}", V3, F3, col, True, afuera=(X(sa), yn, zn)))
        # punto de salida del chorro
        em = bpy.data.objects.new(f"Escape_Aire_{lado}_{j + 1}", None)
        em.location = (X(s1 + T["largo"]), yn, zn)
        em["radio"] = T["r"]
        col.objects.link(em)
    return obs


def rampa(col, lado, yc, W):
    """Placa de 3.4 m articulada adelante, en el techo del ducto. propiedad «cerrada»:
    ángulo (grados) que gira para sellar la toma (crucero, reentrada, cohete marciano)."""
    s_a, largo = G["s0"] + 0.25, 3.4
    zr = zb(s_a, yc) - 0.02
    piso = zb(G["s0"] + 2.0, yc) - prof(G["s0"] + 2.0) + 0.11
    ang = math.degrees(math.asin(min(0.99, (zr - piso - 0.05) / largo)))
    a = W - 0.13
    e = 0.05
    V = [(0, -a, 0), (0, a, 0), (-largo, a, 0), (-largo, -a, 0), (0, -a, -e), (0, a, -e), (-largo, a, -e), (-largo, -a, -e)]
    Fc = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    me = bpy.data.meshes.new(f"Rampa_{lado}")
    me.from_pydata(V, [], Fc)
    ob = bpy.data.objects.new(f"Rampa_{lado}", me)
    ob.location = (X(s_a), yc, zr)
    ob["cerrada"] = ang
    col.objects.link(ob)
    return ob


def tomas(cerradas):
    """0 = abiertas (atmósfera) … 1 = selladas (espacio, reentrada, Marte)."""
    for o in bpy.data.objects:
        if o.name.startswith("Rampa_"):
            o.rotation_euler = (0.0, -math.radians(o["cerrada"]) * cerradas, 0.0)


# ================================================================== anillos de fusión
def zc_fusion(y):
    st = float(F.s_te(np.array([y]))[0])
    return 0.5 * (zt(st - 0.01, y) + zb(st - 0.01, y))


def anillo(col, lado):
    sg = 1 if lado == "Izq" else -1
    yc = sg * FU["y"]
    zc = zc_fusion(FU["y"])
    sA, R, rr, ra = FU["s_anillo"], FU["R"], FU["r_rad"], FU["r_ax"]
    xA = X(sA)

    def p(u, v):
        rad = R + rr * math.cos(v)
        return (xA - ra * math.sin(v), yc + rad * math.cos(u), zc + rad * math.sin(u))

    nu, nv = (160, 40) if DETALLE else (72, 16)
    us = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    obs = []
    for nombre, v0, v1 in ((f"Fusion_Anillo_{lado}", math.radians(225), math.radians(405)),
                           (f"Fusion_Coraza_{lado}", math.radians(45), math.radians(225))):
        vs = np.linspace(v0, v1, nv // 2 + 1)
        V = [p(u, v) for v in vs for u in us]
        Fc = []
        for i in range(len(vs) - 1):
            for j in range(nu):
                a, b = i * nu + j, i * nu + (j + 1) % nu
                Fc.append((a, b, b + nu, a + nu))
        ob = malla(nombre, V, Fc, col, True)
        for pg in ob.data.polygons:                 # normales lejos del tubo
            u = math.atan2(pg.center.z - zc, pg.center.y - yc)
            cen = Vector((xA, yc + R * math.cos(u), zc + R * math.sin(u)))
            if (pg.center - cen).dot(pg.normal) < 0:
                pg.flip()
        obs.append(ob)
    # lentes del láser: ocho, en la cara de atrás, mirando al foco
    foco = Vector((X(FU["s_foco"]), yc, zc))
    Vl, Fl = [], []
    for k in range(8):
        u = math.radians(22.5 + 45 * k)
        v = math.radians(118)
        c = Vector(p(u, v))
        nrm = (foco - c).normalized()
        a1 = nrm.orthogonal().normalized(); a2 = nrm.cross(a1)
        b = len(Vl)
        Vl.append(tuple(c + nrm * 0.012))
        for t in np.linspace(0, 2 * np.pi, 24, endpoint=False):
            Vl.append(tuple(c + nrm * 0.012 + (a1 * float(math.cos(t)) + a2 * float(math.sin(t))) * 0.085))
        Fl += [(b, b + 1 + i, b + 1 + (i + 1) % 24) for i in range(24)]
    ob = malla(f"Fusion_Lentes_{lado}", Vl, Fl, col, True)
    for pg in ob.data.polygons:
        if (foco - pg.center).dot(pg.normal) < 0:
            pg.flip()
    obs.append(ob)
    # alojamientos sustituibles de las lentes: collar de grafito alrededor de cada una
    Va, Fa = [], []
    for k in range(8):
        u = math.radians(22.5 + 45 * k)
        c = Vector(p(u, math.radians(118)))
        nrm = (foco - c).normalized()
        a1 = nrm.orthogonal().normalized(); a2 = nrm.cross(a1)
        b0 = len(Va)
        for rr_, h in ((0.088, 0.03), (0.125, 0.028), (0.135, 0.0)):
            for t in np.linspace(0, 2 * np.pi, 24, endpoint=False):
                Va.append(tuple(c + nrm * h + (a1 * float(math.cos(t)) + a2 * float(math.sin(t))) * rr_))
        for ring in range(2):
            for i in range(24):
                q0 = b0 + ring * 24 + i; q1 = b0 + ring * 24 + (i + 1) % 24
                Fa.append((q0, q1, q1 + 24, q0 + 24))
    ob = malla(f"Fusion_Alojamientos_{lado}", Va, Fa, col, True)
    for pg in ob.data.polygons:
        if (foco - pg.center).dot(pg.normal) < 0:
            pg.flip()
    obs.append(ob)
    # pilones: uno arriba y dos abajo, perfilados al flujo
    s_h = 115.6
    for k, ang in enumerate((90, 212, 328)):
        u = math.radians(ang)
        A = Vector(p(u, math.radians(270)))
        yh = yc + 0.55 * (A.y - yc)
        zh = zt(s_h, yh) - 0.25 if ang == 90 else zb(s_h, yh) + 0.25
        B = Vector((X(s_h), yh, zh))
        d = (B - A).normalized()
        px = Vector((1, 0, 0)) - d * d.x
        largo = (Vector((0, 0, 1)) - d * d.z) if px.length < 0.3 else px
        largo.normalize(); fino = d.cross(largo).normalized()
        anillos_ = []
        for t in np.linspace(-0.08, 1.08, 22):
            t = float(t)
            q = A + (B - A) * t
            # zapata ensanchada en la raíz del casco y collar en el aro
            esc = 1.0 - 0.18 * t + 1.1 * suave(0.80, 1.06, t) ** 2 + 0.45 * (1 - suave(-0.08, 0.12, t))
            anillos_.append([tuple(q + largo * float(0.26 * esc * math.cos(w)) + fino * float(0.085 * esc * math.sin(w)))
                             for w in np.linspace(0, 2 * np.pi, 28, endpoint=False)])
        V, Fc = tubo(anillos_, True, True)
        obs.append(malla(f"Fusion_Pilon_{lado}_{k + 1}", V, Fc, col, True, afuera=None))
        ob = obs[-1]
        for pg in ob.data.polygons:
            t = max(0.0, min(1.0, (pg.center - A).dot(B - A) / (B - A).length_squared))
            eje = A + (B - A) * t
            if (pg.center - eje).dot(pg.normal) < 0 and (pg.center - eje).length > 0.02:
                pg.flip()
    # inyector de perlas: cañón corto en el eje, del borde de salida al plano del anillo
    st = float(F.s_te(np.array([FU["y"]]))[0])
    perfil_i = [(st - 0.4, 0.0), (st - 0.4, 0.34), (st + 0.4, 0.34), (sA - 0.4, 0.26), (sA + 0.05, 0.24),
                (sA + 0.05, 0.13), (sA - 0.3, 0.11), (sA - 0.3, 0.0)]
    an = [[(X(s), yc + r * math.cos(t), zc + r * math.sin(t)) for t in np.linspace(0, 2 * np.pi, 48, endpoint=False)] for s, r in perfil_i]
    V, Fc = tubo(an)
    obs.append(malla(f"Fusion_Inyector_{lado}", V, Fc, col, True, afuera=(X(st + 0.5), yc, zc)))
    em = bpy.data.objects.new(f"Foco_{lado}", None)
    em.location = foco
    em["eje"] = "-x"
    col.objects.link(em)
    return obs


def construir(col, detalle=True):
    """Instala los seis motores. Devuelve la lista de objetos."""
    global DETALLE
    DETALLE = detalle
    todo = []
    for lado in ("Izq", "Der"):
        todo += list(gondola(col, lado).values())
        todo += toberas(col, lado)
        todo += anillo(col, lado)
    return todo
