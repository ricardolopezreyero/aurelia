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

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(nombre, defecto):
    return ARGS[ARGS.index(nombre) + 1] if nombre in ARGS else defecto


RES = arg("--res", "media")
N_LADO, N_U = {"alta": (300, 760), "media": (170, 400), "web": (78, 170)}[RES]
COLECCION = "AURELIA-300"
PROF_RANURA = 0.38        # el canal del IMA se hunde 38 cm en el borde de salida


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
        # aberturas del domo y del óculo (solo cara superior del casco)
        if nombre == "Casco":
            cen = np.array([V[f].mean(0) for f in Fc])
            s_c, y_c = 60.0 - cen[:, 0], cen[:, 1]
            w_d = F.domo_semiancho(s_c)
            hueco = (T == 1) & (w_d > 0) & (np.abs(y_c) < w_d + 0.10)
            r_o = np.hypot(s_c - F.OCULO["s"], y_c)
            hueco |= (T == 1) & (r_o < F.OCULO["r"] + 0.07)
            Fc = [f for f, h in zip(Fc, hueco) if not h]
            T = T[~hueco]
            usados = np.unique(np.concatenate([np.asarray(f) for f in Fc]))
            remap = -np.ones(len(V), int); remap[usados] = np.arange(len(usados))
            V, UV = V[usados], UV[usados]
            Fc = [[int(remap[v]) for v in f] for f in Fc]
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
    apex = Vector((60.0, 0, zc - 0.08 * rz + 0.02))
    verts = A + Bm + [apex]
    ia = lambda k: k % 24
    ib = lambda k: 24 + (k % 12)
    ap = 36
    caras = []
    for k in range(12):
        # cometa: dos vértices del anillo grande, uno intermedio y la estrella
        caras.append((ia(2 * k), ia(2 * k + 1), ib(k)))
        caras.append((ia(2 * k + 1), ia(2 * k + 2), ib(k)))
    for k in range(12):
        caras.append((ib(k), ia(2 * k + 2), ib(k + 1)))
    for k in range(12):
        caras.append((ib(k), ib(k + 1), ap))
    me = bpy.data.meshes.new("Nariz_Gema")
    me.from_pydata([tuple(v) for v in verts], [], caras)
    me.update()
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
    # aro de titanio champagne: una sola pieza maquinada
    aro = aro_desde_contorno("Domo_Aro", contorno_domo(nt, 0.34), contorno_domo(nt, -0.10), col, alto=0.055)
    return vidrio, aro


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

    for i, ss in enumerate(np.arange(s0 + 2.4, s0 + L - 1.2, 3.3)):
        w = float(F.domo_semiancho(np.array([ss]))[0]) + 0.35
        placa(f"Mirador_Cubierta_{i}", ss, -w, w, 0.10, 4.2, 0.24)
        for k in (-1, 1):
            placa(f"Mirador_Sillon_{i}_{k}", ss - 0.62, k * w * 0.62 - 0.9 * w * 0.2, k * w * 0.62 + 0.9 * w * 0.2, 0.55, 1.1, 0.95, 8)
        placa(f"Mirador_Luz_{i}", ss + 0.14, -w * 0.92, w * 0.92, 4.05, 0.02, 0.02)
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
    # divisores entre emisores (y = -10, 0, 10 m)
    vs, cs = [], []
    for yc in (-semi / 2, 0.0, semi / 2):
        st, zt, zb = _borde_salida(yc)
        zd, zu = M.perfil_ranura(yc, zt, zb)
        x0, x1 = 60.0 - st + 0.07, 60.0 - st + PROF_RANURA + 0.01
        y0, y1 = yc - 0.11, yc + 0.11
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
    return ob


# ------------------------------------------------------------------ puntas de cristal
def puntas_cristal(col):
    obs = []
    for lado, signo in (("Izq", 1), ("Der", -1)):
        y = signo * (F.SEMI - 0.08)
        s = float(F.s_te(np.array([F.SEMI - 0.3]))[0]) - 0.15
        z = float(F.superficie(np.array([s - 1.0]), np.array([F.SEMI - 0.5]), False)[0]) + 0.06
        # gota de 40 cm apuntando hacia atrás
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=18, radius=0.13)
        for v in bm.verts:
            x, yy, zz = v.co
            t = (x / 0.13 + 1) / 2          # 0 adelante … 1 atrás
            k = 1.0 - 0.75 * max(0.0, t - 0.45) / 0.55
            v.co = Vector((x * 1.55 - 0.05, yy * k, zz * k * 0.75))
        me = bpy.data.meshes.new(f"Punta_Cristal_{lado}")
        bm.to_mesh(me); bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        # el cristal mira hacia atrás (-X)
        ob = bpy.data.objects.new(f"Punta_Cristal_{lado}", me)
        ob.location = (60 - s - 0.12, y, z)
        ob.rotation_euler = (0, 0, math.pi)
        col.objects.link(ob)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.035)
        me2 = bpy.data.meshes.new(f"Luz_Nav_{lado}")
        bm.to_mesh(me2); bm.free()
        ob2 = bpy.data.objects.new(f"Luz_Nav_{lado}", me2)
        ob2.location = ob.location
        col.objects.link(ob2)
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
    MG.construir(coleccion("Motores", raiz))
    sc["autor"] = _RLR
    sc["rev"] = _rev
    salida = arg("--salida", os.path.join(os.path.dirname(__file__), f"aurelia_{RES}.blend"))
    bpy.ops.wm.save_as_mainfile(filepath=salida, compress=True)
    print("GUARDADO", salida)


if __name__ == "__main__":
    main()
