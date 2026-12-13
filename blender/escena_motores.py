# RLR · AURELIA-300 — tomas de los motores encendidos · Ricardo López Reyero
# blender -b aurelia_alta.blend --python escena_motores.py -- <toma> <ancho> <muestras> <salida.png>
# Tomas: pista, salida, crucero, cerca, prueba
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector, Matrix
import materiales as MAT
import escena as E
import motores_geo as MG
import escapes as X

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TOMA = A[0] if A else "prueba"
ANCHO = int(A[1]) if len(A) > 1 else 1280
MUESTRAS = int(A[2]) if len(A) > 2 else 64
SALIDA = A[3] if len(A) > 3 else f"/tmp/{TOMA}.png"
env = os.environ.get


def vec(n, d):
    v = env(n)
    return tuple(float(x) for x in v.split(",")) if v else d


def volumen_ajustes():
    sc = bpy.context.scene
    sc.cycles.volume_biased = True
    sc.cycles.volume_step_rate = float(env("PASO", "0.5"))
    sc.cycles.volume_max_steps = 1024
    sc.cycles.volume_bounces = 0


def ocultar_interior():
    """Apaga sólo los bañadores cálidos del Mirador; la cavidad, las cubiertas y los
    sillones se quedan: si la cámara ve el vidrio, ve un interior, no un hueco negro."""
    for o in bpy.data.objects:
        if o.name.startswith("Mirador_Calida"):
            o.hide_render = True


def toma_prueba():
    MAT.asignar(brillo_venas=0.3, ima=3.0)
    ocultar_interior()
    modo_a, modo_f = env("AIRE", "pista"), env("FUS", "crucero")
    if modo_a != "no":
        X.escapes_aire(modo_a, float(env("FA", "1")))
    if modo_f != "no":
        X.escapes_fusion(modo_f, float(env("FF", "1")))
    E.mover_nave()
    E.mundo(0.0)
    E.sol(Vector(vec("SOL", (-0.4, -0.7, 0.55))).normalized(), 4.0)
    c = E.camara(vec("CAM", (-150, -55, 14)), vec("OBJ", (-80, 0, 0)), lente=float(env("LENTE", "35")))
    volumen_ajustes()
    alto = int(ANCHO * 9 / 16)
    E.render(ANCHO, alto, MUESTRAS, SALIDA, exposicion=float(env("EXPO", "0")))


# ------------------------------------------------------------------ despegue: subida sobre el mar al atardecer
def cielo_fisico(elev, azim, altitud=600.0, fuerza=1.0):
    w = bpy.data.worlds.new("Cielo_Fisico")
    bpy.context.scene.world = w
    N = MAT.Nodos(w)
    sky = N.n("ShaderNodeTexSky", sky_type="MULTIPLE_SCATTERING")
    sky.sun_elevation = math.radians(elev)
    sky.sun_rotation = math.radians(azim)
    sky.altitude = altitud
    sky.sun_disc = True
    bg = N.n("ShaderNodeBackground")
    N.nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = fuerza
    out = N.n("ShaderNodeOutputWorld")
    N.nt.links.new(bg.outputs[0], out.inputs[0])
    # dirección del Sol en el mundo (misma convención que el nodo)
    e, a = math.radians(elev), math.radians(azim)
    return Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))


def bruma(N, superficie, color, cerca=1500.0, lejos=38000.0, fuerza=1.0):
    """Mezcla un sombreador con la bruma del horizonte según la distancia a la cámara."""
    cam = N.n("ShaderNodeCameraData")
    k = N.suave(cam.outputs["View Distance"], cerca, lejos)
    em = N.n("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = fuerza
    mx = N.n("ShaderNodeMixShader")
    N._in(mx.inputs[0], N.m("MULTIPLY", k, 0.7))
    N.nt.links.new(superficie, mx.inputs[1])
    N.nt.links.new(em.outputs[0], mx.inputs[2])
    return mx.outputs[0]


def costa(c_pos, mira, dist=24000.0, largo=90000.0, color=(0.05, 0.055, 0.07, 1), bruma_c=(0.62, 0.44, 0.33, 1)):
    """Línea de costa lejana: lomas bajas a ~24 km, perpendiculares a la vista."""
    d = (Vector(mira) - Vector(c_pos)); d.z = 0; d.normalize()
    t = Vector((-d.y, d.x, 0))
    nx, ny = 360, 24
    import random
    random.seed(181218)
    fases = [random.uniform(0, 6.28) for _ in range(6)]
    V, Fc = [], []
    for j in range(ny + 1):
        prof = j / ny * 4000.0
        for i in range(nx + 1):
            u = (i / nx - 0.5) * largo
            h = sum(a * (0.5 + 0.5 * math.sin(u / l + f)) for a, l, f in zip((260, 140, 80, 40, 22, 9), (9000, 4100, 1900, 800, 330, 120), fases))
            h *= min(1.0, prof / 900.0) * (0.55 + 0.45 * math.sin(u / 23000.0 + 1.3) ** 2)
            p = Vector(c_pos) + d * (dist + prof) + t * u
            V.append((p.x, p.y, mira[2] - 700.0 + h - 2.0))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            Fc.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new("Costa"); me.from_pydata(V, [], Fc)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("Costa", me)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("Costa")
    N = MAT.Nodos(mat)
    b = N.n("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = 0.9
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(bruma(N, b.outputs[0], bruma_c, 6000.0, 60000.0, 0.55), out.inputs[0])
    ob.data.materials.append(mat)
    return ob


def mar(z, tam=120000.0, bruma_c=(0.62, 0.44, 0.33, 1)):
    mat = bpy.data.materials.new("Mar")
    N = MAT.Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    ola = N.n("ShaderNodeTexNoise")
    ola.inputs["Scale"].default_value = 0.035
    ola.inputs["Detail"].default_value = 9.0
    ola.inputs["Roughness"].default_value = 0.62
    N.nt.links.new(tc.outputs["Object"], ola.inputs["Vector"])
    bump = N.n("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.4
    N.nt.links.new(ola.outputs["Fac"], bump.inputs["Height"])
    b = N.n("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.004, 0.010, 0.016, 1)
    b.inputs["Roughness"].default_value = 0.10          # el mar no es un espejo del cielo
    b.inputs["IOR"].default_value = 1.33
    N.nt.links.new(bump.outputs[0], b.inputs["Normal"])
    out = N.n("ShaderNodeOutputMaterial")
    if bruma_c:
        N.nt.links.new(bruma(N, b.outputs[0], bruma_c, 5000.0, 70000.0, 0.28), out.inputs[0])
    else:
        N.nt.links.new(b.outputs[0], out.inputs[0])
    me = bpy.data.meshes.new("Mar")
    h = tam / 2
    me.from_pydata([(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("Mar", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def toma_pista():
    MAT.asignar(brillo_venas=0.0, ima=float(env("IMA", "3.0")))
    ocultar_interior()
    MG.tomas(0.0)
    E.winglets(25.0)
    X.escapes_aire("pista", float(env("FA", "1")))
    E.mover_nave(rot_z=float(env("GIRO", "0")), inclinar=-float(env("CABECEO", "13")), alabeo=float(env("ALABEO", "-4")))
    elev, azim = vec("SOLSKY", (1.2, 205.0))
    sd = cielo_fisico(elev, azim, altitud=float(env("ALTURA", "700")), fuerza=float(env("CIELO", "1.0")))
    E.sol(sd, float(env("SOLF", "2.2")))
    bpy.data.objects["Sol"].data.color = (1.0, 0.70, 0.46)
    mar(-float(env("ALTURA", "700")))
    cp, mo = vec("CAM", (-205, -120, -38)), vec("OBJ", (-55, 0, -8))
    if env("COSTA", "1") == "1":
        costa(cp, mo)
    E.camara(cp, mo, lente=float(env("LENTE", "40")))
    volumen_ajustes()
    alto = int(ANCHO * 9 / 16)
    E.render(ANCHO, alto, MUESTRAS, SALIDA, exposicion=float(env("EXPO", "0.0")))


# ------------------------------------------------------------------ salida: la fusión enciende a 110 km, de noche
def aurora(centro, fuerza=1.0):
    """La estela de la fusión sigue el campo magnético hacia abajo y enciende el aire:
    una cortina verde del oxígeno (557.7 nm) entre 100 y 140 km y un velo rojo (630 nm)
    entre 180 y 320 km. A la escala de la Tierra de la escena (1/100), bajo la nave."""
    up = (-Vector(centro)).normalized()
    alt = Vector(centro).length - E.R_T                       # altura de la nave sobre el suelo, en la escena
    t = Vector((-1, 0, 0)); t = (t - t.dot(up) * up).normalized()
    l = up.cross(t)
    km = 1000.0 / E.ESC
    c_suelo = -alt
    a0, a1, b0 = -400.0, 9000.0, 800.0
    caida = a1 * a1 / (2.0 * E.R_T)                              # la Tierra se curva bajo la cortina
    c0, c1 = c_suelo + 95 * km - caida, c_suelo + 330 * km
    me = bpy.data.meshes.new("Aurora")
    V = [(a, bb, c) for a in (a0, a1) for bb in (-b0, b0) for c in (c0, c1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(V, [], F)
    ob = bpy.data.objects.new("Aurora", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = Matrix((t, l, up)).transposed().to_4x4()
    mat = bpy.data.materials.new("Aurora")
    mat.cycles.volume_step_rate = 0.5
    N = MAT.Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    a, bb, c = N.sep(tc.outputs["Object"])
    h = N.m("DIVIDE", N.m("ADD", N.m("SUBTRACT", c, c_suelo), N.m("DIVIDE", N.m("MULTIPLY", a, a), 2.0 * E.R_T)), km)   # altura en km reales
    # pliegues de la cortina: crecen hacia atrás, donde el chorro ya se abrió
    ondas = N.m("ADD", N.m("MULTIPLY", N.m("SINE", N.m("DIVIDE", a, 900.0)), 260.0), N.m("MULTIPLY", N.m("SINE", N.m("DIVIDE", a, 310.0)), 70.0))
    ondas = N.m("MULTIPLY", ondas, N.suave(a, 0.0, 3000.0))
    ancho = N.m("ADD", 14.0, N.m("MULTIPLY", N.m("MAXIMUM", a, 0.0), 0.006))
    lat = N.m("EXPONENT", N.m("MULTIPLY", N.m("POWER", N.m("DIVIDE", N.m("SUBTRACT", bb, ondas), ancho), 2.0), -1.0))
    rn = N.n("ShaderNodeTexNoise", noise_dimensions="2D")
    rn.inputs["Scale"].default_value = 1.0
    rn.inputs["Detail"].default_value = 5.0
    N._in(rn.inputs["Vector"], N.xyz(N.m("DIVIDE", a, 40.0), N.m("DIVIDE", h, 400.0)))
    rayos = N.m("POWER", N.m("ADD", 0.25, N.m("MULTIPLY", rn.outputs["Fac"], 1.2)), 2.0)
    largo = N.m("MULTIPLY", N.m("MULTIPLY", N.suave(a, -300.0, 600.0), N.m("EXPONENT", N.m("DIVIDE", a, -4200.0))), N.m("SUBTRACT", 1.0, N.suave(a, 7000.0, 8900.0)))
    verde_v = N.m("MULTIPLY", N.suave(h, 97.0, 108.0), N.m("EXPONENT", N.m("DIVIDE", N.m("SUBTRACT", h, 108.0), -18.0)))
    verde = N.m("MULTIPLY", N.m("MULTIPLY", N.m("MULTIPLY", verde_v, lat), rayos), largo)
    lat_r = N.m("EXPONENT", N.m("MULTIPLY", N.m("POWER", N.m("DIVIDE", N.m("SUBTRACT", bb, N.m("MULTIPLY", ondas, 0.8)), N.m("MULTIPLY", ancho, 4.0)), 2.0), -1.0))
    rojo_v = N.m("EXPONENT", N.m("MULTIPLY", N.m("POWER", N.m("DIVIDE", N.m("SUBTRACT", h, 230.0), 55.0), 2.0), -1.0))
    rojo = N.m("MULTIPLY", N.m("MULTIPLY", rojo_v, lat_r), largo)
    col = X._suma(N, X._escala(N, (0.16, 1.0, 0.36), N.m("MULTIPLY", verde, 0.026 * fuerza)),
                  X._escala(N, (1.0, 0.06, 0.09), N.m("MULTIPLY", rojo, 0.000035 * fuerza)))
    em = N.n("ShaderNodeEmission")
    N._in(em.inputs["Color"], col)
    em.inputs["Strength"].default_value = 1.0
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(em.outputs[0], out.inputs["Volume"])
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


def toma_salida():
    MAT.asignar(brillo_venas=0.55, ima=float(env("IMA", "4.0")))
    ocultar_interior()
    MG.tomas(1.0)
    E.winglets(0.0)
    X.escapes_fusion("salida", float(env("FF", "1")))
    E.mover_nave(rot_z=float(env("GIRO", "0")), alabeo=float(env("ALABEO", "0")))
    E.mundo(float(env("ESTRELLAS", "0.0")))
    c = E.camara(vec("CAM", (150, -120, 112)), vec("OBJ", (-95, 4, -18)), lente=float(env("LENTE", "30")))
    alto = int(ANCHO * 9 / 16)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = ANCHO, alto
    centro = E.centro_para_limbo(c, float(env("LIMBO", "3.5")), float(env("TILT", "-9")))
    arriba = (-Vector(centro)).normalized()
    f = -c.matrix_world.to_3x3().col[2]
    fh = (f - f.dot(arriba) * arriba).normalized()
    fh = Matrix.Rotation(math.radians(float(env("AZ", "28"))), 3, arriba) @ fh
    delta = math.radians(90.0 - math.degrees(math.asin(E.R_T / (E.R_T + E.ALT))) + float(env("BAJO", "3.0")))
    sol_dir = (fh * math.cos(delta) - arriba * math.sin(delta)).normalized()
    E.sol(sol_dir, 5.5)
    col = E.coleccion("Cielo")
    rot = E.rot_para_lugar(c, centro, *vec("LUGAR", (21.0, -96.0)), *vec("PUNTO", (0.10, -0.30)), psi=float(env("PSI", "0")))
    E.tierra(col, sol_dir, rot=rot, noche=True, centro=centro)
    if env("AURORA", "1") == "1":
        aurora(centro, float(env("FAU", "1")))
    volumen_ajustes()
    E.render(ANCHO, alto, MUESTRAS, SALIDA, exposicion=float(env("EXPO", "0.8")))


# ------------------------------------------------------------------ crucero a 1 g en el espacio profundo
def toma_crucero():
    MAT.asignar(brillo_venas=0.55, ima=float(env("IMA", "3.0")))
    ocultar_interior()
    MG.tomas(1.0)
    E.winglets(0.0)
    X.escapes_fusion("crucero", float(env("FF", "1")))
    E.mover_nave(rot_z=float(env("GIRO", "0")), alabeo=float(env("ALABEO", "0")))
    E.mundo(float(env("ESTRELLAS", "0.022")))         # fondo estelar abajo antes que subir el chorro
    E.sol(Vector(vec("SOL", (0.15, -0.55, 0.62))).normalized(), float(env("SOLF", "3.4")))
    c = E.camara(vec("CAM", (70, -165, 62)), vec("OBJ", (-120, 0, -6)), lente=float(env("LENTE", "28")))
    alto = int(ANCHO * 9 / 16)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = ANCHO, alto
    col = E.coleccion("Cielo")
    mx, my = vec("MARTE", (0.40, 0.30))
    E.marte_en_cuadro(col, c, mx, my, fuerza=30.0)
    volumen_ajustes()
    E.render(ANCHO, alto, MUESTRAS, SALIDA, exposicion=float(env("EXPO", "0.0")))


# ------------------------------------------------------------------ hipersónico: Mach 5.5 a 26 km, cielo casi negro
def toma_hipersonico():
    MAT.asignar(brillo_venas=0.0, ima=float(env("IMA", "3.0")))
    ocultar_interior()
    MG.tomas(0.0)
    E.winglets(25.0)          # aún en atmósfera: mismo instante que el modo «Mach 5.5» del visor
    X.escapes_aire("hipersonico", float(env("FA", "1")))
    E.mover_nave(rot_z=float(env("GIRO", "0")), inclinar=-float(env("CABECEO", "4")), alabeo=float(env("ALABEO", "6")))
    elev, azim = vec("SOLSKY", (24.0, 140.0))
    sd = cielo_fisico(elev, azim, altitud=float(env("ALTURA", "26000")), fuerza=float(env("CIELO", "1.0")))
    E.sol(sd, float(env("SOLF", "4.0")))
    E.camara(vec("CAM", (-150, -105, -46)), vec("OBJ", (-52, 0, -4)), lente=float(env("LENTE", "34")))
    volumen_ajustes()
    alto = int(ANCHO * 9 / 16)
    E.render(ANCHO, alto, MUESTRAS, SALIDA, exposicion=float(env("EXPO", "0.0")))


# ------------------------------------------------------------------ de cerca: el hardware de la cola con luz de sol
def toma_cerca():
    MAT.asignar(brillo_venas=0.0, ima=0.0)
    ocultar_interior()
    MG.tomas(1.0)
    E.winglets(float(env("WING", "0")))
    E.mover_nave(rot_z=float(env("GIRO", "0")))
    E.mundo(float(env("ESTRELLAS", "0.0")))
    E.sol(Vector(vec("SOL", (0.35, -0.80, -0.30))).normalized(), float(env("SOLF", "4.5")))
    # luz de la Tierra desde abajo: azul y suave
    ld = bpy.data.lights.new("Luz_Tierra", "SUN")
    ld.energy = float(env("TIERRAF", "0.5"))
    ld.color = (0.55, 0.70, 1.0)
    ld.angle = math.radians(40.0)
    lo = bpy.data.objects.new("Luz_Tierra", ld)
    lo.rotation_euler = Vector((0.0, 0.25, -1.0)).to_track_quat("Z", "Y").to_euler()   # +Z apunta a la fuente: la Tierra está abajo
    bpy.context.scene.collection.objects.link(lo)
    if env("FUS", "") :
        X.escapes_fusion(env("FUS"), float(env("FF", "1")))
    if env("AIRE", ""):
        X.escapes_aire(env("AIRE"), float(env("FA", "1")))
    E.camara(vec("CAM", (-92, -40, -15)), vec("OBJ", (-58, -8, -0.8)), lente=float(env("LENTE", "40")))
    volumen_ajustes()
    alto = int(ANCHO * 9 / 16)
    E.render(ANCHO, alto, MUESTRAS, SALIDA, exposicion=float(env("EXPO", "0.0")))


if __name__ == "__main__":
    {"prueba": toma_prueba, "pista": toma_pista, "hipersonico": toma_hipersonico, "salida": toma_salida,
     "crucero": toma_crucero, "cerca": toma_cerca}[TOMA]()
