# RLR · AURELIA-300 — escapes volumétricos de los motores · Ricardo López Reyero
# Cada modo de vuelo tiene su chorro. El color no es decoración: dice qué se quema.
#   pista / hipersónico: hidrógeno con aire. Llama casi invisible, azul pálido; los
#     diamantes de choque brillan donde el gas se recomprime y se calienta.
#   cohete (Marte): hidrógeno con oxígeno en aire de 6 milibares: pluma ancha y tenue.
#   salida: fusión con mucha agua por perla. Plasma más denso y frío que se recombina:
#     rosa del hidrógeno (H-alfa 656 nm), blanco en el foco.
#   crucero: fusión con perla casi desnuda. Chorro rapidísimo y casi invisible: lo que
#     se ve es el foco y el borde, violeta, que se apaga en pocos cientos de metros.
import math
import numpy as np
import bpy
import materiales as MAT

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

MODOS_AIRE = {
    # R0: radio de salida · kc: crecimiento del núcleo por metro · Lc: decaimiento del núcleo
    # lam: largo de cada celda de choque · x0: primera celda · Ld: decaimiento de diamantes
    "pista": dict(L=34.0, R0=1.18, kc=0.016, Lc=16.0, lam=3.7, x0=0.9, Ld=11.0, Lm=14.0,
                  core=(0.22, 0.36, 1.0), dia=(1.0, 0.66, 0.42), mix=(0.30, 0.42, 1.0),
                  A_core=0.30, A_dia=1.5, A_mix=0.06, rmax=4.2),
    "hipersonico": dict(L=56.0, R0=1.18, kc=0.08, Lc=26.0, lam=11.0, x0=2.0, Ld=16.0, Lm=24.0,
                        core=(0.30, 0.42, 1.0), dia=(0.95, 0.75, 0.62), mix=(0.38, 0.48, 1.0),
                        A_core=0.060, A_dia=0.035, A_mix=0.004, rmax=8.5),
    "cohete": dict(L=48.0, R0=1.18, kc=0.16, Lc=12.0, lam=7.5, x0=1.2, Ld=7.0, Lm=14.0,
                   core=(0.55, 0.62, 1.0), dia=(0.95, 0.88, 1.0), mix=(0.55, 0.62, 1.0),
                   A_core=0.18, A_dia=0.8, A_mix=0.03, rmax=9.0),
}

MODOS_FUSION = {
    # sf: radio del foco · r0, tan: radio inicial y apertura del chorro · L1/L2: decaimientos
    "crucero": dict(L=260.0, sf=0.85, Rc=1.7, r0=0.42, tan=math.tan(math.radians(1.5)), L1=14.0, L2=95.0,
                    fuego=(0.92, 0.88, 1.0), copa=(0.52, 0.40, 1.0), nucleo=(0.74, 0.68, 1.0), vaina=(0.62, 0.40, 1.0),
                    A_f=60.0, A_c=1.0, A_j=0.9, A_s=0.10),
    "salida": dict(L=520.0, sf=1.5, Rc=2.0, r0=1.15, tan=math.tan(math.radians(9.0)), L1=40.0, L2=220.0,
                   fuego=(1.0, 0.90, 0.95), copa=(0.75, 0.45, 1.0), nucleo=(1.0, 0.66, 0.80), vaina=(1.0, 0.30, 0.50),
                   A_f=50.0, A_c=1.5, A_j=0.7, A_s=0.16),
    "reposo": dict(L=40.0, sf=0.55, Rc=1.6, r0=0.4, tan=math.tan(math.radians(4.0)), L1=5.0, L2=18.0,
                   fuego=(0.85, 0.82, 1.0), copa=(0.55, 0.40, 1.0), nucleo=(0.75, 0.70, 1.0), vaina=(0.95, 0.40, 0.85),
                   A_f=6.0, A_c=0.15, A_j=0.15, A_s=0.04),
}


# ------------------------------------------------------------------ mallas dominio
def dominio(nombre, x0, x1, r0, r1, col, n=40, m=24):
    """Cono cerrado en coordenadas locales (+X = aguas abajo)."""
    xs = np.linspace(x0, x1, m)
    rs = np.linspace(r0, r1, m)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = [(float(x), float(r * math.cos(t)), float(r * math.sin(t))) for x, r in zip(xs, rs) for t in a]
    F = []
    for i in range(m - 1):
        for j in range(n):
            p, q = i * n + j, i * n + (j + 1) % n
            F.append((p, q, q + n, p + n))
    c0 = len(V); V.append((float(x0), 0.0, 0.0))
    F += [(c0, (j + 1) % n, j) for j in range(n)]
    c1 = len(V); V.append((float(x1), 0.0, 0.0))
    b = (m - 1) * n
    F += [(c1, b + j, b + (j + 1) % n) for j in range(n)]
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(V, [], F)
    me.update()
    ob = bpy.data.objects.new(nombre, me)
    col.objects.link(ob)
    ob.visible_shadow = False
    try:
        ob.visible_diffuse = True
        ob.visible_glossy = True
    except Exception:
        pass
    return ob


# ------------------------------------------------------------------ ayudantes de nodos
def _escala(N, color, s):
    nd = N.n("ShaderNodeVectorMath", operation="SCALE")
    nd.inputs[0].default_value = color
    N._in(nd.inputs["Scale"], s)
    return nd.outputs[0]


def _suma(N, *vs):
    acc = vs[0]
    for v in vs[1:]:
        nd = N.n("ShaderNodeVectorMath", operation="ADD")
        N._in(nd.inputs[0], acc); N._in(nd.inputs[1], v)
        acc = nd.outputs[0]
    return acc


def _gauss(N, x, w):
    """exp(-(x/w)²)"""
    return N.m("EXPONENT", N.m("MULTIPLY", N.m("POWER", N.m("DIVIDE", x, w), 2.0), -1.0))


def _exp_dec(N, x, L):
    return N.m("EXPONENT", N.m("DIVIDE", N.m("MULTIPLY", x, -1.0), L))


def _salida_vol(N, color, nombre, fuerza):
    em = N.n("ShaderNodeEmission")
    N._in(em.inputs["Color"], color)
    k = N.n("ShaderNodeValue", label="fuerza")
    k.name = "fuerza"
    k.outputs[0].default_value = fuerza
    N._in(em.inputs["Strength"], k.outputs[0])
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(em.outputs[0], out.inputs["Volume"])
    return em


def _local(N):
    tc = N.n("ShaderNodeTexCoord")
    x, y, z = N.sep(tc.outputs["Object"])
    r = N.m("SQRT", N.m("ADD", N.m("MULTIPLY", y, y), N.m("MULTIPLY", z, z)))
    return x, y, z, r


# ------------------------------------------------------------------ materiales
def mat_aire(modo, fuerza=1.0):
    P = MODOS_AIRE[modo]
    mat = bpy.data.materials.new(f"Escape_Aire_{modo}")
    mat.cycles.volume_step_rate = 0.25
    N = MAT.Nodos(mat)
    x, y, z, r = _local(N)
    Rj = N.m("MULTIPLY", N.m("ADD", 1.0, N.m("MULTIPLY", x, P["kc"])), P["R0"])
    u = N.m("DIVIDE", r, Rj)
    entra = N.suave(x, -0.05, 0.5)
    core = N.m("MULTIPLY", N.m("MULTIPLY", N.m("EXPONENT", N.m("MULTIPLY", N.m("POWER", u, 4.0), -1.0)), _exp_dec(N, x, P["Lc"])), entra)
    xc = N.m("SUBTRACT", x, P["x0"])
    hay = N.suave(xc, -0.3, 0.2)
    d = N.m("SUBTRACT", N.m("FRACT", N.m("DIVIDE", N.m("MAXIMUM", xc, 0.0), P["lam"])), 0.5)
    q = N.m("ADD", N.m("ABSOLUTE", N.m("MULTIPLY", d, 2.0)), N.m("DIVIDE", u, 0.9))
    dec = _exp_dec(N, N.m("MAXIMUM", xc, 0.0), P["Ld"])
    rombo = N.m("MULTIPLY", N.m("SUBTRACT", 1.0, N.suave(q, 0.42, 1.0)), N.m("MULTIPLY", dec, hay))
    disco = N.m("MULTIPLY", N.m("MULTIPLY", _gauss(N, N.m("MULTIPLY", d, P["lam"]), 0.22), _gauss(N, u, 0.55)), N.m("MULTIPLY", dec, hay))
    dia = N.m("ADD", N.m("MULTIPLY", rombo, 0.55), disco)
    capa = N.m("MULTIPLY", _gauss(N, N.m("SUBTRACT", r, Rj), N.m("ADD", 0.35, N.m("MULTIPLY", x, 0.06))), N.m("MULTIPLY", _exp_dec(N, x, P["Lm"]), entra))
    color = _suma(N, _escala(N, P["core"], N.m("MULTIPLY", core, P["A_core"])),
                  _escala(N, P["dia"], N.m("MULTIPLY", dia, P["A_dia"])),
                  _escala(N, P["mix"], N.m("MULTIPLY", capa, P["A_mix"])))
    _salida_vol(N, color, mat.name, fuerza)
    return mat


def mat_fusion(modo, fuerza=1.0):
    P = MODOS_FUSION[modo]
    mat = bpy.data.materials.new(f"Escape_Fusion_{modo}")
    mat.cycles.volume_step_rate = 0.2
    N = MAT.Nodos(mat)
    x, y, z, r = _local(N)
    rho = N.m("SQRT", N.m("ADD", N.m("MULTIPLY", x, x), N.m("MULTIPLY", r, r)))
    fuego = _gauss(N, rho, P["sf"])
    halo = N.m("MULTIPLY", _gauss(N, rho, P["sf"] * 2.6), 0.011)    # menos halo: se ven los anillos
    copa = N.m("MULTIPLY", _gauss(N, N.m("SUBTRACT", rho, P["Rc"]), 0.30), N.m("SUBTRACT", 1.0, N.suave(x, -1.6, 0.6)))
    xp = N.m("MAXIMUM", x, 0.0)
    Rj = N.m("ADD", P["r0"], N.m("MULTIPLY", xp, P["tan"]))
    u = N.m("DIVIDE", r, Rj)
    entra = N.suave(x, -0.6, 1.2)
    largo = N.m("ADD", N.m("MULTIPLY", _exp_dec(N, xp, P["L1"]), 0.8), N.m("MULTIPLY", _exp_dec(N, xp, P["L2"]), 0.2))
    largo = N.m("MULTIPLY", largo, N.m("SUBTRACT", 1.0, N.suave(x, P["L"] * 0.55, P["L"] * 0.97)))
    largo = N.m("DIVIDE", N.m("MULTIPLY", largo, P["r0"]), Rj)          # el gas se abre: la misma luz, más repartida
    nucleo = N.m("MULTIPLY", N.m("MULTIPLY", N.m("EXPONENT", N.m("MULTIPLY", N.m("MULTIPLY", u, u), -2.5)), largo), entra)
    vaina = N.m("MULTIPLY", N.m("MULTIPLY", _gauss(N, N.m("SUBTRACT", u, 1.0), 0.45), largo), N.suave(x, 0.0, 3.0))
    color = _suma(N, _escala(N, P["fuego"], N.m("MULTIPLY", N.m("ADD", fuego, halo), P["A_f"])),
                  _escala(N, P["copa"], N.m("MULTIPLY", copa, P["A_c"])),
                  _escala(N, P["nucleo"], N.m("MULTIPLY", nucleo, P["A_j"])),
                  _escala(N, P["vaina"], N.m("MULTIPLY", vaina, P["A_s"])))
    _salida_vol(N, color, mat.name, fuerza)
    return mat


# ------------------------------------------------------------------ armar
def _colocar(ob, empty):
    ob.location = empty.matrix_world.translation
    ob.rotation_euler = (0.0, 0.0, math.pi)        # +X local = -X del mundo (hacia atrás de la nave)


def escapes_aire(modo, fuerza=1.0, col=None):
    col = col or bpy.context.scene.collection
    P = MODOS_AIRE[modo]
    mat = mat_aire(modo, fuerza)
    obs = []
    for e in [o for o in bpy.data.objects if o.name.startswith("Escape_Aire_")]:
        for parte, (a, b, ra, rb) in {"cerca": (-0.2, 9.0, P["R0"] + 0.3, P["R0"] * (1 + P["kc"] * 9) + 1.3),
                                      "lejos": (9.0, P["L"], P["R0"] * (1 + P["kc"] * 9) + 1.3, P["rmax"])}.items():
            ob = dominio(f"Chorro_{e.name}_{parte}", a, b, ra, rb, col)
            ob.data.materials.append(mat)
            _colocar(ob, e)
            obs.append(ob)
    return obs


def escapes_fusion(modo, fuerza=1.0, col=None):
    col = col or bpy.context.scene.collection
    P = MODOS_FUSION[modo]
    mat = mat_fusion(modo, fuerza)
    obs = []
    for e in [o for o in bpy.data.objects if o.name.startswith("Foco_")]:
        R = lambda x: (P["r0"] + max(x, 0.0) * P["tan"]) * 2.3 + 2.4      # el borde del chorro cabe completo
        Rf = max(R(0.0), P["sf"] * 6.4 + 1.0)                                # y el halo del foco también
        # un solo volumen por foco: dos volúmenes con tapas que se tocan dejan una costura
        tramos = {"chorro": (-3.2, P["L"], Rf, R(P["L"]))}
        for parte, (a, b, ra, rb) in tramos.items():
            ob = dominio(f"Chorro_{e.name}_{parte}", a, b, ra, rb, col)
            ob.data.materials.append(mat)
            _colocar(ob, e)
            obs.append(ob)
        # luz real del foco: ilumina la coraza, los anillos y la cola
        ld = bpy.data.lights.new(f"Luz_{e.name}", "POINT")
        ld.energy = 3.0e3 * fuerza * (P["A_f"] / 60.0)
        ld.color = P["fuego"][:3]
        ld.shadow_soft_size = P["sf"]
        lo = bpy.data.objects.new(f"Luz_{e.name}", ld)
        lo.location = e.matrix_world.translation
        col.objects.link(lo)
        obs.append(lo)
    return obs
