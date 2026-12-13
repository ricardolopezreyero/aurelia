# RLR · AURELIA-300 — tomas animadas del tráiler · Ricardo López Reyero
# blender -b aurelia_alta.blend --python escena_trailer.py -- <toma> <ancho> <muestras> <carpeta/> [cuadros a-b]
# Tomas: despegue (pista al atardecer), entrada (plasma sobre Marte), aterrizaje (en pista, con los cohetes del vientre)
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import materiales as MAT
import escena as E
import escapes as X
import escena_motores as EM
import motores_geo as MG
import tren_geo as TG

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TOMA = A[0] if A else "despegue"
ANCHO = int(A[1]) if len(A) > 1 else 960
MUESTRAS = int(A[2]) if len(A) > 2 else 24
SALIDA = A[3] if len(A) > 3 else f"/tmp/{TOMA}/"
CUADROS = A[4] if len(A) > 4 else ""
FPS = 24
env = os.environ.get
vec = EM.vec


# ------------------------------------------------------------------ comunes
def preparar(cuadros, exposicion=0.0, look="Medium High Contrast"):
    TG.fijar_pozos()                   # los pozos ya cortados, fijos: la nave se mueve sin recalcularlos
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"
    sc.cycles.device = "GPU"
    sc.cycles.samples = MUESTRAS
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    try:
        sc.cycles.denoising_use_gpu = True
    except Exception:
        pass
    sc.cycles.max_bounces = 6
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 6
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.volume_bounces = 0
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    sc.cycles.sample_clamp_indirect = 6.0
    sc.cycles.volume_biased = True
    sc.cycles.volume_step_rate = float(env("PASO", "1.0"))
    sc.cycles.volume_max_steps = 256
    sc.render.resolution_x, sc.render.resolution_y = ANCHO, int(ANCHO * 9 / 16)
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.fps = FPS
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.view_settings.view_transform = "AgX"
    opciones = [e.identifier for e in sc.view_settings.bl_rna.properties["look"].enum_items]
    sc.view_settings.look = next((o for o in opciones if look in o), "None")
    sc.view_settings.exposure = exposicion
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.render.use_persistent_data = True
    sc.frame_start, sc.frame_end = 1, cuadros
    if CUADROS:
        a, b = (int(x) for x in CUADROS.split("-"))
        sc.frame_start, sc.frame_end = a, b
    sc.render.filepath = os.path.join(SALIDA, "c_")
    E.resplandor()


def lanzar():
    sc = bpy.context.scene
    if sc.frame_start == sc.frame_end:
        sc.frame_set(sc.frame_start)
        sc.render.filepath = os.path.join(SALIDA, f"c_{sc.frame_start:04d}.png")
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
    print("RENDER", SALIDA)


def clave(ob, ruta, f, valor, lineal=False):
    setattr(ob, ruta, valor) if not isinstance(valor, (tuple, list)) else setattr(ob, ruta, valor)
    ob.keyframe_insert(ruta, frame=f)
    if lineal and ob.animation_data and ob.animation_data.action:
        _interp(ob, "LINEAR")


def _interp(ob, modo):
    act = ob.animation_data.action
    curvas = []
    try:
        curvas = list(act.fcurves)
    except Exception:
        for capa in getattr(act, "layers", []):
            for tira in capa.strips:
                for cb in tira.channelbags:
                    curvas += list(cb.fcurves)
    for fc in curvas:
        for k in fc.keyframe_points:
            k.interpolation = modo


def plano(nombre, x0, x1, y0, y1, z, mat, cortes=0):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    if cortes:
        m = ob.modifiers.new("Sub", "SUBSURF")
        m.subdivision_type = "SIMPLE"
        m.levels = m.render_levels = cortes
    return ob


def cilindro(nombre, a, b, r, mat, col=None, v=16):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=(b - a).length, location=(a + b) / 2)
    o = bpy.context.active_object
    o.name = nombre
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def bajo_casco(x, y):
    """Altura del vientre en (x, y): un rayo de abajo hacia arriba."""
    dg = bpy.context.evaluated_depsgraph_get()
    ok, p, *_ = bpy.context.scene.ray_cast(dg, Vector((x, y, -60.0)), Vector((0, 0, 1)))
    return p.z if ok else 0.0


def metal(nombre, color=(0.62, 0.63, 0.65), rug=0.28):
    return MAT.principled(nombre, **{"Base Color": (*color, 1), "Metallic": 1.0, "Roughness": rug})[0]


# ------------------------------------------------------------------ tren de pista y cohetes del vientre
def tren(G=None):
    """Triciclo del modelo (tren_geo): nariz y dos principales entre las góndolas,
    compuertas abiertas y pozos recortados en la piel. G se ignora: el suelo sale de la
    altura del vientre (sistemas.ALTURA_VIENTRE)."""
    TG.desplegar(tren=1.0, cohetes=0.0, escalera=0.0)


# seis cohetes en el vientre, dos filas de tres alrededor del centro de masa (x ≈ −18):
# adelante de las góndolas y, atrás, entre ellas
VIENTRE = [(-4.0, -7.0), (-4.0, 0.0), (-4.0, 7.0), (-32.0, -4.0), (-32.0, 0.0), (-32.0, 4.0)]


def mat_chorro_vientre():
    """Chorro de hidrógeno y oxígeno en aire casi vacío: tenue, azulado, con discos de choque."""
    mat = bpy.data.materials.new("Chorro_Vientre")
    N = MAT.Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    x, y, z = N.sep(tc.outputs["Object"])
    d = N.m("SUBTRACT", 0.0, z)                                   # metros desde la tobera, hacia abajo
    r = N.m("SQRT", N.m("ADD", N.m("MULTIPLY", x, x), N.m("MULTIPLY", y, y)))
    radio = N.m("ADD", 1.05, N.m("MULTIPLY", d, 0.30))
    rn = N.m("DIVIDE", r, radio)
    nucleo = N.m("SUBTRACT", 1.0, N.suave(rn, 0.15, 1.0))
    cae = N.m("EXPONENT", N.m("DIVIDE", d, -float(env("LCH", "5.5"))))
    diamante = N.m("ADD", 0.72, N.m("MULTIPLY", 0.28, N.m("COSINE", N.m("MULTIPLY", d, 2.6))))
    t = N.n("ShaderNodeValue"); t.name = "empuje"
    fuerza = N.m("MULTIPLY", N.m("MULTIPLY", N.m("MULTIPLY", nucleo, cae), diamante), N.m("MULTIPLY", t.outputs[0], float(env("FCH", "9.0"))))
    fuerza = N.m("MULTIPLY", fuerza, N.suave(d, 0.0, 0.25))
    col = N.mezcla(N.m("SUBTRACT", 1.0, cae), (0.92, 0.90, 1.0, 1), (0.48, 0.58, 1.0, 1))
    em = N.n("ShaderNodeEmission")
    N._in(em.inputs["Color"], col); N._in(em.inputs["Strength"], fuerza)
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(em.outputs[0], out.inputs["Volume"])
    return mat, t


def cohetes_vientre():
    """Seis campanas hundidas en sus pozos (tren_geo), tapas abiertas; el chorro nace en
    la boca, 35 cm dentro de la piel. Devuelve (valor de empuje, luces)."""
    TG.desplegar(tren=1.0, cohetes=1.0, escalera=0.0)
    m_boca = MAT.principled("Boca_Vientre", **{"Base Color": (0, 0, 0, 1), "Emission Color": (0.75, 0.82, 1.0, 1), "Emission Strength": 30.0})[0]
    m_ch, t = mat_chorro_vientre()
    luces = []
    for e in sorted([o for o in bpy.data.objects if o.name.startswith("Escape_Cohete_")], key=lambda o: o.name):
        p = e.matrix_world.translation
        bpy.ops.mesh.primitive_circle_add(vertices=40, radius=0.52, fill_type="NGON", location=(p.x, p.y, p.z + 1.45))
        bc = bpy.context.active_object; bc.name = "Boca_Vientre"; bc.data.materials.append(m_boca)
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=7.0, depth=16.0, location=(p.x, p.y, p.z - 8.0))
        ch = bpy.context.active_object; ch.name = "Chorro_Vientre"; ch.data.materials.append(m_ch)
        ch.visible_shadow = False
        for v in ch.data.vertices:                                    # el origen en la boca, el chorro hacia abajo
            v.co.z -= 8.0
        ch.location.z += 8.0
        ld = bpy.data.lights.new("Luz_Vientre", "POINT"); ld.color = (0.80, 0.86, 1.0); ld.shadow_soft_size = 2.5
        lo = bpy.data.objects.new("Luz_Vientre", ld); bpy.context.scene.collection.objects.link(lo)
        lo.location = (p.x, p.y, p.z - 3.5)
        luces.append(lo)
    return t, luces


# ------------------------------------------------------------------ escala: en pista, a la altura de los ojos
def figura(nombre, x, y, G, gira=0.0, alto=1.75):
    """Maniquí neutro de 1.75 m (sin rasgos): sólo para leer la escala."""
    m = MAT.principled("Maniqui", **{"Base Color": (0.55, 0.56, 0.58, 1), "Roughness": 0.6})[0]
    k = alto / 1.75
    piezas = []
    for dy in (-0.11, 0.11):
        piezas.append(cilindro(f"{nombre}_Pierna", (x, y + dy, G), (x, y + dy * 0.9, G + 0.86 * k), 0.075 * k, m))
    piezas.append(cilindro(f"{nombre}_Torso", (x, y, G + 0.86 * k), (x, y, G + 1.43 * k), 0.17 * k, m, v=20))
    for dy in (-0.23, 0.23):
        piezas.append(cilindro(f"{nombre}_Brazo", (x, y + dy, G + 1.40 * k), (x + 0.04, y + dy * 1.08, G + 0.82 * k), 0.05 * k, m))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.11 * k, location=(x, y, G + 1.62 * k))
    c = bpy.context.active_object; c.name = f"{nombre}_Cabeza"; c.data.materials.append(m); bpy.ops.object.shade_smooth()
    return piezas + [c]


def vehiculo(nombre, x, y, G, gira=0.0):
    """Vehículo de servicio en tierra de 6.4 × 2.4 × 2.5 m con faro ámbar."""
    blanco = MAT.principled("Vehiculo", **{"Base Color": (0.80, 0.80, 0.78, 1), "Roughness": 0.35, "Coat Weight": 0.5})[0]
    franja = MAT.principled("Vehiculo_Franja", **{"Base Color": (0.80, 0.30, 0.04, 1), "Roughness": 0.4})[0]
    vidrio = MAT.principled("Vehiculo_Vidrio", **{"Base Color": (0.02, 0.025, 0.03, 1), "Roughness": 0.05, "Coat Weight": 1.0})[0]
    llanta = MAT.principled("Llanta", **{"Base Color": (0.018, 0.018, 0.018, 1), "Roughness": 0.78})[0]
    ambar = MAT.principled("Faro_Ambar", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.55, 0.08, 1), "Emission Strength": 40.0})[0]
    vac = bpy.data.objects.new(nombre, None); bpy.context.scene.collection.objects.link(vac)
    vac.location = (x, y, G); vac.rotation_euler = (0, 0, math.radians(gira))
    def caja_(n, c, d, mat, bisel=0.06):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=c)
        o = bpy.context.active_object; o.name = n; o.scale = d
        bpy.ops.object.transform_apply(scale=True)
        bv = o.modifiers.new("Bisel", "BEVEL"); bv.width = bisel; bv.segments = 3
        o.data.materials.append(mat); o.parent = vac
        return o
    caja_(f"{nombre}_Caja", (-0.9, 0, 1.45), (4.4, 2.4, 2.1), blanco)
    caja_(f"{nombre}_Cabina", (2.25, 0, 1.30), (1.9, 2.36, 1.8), blanco, 0.12)
    caja_(f"{nombre}_Parabrisas", (3.21, 0, 1.70), (0.04, 2.1, 0.75), vidrio, 0.01)
    caja_(f"{nombre}_Franja", (-0.9, 0, 0.95), (4.42, 2.42, 0.16), franja, 0.01)
    for dx in (-2.2, 2.2):
        for dy in (-1.08, 1.08):
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.46, depth=0.32, location=(dx, dy, 0.46), rotation=(math.pi / 2, 0, 0))
            w = bpy.context.active_object; w.name = f"{nombre}_Rueda"; w.data.materials.append(llanta); w.parent = vac
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.12, depth=0.16, location=(2.4, 0, 2.30))
    f = bpy.context.active_object; f.name = f"{nombre}_Faro"; f.data.materials.append(ambar); f.parent = vac
    return vac


def mat_concreto():
    """Plataforma de losas de 7.5 × 7.5 m: juntas selladas, tono por losa, manchas de uso."""
    mat = bpy.data.materials.new("Plataforma")
    N = MAT.Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    x, y, z = N.sep(tc.outputs["Object"])
    fx = N.m("SUBTRACT", N.m("FRACT", N.m("DIVIDE", x, 7.5)), 0.5)
    fy = N.m("SUBTRACT", N.m("FRACT", N.m("DIVIDE", y, 7.5)), 0.5)
    d = N.m("MULTIPLY", N.m("SUBTRACT", 0.5, N.m("MAXIMUM", N.m("ABSOLUTE", fx), N.m("ABSOLUTE", fy))), 7.5)
    junta = N.m("SUBTRACT", 1.0, N.suave(d, 0.006, 0.012))
    losa = N.ruido(N.xyz(N.m("FLOOR", N.m("DIVIDE", x, 7.5)), N.m("FLOOR", N.m("DIVIDE", y, 7.5)), 4.0))
    ns = N.n("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 0.05; ns.inputs["Detail"].default_value = 8.0
    N._in(ns.inputs["Vector"], tc.outputs["Object"])
    fino = N.n("ShaderNodeTexNoise"); fino.inputs["Scale"].default_value = 3.0; fino.inputs["Detail"].default_value = 10.0
    N._in(fino.inputs["Vector"], tc.outputs["Object"])
    t = N.m("ADD", N.m("MULTIPLY", N.m("SUBTRACT", losa, 0.5), 0.16), N.m("MULTIPLY", N.m("SUBTRACT", ns.outputs["Fac"], 0.5), 0.7))
    col = N.mezcla(N.m("ADD", 0.5, t), (0.24, 0.235, 0.22, 1), (0.36, 0.35, 0.33, 1))
    col = N.mezcla(N.m("MULTIPLY", junta, 0.8), col, (0.06, 0.06, 0.06, 1))
    b = N.n("ShaderNodeBsdfPrincipled")
    N._in(b.inputs["Base Color"], col)
    N._in(b.inputs["Roughness"], N.m("ADD", 0.82, N.m("MULTIPLY", N.m("SUBTRACT", fino.outputs["Fac"], 0.5), 0.2)))
    bump = N.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    N._in(bump.inputs["Height"], N.m("ADD", N.m("MULTIPLY", fino.outputs["Fac"], 0.3), N.m("MULTIPLY", junta, -1.0)))
    N._in(b.inputs["Normal"], bump.outputs[0])
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(b.outputs[0], out.inputs[0])
    return mat


def toma_escala():
    """Foto fija a 1.65 m del suelo: la nave en su tren, escalinata abajo con el umbral
    encendido, una persona al pie, un vehículo de servicio y calzas en las ruedas."""
    MAT.asignar(brillo_venas=0.0, ima=float(env("IMA", "2.0")))
    cas = bpy.data.materials.get("Casco")
    if cas and "umbral" in cas.node_tree.nodes:
        cas.node_tree.nodes["umbral"].outputs[0].default_value = 1.0
    EM.ocultar_interior()
    MG.tomas(0.0)
    E.winglets(25.0)
    TG.desplegar(tren=1.0, cohetes=0.0, escalera=1.0)
    G = TG.SUELO
    for o in bpy.data.objects:
        if o.name.startswith("Tren_Nariz_Faro") or o.name.startswith("Tren_Nariz_Llanta"):
            pass
    faro = bpy.data.materials.get("Tren_Faro")
    if faro:
        faro.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 25.0
    elev, azim = vec("SOLSKY", (12.0, 140.0))
    sd = EM.cielo_fisico(elev, azim, altitud=2.0, fuerza=float(env("CIELO", "1.0")))
    E.sol(sd, float(env("SOLF", "2.4")))
    bpy.data.objects["Sol"].data.color = (1.0, 0.80, 0.60)
    # plataforma de concreto alrededor y la pista al lado
    plano("Plataforma", -700, 700, -260, 260, G, mat_concreto())
    pista = plano("Pista", -3000, 3000, -46, 46, G + 0.01, mat_pista())
    pista.location.y = -170.0
    luces_pista(G, -3000.0, 100, 60.0, y=44.0, fuerza=float(env("FL", "40")))
    for o in bpy.data.objects:
        if o.name.startswith("Luces_Pista"):
            o.location.y += -170.0
    # persona al pie de la escalinata, otra junto al tren de nariz, vehículo y calzas
    d = next(c for c in TG.SI.COMPUERTAS if c["nombre"] == "Escalinata")
    s_pie = d["s"] + d["hs"] - 2 * d["hs"] * math.cos(TG.math.asin(min(0.98, (TG.zb(d["s"], 0) - G) / (2 * d["hs"]))))
    figura("Persona_1", 60.0 - s_pie + 1.4, 1.9, G)
    figura("Persona_2", 60.0 - 61.5, -6.6, G)
    vehiculo("Servicio", 60.0 - 58.0, -9.5, G, gira=18.0)
    calza = MAT.principled("Calza", **{"Base Color": (0.85, 0.62, 0.05, 1), "Roughness": 0.5})[0]
    for (s_, y_) in ((84.3, 5.2), (87.7, 5.2), (84.3, -5.2), (87.7, -5.2), (26.9, 0.0)):
        for dy in (-0.75, 0.75):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(60.0 - s_, y_ + dy * (1.0 if abs(y_) > 1 else 0.55), G + 0.12))
            c = bpy.context.active_object; c.scale = (0.35, 0.35, 0.24); c.data.materials.append(calza); c.name = "Calza"
    alto = int(ANCHO * 9 / 16)
    c = E.camara(vec("CAM", (-66.0, -56.0, G + 1.65)), vec("OBJ", (10.0, 0.0, G + 6.0)), lente=float(env("LENTE", "30")))
    sc = bpy.context.scene
    preparar(1, exposicion=float(env("EXPO", "-4.0")))
    sc.render.use_motion_blur = False
    sc.cycles.max_bounces = 10; sc.cycles.glossy_bounces = 5
    sc.render.resolution_x, sc.render.resolution_y = ANCHO, alto
    sc.render.image_settings.color_depth = "16"
    sc.render.filepath = SALIDA if SALIDA.endswith(".png") else os.path.join(SALIDA, "escala.png")
    if E.ANIMAR:                       # escena_mov.py: la misma toma, caminando hacia la nave
        return E.ANIMAR(sc)
    bpy.ops.render.render(write_still=True)
    print("RENDER", sc.render.filepath)


# ------------------------------------------------------------------ materiales del suelo
def mat_pista(asfalto=((0.035, 0.035, 0.038, 1), (0.075, 0.072, 0.07, 1)), tierra_c=((0.20, 0.15, 0.09, 1), (0.34, 0.28, 0.17, 1)), pintura_c=(0.75, 0.74, 0.70, 1)):
    mat = bpy.data.materials.new("Pista")
    N = MAT.Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    x, y, z = N.sep(tc.outputs["Object"])
    ay = N.m("ABSOLUTE", y)
    ns = N.n("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 0.08; ns.inputs["Detail"].default_value = 10.0
    N._in(ns.inputs["Vector"], tc.outputs["Object"])
    pista = N.m("SUBTRACT", 1.0, N.suave(ay, 44.0, 46.0))
    # pintura: línea central a trazos, orillas continuas, zona de toque
    centro = N.m("MULTIPLY", N.m("SUBTRACT", 1.0, N.suave(ay, 0.45, 0.6)), N.m("LESS_THAN", N.m("FRACT", N.m("DIVIDE", x, 60.0)), 0.5))
    orilla = N.m("MULTIPLY", N.suave(ay, 41.0, 41.3), N.m("SUBTRACT", 1.0, N.suave(ay, 42.2, 42.5)))
    pintura = N.m("MINIMUM", N.m("ADD", centro, orilla), 1.0)
    asf = N.mezcla(N.m("MULTIPLY", ns.outputs["Fac"], 1.0), *asfalto)
    tierra = N.mezcla(ns.outputs["Fac"], *tierra_c)
    base = N.mezcla(pista, tierra, asf)
    col = N.mezcla(N.m("MULTIPLY", pintura, pista), base, pintura_c)
    b = N.n("ShaderNodeBsdfPrincipled")
    N._in(b.inputs["Base Color"], col)
    N._in(b.inputs["Roughness"], N.m("SUBTRACT", 0.92, N.m("MULTIPLY", pista, 0.22)))
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(b.outputs[0], out.inputs[0])
    return mat


def mat_regolito():
    mat = bpy.data.materials.new("Regolito")
    N = MAT.Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    ns = N.n("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 0.004; ns.inputs["Detail"].default_value = 12.0; ns.inputs["Roughness"].default_value = 0.6
    N._in(ns.inputs["Vector"], tc.outputs["Object"])
    fino = N.n("ShaderNodeTexNoise"); fino.inputs["Scale"].default_value = 0.6; fino.inputs["Detail"].default_value = 8.0
    N._in(fino.inputs["Vector"], tc.outputs["Object"])
    vo = N.n("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = float(env("PIEDRA", "1.4"))
    N._in(vo.inputs["Vector"], tc.outputs["Object"])
    piedra = N.m("SUBTRACT", 1.0, N.suave(vo.outputs["Distance"], 0.05, 0.22))
    col = N.mezcla(ns.outputs["Fac"], (0.36, 0.16, 0.075, 1), (0.58, 0.31, 0.16, 1))
    col = N.mezcla(N.m("MULTIPLY", piedra, 0.35), col, (0.22, 0.12, 0.07, 1))
    b = N.n("ShaderNodeBsdfPrincipled")
    N._in(b.inputs["Base Color"], col)
    b.inputs["Roughness"].default_value = 0.96
    bump = N.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
    N._in(bump.inputs["Height"], N.m("ADD", N.m("MULTIPLY", piedra, 0.6), fino.outputs["Fac"]))
    N._in(b.inputs["Normal"], bump.outputs[0])
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(b.outputs[0], out.inputs[0])
    return mat


# ------------------------------------------------------------------ 1. despegue
def toma_despegue():
    n = int(float(env("SEG", "5.5")) * FPS)
    MAT.asignar(brillo_venas=0.0, ima=float(env("IMA", "3.0")))
    EM.ocultar_interior()
    E.winglets(25.0)
    X.escapes_aire("pista", float(env("FA", "1.15")))
    G = TG.SUELO
    # rueda a 350 km/h, rota y se despega en el último tercio
    v = 97.0 / FPS
    x0 = -float(env("X0", "330"))
    f_rot, f_fin = int(n * float(env("ROTA", "0.50"))), n
    # en cuanto despega, el tren sube: patas primero, compuertas al final
    f_g0 = int(f_rot + (f_fin - f_rot) * float(env("GUARDA", "0.22")))
    curva = [(1, 1.0)] + [(f, 1.0 - (lambda u: u * u * (3 - 2 * u))(min(1.0, (f - f_g0) / max(1, f_fin - f_g0))))
                          for f in range(f_g0, f_fin + 1, 2)]
    TG.animar(curva)
    nave = E.mover_nave()
    for f in range(1, n + 1, 2):
        t = max(0.0, (f - f_rot) / (f_fin - f_rot))
        th = math.radians(9.0) * (3 * t * t - 2 * t * t * t)
        nave.location = (x0 + v * (f - 1) * (1 + 0.15 * (f / n)), 0.0, 62.0 * math.sin(th) * 0.55 + 14.0 * t * t)
        nave.rotation_euler = (0.0, -th, 0.0)
        nave.keyframe_insert("location", frame=f)
        nave.keyframe_insert("rotation_euler", frame=f)
    elev, azim = vec("SOLSKY", (-1.5, 330.0))
    sd = EM.cielo_fisico(elev, azim, altitud=10.0, fuerza=float(env("CIELO", "1.0")))
    E.sol(sd, float(env("SOLF", "2.6")))
    bpy.data.objects["Sol"].data.color = (1.0, 0.72, 0.50)
    plano("Suelo", -6000, 6000, -3000, float(env("COSTA", "380")), G, mat_pista())
    EM.mar(G - 3.0, tam=200000.0)
    if env("LUCES", "1") == "1":
        ml = MAT.principled("Luz_Pista", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.78, 0.45, 1), "Emission Strength": float(env("FL", "60"))})[0]
        for y in (-44.0, 44.0):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.35, location=(-3000.0, y, G + 0.4))
            lz = bpy.context.active_object
            lz.name = "Luces_Pista"
            lz.data.materials.append(ml)
            ar = lz.modifiers.new("Fila", "ARRAY"); ar.count = 100; ar.relative_offset_displace = (0, 0, 0)
            ar.use_relative_offset = False; ar.use_constant_offset = True; ar.constant_offset_displace = (60.0, 0, 0)
            lz.visible_shadow = False
    # la cámara a un lado de la pista, baja, siguiendo a la nave
    c = E.camara(vec("CAM", (30.0, -130.0, G + 3.0)), (0, 0, 0), lente=float(env("LENTE", "32")))
    mira = bpy.data.objects.new("Mira", None)
    bpy.context.scene.collection.objects.link(mira)
    mira.parent = nave
    mira.location = (0.0, 0.0, 2.0)
    tr = c.constraints.new("TRACK_TO")
    tr.target, tr.track_axis, tr.up_axis = mira, "TRACK_NEGATIVE_Z", "UP_Y"
    preparar(n, exposicion=float(env("EXPO", "1.2")))
    EM.volumen_ajustes()
    bpy.context.scene.cycles.volume_step_rate = float(env("PASO", "1.0"))
    lanzar()


# ------------------------------------------------------------------ 2. entrada: plasma bajo el vientre, Marte abajo
def mat_plasma():
    mat = bpy.data.materials.new("Plasma")
    mat.cycles.volume_step_rate = 0.5
    N = MAT.Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    x, y, z = N.sep(tc.outputs["Object"])
    t = N.n("ShaderNodeValue"); t.name = "tiempo"
    ns = N.n("ShaderNodeTexNoise", noise_dimensions="4D"); ns.inputs["Scale"].default_value = 0.09; ns.inputs["Detail"].default_value = 6.0
    N._in(ns.inputs["Vector"], tc.outputs["Object"]); N._in(ns.inputs["W"], t.outputs[0])
    # capa de choque: una lámina delgada bajo el vientre, más caliente en la nariz y en las orillas
    grueso = N.m("ADD", 1.0, N.m("MULTIPLY", N.m("SUBTRACT", 62.0, x), 0.03))
    capa = X._gauss(N, N.m("DIVIDE", N.m("ADD", z, 3.2), grueso), 1.0)
    semi = N.m("MULTIPLY", N.m("SUBTRACT", 62.0, x), 0.47)
    borde = N.m("SUBTRACT", semi, N.m("ABSOLUTE", y))
    dentro = N.suave(borde, -3.0, 2.0)
    orilla = N.m("ADD", 0.6, N.m("MULTIPLY", X._gauss(N, borde, 4.0), 1.2))
    calor = N.m("ADD", 0.3, N.m("MULTIPLY", N.suave(x, -55.0, 58.0), 1.8))
    caja_f = N.m("MULTIPLY", N.suave(x, -63.0, -56.0), N.m("SUBTRACT", 1.0, N.suave(x, 58.0, 63.0)))
    d = N.m("MULTIPLY", N.m("MULTIPLY", N.m("MULTIPLY", N.m("MULTIPLY", capa, dentro), N.m("MULTIPLY", calor, orilla)), caja_f), N.m("ADD", 0.45, ns.outputs["Fac"]))
    col = X._suma(N, X._escala(N, (1.0, 0.36, 0.12), N.m("MULTIPLY", d, 0.55)),
                  X._escala(N, (1.0, 0.75, 0.55), N.m("MULTIPLY", N.m("POWER", d, 3.0), 0.35)))
    em = N.n("ShaderNodeEmission"); N._in(em.inputs["Color"], col); em.inputs["Strength"].default_value = float(env("FP", "0.55"))
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(em.outputs[0], out.inputs["Volume"])
    return mat, t


def mat_estela():
    mat = bpy.data.materials.new("Estela")
    mat.cycles.volume_step_rate = 0.5
    N = MAT.Nodos(mat)
    x, y, z, r = X._local(N)
    t = N.n("ShaderNodeValue"); t.name = "tiempo"
    tc = N.n("ShaderNodeTexCoord")
    ns = N.n("ShaderNodeTexNoise", noise_dimensions="4D"); ns.inputs["Scale"].default_value = 0.02; ns.inputs["Detail"].default_value = 5.0
    N._in(ns.inputs["Vector"], tc.outputs["Object"]); N._in(ns.inputs["W"], t.outputs[0])
    R = N.m("ADD", float(env("ER0", "3.0")), N.m("MULTIPLY", x, float(env("ERK", "0.03"))))
    d = N.m("MULTIPLY", N.m("MULTIPLY", N.m("MULTIPLY", X._gauss(N, N.m("DIVIDE", r, R), 1.0), X._exp_dec(N, x, float(env("LE", "140")))), N.m("ADD", 0.2, ns.outputs["Fac"])), N.m("MULTIPLY", N.suave(x, 0.0, 40.0), N.m("SUBTRACT", 1.0, N.suave(x, 450.0, 880.0))))
    col = X._escala(N, (1.0, 0.42, 0.18), N.m("MULTIPLY", d, 0.06))
    em = N.n("ShaderNodeEmission"); N._in(em.inputs["Color"], col); em.inputs["Strength"].default_value = float(env("FE", "0.35"))
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(em.outputs[0], out.inputs["Volume"])
    return mat, t


def caja(nombre, x0, x1, y0, y1, z0, z1, mat):
    me = bpy.data.meshes.new(nombre)
    V = [(a, b, c) for a in (x0, x1) for b in (y0, y1) for c in (z0, z1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(V, [], F)
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


def toma_entrada():
    n = int(float(env("SEG", "5.0")) * FPS)
    MAT.asignar(brillo_venas=0.25, ima=float(env("IMA", "3.0")))
    EM.ocultar_interior()
    E.winglets(0.0)
    mp, tp = mat_plasma()
    caja("Plasma", -64.0, 64.0, -34.0, 34.0, -16.0, -1.5, mp)
    me, te = mat_estela()
    est = X.dominio("Estela", -2.0, 900.0, 8.0, 60.0, bpy.context.scene.collection, n=32, m=16)
    est.data.materials.append(me)
    est.location = (-60.0, 0.0, -4.0)
    est.rotation_euler = (0.0, math.radians(-30.0), math.pi)       # hacia atrás y arriba, con el viento
    luz = bpy.data.lights.new("Luz_Plasma", "AREA"); luz.energy = float(env("LP", "1.5e5")); luz.size = 90.0
    luz.color = (1.0, 0.45, 0.2)
    lo = bpy.data.objects.new("Luz_Plasma", luz); bpy.context.scene.collection.objects.link(lo)
    lo.location = (0.0, 0.0, -18.0); lo.rotation_euler = (0.0, 0.0, 0.0)
    nave = E.mover_nave(inclinar=-float(env("ATAQUE", "38")), alabeo=float(env("ALABEO", "8")))
    for nodo, k in ((tp, 1.0), (te, 0.6)):
        for f, val in ((1, 0.0), (n, k * n / FPS)):
            nodo.outputs[0].default_value = val
            nodo.outputs[0].keyframe_insert("default_value", frame=f)
    # temblor pequeño de la nave
    for f in range(1, n + 1, 3):
        nave.rotation_euler = (math.radians(float(env("ALABEO", "8")) + 0.25 * math.sin(f * 1.7)),
                               math.radians(-float(env("ATAQUE", "38")) + 0.2 * math.sin(f * 2.3)), 0.0)
        nave.keyframe_insert("rotation_euler", frame=f)
    E.mundo(0.0)
    sol_dir = Vector(vec("SOL", (0.35, -0.35, 0.87))).normalized()
    E.sol(sol_dir, float(env("SOLF", "3.2")))
    # Marte a 1/100: la nave a ~45 km
    R_M = 3_389_500.0 / E.ESC
    alt = float(env("ALT", "1000"))
    centro = Vector((0.0, 0.0, -(R_M + alt)))
    col = E.coleccion("Cielo")
    ob, sm = E.esfera_gn("Marte_Planeta", R_M, col)
    ob.location = centro
    sm.inputs["Material"].default_value = E.material_marte(sol_dir)
    giro = 5000.0 / E.ESC / R_M / FPS * float(env("VEL", "1.0"))       # 5 km/s sobre el suelo
    for f, a in ((1, 0.0), (n, giro * n)):
        ob.rotation_euler = (math.radians(90.0 + float(env("LAT", "-8"))), -a + math.radians(float(env("LON", "0"))), 0.0)
        ob.keyframe_insert("rotation_euler", frame=f)
    _interp(ob, "LINEAR")
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R_M + 600.0, location=centro)
    at = bpy.context.active_object
    at.name = "Atmosfera_Marte"
    for cc in at.users_collection:
        cc.objects.unlink(at)
    col.objects.link(at)
    at.data.materials.append(E.material_atm_marte(centro, R_M))
    at.visible_shadow = False
    c = E.camara(vec("CAM", (-260.0, 190.0, 120.0)), vec("OBJ", (40.0, 0.0, -60.0)), lente=float(env("LENTE", "30")))
    for f, p in ((1, vec("CAM", (-260.0, 190.0, 120.0))), (n, vec("CAM2", (-230.0, 225.0, 110.0)))):
        c.location = p
        c.keyframe_insert("location", frame=f)
    mira = bpy.data.objects.new("Mira", None); bpy.context.scene.collection.objects.link(mira)
    mira.location = vec("OBJ", (40.0, 0.0, -60.0))
    tr = c.constraints.new("TRACK_TO"); tr.target, tr.track_axis, tr.up_axis = mira, "TRACK_NEGATIVE_Z", "UP_Y"
    preparar(n, exposicion=float(env("EXPO", "0.0")))
    lanzar()


# ------------------------------------------------------------------ 3. aterrizaje en pista en Marte
def mat_polvo():
    mat = bpy.data.materials.new("Polvo")
    mat.cycles.volume_step_rate = 0.6
    N = MAT.Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    x, y, z = N.sep(tc.outputs["Object"])
    r = N.m("SQRT", N.m("ADD", N.m("MULTIPLY", x, x), N.m("MULTIPLY", y, y)))
    t = N.n("ShaderNodeValue"); t.name = "fuerza_polvo"
    w = N.n("ShaderNodeValue"); w.name = "tiempo"
    ns = N.n("ShaderNodeTexNoise", noise_dimensions="4D"); ns.inputs["Scale"].default_value = float(env("PSC", "0.07")); ns.inputs["Detail"].default_value = 7.0; ns.inputs["Roughness"].default_value = 0.62
    N._in(ns.inputs["Vector"], tc.outputs["Object"]); N._in(ns.inputs["W"], w.outputs[0])
    alcance = N.m("ADD", 30.0, N.m("MULTIPLY", t.outputs[0], 170.0))
    anillo = N.m("SUBTRACT", 1.0, N.suave(r, N.m("MULTIPLY", alcance, 0.55), alcance))
    alto = N.m("EXPONENT", N.m("DIVIDE", z, N.m("MULTIPLY", N.m("ADD", 3.0, N.m("MULTIPLY", r, 0.05)), -1.0)))
    dens = N.m("MULTIPLY", N.m("MULTIPLY", N.m("MULTIPLY", anillo, alto), N.m("POWER", N.m("MAXIMUM", N.m("SUBTRACT", ns.outputs["Fac"], float(env("PUM", "0.42"))), 0.0), float(env("PPOT", "1.0")))), N.m("MULTIPLY", t.outputs[0], float(env("DP", "2.4"))))
    vs = N.n("ShaderNodeVolumePrincipled")
    vs.inputs["Color"].default_value = (0.78, 0.48, 0.30, 1)
    vs.inputs["Anisotropy"].default_value = 0.35
    N._in(vs.inputs["Density"], dens)
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(vs.outputs[0], out.inputs["Volume"])
    return mat, t, w


def cielo_marte(sol_dir):
    w = bpy.data.worlds.new("Cielo_Marte")
    bpy.context.scene.world = w
    N = MAT.Nodos(w)
    tc = N.n("ShaderNodeTexCoord")
    d = N.v("NORMALIZE", tc.outputs["Generated"])
    _, _, z = N.sep(d)
    alto = N.suave(z, -0.02, 0.55)
    col = N.mezcla(alto, (0.86, 0.60, 0.40, 1), (0.40, 0.25, 0.17, 1))
    # el Sol de Marte tiene un halo azul alrededor
    cosang = N.v("DOT_PRODUCT", d, tuple(sol_dir))
    halo = N.m("POWER", N.m("MAXIMUM", cosang, 0.0), 40.0)
    col = N.mezcla(N.m("MULTIPLY", halo, 0.55), col, (0.62, 0.72, 0.88, 1))
    bg = N.n("ShaderNodeBackground"); N._in(bg.inputs["Color"], col); bg.inputs["Strength"].default_value = float(env("CIELO", "1.1"))
    out = N.n("ShaderNodeOutputWorld")
    N.nt.links.new(bg.outputs[0], out.inputs[0])


def luces_pista(G, x0, n, paso, y=44.0, fuerza=60.0):
    ml = MAT.principled("Luz_Pista", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.78, 0.45, 1), "Emission Strength": fuerza})[0]
    for yy in (-y, y):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.35, location=(x0, yy, G + 0.4))
        lz = bpy.context.active_object
        lz.name = "Luces_Pista"
        lz.data.materials.append(ml)
        ar = lz.modifiers.new("Fila", "ARRAY"); ar.count = n; ar.use_relative_offset = False
        ar.use_constant_offset = True; ar.constant_offset_displace = (paso, 0, 0)
        lz.visible_shadow = False


def colonia(G):
    """La base a lo lejos: domos, tanques y una torre, para dar escala."""
    blanco = MAT.principled("Domo", **{"Base Color": (0.78, 0.74, 0.68, 1), "Roughness": 0.55})[0]
    ventana = MAT.principled("Ventana_Base", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.82, 0.55, 1), "Emission Strength": 6.0})[0]
    for (x, y, r) in ((820.0, 520.0, 34.0), (880.0, 470.0, 20.0), (760.0, 470.0, 16.0), (950.0, 560.0, 26.0)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=(x, y, G))
        d = bpy.context.active_object; d.name = "Domo"; d.data.materials.append(blanco); bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.985, minor_radius=0.5, location=(x, y, G + r * 0.17))
        v = bpy.context.active_object; v.name = "Ventanas"; v.data.materials.append(ventana)
    for k in range(3):
        cilindro("Tanque", (700.0 + k * 16, 600.0, G), (700.0 + k * 16, 600.0, G + 22.0), 6.0, blanco)
    cilindro("Torre", (640.0, 380.0, G), (640.0, 380.0, G + 48.0), 2.2, blanco)


def toma_aterrizaje():
    """En pista, en Marte: los últimos segundos antes de tocar. Vuela casi plana a 50 m/s
    (180 km/h), bajando 1.2 m/s, sostenida por los seis cohetes del vientre; toca con el
    tren principal, baja la nariz, apaga y frena. (motor_logica.py, 5a.)"""
    n = int(float(env("SEG", "6.0")) * FPS)
    MAT.asignar(brillo_venas=0.0, ima=float(env("IMA", "2.0")))
    EM.ocultar_interior()
    E.winglets(25.0)
    G = TG.SUELO
    tren(G)
    empuje, luces = cohetes_vientre()
    nave = E.mover_nave()
    v, baja = 50.0 / FPS, 1.2 / FPS
    f_toque = int(n * float(env("TOQUE", "0.62")))
    cab = math.radians(1.6)
    x_toque = 0.0
    for f in range(1, n + 1):
        if f <= f_toque:
            x = x_toque - v * (f_toque - f)
            th = cab
            z = 26.0 * math.sin(cab) + baja * (f_toque - f) + 0.05 * math.sin(f * 0.37)
        else:
            u = (f - f_toque) / FPS
            x = x_toque + 50.0 * u - 0.5 * 1.5 * u * u
            k = min(1.0, (f - f_toque) / 20.0)
            th = cab * (1 - k * k * (3 - 2 * k))
            z = 26.0 * math.sin(th)
        nave.location = (x, 0.0, z)
        nave.rotation_euler = (0.0, -th, 0.0)
        nave.keyframe_insert("location", frame=f)
        nave.keyframe_insert("rotation_euler", frame=f)
    # empuje: sostiene hasta tocar, luego se apaga en medio segundo
    lf = float(env("LF", "6e4"))
    for f, val in ((1, 1.0), (f_toque, 1.0), (f_toque + 12, 0.0), (n, 0.0)):
        empuje.outputs[0].default_value = val; empuje.outputs[0].keyframe_insert("default_value", frame=f)
        for lo in luces:
            lo.data.energy = lf * val; lo.data.keyframe_insert("energy", frame=f)
    sol_dir = Vector(vec("SOL", (-0.35, -0.80, 0.42))).normalized()
    cielo_marte(sol_dir)
    E.sol(sol_dir, float(env("SOLF", "2.6")))
    bpy.data.objects["Sol"].data.color = (1.0, 0.93, 0.84)
    # pista de regolito sinterizado y suelo marciano alrededor, con lomas a lo lejos
    plano("Pista_Marte", -3000, 3000, -60, 60, G + 0.02, mat_pista(asfalto=((0.10, 0.065, 0.05, 1), (0.16, 0.105, 0.08, 1)),
                                                                   tierra_c=((0.36, 0.16, 0.075, 1), (0.52, 0.27, 0.14, 1)),
                                                                   pintura_c=(0.62, 0.52, 0.42, 1)))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=240, y_subdivisions=240, size=12000.0, location=(0, 0, G - 0.05))
    suelo = bpy.context.active_object
    suelo.name = "Suelo_Marte"
    suelo.data.materials.append(mat_regolito())
    vg = suelo.vertex_groups.new(name="lejos")
    for vv in suelo.data.vertices:
        w = min(max((abs(vv.co.y) - 1200.0) / 1800.0, 0.0), 1.0)
        vg.add([vv.index], w * w * (3 - 2 * w), "REPLACE")
    tx = bpy.data.textures.new("Relieve", "CLOUDS"); tx.noise_scale = 420.0
    dm = suelo.modifiers.new("Relieve", "DISPLACE"); dm.texture = tx; dm.strength = float(env("LOMAS", "160")); dm.mid_level = 0.0
    dm.texture_coords = "OBJECT"; dm.vertex_group = "lejos"
    bpy.ops.object.shade_smooth()
    luces_pista(G, -3000.0, 100, 60.0, y=58.0, fuerza=float(env("FL", "40")))
    colonia(G)
    # polvo que levantan los chorros: viaja con la nave y se queda atrás
    mpv, tpv, wpv = mat_polvo()
    polvo = caja("Polvo", -260, 260, -260, 260, -2.0, 60.0, mpv)
    polvo.scale = (1.6, 1.0, 1.0)
    for f in (1, f_toque, n):
        u = (f - f_toque) / FPS
        xn = x_toque - 50.0 * (f_toque - f) / FPS if f <= f_toque else x_toque + 50.0 * u
        polvo.location = (xn - float(env("POLVO_ATRAS", "45")), 0.0, G)
        polvo.keyframe_insert("location", frame=f)
    for f, val in ((1, 0.18), (f_toque, 0.30), (f_toque + 14, 0.34), (n, 0.26)):
        tpv.outputs[0].default_value = val; tpv.outputs[0].keyframe_insert("default_value", frame=f)
    for f, val in ((1, 0.0), (n, 1.8)):
        wpv.outputs[0].default_value = val; wpv.outputs[0].keyframe_insert("default_value", frame=f)
    # cámara a ras del suelo, a un lado de la pista, siguiendo a la nave
    c = E.camara(vec("CAM", (40.0, -112.0, G + 1.6)), (0, 0, 0), lente=float(env("LENTE", "26")))
    mira = bpy.data.objects.new("Mira", None); bpy.context.scene.collection.objects.link(mira)
    mira.parent = nave
    mira.location = vec("MIRA", (-8.0, 0.0, 4.0))
    tr = c.constraints.new("TRACK_TO"); tr.target, tr.track_axis, tr.up_axis = mira, "TRACK_NEGATIVE_Z", "UP_Y"
    preparar(n, exposicion=float(env("EXPO", "0.0")))
    lanzar()


if __name__ == "__main__":
    os.makedirs(SALIDA if not SALIDA.endswith(".png") else os.path.dirname(SALIDA) or ".", exist_ok=True)
    {"despegue": toma_despegue, "entrada": toma_entrada, "aterrizaje": toma_aterrizaje, "escala": toma_escala}[TOMA]()
