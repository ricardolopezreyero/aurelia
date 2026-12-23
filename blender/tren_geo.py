# RLR · AURELIA-300 — tren de aterrizaje, compuertas, pozos y cohetes del vientre · Ricardo López Reyero
# Maqueta cinemática: cada pieza gira o se desliza desde la posición guardada a la
# desplegada con un solo número (0 guardado … 1 abajo). Las compuertas son pedazos de
# la misma piel del vientre (mismo UV y mismo sombreador) con su reverso estructural;
# los pozos se abren en el casco sólo cuando algo está abierto (booleano exacto).
# Medidas y lugares: sistemas.py. Lo usan construir.py, escena_trailer.py y escena.py.
import math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
import forma as F
import sistemas as SI

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR


def X(s):
    return 60.0 - s


def zb(s, y):
    return float(F.superficie(np.array([float(s)]), np.array([float(y)]), False)[0])


SUELO = zb(SI.TREN["principal"]["s"], SI.TREN["principal"]["y"]) - SI.ALTURA_VIENTRE   # nave nivelada


# ------------------------------------------------------------------ contornos de compuertas
def contorno(d, n=160, inset=0.0):
    """Polígono (s, y) del borde de una compuerta, metido `inset` metros hacia adentro."""
    if d["tipo"] == "circ":
        r = d["r"] - inset
        t = np.linspace(0, 2 * np.pi, n, endpoint=False)
        return np.stack([d["s"] + r * np.cos(t), d["y"] + r * np.sin(t)], -1)
    hs, hy, rc = d["hs"] - inset, d["hy"] - inset, max(d["rc"] - inset, 0.02)
    pts = []
    k = n // 4
    for (cs, cy, a0) in ((hs - rc, hy - rc, 0), (-(hs - rc), hy - rc, 90), (-(hs - rc), -(hy - rc), 180), (hs - rc, -(hy - rc), 270)):
        for a in np.linspace(math.radians(a0), math.radians(a0 + 90), k, endpoint=False):
            pts.append((d["s"] + cs + rc * math.cos(a), d["y"] + cy + rc * math.sin(a)))
    return np.array(pts)


def recortar(P, eje, c, lado, hueco=0.002):
    """Sutherland–Hodgman contra el semiplano eje(s=0|y=1) ≥/≤ c ± hueco."""
    lim = c + lado * hueco
    dentro = lambda p: (p[eje] - lim) * lado >= 0
    out = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        da, db = dentro(a), dentro(b)
        if da:
            out.append(a)
        if da != db:
            t = (lim - a[eje]) / (b[eje] - a[eje])
            out.append(a + t * (b - a))
    return np.array(out)


def remuestrear(P, n):
    ext = np.vstack([P, P[:1]])
    lr = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ext, axis=0), axis=1))]
    u = np.linspace(0, lr[-1], n, endpoint=False)
    return np.stack([np.interp(u, lr, ext[:, 0]), np.interp(u, lr, ext[:, 1])], -1)


# ------------------------------------------------------------------ mallas
def malla(nombre, V, Fc, col, suave=False, mats=None):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in Fc])
    me.update()
    if mats is not None:
        me.polygons.foreach_set("material_index", mats)
    me.polygons.foreach_set("use_smooth", [suave] * len(me.polygons))
    ob = bpy.data.objects.new(nombre, me)
    col.objects.link(ob)
    return ob


def hoja(nombre, P, col, grosor=0.07):
    """Hoja de compuerta: frente = piel del vientre (UV planta, cara = 0), reverso con
    costillas y canto (material 1). P: polígono convexo (s, y)."""
    P = remuestrear(P, 64)
    c = P.mean(0)
    anillos = [c + (P - c) * f for f in (1.0, 0.8, 0.55, 0.3)]
    V, UV, Fc, mats = [], [], [], []
    m = len(P)
    for A in anillos:
        for s_, y_ in A:
            V.append((X(s_), y_, zb(s_, y_))); UV.append((s_ / F.LARGO, (y_ + F.SEMI) / (2 * F.SEMI)))
    V.append((X(c[0]), c[1], zb(c[0], c[1]))); UV.append((c[0] / F.LARGO, (c[1] + F.SEMI) / (2 * F.SEMI)))
    ic = len(V) - 1
    for k in range(len(anillos) - 1):
        for j in range(m):
            a, b = k * m + j, k * m + (j + 1) % m
            Fc.append((a, a + m, b + m, b)); mats.append(0)
    o = (len(anillos) - 1) * m
    for j in range(m):
        Fc.append((o + j, ic, o + (j + 1) % m)); mats.append(0)
    nf = len(V)
    # reverso: copia hacia adentro, invertida
    for (x, y, z) in V[:nf]:
        V.append((x, y, z + grosor)); UV.append((0, 0))
    for f, mt in list(zip(Fc, mats)):
        Fc.append(tuple(v + nf for v in f[::-1])); mats.append(1)
    for j in range(m):                               # canto
        a, b = j, (j + 1) % m
        Fc.append((a, b, b + nf, a + nf)); mats.append(1)
    ob = malla(nombre, V, Fc, col, True, mats)
    me = ob.data
    lay = me.uv_layers.new(name="planta")
    loops = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", loops)
    lay.data.foreach_set("uv", np.asarray(UV, np.float32)[loops].ravel())
    a = me.attributes.new("cara", "FLOAT", "FACE")
    a.data.foreach_set("value", np.zeros(len(me.polygons), np.float32))
    # sólido cerrado: normales hacia afuera (el frente mira abajo)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return ob


def pozo(nombre, P, prof, col):
    """Paredes y techo del alojamiento (normales hacia adentro: se ve desde abajo)."""
    P = remuestrear(P, 96)
    V, Fc = [], []
    m = len(P)
    for s_, y_ in P:
        z = zb(s_, y_)
        V.append((X(s_), y_, z - 0.02)); V.append((X(s_), y_, z + prof))
    for j in range(m):
        a, b = 2 * j, 2 * ((j + 1) % m)
        Fc.append((a, b, b + 1, a + 1))
    c = P.mean(0)
    V.append((X(c[0]), c[1], zb(c[0], c[1]) + prof)); ic = len(V) - 1
    for j in range(m):
        Fc.append((2 * j + 1, 2 * ((j + 1) % m) + 1, ic))
    ob = malla(nombre, V, Fc, col)
    cen = Vector((X(c[0]), c[1], zb(c[0], c[1]) + prof * 0.5))
    for p in ob.data.polygons:
        if (cen - p.center).dot(p.normal) < 0:
            p.flip()
    return ob


def cortador(nombre, P, col):
    """Prisma que abre la piel de abajo (solo la de abajo) al borde exacto de la compuerta."""
    P = remuestrear(P, 128)
    V, Fc = [], []
    m = len(P)
    for s_, y_ in P:
        z = zb(s_, y_)
        V.append((X(s_), y_, z - 0.5)); V.append((X(s_), y_, z + 0.22))
    for j in range(m):
        a, b = 2 * j, 2 * ((j + 1) % m)
        Fc.append((a, b, b + 1, a + 1))
    Fc.append(tuple(2 * j for j in range(m))[::-1]); Fc.append(tuple(2 * j + 1 for j in range(m)))
    ob = malla(nombre, V, Fc, col)
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    ob.display_type = "WIRE"
    ob.hide_render = True
    return ob


def cilindro(nombre, a, b, r, col, v=24, tapas=True):
    a, b = Vector(a), Vector(b)
    d = b - a
    q = d.to_track_quat("Z", "Y")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=tapas, segments=v, radius1=r, radius2=r, depth=d.length)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(nombre, me)
    ob.location = (a + b) / 2
    ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = q
    col.objects.link(ob)
    return ob


def caja(nombre, c, dims, col):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * dims[0], v.co.y * dims[1], v.co.z * dims[2]))
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me); ob.location = c
    col.objects.link(ob)
    return ob


def rueda(nombre, c, r, ancho, col):
    """Llanta con banda de rodadura redondeada y rin hundido."""
    bm = bmesh.new()
    n = 48
    perfil = [(r * 0.55, -ancho * 0.42), (r * 0.62, -ancho * 0.5), (r * 0.94, -ancho * 0.5), (r, -ancho * 0.36),
              (r, ancho * 0.36), (r * 0.94, ancho * 0.5), (r * 0.62, ancho * 0.5), (r * 0.55, ancho * 0.42)]
    anillos = []
    for rr, yy in perfil:
        anillos.append([bm.verts.new((rr * math.cos(t), yy, rr * math.sin(t))) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)])
    for i in range(len(anillos) - 1):
        for j in range(n):
            bm.faces.new((anillos[i][j], anillos[i][(j + 1) % n], anillos[i + 1][(j + 1) % n], anillos[i + 1][j]))
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(nombre, me); ob.location = c
    col.objects.link(ob)
    return ob


def vacio(nombre, loc, col, padre=None):
    e = bpy.data.objects.new(nombre, None)
    e.location = loc
    e.empty_display_size = 0.5
    col.objects.link(e)
    if padre is not None:
        e.parent = padre
    return e


def emparentar(hijo, padre):
    bpy.context.view_layer.update()
    mw = hijo.matrix_world.copy()
    hijo.parent = padre
    hijo.matrix_world = mw


# ------------------------------------------------------------------ patas
def pata(col, clave, lado_y):
    """Pata completa en su muñón. Devuelve el vacío del muñón (gira en Y)."""
    T = SI.TREN[clave]
    nom = f"Tren_{'Nariz' if clave == 'nariz' else 'Principal'}{'' if clave == 'nariz' else ('_I' if lado_y > 0 else '_D')}"
    y = lado_y
    sp = T["s_piv"]
    zp = zb(sp, abs(y)) + T["alto_piv"]
    r = T["rueda_r"]
    za = SUELO + r
    L = math.hypot(T["s"] - sp, zp - za)
    beta_abajo = math.asin(abs(T["s"] - sp) / L)
    sgn = -1.0 if clave == "nariz" else 1.0             # nariz: el eje queda delante del muñón
    piv = vacio(f"{nom}_Munon", (X(sp), y, zp), col)
    piv["abajo"] = sgn * beta_abajo
    piv["guardado"] = sgn * math.pi / 2
    piv["encoge"] = T["encoge"]
    # construida a lo largo de −Z local del muñón, con el muñón sin girar
    o = Vector((X(sp), y, zp))
    ab = lambda d: o + Vector((0, 0, -d))
    partes = []
    partes.append(cilindro(f"{nom}_Munon_Eje", o + Vector((0, -0.48, 0)), o + Vector((0, 0.48, 0)), 0.26, col))
    partes.append(cilindro(f"{nom}_Cilindro", ab(-0.2), ab(L - 2.7), 0.25 if T["bogie"] else 0.2, col))
    partes.append(cilindro(f"{nom}_Collar", ab(L - 2.85), ab(L - 2.6), 0.29 if T["bogie"] else 0.24, col))
    for p_ in partes:
        p_["material"] = "Tren_Acero"
    piston = vacio(f"{nom}_Piston", o, col)
    pz = []
    pz.append(cilindro(f"{nom}_Vastago", ab(L - 3.1), ab(L - 0.2), 0.17 if T["bogie"] else 0.14, col))
    pz[-1]["material"] = "Tren_Cromo"
    # tijera de torsión: dos brazos en V delante del amortiguador
    for k, (d0, d1) in enumerate(((L - 2.75, L - 1.6), (L - 1.6, L - 0.45))):
        c = (ab(d0) + ab(d1)) / 2 + Vector((0.32 * sgn, 0, 0))
        b_ = caja(f"{nom}_Tijera_{k}", c, (0.08, 0.16, abs(d1 - d0)), col)
        b_.rotation_euler = (0, math.radians(14 if k == 0 else -14) * sgn, 0)
        b_["material"] = "Tren_Acero"; pz.append(b_)
    base = ab(L)
    if T["bogie"]:
        bog = vacio(f"{nom}_Bogie", base, col)
        bb = []
        bb.append(caja(f"{nom}_Viga", base, (3.3, 0.22, 0.26), col)); bb[-1]["material"] = "Tren_Acero"
        for dx in (-0.85, 0.85):
            c = base + Vector((dx, 0, 0))
            bb.append(cilindro(f"{nom}_Eje", c + Vector((0, -0.62, 0)), c + Vector((0, 0.62, 0)), 0.12, col)); bb[-1]["material"] = "Tren_Acero"
            for dy in (-0.40, 0.40):
                w = rueda(f"{nom}_Llanta", c + Vector((0, dy, 0)), r, T["ancho"], col); w["material"] = "Llanta"; bb.append(w)
                h = cilindro(f"{nom}_Rin", c + Vector((0, dy - 0.19, 0)), c + Vector((0, dy + 0.19, 0)), r * 0.54, col); h["material"] = "Tren_Rin"; bb.append(h)
        for p_ in bb:
            emparentar(p_, bog)
        emparentar(bog, piston)
        bog["nivel"] = True
    else:
        c = base
        pz.append(cilindro(f"{nom}_Eje", c + Vector((0, -0.48, 0)), c + Vector((0, 0.48, 0)), 0.1, col)); pz[-1]["material"] = "Tren_Acero"
        for dy in (-0.27, 0.27):
            w = rueda(f"{nom}_Llanta", c + Vector((0, dy, 0)), r, T["ancho"], col); w["material"] = "Llanta"; pz.append(w)
            h = cilindro(f"{nom}_Rin", c + Vector((0, dy - 0.16, 0)), c + Vector((0, dy + 0.16, 0)), r * 0.54, col); h["material"] = "Tren_Rin"; pz.append(h)
        # luz de rodaje en la pata de nariz
        lz = cilindro(f"{nom}_Faro", ab(L - 2.4) + Vector((0.3, 0, 0)), ab(L - 2.4) + Vector((0.42, 0, 0)), 0.11, col); lz["material"] = "Tren_Faro"; pz.append(lz)
    for p_ in pz:
        emparentar(p_, piston)
    emparentar(piston, piv)
    for p_ in partes:
        emparentar(p_, piv)
    return piv


# ------------------------------------------------------------------ cohetes del vientre
def campana(nombre, s_, y_, col):
    """Campana hundida 35 cm dentro de su pozo: boca hacia abajo, garganta arriba."""
    C = SI.COHETE
    zbo = zb(s_, y_) + C["hundido"]
    n = 48
    perfil = []
    for t in np.linspace(0, 1, 12):
        r = C["boca_r"] + (C["garganta_r"] - C["boca_r"]) * (1 - (1 - t) ** 1.8)
        perfil.append((r, zbo + t * C["largo"]))
    V, Fc = [], []
    for r, z in perfil:
        V += [(X(s_) + r * math.cos(a), y_ + r * math.sin(a), z) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    for r, z in perfil[::-1]:
        V += [(X(s_) + (r - 0.04) * math.cos(a), y_ + (r - 0.04) * math.sin(a), z) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    k = len(perfil) * 2
    for i in range(k - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            Fc.append((a, b, b + n, a + n))
    ob = malla(nombre, V, Fc, col, True)
    eje = Vector((X(s_), y_, 0))
    for p in ob.data.polygons:
        rr = Vector((p.center.x - eje.x, p.center.y - eje.y, 0))
        if p.index < (len(perfil) - 1) * n:
            if rr.dot(Vector((p.normal.x, p.normal.y, 0))) < 0:
                p.flip()
        elif rr.dot(Vector((p.normal.x, p.normal.y, 0))) > 0:
            p.flip()
    ob["material"] = "Tobera"
    e = vacio(f"Escape_Cohete_{nombre[-1]}", (X(s_), y_, zbo), col)
    e["radio"] = C["boca_r"]
    return ob


# ------------------------------------------------------------------ armar todo
def construir(col):
    """Construye todo guardado y oculto. desplegar() lo mueve y lo muestra."""
    cortes = bpy.data.collections.get("Cortes") or bpy.data.collections.new("Cortes")
    if cortes.name not in col.children:
        col.children.link(cortes)
    sistemas = {}
    for d in SI.COMPUERTAS:
        if d["cara"] != "abajo" or not (d["nombre"].startswith(("Tren", "Cohete", "Escalinata"))):
            continue
        P = contorno(d)
        Pi = contorno(d, inset=0.003)
        grupo = []
        if d["nombre"] == "Escalinata":
            ref = vacio(f"{d['nombre']}_Bisagra", (X(d["s"] + d["hs"]), d["y"], zb(d["s"] + d["hs"], d["y"])), col)
            ref["eje"] = "y"; ref["abre"] = math.asin(min(0.98, (zb(d["s"], 0) - SUELO) / (2 * d["hs"])))
            h_ = hoja(f"{d['nombre']}_Hoja", Pi, col, 0.12)
            emparentar(h_, ref)
            peldanos(d, ref, col)
            grupo.append(ref)
        else:
            for sg in (1, -1):
                Ph = recortar(Pi, 1, d["y"], sg)
                yb = d["y"] + sg * (d["r"] if d["tipo"] == "circ" else d["hy"])
                ref = vacio(f"{d['nombre']}_Bisagra_{'a' if sg > 0 else 'b'}", (X(d["s"]), yb, zb(d["s"], yb) + 0.02), col)
                ref["eje"] = "x"; ref["abre"] = sg * math.radians(98)
                h_ = hoja(f"{d['nombre']}_Hoja_{'a' if sg > 0 else 'b'}", Ph, col)
                emparentar(h_, ref)
                grupo.append(ref)
        prof = {"Tren_Nariz": SI.TREN["nariz"]["pozo"][2]}.get(d["nombre"], SI.TREN["principal"]["pozo"][2] if d["nombre"].startswith("Tren") else (2.2 if d["nombre"].startswith("Cohete") else 2.6))
        pz = pozo(f"{d['nombre']}_Pozo", P, prof, col)
        ct = cortador(f"{d['nombre']}_Corte", P, cortes)
        sistemas[d["nombre"]] = dict(hojas=grupo, pozo=pz, corte=ct)
    for k, (s_, y_) in enumerate(SI.COHETES):
        campana(f"Cohete_Campana_{k + 1}", s_, y_, col)
    pata(col, "nariz", 0.0)
    pata(col, "principal", SI.TREN["principal"]["y"])
    pata(col, "principal", -SI.TREN["principal"]["y"])
    desplegar(0.0, 0.0, 0.0)
    return sistemas


def peldanos(d, ref, col):
    """Peldaños y pasamanos en la cara interior de la escalinata (se ven al bajarla)."""
    n = 26
    obs = []
    for k in range(n):
        s_ = d["s"] - d["hs"] + 0.35 + k * (2 * d["hs"] - 0.6) / (n - 1)
        z = zb(s_, 0) + 0.12
        st = caja(f"Escalinata_Peldano_{k}", (X(s_), 0.0, z + 0.14), (0.27, 2 * d["hy"] - 0.30, 0.045), col)
        st["material"] = "Tren_Acero"; st["nivela"] = True; obs.append(st)
    for sg in (1, -1):
        a = (X(d["s"] - d["hs"] + 0.3), sg * (d["hy"] - 0.12), zb(d["s"] - d["hs"], 0) + 1.05)
        b = (X(d["s"] + d["hs"] - 0.3), sg * (d["hy"] - 0.12), zb(d["s"] + d["hs"], 0) + 1.05)
        pm = cilindro(f"Escalinata_Pasamanos_{'a' if sg > 0 else 'b'}", a, b, 0.025, col, 12); pm["material"] = "Titanio_Natural"; obs.append(pm)
        for t in (0.08, 0.5, 0.92):
            pa = Vector(a) * (1 - t) + Vector(b) * t
            pi = cilindro(f"Escalinata_Poste", pa, pa + Vector((0, 0, -0.95)), 0.018, col, 10); pi["material"] = "Titanio_Natural"; obs.append(pi)
    for o in obs:
        emparentar(o, ref)


def _suave(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def desplegar(tren=0.0, cohetes=0.0, escalera=0.0, casco=None, pozos=True, visibilidad=True):
    """0 guardado … 1 desplegado. Las compuertas del tren abren en el primer 30 %.
    pozos=False: sólo gira piezas (para poner claves cuadro a cuadro sin rehacer los booleanos)."""
    puertas_tren = _suave(0.0, 0.3, tren)
    pata_ = _suave(0.25, 1.0, tren)
    abiertos = set()
    for ob in bpy.data.objects:
        n = ob.name
        if n.endswith("_Munon") and n.startswith("Tren_"):
            ang = ob["guardado"] + (ob["abajo"] - ob["guardado"]) * pata_
            ob.rotation_euler = (0.0, ang, 0.0)
            pis = bpy.data.objects.get(n.replace("_Munon", "_Piston"))
            if pis:
                pis.location = Vector((0, 0, ob["encoge"] * (1 - pata_)))
            bog = bpy.data.objects.get(n.replace("_Munon", "_Bogie"))
            if bog:
                bog.rotation_euler = (0.0, -ang, 0.0)          # el bogie queda nivelado
        elif "_Bisagra" in n:
            if n.startswith("Tren"):
                f = puertas_tren
            elif n.startswith("Cohete"):
                f = cohetes
            else:
                f = escalera
            if ob["eje"] == "x":
                ob.rotation_euler = (ob["abre"] * f, 0.0, 0.0)
            else:
                ob.rotation_euler = (0.0, ob["abre"] * f, 0.0)
                for h in ob.children:                       # peldaños siempre a nivel
                    if "nivela" in h.keys():
                        h.rotation_euler = (0.0, -ob["abre"] * f, 0.0)
            if f > 1e-3:
                abiertos.add(n.split("_Bisagra")[0])
    if not pozos:                     # animación: sólo se mueven las piezas (los pozos ya están cortados)
        return
    visibles = {"Tren": tren > 1e-3, "Cohete": cohetes > 1e-3, "Escalinata": escalera > 1e-3}
    col = bpy.data.collections.get("Tren")
    if col and visibilidad:
        for ob in list(col.all_objects):   # copia: ocultar piezas invalida el recorrido
            if ob.name.endswith("_Corte"):
                continue
            clave = "Tren" if ob.name.startswith("Tren") else ("Cohete" if ob.name.startswith(("Cohete", "Escape_Cohete")) else "Escalinata")
            ob.hide_render = not visibles[clave]
            ob.hide_viewport = not visibles[clave]
    casco = casco or bpy.data.objects.get("Casco")
    if casco is None:
        return
    if casco.get("malla_entera"):      # partir siempre del casco sin cortar
        casco.data = bpy.data.meshes[casco["malla_entera"]]
        del casco["malla_entera"]
    for m in [m for m in casco.modifiers if m.name.startswith("Pozo_")]:
        casco.modifiers.remove(m)
    for nombre in sorted(abiertos):
        ct = bpy.data.objects.get(f"{nombre}_Corte")
        if ct is None:
            continue
        m = casco.modifiers.new(f"Pozo_{nombre}", "BOOLEAN")
        m.operation = "DIFFERENCE"
        m.solver = "EXACT"
        m.use_hole_tolerant = True
        m.object = ct
    if FIJAR:
        fijar_pozos(casco)


def piezas_moviles():
    """Objetos que desplegar() mueve: muñones, pistones, bogies, bisagras y peldaños."""
    out = []
    for ob in bpy.data.objects:
        n = ob.name
        if (n.startswith("Tren_") and n.endswith(("_Munon", "_Piston", "_Bogie"))) or "_Bisagra" in n:
            out.append(ob)
            out += [h for h in ob.children if "nivela" in h.keys()]
    return out


def animar(curva, cohetes=0.0, escalera=0.0):
    """curva: [(cuadro, tren 0…1)]. Corta los pozos con todo abierto y luego pone claves."""
    desplegar(tren=1.0, cohetes=cohetes, escalera=escalera)
    piezas = piezas_moviles()
    for f, k in curva:
        desplegar(tren=k, cohetes=cohetes, escalera=escalera, pozos=False)
        for ob in piezas:
            ob.keyframe_insert("rotation_euler", frame=f)
            ob.keyframe_insert("location", frame=f)


FIJAR = False      # el corto «El viaje» lo enciende: hornea los pozos en cuanto se cortan
CACHE = None       # carpeta donde guardar los cascos ya cortados


def fijar_pozos(casco=None):
    """Hornea los booleanos de los pozos en la malla del casco. Cuando la nave se mueve
    (tráiler), un booleano EXACTO sobre 740 mil vértices se recalcula en cada cuadro."""
    casco = casco or bpy.data.objects.get("Casco")
    if casco is None or not any(m.name.startswith("Pozo_") for m in casco.modifiers):
        return
    viejo = casco.data
    archivo = nuevo = None
    if CACHE:
        import hashlib, os
        cortes = [(m.name, len(m.object.data.vertices), [round(v, 4) for fila in m.object.matrix_local for v in fila])
                  for m in casco.modifiers if m.name.startswith("Pozo_")]
        llave = hashlib.md5(repr((cortes, len(viejo.vertices), len(viejo.polygons))).encode()).hexdigest()[:12]
        os.makedirs(CACHE, exist_ok=True)
        archivo = os.path.join(CACHE, f"casco_{llave}.blend")
        if os.path.exists(archivo):
            with bpy.data.libraries.load(archivo, link=False) as (hay, trae):
                trae.meshes = [n for n in hay.meshes if n.startswith("Corte_Casco")]
            nuevo = trae.meshes[0]
            for i, mat in enumerate(nuevo.materials):      # volver a los materiales de esta escena
                propio = bpy.data.materials.get(mat["origen"]) if mat and "origen" in mat else None
                if propio:
                    nuevo.materials[i] = propio
            print("[pozos] casco de la memoria", llave, flush=True)
    if nuevo is None:
        dg = bpy.context.evaluated_depsgraph_get()
        nuevo = bpy.data.meshes.new_from_object(casco.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        if archivo:
            nuevo.name = "Corte_Casco"
            for mat in nuevo.materials:
                if mat:
                    mat["origen"] = mat.name
            tmp = f"{archivo[:-6]}_{os.getpid()}.blend"
            bpy.data.libraries.write(tmp, {nuevo}, fake_user=True)
            os.replace(tmp, archivo)
    nuevo.name = viejo.name + "_Pozos"
    for m in list(casco.modifiers):
        if m.name.startswith("Pozo_"):
            casco.modifiers.remove(m)
    casco["malla_entera"] = viejo.name
    viejo.use_fake_user = True
    casco.data = nuevo
