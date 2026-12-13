# RLR · AURELIA-300 — construye la nave en Blender · Ricardo López Reyero
# Uso: blender -b --python construir.py -- [--res alta|media|web] [--salida archivo.blend]
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
import forma as F
import malla as M
import motores_geo as MG
import tren_geo as TG

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(nombre, defecto):
    return ARGS[ARGS.index(nombre) + 1] if nombre in ARGS else defecto


RES = arg("--res", "media")
N_LADO, N_U = {"alta": (300, 760), "media": (170, 400), "web": (78, 170)}[RES]
COLECCION = "AURELIA-300"
PROF_RANURA = 0.38        # el canal del IMA se hunde 38 cm en el borde de salida
REMATE_NARIZ = float(os.environ.get("REMATE", "0.06"))   # radio del casquete de la nariz (m)


def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def coleccion(nombre, padre=None):
    c = bpy.data.collections.get(nombre) or bpy.data.collections.new(nombre)
    if c.name not in (padre or bpy.context.scene.collection).children:
        (padre or bpy.context.scene.collection).children.link(c)
    return c


def objeto_malla(nombre, V, Fc, col, uv=None, suave=True, atributos=None):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in Fc])
    me.update()
    if uv is not None:
        lay = me.uv_layers.new(name="planta")
        loops = np.zeros(len(me.loops), int)
        me.loops.foreach_get("vertex_index", loops)
        lay.data.foreach_set("uv", np.asarray(uv, np.float32)[loops].ravel())
    if atributos:
        for k, (dominio, vals) in atributos.items():
            a = me.attributes.new(k, "FLOAT", dominio)
            a.data.foreach_set("value", np.asarray(vals, np.float32))
    me.polygons.foreach_set("use_smooth", [suave] * len(me.polygons))
    ob = bpy.data.objects.new(nombre, me)
    col.objects.link(ob)
    return ob


# ------------------------------------------------------------------ casco
def casco(col):
    g = M.construir(N_LADO, N_U)
    ys = g["ys"]
    kL = int(np.argmin(np.abs(ys - F.WINGLET_Y)))
    kR = int(np.argmin(np.abs(ys + F.WINGLET_Y)))
    partes = {"Casco": (kR, kL), "Winglet_Izq": (kL, len(ys) - 1), "Winglet_Der": (0, kR)}
    obs = {}
    puntas = {"Casco": None, "Winglet_Izq": "fin", "Winglet_Der": "ini"}
    for nombre, filas in partes.items():
        V, Fc, T, UV = M.a_blender(g, filas, ranura=PROF_RANURA if nombre == "Casco" else 0.0,
                                   punta=puntas[nombre])
        # aberturas del domo y del óculo: se quita la piel y la orilla se cose contra el
        # contorno exacto (bajo el aro), en las tres resoluciones; sin dientes ni rendijas
        if nombre == "Casco":
            V, Fc, T, UV = coser_hueco(V, Fc, T, UV, contorno_domo(260, 0.16), contorno_domo(260, 0.12))
            V, Fc, T, UV = coser_hueco(V, Fc, T, UV, circulo(F.OCULO["s"], 0.0, F.OCULO["r"] + 0.14, 96),
                                       circulo(F.OCULO["s"], 0.0, F.OCULO["r"] + 0.10, 96))
        ob = objeto_malla(nombre, V, Fc, col, UV, True,
                          {"cara": ("FACE", T.astype(np.float32))})
        # el borde de salida y el canal del IMA van planos
        flags = (T < 2).tolist()
        ob.data.polygons.foreach_set("use_smooth", flags)
        obs[nombre] = ob
    # charnela de los winglets: pivote sobre la línea y = ±26.6
    for nombre, signo in (("Winglet_Izq", 1), ("Winglet_Der", -1)):
        ob = obs[nombre]
        s_h = F.s_le(F.WINGLET_Y) + 2.0
        z_h = float(F.superficie(np.array([s_h]), np.array([F.WINGLET_Y]), False)[0])
        piv = Vector((60.0 - (F.s_le(F.WINGLET_Y) + F.s_te(F.WINGLET_Y)) / 2, signo * F.WINGLET_Y, z_h))
        ob.data.transform(Matrix.Translation(-piv))
        ob.location = piv
        ob["charnela"] = "x"
        ob["signo"] = signo
    return obs


def _dentro(P, poly):
    """Punto en polígono (rayo par-impar), vectorizado. P: (n, 2) en (s, y)."""
    x, y = P[:, 0], P[:, 1]
    xs, ys = poly[:, 0], poly[:, 1]
    xs2, ys2 = np.roll(xs, -1), np.roll(ys, -1)
    den = np.where(np.abs(ys2 - ys) < 1e-12, 1e-12, ys2 - ys)
    adentro = np.zeros(len(P), bool)
    for k in range(len(poly)):
        cruza = ((ys[k] > y) != (ys2[k] > y)) & (x < xs[k] + (y - ys[k]) * (xs2[k] - xs[k]) / den[k])
        adentro ^= cruza
    return adentro


def coser_hueco(V, Fc, T, UV, corte, anillo):
    """Quita las caras de arriba que tocan el polígono `corte` y cose la orilla con un
    anillo nuevo de vértices sobre el contorno `anillo` (más chico, bajo el aro)."""
    sv = np.stack([60.0 - V[:, 0], V[:, 1]], -1)
    vin = _dentro(sv, corte)
    quitar = np.array([(t == 1) and bool(vin[f].any()) for f, t in zip(Fc, T)])
    Fc = [f for f, q in zip(Fc, quitar) if not q]
    T = T[~quitar]
    # orilla: aristas de cara de arriba usadas una sola vez, cerca del hueco
    cuenta = {}
    for f, t in zip(Fc, T):                 # todas las caras: el borde de ataque no es orilla
        for a, b in zip(f, f[1:] + f[:1]):
            k = (min(a, b), max(a, b))
            cuenta[k] = cuenta.get(k, 0) + 1
    c = anillo.mean(0)
    R = np.max(np.linalg.norm(anillo - c, axis=1)) + 3.0
    vec = {}
    for (a, b), n in cuenta.items():
        if n == 1 and np.linalg.norm(sv[a] - c) < R and np.linalg.norm(sv[b] - c) < R:
            vec.setdefault(a, []).append(b); vec.setdefault(b, []).append(a)
    ini = next(iter(vec))
    lazo, prev = [ini], None
    while True:
        cur = lazo[-1]
        nxt = [v for v in vec[cur] if v != prev]
        if not nxt or nxt[0] == ini:
            break
        prev = cur
        lazo.append(nxt[0])
    A = np.array(lazo)
    # anillo nuevo sobre la piel
    n_r = max(len(A) * 2, 96)
    t_ = np.linspace(0, 1, len(anillo) + 1)
    ext = np.vstack([anillo, anillo[:1]])
    lr = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ext, axis=0), axis=1))]
    u = np.linspace(0, lr[-1], n_r, endpoint=False)
    Bs = np.stack([np.interp(u, lr, ext[:, 0]), np.interp(u, lr, ext[:, 1])], -1)
    area = lambda P: 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    if np.sign(area(sv[A])) != np.sign(area(Bs)):
        Bs = Bs[::-1]
    k0 = int(np.argmin(np.linalg.norm(Bs - sv[A[0]], axis=1)))
    Bs = np.roll(Bs, -k0, axis=0)
    zB = F.superficie(Bs[:, 0], Bs[:, 1], True)
    i0 = len(V)
    V = np.vstack([V, np.stack([60.0 - Bs[:, 0], Bs[:, 1], zB], -1)])
    UV = np.vstack([UV, np.stack([Bs[:, 0] / F.LARGO, (Bs[:, 1] + F.SEMI) / (2 * F.SEMI)], -1)])
    Bi = i0 + np.arange(n_r)
    # cremallera por fracción de largo: une el lazo de la orilla con el anillo
    def frac(P):
        d = np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1)
        return np.r_[0, np.cumsum(d)] / d.sum()
    fa, fb = frac(sv[A]), frac(Bs)
    nuevas = []
    i = j = 0
    na, nb = len(A), n_r
    while i < na or j < nb:
        if j >= nb or (i < na and fa[i + 1] <= fb[j + 1]):
            nuevas.append([int(A[i % na]), int(A[(i + 1) % na]), int(Bi[j % nb])]); i += 1
        else:
            nuevas.append([int(A[i % na]), int(Bi[(j + 1) % nb]), int(Bi[j % nb])]); j += 1
    # las caras nuevas miran hacia arriba
    for k, f in enumerate(nuevas):
        p0, p1, p2 = V[f[0]], V[f[1]], V[f[2]]
        if np.cross(p1 - p0, p2 - p0)[2] < 0:
            nuevas[k] = [f[0], f[2], f[1]]
    nuevas = [f for f in nuevas if len(set(f)) == 3]
    Fc = Fc + nuevas
    T = np.concatenate([T, np.ones(len(nuevas), T.dtype)])
    usados = np.unique(np.concatenate([np.asarray(f) for f in Fc]))
    remap = -np.ones(len(V), int); remap[usados] = np.arange(len(usados))
    V, UV = V[usados], UV[usados]
    Fc = [[int(remap[v]) for v in f] for f in Fc]
    return V, Fc, T, UV


# ------------------------------------------------------------------ nariz gema
def gema(col):
    """Punta de cerámica tallada en 24 facetas (12 cometas + 12 estrellas)."""
    s1 = F.GEMA
    bw = float(F.b_le(s1))
    zt = float(F.superficie(np.array([s1]), np.array([0.0]), True)[0])
    zb = float(F.superficie(np.array([s1]), np.array([0.0]), False)[0])
    zc, rz = (zt + zb) / 2, (zt - zb) / 2
    def anillo(s, n, rot, ry, rz_, zc_):
        return [Vector((60 - s, ry * math.cos(2 * math.pi * (k + rot) / n), zc_ + rz_ * math.sin(2 * math.pi * (k + rot) / n))) for k in range(n)]
    A = anillo(s1, 24, 0.0, bw, rz, zc)
    sm = 0.55 * s1
    Bm = anillo(sm, 12, 0.5, 0.62 * bw, 0.62 * rz, zc - 0.04 * rz)
    # remate: casquete cerámico sustituible de radio finito en lugar de un vértice ideal
    Rr = REMATE_NARIZ
    zr = zc - 0.08 * rz + 0.02
    cen = Vector((60.0 - Rr, 0.0, zr))
    capas = [(math.radians(90 - 90 * k / 4), k) for k in range(4)]         # 90°, 67.5°, 45°, 22.5°
    rem = []
    for a_, k in capas:
        rem.append([cen + Vector((Rr * math.cos(a_), Rr * math.sin(a_) * math.cos(2 * math.pi * (j + 0.5) / 12),
                                  Rr * math.sin(a_) * math.sin(2 * math.pi * (j + 0.5) / 12))) for j in range(12)])
    apex = cen + Vector((Rr, 0, 0))
    verts = A + Bm + [v for r_ in rem for v in r_] + [apex]
    ia = lambda k: k % 24
    ib = lambda k: 24 + (k % 12)
    ic = lambda c, k: 36 + 12 * c + (k % 12)
    ap = 36 + 12 * len(rem)
    caras, mats = [], []
    for k in range(12):
        # cometa: dos vértices del anillo grande, uno intermedio y la estrella
        caras.append((ia(2 * k), ia(2 * k + 1), ib(k)))
        caras.append((ia(2 * k + 1), ia(2 * k + 2), ib(k)))
    for k in range(12):
        caras.append((ib(k), ia(2 * k + 2), ib(k + 1)))
    for k in range(12):                       # estrellas → ecuador del remate
        caras.append((ib(k), ib(k + 1), ic(0, k)))
    mats = [0] * len(caras)
    for c_ in range(len(rem) - 1):
        for k in range(12):
            caras.append((ic(c_, k), ic(c_, k + 1), ic(c_ + 1, k + 1), ic(c_ + 1, k))); mats.append(1)
    for k in range(12):
        caras.append((ic(len(rem) - 1, k), ic(len(rem) - 1, k + 1), ap)); mats.append(1)
    me = bpy.data.meshes.new("Nariz_Gema")
    me.from_pydata([tuple(v) for v in verts], [], caras)
    me.update()
    me.polygons.foreach_set("material_index", mats)
    # normales hacia afuera
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Nariz_Gema", me)
    col.objects.link(ob)
    return ob


# ------------------------------------------------------------------ domo y óculo
def _sobre_casco(s, y, dz=0.0):
    return Vector((60.0 - s, y, float(F.superficie(np.array([s]), np.array([y]), True)[0]) + dz))


def contorno_domo(n=220, off=0.0):
    """Contorno de la gota en planta (con desplazamiento normal off)."""
    s0, L = F.DOMO["s0"], F.DOMO["largo"]
    t = np.linspace(0, 1, n // 2 + 1)
    u = (1 - np.cos(np.pi * t)) / 2
    ss = s0 + u * L
    ww = F.domo_semiancho(ss)
    pts = [(s, w) for s, w in zip(ss, ww)] + [(s, -w) for s, w in zip(ss[::-1][1:-1], ww[::-1][1:-1])]
    P = np.array(pts)
    if off:
        Q = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        Nn = np.stack([Q[:, 1], -Q[:, 0]], -1)
        Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12
        c = P.mean(0)
        sgn = np.sign(((P - c) * Nn).sum(1, keepdims=True))
        P = P + Nn * sgn * off
    return P


def domo(col):
    s0, L = F.DOMO["s0"], F.DOMO["largo"]
    # vidrio: rejilla polar desde el centroide de la gota, abombado 0.45 m
    nr, nt = 26, 220
    borde = contorno_domo(nt, -0.06)
    c = np.array([s0 + 0.36 * L, 0.0])
    verts, caras = [], []
    for i in range(nr + 1):
        f = i / nr
        for j in range(len(borde)):
            p = c + (borde[j] - c) * f
            bulto = 0.45 * (1 - f ** 2.2) * (1 - 0.35 * max(0.0, (p[0] - c[0]) / (L * 0.64)))
            verts.append(_sobre_casco(p[0], p[1], 0.03 + bulto))
    m = len(borde)
    for i in range(nr):
        for j in range(m):
            a = i * m + j; b = i * m + (j + 1) % m
            caras.append((a, b, b + m, a + m))
    me = bpy.data.meshes.new("Domo_Vidrio")
    me.from_pydata([tuple(v) for v in verts], [], caras)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    vidrio = bpy.data.objects.new("Domo_Vidrio", me)
    col.objects.link(vidrio)
    for p in vidrio.data.polygons:
        if p.normal.z < 0:
            p.flip()
    espesor_vidrio(vidrio, 0.05)
    # aro de titanio champagne: una sola pieza maquinada; debajo, el asiento del vidrio
    aro = aro_desde_contorno("Domo_Aro", contorno_domo(nt, 0.34), contorno_domo(nt, -0.10), col, alto=0.055)
    asiento("Domo_Asiento", contorno_domo(nt, -0.03), contorno_domo(nt, -0.24), col)
    return vidrio, aro


def espesor_vidrio(ob, grosor):
    """Laminado de vidrio con espesor real: cara interior y canto (sin lámina sin respaldo)."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=grosor)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))


def asiento(nombre, ext, inn, col, dz=-0.035, fondo=-0.42):
    """Repisa oscura bajo el canto del vidrio y pared hacia adentro: segundo asiento."""
    verts, caras = [], []
    m = len(ext)
    for P, d in ((ext, dz), (inn, dz), (inn, fondo)):
        for s_, y_ in P:
            verts.append(_sobre_casco(s_, y_, d))
    for k in range(2):
        for j in range(m):
            a = k * m + j; b = k * m + (j + 1) % m
            caras.append((a, b, b + m, a + m))
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(v) for v in verts], [], caras)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me)
    col.objects.link(ob)
    return ob


def aro_desde_contorno(nombre, ext, inn, col, alto=0.06):
    verts, caras = [], []
    m = len(ext)
    capas = [(ext, 0.0), (ext, alto * 0.65), (inn, alto), (inn, -0.35)]
    for P, dz in capas:
        for s, y in P:
            verts.append(_sobre_casco(s, y, dz))
    for k in range(len(capas) - 1):
        for j in range(m):
            a = k * m + j; b = k * m + (j + 1) % m
            caras.append((a, b, b + m, a + m))
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(v) for v in verts], [], caras)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(nombre, me)
    col.objects.link(ob)
    return ob


def circulo(s0, y0, r, n=96):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([s0 + r * np.cos(a), y0 + r * np.sin(a)], -1)


def oculo(col):
    s0, r = F.OCULO["s"], F.OCULO["r"]
    aro = aro_desde_contorno("Oculo_Aro", circulo(s0, 0, r + 0.26), circulo(s0, 0, r - 0.06), col, alto=0.045)
    verts, caras = [], []
    nr, n = 8, 96
    for i in range(nr + 1):
        f = i / nr
        for (s, y) in circulo(s0, 0, (r - 0.04) * f, n):
            verts.append(_sobre_casco(s, y, 0.03 + 0.10 * (1 - f * f)))
    for i in range(nr):
        for j in range(n):
            a = i * n + j; b = i * n + (j + 1) % n
            caras.append((a, b, b + n, a + n))
    me = bpy.data.meshes.new("Oculo_Vidrio")
    me.from_pydata([tuple(v) for v in verts], [], caras)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("Oculo_Vidrio", me)
    col.objects.link(ob)
    for p in ob.data.polygons:
        if p.normal.z < 0:
            p.flip()
    espesor_vidrio(ob, 0.04)
    asiento("Oculo_Asiento", circulo(s0, 0, r - 0.01), circulo(s0, 0, r - 0.20), col)
    # pozo del Santuario bajo el óculo (madera clara) y su luz tenue
    zt = float(F.superficie(np.array([s0]), np.array([0.0]), True)[0])
    vs, cs = [], []
    n2 = 64
    for (ss, yy) in circulo(s0, 0, r - 0.02, n2):
        z = float(F.superficie(np.array([ss]), np.array([yy]), True)[0])
        vs.append((60 - ss, yy, z - 0.04)); vs.append((60 - ss, yy, zt - 2.6))
    for j in range(n2):
        a, b = 2 * j, 2 * ((j + 1) % n2)
        cs.append((a, b, b + 1, a + 1))
    vs.append((60 - s0, 0.0, zt - 2.6)); ic = len(vs) - 1
    for j in range(n2):
        cs.append((2 * j + 1, 2 * ((j + 1) % n2) + 1, ic))
    me2 = bpy.data.meshes.new("Oculo_Pozo"); me2.from_pydata(vs, [], cs)
    bm = bmesh.new(); bm.from_mesh(me2); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me2); bm.free()
    col.objects.link(bpy.data.objects.new("Oculo_Pozo", me2))
    ld = bpy.data.lights.new("Oculo_Calida", "AREA")
    ld.shape = "DISK"; ld.size = 2.4; ld.energy = 22.0; ld.color = (1.0, 0.72, 0.48)
    lo = bpy.data.objects.new("Oculo_Calida", ld)
    lo.location = (60 - s0, 0.0, zt - 0.5)
    lo.visible_camera = False; lo.visible_glossy = False; lo.visible_transmission = False
    col.objects.link(lo)
    return ob, aro


# ------------------------------------------------------------------ interior bajo el domo
def interior_mirador(col):
    """Insinuación del Mirador bajo el Domo: cubiertas perpendiculares al largo
    (en crucero el «abajo» apunta a la cola), nogal, sillones de lana y luz cálida
    indirecta. Todo sigue la piel por dentro para no asomarse por el casco."""
    s0, L = F.DOMO["s0"], F.DOMO["largo"]
    obs = []
    surf = lambda ss, yy: F.superficie(np.atleast_1d(ss).astype(float), np.atleast_1d(yy).astype(float), True)

    def malla(nombre, verts, caras):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata([tuple(map(float, v)) for v in verts], [], caras)
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(nombre, me)
        col.objects.link(o)
        obs.append(o)
        return o

    # tina oscura: piso y pared que siguen la piel a 4.5 m por dentro
    cont = contorno_domo(160, 0.45)
    prof = 4.4
    vs, cs = [], []
    m = len(cont)
    surf_b = lambda ss, yy: F.superficie(np.atleast_1d(ss).astype(float), np.atleast_1d(yy).astype(float), False)
    for (ss, yy) in cont:
        z = float(surf(ss, yy)[0])
        zb = float(surf_b(ss, yy)[0])
        vs.append((60 - ss, yy, z - 0.06))
        vs.append((60 - ss, yy, max(z - prof, zb + 0.30)))
    for j in range(m):
        a, b = 2 * j, 2 * ((j + 1) % m)
        cs.append((a, b, b + 1, a + 1))
    c = cont.mean(0)
    zc = max(float(surf(c[0], c[1])[0]) - prof, float(surf_b(c[0], c[1])[0]) + 0.30)
    vs.append((60 - c[0], c[1], zc))
    ic = len(vs) - 1
    for j in range(m):
        cs.append((2 * j + 1, 2 * ((j + 1) % m) + 1, ic))
    malla("Mirador_Cavidad", vs, cs)

    def placa(nombre, ss, y0, y1, dz_top, alto, grosor, n=24):
        ys = np.linspace(y0, y1, n)
        zb = surf_b(np.full(n, ss), ys) + 0.34
        sup = surf(np.full(n, ss), ys)
        zt = np.minimum(np.maximum(sup - dz_top, zb + alto), sup - 0.10)
        vs = []
        for x in (60 - ss - grosor / 2, 60 - ss + grosor / 2):
            for yy, z, zf in zip(ys, zt, zb):
                vs.append((x, yy, z)); vs.append((x, yy, max(z - alto, zf)))
        cs = []
        for side in (0, 1):
            o = side * 2 * n
            for i in range(n - 1):
                a = o + 2 * i
                cs.append((a, a + 2, a + 3, a + 1))
        for i in range(n - 1):
            a, b = 2 * i, 2 * n + 2 * i
            cs.append((a, b, b + 2, a + 2)); cs.append((a + 1, a + 3, b + 3, b + 1))
        cs.append((0, 1, 2 * n + 1, 2 * n)); cs.append((2 * n - 2, 2 * n * 2 - 2, 2 * n * 2 - 1, 2 * n - 1))
        return malla(nombre, vs, cs)

    # sillones: respaldo, asiento, brazos y pedestal a escala humana. En crucero el piso
    # de cada cubierta mira a la nariz (+X de Blender) y el sillón mira al vidrio (+Z).
    acum = {"Mirador_Sillones": ([], []), "Mirador_Marcos": ([], []), "Mirador_Pasamanos": ([], [])}

    def caja_l(clave, o, a0, a1, b0, b1, c0, c1, inclina=0.0):
        """Caja en el marco del sillón: a = arriba (+X), b = lado (Y), c = al vidrio (+Z)."""
        V_, F_ = acum[clave]
        base = len(V_)
        ca, sa = math.cos(inclina), math.sin(inclina)
        for a in (a0, a1):
            for b in (b0, b1):
                for c in (c0, c1):
                    aa = a * ca + c * sa; cc = -a * sa + c * ca      # respaldo reclinado hacia atrás
                    V_.append((o[0] + aa, o[1] + b, o[2] + cc))
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            F_.append(tuple(base + k for k in f))

    for i, ss in enumerate(np.arange(s0 + 2.4, s0 + L - 1.2, 3.3)):
        w = float(F.domo_semiancho(np.array([ss]))[0]) + 0.35
        placa(f"Mirador_Cubierta_{i}", ss, -w, w, 0.10, 4.2, 0.24)
        placa(f"Mirador_Luz_{i}", ss + 0.14, -w * 0.92, w * 0.92, 4.05, 0.02, 0.02)
        if w < 1.9:
            continue
        piso = 60.0 - ss + 0.12
        lugares = [k * (w * 0.62 + d) for k in (-1, 1) for d in (-0.42, 0.42)]
        for yy in lugares:
            zt_ = float(surf(ss, yy)[0])
            o = (piso, yy, zt_ - 1.55)
            caja_l("Mirador_Marcos", o, 0.0, 0.36, -0.12, 0.12, 0.10, 0.34)
            caja_l("Mirador_Sillones", o, 0.36, 0.50, -0.31, 0.31, -0.02, 0.50)
            caja_l("Mirador_Sillones", o, 0.50, 1.22, -0.29, 0.29, -0.13, 0.0, math.radians(-12))
            caja_l("Mirador_Sillones", o, 1.08, 1.30, -0.15, 0.15, -0.16, -0.04, math.radians(-12))   # cabecera
            for sb in (-1, 1):
                caja_l("Mirador_Marcos", o, 0.50, 0.70, sb * 0.31, sb * 0.39, 0.02, 0.48)
        # pasamanos frente a los sillones, a lo ancho, siguiendo la curva del vidrio
        V_, F_ = acum["Mirador_Pasamanos"]
        n_ = 12
        wl = (w - 0.35) * 0.86
        yy_ = np.linspace(-wl, wl, 17)
        b0 = len(V_)
        for yy in yy_:
            zr = float(surf(ss, float(yy))[0]) - 0.70
            for t in np.linspace(0, 2 * np.pi, n_, endpoint=False):
                V_.append((piso + 0.95 + 0.025 * math.cos(t), float(yy), zr + 0.025 * math.sin(t)))
        for i_ in range(len(yy_) - 1):
            a_ = b0 + i_ * n_
            for j in range(n_):
                F_.append((a_ + j, a_ + (j + 1) % n_, a_ + n_ + (j + 1) % n_, a_ + n_ + j))
    for nombre, (V_, F_) in acum.items():
        if V_:
            o_ = malla(nombre, V_, F_)
            o_.data.polygons.foreach_set("use_smooth", [nombre == "Mirador_Pasamanos"] * len(o_.data.polygons))
    # luz cálida indirecta: bañadores ocultos bajo el aro, apuntando al fondo
    for j, ss in enumerate((s0 + 0.24 * L, s0 + 0.50 * L, s0 + 0.76 * L)):
        w = float(F.domo_semiancho(np.array([ss]))[0])
        ld = bpy.data.lights.new(f"Mirador_Calida_{j}", "AREA")
        ld.shape = "RECTANGLE"; ld.size = 4.0; ld.size_y = max(2.0, 1.8 * w)
        ld.energy = 150.0; ld.color = (1.0, 0.78, 0.60)
        lo = bpy.data.objects.new(f"Mirador_Calida_{j}", ld)
        z = float(surf(ss, 0.0)[0]) - 0.9
        lo.location = (60 - ss, 0.0, z)
        lo.rotation_euler = (0, 0, 0)       # el área ilumina hacia -Z (hacia el fondo)
        lo.visible_camera = False; lo.visible_glossy = False; lo.visible_transmission = False
        col.objects.link(lo)
    return obs


# ------------------------------------------------------------------ ranura del IMA
def _borde_salida(y):
    st = float(F.s_te(np.array([y]))[0])
    zt = float(F.superficie(np.array([st]), np.array([y]), True)[0])
    zb = float(F.superficie(np.array([st]), np.array([y]), False)[0])
    return st, zt, zb


def ranura_ima(col):
    """Cuatro emisores al fondo del canal de 40 m hundido en el borde de salida,
    separados por tres divisores de grafito."""
    semi = F.RANURA["semi"]
    ys = np.linspace(-semi, semi, 321)
    verts, caras = [], []
    for y in ys:
        st, zt, zb = _borde_salida(y)
        zd, zu = M.perfil_ranura(y, zt, zb)
        x = 60.0 - st + PROF_RANURA - 0.015
        verts += [(x, y, zd + 0.035), (x, y, zu - 0.035)]
    for i in range(len(ys) - 1):
        a = 2 * i
        caras.append((a, a + 2, a + 3, a + 1))
    me = bpy.data.meshes.new("IMA_Ranura")
    me.from_pydata(verts, [], caras)
    a = me.attributes.new("tramo", "FLOAT", "POINT")
    a.data.foreach_set("value", np.repeat(ys / semi, 2).astype(np.float32))
    ob = bpy.data.objects.new("IMA_Ranura", me)
    col.objects.link(ob)
    for p in ob.data.polygons:
        if p.normal.x > 0:
            p.flip()
    # divisores entre emisores (y = -10, 0, 10 m) y pasos opacos de los inyectores (±4 m)
    vs, cs = [], []
    for yc in (-semi / 2, -F.FUSION["y"], 0.0, F.FUSION["y"], semi / 2):
        st, zt, zb = _borde_salida(yc)
        zd, zu = M.perfil_ranura(yc, zt, zb)
        x0, x1 = 60.0 - st + 0.07, 60.0 - st + PROF_RANURA + 0.01
        ancho = 0.11 if abs(abs(yc) - F.FUSION["y"]) > 0.01 else 0.42      # el inyector mide 0.68 m
        y0, y1 = yc - ancho, yc + ancho
        z0, z1 = zd - 0.03, zu + 0.03
        b = len(vs)
        vs += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
               (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        cs += [(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7), (b, b + 1, b + 5, b + 4),
               (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)]
    me2 = bpy.data.meshes.new("IMA_Divisor")
    me2.from_pydata(vs, [], cs)
    ob2 = bpy.data.objects.new("IMA_Divisor", me2)
    col.objects.link(ob2)
    return ob


# ------------------------------------------------------------------ puerto de acoplamiento
def puerto(col):
    """Bisel de titanio del puerto dorsal (como el de un reloj) con 12 marcas grabadas."""
    s0, n = F.PUERTO["s"], 192
    radios = [(1.20, -0.012), (1.225, 0.028), (1.525, 0.028), (1.55, -0.012)]
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    verts, caras = [], []
    for r, dz in radios:
        for t in a:
            verts.append(_sobre_casco(s0 + r * np.cos(t), r * np.sin(t), dz))
    for k in range(len(radios) - 1):
        for j in range(n):
            p0, p1 = k * n + j, k * n + (j + 1) % n
            caras.append((p0, p1, p1 + n, p0 + n))
    me = bpy.data.meshes.new("Puerto_Bisel")
    me.from_pydata([tuple(v) for v in verts], [], caras)
    bm = bmesh.new(); bm.from_mesh(me)
    for f in bm.faces:
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("Puerto_Bisel", me)
    col.objects.link(ob)
    # 12 marcas: incrustaciones oscuras radiales sobre el bisel
    vs, cs = [], []
    for k in range(12):
        t = 2 * np.pi * k / 12
        u = np.array([np.cos(t), np.sin(t)]); w = np.array([-u[1], u[0]])
        largo = 0.16 if k % 3 == 0 else 0.10
        b = len(vs)
        for (r, lado) in ((1.505 - largo, -1), (1.505, -1), (1.505, 1), (1.505 - largo, 1)):
            p = np.array([s0, 0.0]) + u * r + w * lado * (0.03 if k % 3 == 0 else 0.018)
            vs.append(_sobre_casco(p[0], p[1], 0.0295))
        cs.append((b, b + 1, b + 2, b + 3))
    me2 = bpy.data.meshes.new("Puerto_Marcas")
    me2.from_pydata([tuple(v) for v in vs], [], cs)
    for p in me2.polygons:
        if p.normal.z < 0:
            p.flip()
    ob2 = bpy.data.objects.new("Puerto_Marcas", me2)
    col.objects.link(ob2)
    escotilla(col)
    return ob


def escotilla(col):
    """Dentro del bisel: pedestal de transición, cara de acople plana (una regla apoya
    en ella sin tocar el lomo), junta concéntrica, tapa central retraída y tres guías."""
    s0, n = F.PUERTO["s"], 160
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    zmax = max(float(F.superficie(np.array([s0 + 1.19 * math.cos(t)]), np.array([1.19 * math.sin(t)]), True)[0]) for t in a)
    zf = zmax + 0.07                                       # plano de contacto
    verts, caras = [], []
    def anillo_z(r, z):
        return [(60.0 - (s0 + r * math.cos(t)), r * math.sin(t), z) for t in a]
    # pedestal: de la piel (r 1.19) al plano, luego la cara anular plana hasta r 0.97
    piel = [_sobre_casco(s0 + 1.19 * math.cos(t), 1.19 * math.sin(t), -0.01) for t in a]
    capas = [[tuple(v) for v in piel], anillo_z(1.19, zf - 0.012), anillo_z(1.175, zf), anillo_z(0.97, zf), anillo_z(0.955, zf - 0.012),
             anillo_z(0.955, zf - 0.06)]
    for c_ in capas:
        verts += c_
    for k in range(len(capas) - 1):
        for j in range(n):
            p0, p1 = k * n + j, k * n + (j + 1) % n
            caras.append((p0, p1, p1 + n, p0 + n))
    me = bpy.data.meshes.new("Puerto_Cara")
    me.from_pydata(verts, [], caras)
    bm = bmesh.new(); bm.from_mesh(me)
    for f in bm.faces:
        f.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:                 # el pedestal mira afuera y la cara mira arriba
        c = p.center
        rr = math.hypot(60.0 - c.x - s0, c.y)
        radial = Vector((-(60.0 - c.x - s0), c.y, 0)).normalized() if rr > 1e-6 else Vector((0, 0, 1))
        hacia = Vector((0, 0, 1)) if abs(p.normal.z) > 0.5 else (radial if rr > 1.0 else -radial)
        if p.normal.dot(hacia) < 0:
            p.flip()
    col.objects.link(bpy.data.objects.new("Puerto_Cara", me))
    # junta concéntrica (elastómero oscuro) a ras de la cara
    vs, cs = anillo_z(1.09, zf + 0.002) + anillo_z(1.04, zf + 0.002), []
    for j in range(n):
        cs.append((j, (j + 1) % n, n + (j + 1) % n, n + j))
    me = bpy.data.meshes.new("Puerto_Junta"); me.from_pydata(vs, [], cs)
    for p in me.polygons:
        if p.normal.z < 0:
            p.flip()
    col.objects.link(bpy.data.objects.new("Puerto_Junta", me))
    # tapa central retraída 5 cm, con su ranura de cierre
    vs, cs = [], []
    for r, z in ((0.94, zf - 0.05), (0.90, zf - 0.05), (0.0, zf - 0.05)):
        vs += anillo_z(max(r, 1e-4), z)
    for k in range(2):
        for j in range(n):
            cs.append((k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j))
    me = bpy.data.meshes.new("Puerto_Tapa"); me.from_pydata(vs, [], cs)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        if p.normal.z < 0:
            p.flip()
    col.objects.link(bpy.data.objects.new("Puerto_Tapa", me))
    # tres guías (pétalos) a 120°
    vs, cs = [], []
    for k in range(3):
        t = math.radians(90 + 120 * k)
        u = Vector((-math.cos(t), math.sin(t), 0)); w = Vector((-u.y, u.x, 0))
        c = Vector((60.0 - s0, 0, zf)) + u * 1.12
        b0 = len(vs)
        for dz in (0.0, 0.14):
            for du, dw in ((-0.05, -0.09), (0.05, -0.06), (0.05, 0.06), (-0.05, 0.09)):
                vs.append(tuple(c + u * du + w * dw + Vector((0, 0, dz)) + (u * -0.04 if dz else Vector())))
        cs += [(b0, b0 + 3, b0 + 2, b0 + 1), (b0 + 4, b0 + 5, b0 + 6, b0 + 7)]
        cs += [(b0 + i, b0 + (i + 1) % 4, b0 + 4 + (i + 1) % 4, b0 + 4 + i) for i in range(4)]
    me = bpy.data.meshes.new("Puerto_Guias"); me.from_pydata(vs, [], cs)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    col.objects.link(bpy.data.objects.new("Puerto_Guias", me))


# ------------------------------------------------------------------ charnela y elevones
def labio_charnela(col):
    """Labio flexible sobre la charnela: una banda de 24 cm que en reposo es un sello a
    ras y al plegar se curva con el winglet (clave de forma «plegado» = 25°). Tapa el
    pliegue del lomo sin dejar ver una grieta en todo el giro."""
    obs = []
    for lado, sg in (("Izq", 1), ("Der", -1)):
        w = bpy.data.objects.get(f"Winglet_{lado}")
        piv = w.location.copy()
        s_a = float(F.s_le(F.WINGLET_Y)) + 0.6
        s_b = float(F.s_te(np.array([F.WINGLET_Y]))[0]) - 0.05
        ss = np.linspace(s_a, s_b, 70)
        offs = np.linspace(-0.12, 0.12, 9)
        V0, V1 = [], []
        ang = math.radians(25.0)
        for s_ in ss:
            for o in offs:
                yy = sg * (F.WINGLET_Y + o)
                z = float(F.superficie(np.array([s_]), np.array([abs(yy)]), True)[0]) + 0.003
                V0.append((60.0 - s_, yy, z))
                f = 0.5 - 0.5 * math.cos(math.pi * (o + 0.12) / 0.24)          # 0 adentro … 1 afuera
                a = sg * ang * f
                dy, dz = yy - piv.y, z - piv.z
                V1.append((60.0 - s_, piv.y + dy * math.cos(a) - dz * math.sin(a), piv.z + dy * math.sin(a) + dz * math.cos(a) + 0.004 * math.sin(math.pi * f)))
        m = len(offs)
        Fc = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(ss) - 1) for j in range(m - 1)]
        me = bpy.data.meshes.new(f"Charnela_Labio_{lado}")
        me.from_pydata(V0, [], Fc)
        for p in me.polygons:
            if p.normal.z < 0:
                p.flip()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        ob = bpy.data.objects.new(f"Charnela_Labio_{lado}", me)
        col.objects.link(ob)
        ob.shape_key_add(name="Base")
        k = ob.shape_key_add(name="plegado")
        for i, v in enumerate(V1):
            k.data[i].co = Vector(v)
        obs.append(ob)
    return obs


def elevones(casco_ob, grados=3.0):
    """Elevones adaptables: los últimos 2.6 m de cuerda entre la ranura y la charnela se
    curvan sin rendijas (clave de forma «alabeo»: izquierdo arriba, derecho abajo)."""
    me = casco_ob.data
    if not me.shape_keys:
        casco_ob.shape_key_add(name="Base")
    k = casco_ob.shape_key_add(name="alabeo")
    n = len(me.vertices)
    co = np.zeros(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    s_ = 60.0 - co[:, 0]; y_ = co[:, 1]; ay = np.abs(y_)
    ste = F.s_te(ay)
    L = 2.6
    t = np.clip((s_ - (ste - L)) / L, 0, 1)
    wy = np.clip((ay - 20.3) / 1.0, 0, 1) * np.clip((26.2 - ay) / 0.7, 0, 1)
    wy = wy * wy * (3 - 2 * wy)
    dz = -np.sign(y_) * math.tan(math.radians(grados)) * L * t * t * wy
    nuevo = co.copy(); nuevo[:, 2] += dz
    k.data.foreach_set("co", nuevo.ravel())
    return k


# ------------------------------------------------------------------ puntas de cristal
def puntas_cristal(col):
    obs = []
    for lado, signo in (("Izq", 1), ("Der", -1)):
        # alojado en el espesor de la punta (≈17 cm en y = 29.25), sin atravesar la piel
        ya = F.SEMI - 0.75
        y = signo * ya
        s = float(F.s_te(np.array([ya]))[0]) - 0.20
        zt_ = float(F.superficie(np.array([s]), np.array([ya]), True)[0])
        zb_ = float(F.superficie(np.array([s]), np.array([ya]), False)[0])
        th = zt_ - zb_
        z = (zt_ + zb_) / 2
        kz = 0.36 * th / (0.13 * 0.75)
        # gota de 40 cm apuntando hacia atrás
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=18, radius=0.13)
        for v in bm.verts:
            x, yy, zz = v.co
            t = (x / 0.13 + 1) / 2          # 0 adelante … 1 atrás
            k = 1.0 - 0.75 * max(0.0, t - 0.45) / 0.55
            v.co = Vector((x * 1.55 - 0.05, yy * k * 0.9, zz * k * 0.75 * kz))
        me = bpy.data.meshes.new(f"Punta_Cristal_{lado}")
        bm.to_mesh(me); bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        # el cristal mira hacia atrás (-X)
        ob = bpy.data.objects.new(f"Punta_Cristal_{lado}", me)
        ob.location = (60 - s - 0.12, y, z)
        ob.rotation_euler = (0, 0, math.pi)
        col.objects.link(ob)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=min(0.035, 0.22 * th))
        me2 = bpy.data.meshes.new(f"Luz_Nav_{lado}")
        bm.to_mesh(me2); bm.free()
        ob2 = bpy.data.objects.new(f"Luz_Nav_{lado}", me2)
        ob2.location = ob.location
        col.objects.link(ob2)
        # la luz y su cristal viajan con el winglet: se emparentan sin moverse en reposo
        w = bpy.data.objects.get("Winglet_Izq" if signo > 0 else "Winglet_Der")
        if w is not None:
            bpy.context.view_layer.update()
            for o in (ob, ob2):
                o.parent = w
                o.matrix_parent_inverse = w.matrix_world.inverted()
        obs += [ob, ob2]
    return obs


def main():
    limpiar()
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    raiz = coleccion(COLECCION)
    nave = coleccion("Nave", raiz)
    obs = casco(nave)
    gema(nave)
    domo(nave)
    oculo(nave)
    interior_mirador(coleccion("Interior", raiz))
    ranura_ima(nave)
    puerto(nave)
    puntas_cristal(nave)
    labio_charnela(nave)
    if RES != "web":
        elevones(obs["Casco"])
    MG.construir(coleccion("Motores", raiz), detalle=RES != "web")
    if RES != "web":
        TG.construir(coleccion("Tren", raiz))
    sc["autor"] = _RLR
    sc["rev"] = _rev
    salida = arg("--salida", os.path.join(os.path.dirname(__file__), f"aurelia_{RES}.blend"))
    bpy.ops.wm.save_as_mainfile(filepath=salida, compress=True)
    print("GUARDADO", salida)


if __name__ == "__main__":
    main()
