# RLR · AURELIA-300 — escenas fotorrealistas (Cycles) · Ricardo López Reyero
# blender -b aurelia_alta.blend --python escena.py -- <toma> <ancho> <muestras> <salida.png>
# Tomas: heroe, noche, planta, perfil, vientre, nariz, domo, cola, marte
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector, Euler, Matrix
import materiales as MAT

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR
TEX = MAT.TEX
A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TOMA = A[0] if len(A) > 0 else "heroe"
ANCHO = int(A[1]) if len(A) > 1 else 1280
MUESTRAS = int(A[2]) if len(A) > 2 else 128
SALIDA = A[3] if len(A) > 3 else f"/tmp/{TOMA}.png"
ANIMAR = None                  # gancho: si se pone, render() anima en vez de una foto fija
ESC = 100.0                     # la Tierra va a 1/100 (misma imagen, sin errores de precisión)
R_T = 6_371_000.0 / ESC
ALT = 400_000.0 / ESC           # órbita baja: 400 km


def coleccion(nombre):
    c = bpy.data.collections.get(nombre) or bpy.data.collections.new(nombre)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def esfera_punto(nombre, radio, col):
    """Esfera perfecta: un solo punto de nube de puntos (Cycles la traza analítica)."""
    pc = bpy.data.pointclouds.new(nombre)
    pc.points.add(1) if hasattr(pc.points, "add") else None
    try:
        pc.points[0].co = (0, 0, 0)
        pc.points[0].radius = radio
    except Exception:
        pos = pc.attributes["position"]
        pos.data[0].vector = (0, 0, 0)
        pc.attributes["radius"].data[0].value = radio
    ob = bpy.data.objects.new(nombre, pc)
    col.objects.link(ob)
    return ob


def esfera_gn(nombre, radio, col):
    """Plan B: esfera perfecta vía Geometry Nodes (un punto con radio)."""
    me = bpy.data.meshes.new(nombre)
    ob = bpy.data.objects.new(nombre, me)
    col.objects.link(ob)
    ng = bpy.data.node_groups.new(nombre + "_gn", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    pts = ng.nodes.new("GeometryNodePoints")
    pts.inputs["Count"].default_value = 1
    pts.inputs["Radius"].default_value = radio
    setm = ng.nodes.new("GeometryNodeSetMaterial")
    out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(pts.outputs[0], setm.inputs[0])
    ng.links.new(setm.outputs[0], out.inputs[0])
    mod = ob.modifiers.new("esfera", "NODES")
    mod.node_group = ng
    return ob, setm


def material_tierra(sol_dir, noche=False):
    mat = bpy.data.materials.new("Tierra")
    N = MAT.Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    p = N.v("NORMALIZE", tc.outputs["Object"])
    P = N.sep(p)
    lon = N.m("ARCTAN2", P[1], P[0])
    lat = N.m("ARCSINE", P[2])
    u = N.m("ADD", 0.5, N.m("DIVIDE", lon, 2 * math.pi))
    v = N.m("ADD", 0.5, N.m("DIVIDE", lat, math.pi))
    uv = N.xyz(u, v)
    dia = MAT.tex_img(N, MAT.imagen("tierra_dia", "tex-tierra-dic-8k.jpg", False), uv, "Cubic", "REPEAT")
    noc = MAT.tex_img(N, MAT.imagen("tierra_noche", "tex-tierra-noche-8k.jpg", False), uv, "Cubic", "REPEAT")
    mar = MAT.tex_img(N, MAT.imagen("tierra_mar", "tex-tierra-mar-4k.png"), uv, "Linear", "REPEAT")
    # el mar oscuro y brillante (destello del Sol), la tierra mate
    agua = mar.outputs["Color"]
    col = N.mezcla(N.m("MULTIPLY", agua, 0.35), dia.outputs["Color"], N.mezcla(0.6, dia.outputs["Color"], (0.004, 0.012, 0.03, 1)))
    bsdf = N.n("ShaderNodeBsdfPrincipled")
    N._in(bsdf.inputs["Base Color"], col)
    N._in(bsdf.inputs["Roughness"], N.mezf(agua, 0.92, 0.28))
    bsdf.inputs["Specular IOR Level"].default_value = 0.5
    # luces de las ciudades solo del lado de noche
    geo = N.n("ShaderNodeNewGeometry")
    luzsol = N.v("DOT_PRODUCT", geo.outputs["Normal"], tuple(sol_dir))
    lado_noche = N.suave(N.m("MULTIPLY", luzsol, -1.0), -0.02, 0.12)
    ciudades = N.m("POWER", N.n("ShaderNodeRGBToBW").outputs[0], 1.0)
    bw = N.nt.nodes[-1]
    N._in(bw.inputs[0], noc.outputs["Color"])
    N._in(bsdf.inputs["Emission Color"], N.mezcla(0.0, (1.0, 0.62, 0.28, 1), (1, 0.62, 0.28, 1)))
    N._in(bsdf.inputs["Emission Strength"], N.m("MULTIPLY", N.m("MULTIPLY", N.m("POWER", bw.outputs[0], 1.6), lado_noche), 3.5 if noche else 1.2))
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(bsdf.outputs[0], out.inputs[0])
    return mat


def material_nubes():
    mat = bpy.data.materials.new("Nubes")
    N = MAT.Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    P = N.sep(N.v("NORMALIZE", tc.outputs["Object"]))
    u = N.m("ADD", 0.5, N.m("DIVIDE", N.m("ARCTAN2", P[1], P[0]), 2 * math.pi))
    v = N.m("ADD", 0.5, N.m("DIVIDE", N.m("ARCSINE", P[2]), math.pi))
    nb = MAT.tex_img(N, MAT.imagen("tierra_nubes", "tex-tierra-nubes-4k.jpg"), N.xyz(u, v), "Cubic", "REPEAT")
    bw = N.n("ShaderNodeRGBToBW")
    N._in(bw.inputs[0], nb.outputs["Color"])
    alfa = N.suave(bw.outputs[0], 0.08, 0.85)
    dif = N.n("ShaderNodeBsdfPrincipled")
    dif.inputs["Base Color"].default_value = (0.92, 0.93, 0.95, 1)
    dif.inputs["Roughness"].default_value = 1.0
    tr = N.n("ShaderNodeBsdfTransparent")
    mx = N.n("ShaderNodeMixShader")
    N._in(mx.inputs[0], alfa)
    N.nt.links.new(tr.outputs[0], mx.inputs[1])
    N.nt.links.new(dif.outputs[0], mx.inputs[2])
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(mx.outputs[0], out.inputs[0])
    return mat


def material_atmosfera(centro):
    """Dispersión de Rayleigh (azul) y Mie (bruma) con densidad exponencial real,
    escalada 1/100: altura de escala 8 km → 80 m; coeficientes ×100."""
    mat = bpy.data.materials.new("Atmosfera")
    N = MAT.Nodos(mat)
    geo = N.n("ShaderNodeNewGeometry")
    h = N.m("SUBTRACT", N.v("DISTANCE", geo.outputs["Position"], tuple(centro)), R_T)
    h = N.m("MAXIMUM", h, 0.0)
    rho_r = N.m("EXPONENT", N.m("DIVIDE", h, -80.0))
    rho_m = N.m("EXPONENT", N.m("DIVIDE", h, -12.0))
    ray = N.n("ShaderNodeVolumeScatter")
    ray.inputs["Color"].default_value = (5.8 / 33.1, 13.5 / 33.1, 1.0, 1)
    N._in(ray.inputs["Density"], N.m("MULTIPLY", rho_r, 33.1e-6 * ESC))
    ray.inputs["Anisotropy"].default_value = 0.0
    mie = N.n("ShaderNodeVolumeScatter")
    mie.inputs["Color"].default_value = (1, 1, 1, 1)
    N._in(mie.inputs["Density"], N.m("MULTIPLY", rho_m, 4.0e-6 * ESC))
    mie.inputs["Anisotropy"].default_value = 0.76
    oz = N.n("ShaderNodeVolumeAbsorption")
    oz.inputs["Color"].default_value = (0.65, 0.88, 1.0, 1)
    N._in(oz.inputs["Density"], N.m("MULTIPLY", N.m("EXPONENT", N.m("MULTIPLY", N.m("POWER", N.m("DIVIDE", N.m("SUBTRACT", h, 250.0), 150.0), 2.0), -1.0)), 1.2e-6 * ESC))
    ad = N.n("ShaderNodeAddShader")
    N.nt.links.new(ray.outputs[0], ad.inputs[0]); N.nt.links.new(mie.outputs[0], ad.inputs[1])
    ad2 = N.n("ShaderNodeAddShader")
    N.nt.links.new(ad.outputs[0], ad2.inputs[0]); N.nt.links.new(oz.outputs[0], ad2.inputs[1])
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(ad2.outputs[0], out.inputs["Volume"])
    return mat


def centro_para_limbo(cam, limbo_grados=4.0, giro_grados=0.0, nave=(0, 0, 0)):
    """Centro de la Tierra tal que, visto desde la cámara, el limbo quede
    limbo_grados por debajo del centro del cuadro (y girado giro_grados).
    La nave queda siempre a 400 km de altura (1/100)."""
    bpy.context.view_layer.update()
    M = cam.matrix_world.to_3x3()
    f = (-M.col[2]).normalized(); r = M.col[0].normalized()
    C = cam.matrix_world.translation - Vector(nave)
    D = R_T + ALT
    for _ in range(4):
        alfa = math.asin(min(0.9999, (R_T + 600.0) / D))
        n = Matrix.Rotation(-(alfa + math.radians(limbo_grados)), 3, r) @ f
        n = (Matrix.Rotation(math.radians(giro_grados), 3, f) @ n).normalized()
        cn = C.dot(n)
        D = -cn + math.sqrt(max(0.0, cn * cn - C.length_squared + (R_T + ALT) ** 2))
    return cam.matrix_world.translation + n * D


def rot_para_lugar(cam, centro, lat, lon, fx, fy, psi=0.0):
    """Gira la Tierra para que el lugar (lat, lon) quede en el punto (fx, fy) del cuadro,
    con el norte hacia arriba del cuadro (más psi grados)."""
    bpy.context.view_layer.update()
    cd = cam.data; sc = bpy.context.scene
    asp = sc.render.resolution_y / sc.render.resolution_x
    M = cam.matrix_world.to_3x3()
    o = cam.matrix_world.translation
    d = (M @ Vector((fx * cd.sensor_width / cd.lens, fy * cd.sensor_width / cd.lens * asp, -1.0))).normalized()
    c = Vector(centro)
    oc = o - c
    b = oc.dot(d); disc = b * b - (oc.length_squared - R_T * R_T)
    t = -b - math.sqrt(max(disc, 0.0))
    h = ((o + d * t) - c).normalized()
    la, lo = math.radians(lat), math.radians(lon)
    g = Vector((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)))
    n_o = Vector((-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)))
    up = M.col[1]
    n_w = (up - up.dot(h) * h).normalized()
    n_w = Matrix.Rotation(math.radians(psi), 3, h) @ n_w
    O = Matrix((g, n_o, g.cross(n_o))).transposed()
    W = Matrix((h, n_w, h.cross(n_w))).transposed()
    return (W @ O.transposed()).to_euler()


def tierra(col, sol_dir, rot=(0, 0, 0), noche=False, centro=None):
    centro = Vector(centro) if centro is not None else Vector((0, 0, -(R_T + ALT)))
    ob, sm = esfera_gn("Tierra", R_T, col)
    ob.location = centro
    ob.rotation_euler = rot
    sm.inputs["Material"].default_value = material_tierra(sol_dir, noche)
    nb, sm2 = esfera_gn("Nubes", R_T + 90.0, col)
    nb.location = centro
    nb.rotation_euler = rot
    sm2.inputs["Material"].default_value = material_nubes()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=512, ring_count=256, radius=R_T + 1000.0, location=centro)
    at = bpy.context.active_object
    at.name = "Atmosfera"
    for c in at.users_collection:
        c.objects.unlink(at)
    col.objects.link(at)
    at.data.materials.append(material_atmosfera(centro))
    at.visible_shadow = False
    return ob


def marte(col, direccion, dist=60000.0, radio=16.0, fuerza=60.0):
    mat, N, b = MAT.principled("Marte_Punto", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.38, 0.18, 1), "Emission Strength": fuerza})
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radio, location=Vector(direccion).normalized() * dist)
    o = bpy.context.active_object
    o.name = "Marte"
    for c in o.users_collection:
        c.objects.unlink(o)
    col.objects.link(o)
    o.data.materials.append(mat)
    o.visible_shadow = False
    return o


def marte_en_cuadro(col, cam, fx, fy, fuerza=40.0, dist=60000.0):
    """Coloca a Marte en un punto del cuadro (fx, fy en -0.5..0.5)."""
    cd = cam.data
    sc = bpy.context.scene
    asp = sc.render.resolution_y / sc.render.resolution_x
    d = Vector((fx * cd.sensor_width / cd.lens, fy * cd.sensor_width / cd.lens * asp, -1.0))
    bpy.context.view_layer.update()
    direc = (cam.matrix_world.to_3x3() @ d).normalized()
    o = marte(col, tuple(direc), dist=dist, fuerza=fuerza)
    o.location = cam.matrix_world.translation + direc * dist
    return o


def mundo(estrellas=0.0):
    w = bpy.data.worlds.new("Espacio")
    bpy.context.scene.world = w
    N = MAT.Nodos(w)
    out = N.n("ShaderNodeOutputWorld")
    bg = N.n("ShaderNodeBackground")
    if estrellas > 0:
        tc = N.n("ShaderNodeTexCoord")
        img = MAT.imagen("via_lactea", "via-lactea-8k.jpg", False)
        env = N.n("ShaderNodeTexEnvironment", image=img, interpolation="Cubic")
        N.nt.links.new(tc.outputs["Generated"], env.inputs[0])
        N.nt.links.new(env.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = estrellas
    else:
        bg.inputs[0].default_value = (0, 0, 0, 1)
        bg.inputs[1].default_value = 0
    N.nt.links.new(bg.outputs[0], out.inputs[0])
    return w


def sol(direccion, fuerza=6.0):
    d = bpy.data.lights.new("Sol", "SUN")
    d.energy = fuerza
    d.angle = math.radians(0.53)
    d.color = (1.0, 0.985, 0.96)
    o = bpy.data.objects.new("Sol", d)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Vector(direccion).to_track_quat("Z", "Y").to_euler()
    return o


def camara(pos, objetivo, lente=50.0, orto=None, rodar=0.0):
    cd = bpy.data.cameras.new("Camara")
    cd.sensor_width = 36.0
    cd.clip_start = 0.5
    cd.clip_end = 400000.0
    c = bpy.data.objects.new("Camara", cd)
    bpy.context.scene.collection.objects.link(c)
    bpy.context.scene.camera = c
    c.location = pos
    q = (Vector(objetivo) - Vector(pos)).to_track_quat("-Z", "Y")
    c.rotation_euler = q.to_euler()
    if rodar:
        c.rotation_euler.rotate_axis("Z", math.radians(rodar))
    if orto:
        cd.type = "ORTHO"; cd.ortho_scale = orto
    else:
        cd.lens = lente
    return c


def render(ancho, alto, muestras, salida, exposicion=0.0, look="Medium High Contrast", ruido=0.006, transparente=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"
    sc.cycles.device = "GPU"
    sc.cycles.samples = muestras
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = ruido
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    try:
        sc.cycles.denoising_use_gpu = True
    except Exception:
        pass
    sc.cycles.max_bounces = 12
    sc.cycles.glossy_bounces = 6
    sc.cycles.transmission_bounces = 12
    sc.cycles.transparent_max_bounces = 24
    sc.cycles.volume_bounces = 2
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    sc.cycles.sample_clamp_indirect = 8.0
    sc.render.resolution_x, sc.render.resolution_y = ancho, alto
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparente
    try:
        sc.view_settings.view_transform = "AgX"
        opciones = [e.identifier for e in sc.view_settings.bl_rna.properties["look"].enum_items]
        elegido = next((o for o in opciones if look in o), "None")
        sc.view_settings.look = elegido
    except Exception as e:
        print("vista", e)
    sc.view_settings.exposure = exposicion
    if "_lineal" in salida:
        # radiancia lineal ÷ 2 en sRGB de 8 bits: el visor la multiplica por 2 y la
        # pasa por el mismo mapeo de tonos que la nave
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGB"
        sc.render.image_settings.color_depth = "8"
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.view_settings.exposure = -1.0
        sc.render.dither_intensity = 1.0
    elif salida.lower().endswith(".hdr"):
        sc.render.image_settings.file_format = "HDR"
        sc.render.image_settings.color_mode = "RGB"
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
    else:
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGBA" if transparente else "RGB"
        sc.render.image_settings.color_depth = "16"
    sc.render.filepath = salida
    resplandor()
    if ANIMAR:                       # escena_mov.py: la misma toma, en movimiento
        return ANIMAR(sc)
    bpy.ops.render.render(write_still=True)
    print("RENDER", salida)


def resplandor():
    """Bloom suave para la ranura del IMA, las luces de navegación y la línea aurora."""
    sc = bpy.context.scene
    try:
        ng = bpy.data.node_groups.new("Composicion", "CompositorNodeTree")
        sc.compositing_node_group = ng
        ri = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        try:
            gl.inputs["Type"].default_value = "Bloom"
        except Exception:
            try:
                gl.glare_type = "BLOOM"
            except Exception:
                pass
        # la mitad de fuerza que antes y umbral más alto: el destello no tapa la forma
        for nombre, val in (("Threshold", float(os.environ.get("BLOOM_UMBRAL", "1.6"))), ("Size", 0.5),
                            ("Strength", float(os.environ.get("BLOOM", "0.18"))), ("Smoothness", 0.4), ("Quality", "High")):
            try:
                gl.inputs[nombre].default_value = val
            except Exception:
                pass
        out = ng.nodes.new("NodeGroupOutput")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        ng.links.new(ri.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs[0], out.inputs[0])
        sc.render.use_compositing = True
    except Exception as e:
        print("sin bloom:", e)


def mover_nave(rot_z=0.0, inclinar=0.0, alabeo=0.0, loc=(0, 0, 0)):
    """Agrupa la nave bajo un vacío para orientarla en la escena."""
    vacio = bpy.data.objects.new("Aurelia", None)
    bpy.context.scene.collection.objects.link(vacio)
    for o in bpy.data.objects:
        if o is not vacio and o.type in ("MESH", "LIGHT", "EMPTY") and o.name != "Sol" and o.name not in ("Atmosfera", "Marte") and not o.name.startswith(("Tierra", "Nubes", "Marte_", "Atmosfera_")) and o.parent is None:
            o.parent = vacio
    vacio.rotation_euler = (math.radians(alabeo), math.radians(inclinar), math.radians(rot_z))
    vacio.location = loc
    return vacio


def winglets(grados):
    for n, sg in (("Winglet_Izq", 1), ("Winglet_Der", -1)):
        o = bpy.data.objects.get(n)
        if o:
            o.rotation_euler = (math.radians(grados) * sg, 0, 0)
    # el labio flexible de la charnela se curva con ellos
    for n in ("Charnela_Labio_Izq", "Charnela_Labio_Der"):
        o = bpy.data.objects.get(n)
        if o and o.data.shape_keys:
            o.data.shape_keys.key_blocks["plegado"].value = max(0.0, min(1.0, grados / 25.0))


def girar_sol(v, grados=None):
    """Giro de la luz alrededor de la vertical para que el reflejo cruce los paños."""
    g = float(os.environ.get("GIRO_SOL", "20")) if grados is None else grados
    return (Matrix.Rotation(math.radians(g), 3, "Z") @ Vector(v)).normalized()


# ============================================================================ tomas
def _env_vec(nombre, defecto):
    v = os.environ.get(nombre)
    return tuple(float(x) for x in v.split(",")) if v else defecto


def toma_heroe(noche=False):
    """Órbita baja, tres cuartos de frente y un poco desde arriba; el limbo azul
    de la Tierra detrás y Marte como un punto rojo (como pide el prompt maestro)."""
    sd = _env_vec("SOL", None)
    sol_dir = (Vector(sd).normalized() if sd else girar_sol((-0.55, -0.45, 0.62))) if not noche else Vector((0.25, 0.9, -0.36)).normalized()
    MAT.asignar(brillo_venas=0.45 if noche else 0.3, ima=34.0 if noche else 12.0)
    mover_nave(rot_z=float(os.environ.get("GIRO", "0")), alabeo=float(os.environ.get("ALABEO", "0")))
    col = coleccion("Cielo")
    mundo(0.0)
    lente = float(os.environ.get("LENTE", "50"))
    c = camara(_env_vec("CAM", (150, -112, 128)), _env_vec("OBJ", (-6, 2, -4)), lente=lente,
               rodar=float(os.environ.get("RODAR", "0")))
    # portada: la nave corrida a la derecha para dejar aire al título
    c.data.shift_x = float(os.environ.get("SHIFTX", "0"))
    alto = int(ANCHO * 9 / 16)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = ANCHO, alto
    centro = centro_para_limbo(c, float(os.environ.get("LIMBO", "3.5")), float(os.environ.get("TILT", "-9")))
    if noche:
        # el Sol unos grados bajo el horizonte: la nave en la sombra de la Tierra
        # y el limbo encendido por el amanecer orbital
        arriba = (-Vector(centro)).normalized()
        f = -c.matrix_world.to_3x3().col[2]
        fh = (f - f.dot(arriba) * arriba).normalized()
        fh = Matrix.Rotation(math.radians(float(os.environ.get("AZ", "28"))), 3, arriba) @ fh
        delta = math.radians(90.0 - math.degrees(math.asin(R_T / (R_T + ALT))) + float(os.environ.get("BAJO", "3.0")))
        sol_dir = (fh * math.cos(delta) - arriba * math.sin(delta)).normalized()
    sol(sol_dir, 5.5)
    rot = rot_para_lugar(c, centro, *_env_vec("LUGAR", (25.5, -111.0)), *_env_vec("PUNTO", (0.24, -0.34)),
                         psi=float(os.environ.get("PSI", "0")))
    tierra(col, sol_dir, rot=rot, noche=noche, centro=centro)
    mx, my = _env_vec("MARTE", (-0.39, 0.36))
    marte_en_cuadro(col, c, mx, my, fuerza=40.0 if not noche else 25.0)
    render(ANCHO, alto, MUESTRAS, SALIDA, exposicion=0.0 if not noche else float(os.environ.get("EXPO", "0.8")))


def material_marte(sol_dir):
    mat = bpy.data.materials.new("Marte")
    N = MAT.Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    P = N.sep(N.v("NORMALIZE", tc.outputs["Object"]))
    u = N.m("ADD", 0.5, N.m("DIVIDE", N.m("ARCTAN2", P[1], P[0]), 2 * math.pi))
    v = N.m("ADD", 0.5, N.m("DIVIDE", N.m("ARCSINE", P[2]), math.pi))
    tx = MAT.tex_img(N, MAT.imagen("marte_tex", "tex-marte.jpg", False), N.xyz(u, v), "Cubic", "REPEAT")
    # detalle fino que la textura de 2K no alcanza: polvo y cráteres suaves
    ns = N.n("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 180.0; ns.inputs["Detail"].default_value = 12.0
    N._in(ns.inputs["Vector"], tc.outputs["Object"])
    col = N.mezcla(N.m("MULTIPLY", N.m("SUBTRACT", ns.outputs["Fac"], 0.5), 0.22), tx.outputs["Color"], (0.0, 0.0, 0.0, 1))
    bsdf = N.n("ShaderNodeBsdfPrincipled")
    N._in(bsdf.inputs["Base Color"], tx.outputs["Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    bump = N.n("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.15
    bw = N.n("ShaderNodeRGBToBW"); N._in(bw.inputs[0], tx.outputs["Color"])
    N._in(bump.inputs["Height"], N.m("ADD", bw.outputs[0], N.m("MULTIPLY", ns.outputs["Fac"], 0.2)))
    N._in(bsdf.inputs["Normal"], bump.outputs[0])
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(bsdf.outputs[0], out.inputs[0])
    return mat


def material_atm_marte(centro, R):
    mat = bpy.data.materials.new("Atm_Marte")
    N = MAT.Nodos(mat)
    geo = N.n("ShaderNodeNewGeometry")
    h = N.m("MAXIMUM", N.m("SUBTRACT", N.v("DISTANCE", geo.outputs["Position"], tuple(centro)), R), 0.0)
    rho = N.m("EXPONENT", N.m("DIVIDE", h, -110.0))          # altura de escala 11 km → 110 m
    sc_ = N.n("ShaderNodeVolumeScatter")
    sc_.inputs["Color"].default_value = (1.0, 0.62, 0.42, 1)
    sc_.inputs["Anisotropy"].default_value = 0.6
    N._in(sc_.inputs["Density"], N.m("MULTIPLY", rho, 0.0009))
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(sc_.outputs[0], out.inputs["Volume"])
    return mat


def toma_marte():
    """Llegada a Marte: la nave en órbita alta, Marte gibboso detrás."""
    R_M = 3_389_500.0 / ESC
    # tres cuartos trasero con 90 mm desde más lejos: la punta se separa del limbo y los
    # anillos de fusión quedan al frente (no la misma cámara de 50 mm que la Tierra)
    sol_dir = Vector(_env_vec("SOL", (0.30, -0.78, 0.55))).normalized()
    MAT.asignar(brillo_venas=0.3, ima=12.0)
    mover_nave(rot_z=float(os.environ.get("GIRO", "0")), alabeo=float(os.environ.get("ALABEO", "0")))
    col = coleccion("Cielo")
    mundo(0.0)
    sol(sol_dir, 5.0)
    c = camara(_env_vec("CAM", (-262, -205, 150)), _env_vec("OBJ", (4, 2, -3)), lente=float(os.environ.get("LENTE", "90")),
               rodar=float(os.environ.get("RODAR", "0")))
    # portada: la nave corrida a la derecha para dejar aire al título
    c.data.shift_x = float(os.environ.get("SHIFTX", "0"))
    alto = int(ANCHO * 9 / 16)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = ANCHO, alto
    bpy.context.view_layer.update()
    fx, fy = _env_vec("PUNTO", (0.27, -0.33))
    cd = c.data
    d = (c.matrix_world.to_3x3() @ Vector((fx * cd.sensor_width / cd.lens, fy * cd.sensor_width / cd.lens * alto / ANCHO, -1.0))).normalized()
    dist = float(os.environ.get("DIST", "420000"))
    centro = c.matrix_world.translation + d * dist
    ob, sm = esfera_gn("Marte_Planeta", R_M, col)
    ob.location = centro
    # Valles Marineris al centro de la cara iluminada, el norte arriba
    h = (c.matrix_world.translation - centro).normalized()
    h = (h + 0.45 * sol_dir).normalized()
    lat, lon = (math.radians(a) for a in _env_vec("LUGAR", (-12.0, -66.0)))
    g = Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))
    n_o = Vector((-math.sin(lat) * math.cos(lon), -math.sin(lat) * math.sin(lon), math.cos(lat)))
    up = c.matrix_world.to_3x3().col[1]
    n_w = (up - up.dot(h) * h).normalized()
    O = Matrix((g, n_o, g.cross(n_o))).transposed()
    W = Matrix((h, n_w, h.cross(n_w))).transposed()
    ob.rotation_euler = (W @ O.transposed()).to_euler()
    sm.inputs["Material"].default_value = material_marte(sol_dir)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R_M + 600.0, location=centro)
    at = bpy.context.active_object
    at.name = "Atmosfera_Marte"
    for cc in at.users_collection:
        cc.objects.unlink(at)
    col.objects.link(at)
    at.data.materials.append(material_atm_marte(centro, R_M))
    at.visible_shadow = False
    render(ANCHO, alto, MUESTRAS, SALIDA)


def toma_pano():
    """Panorama equirectangular desde la nave (sin la nave) para el visor web:
    la Tierra abajo, Marte como un punto, el espacio negro. Centro del cuadro = nariz (+X)."""
    for o in list(bpy.data.objects):
        if o.type in ("MESH", "LIGHT", "EMPTY") and o.name != "Sol":
            bpy.data.objects.remove(o)
    sol_dir = Vector(_env_vec("SOL", (-0.55, -0.45, 0.62))).normalized()
    col = coleccion("Cielo")
    mundo(0.0)
    sol(sol_dir, 5.5)
    centro = Vector((0, 0, -(R_T + ALT)))
    # el golfo de California bajo la nave, el norte hacia la nariz
    lat, lon = (math.radians(a) for a in _env_vec("LUGAR", (24.0, -110.0)))
    g = Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))
    n_o = Vector((-math.sin(lat) * math.cos(lon), -math.sin(lat) * math.sin(lon), math.cos(lat)))
    h = Vector((0, 0, 1)); n_w = Vector((1, 0, 0))
    O = Matrix((g, n_o, g.cross(n_o))).transposed()
    W = Matrix((h, n_w, h.cross(n_w))).transposed()
    tierra(col, sol_dir, rot=(W @ O.transposed()).to_euler(), centro=centro)
    marte(col, tuple(Vector((-0.62, 0.55, 0.22)).normalized()), fuerza=40.0)
    cd = bpy.data.cameras.new("Pano")
    cd.type = "PANO"
    try:
        cd.panorama_type = "EQUIRECTANGULAR"
    except Exception:
        cd.cycles.panorama_type = "EQUIRECTANGULAR"
    cd.clip_start = 0.5; cd.clip_end = 400000.0
    c = bpy.data.objects.new("Pano", cd)
    bpy.context.scene.collection.objects.link(c)
    bpy.context.scene.camera = c
    c.location = (0, 0, 0)
    c.rotation_euler = (math.radians(90), 0, math.radians(-90))
    alto = ANCHO // 2
    ext = os.path.splitext(SALIDA)[1].lower()
    sc = bpy.context.scene
    render(ANCHO, alto, MUESTRAS, SALIDA, look="Medium High Contrast")


def toma_ortho(vista):
    MAT.asignar(brillo_venas=0.25, ima=18.0)
    mundo(0.0)
    w = bpy.context.scene.world
    # estudio neutro: cielo gris muy oscuro y una luz principal suave
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.012, 0.013, 0.016, 1); bg.inputs[1].default_value = 1.0
    sol(Vector((0.35, -0.45, 0.82)).normalized(), 4.5)
    if vista == "planta":
        c = camara((0, 0, 400), (0, 0, 0), orto=126)
        c.rotation_euler = (0, 0, 0)
        alto = int(ANCHO * 0.56)
    elif vista == "perfil":
        c = camara((0, -400, 4.5), (0, 0, 4.5), orto=126); alto = int(ANCHO * 0.28)
    elif vista == "vientre":
        sol(Vector((0.3, -0.4, -0.86)).normalized(), 4.0)
        c = camara((0, 0, -400), (0, 0, 0), orto=126)
        c.rotation_euler = (math.pi, 0, 0)
        alto = int(ANCHO * 0.56)
    render(ANCHO, alto, MUESTRAS, SALIDA, look="Base Contrast", transparente=True)


def sol_para_destello(cam_pos, objeto="Nariz_Gema", elev=0.42):
    """Dirección del Sol para que una faceta de la gema refleje el disco solar
    exactamente hacia la cámara (el destello del brillante)."""
    ob = bpy.data.objects[objeto]
    mw = ob.matrix_world
    mejor, sd = 9.0, None
    for p in ob.data.polygons:
        if p.material_index != 0 or p.center.x > 60.0 - 0.45:
            continue                       # el destello va en una faceta, nunca sobre el remate
        c = mw @ p.center
        n = (mw.to_3x3() @ p.normal).normalized()
        v = (c - Vector(cam_pos)).normalized()
        if v.dot(n) >= -0.05:
            continue
        r = v - 2 * v.dot(n) * n
        if r.z < 0.12:
            continue
        err = abs(r.z - elev) + 0.3 * max(0.0, r.x) + 0.6 * max(0.0, r.y + 0.15)
        if err < mejor:
            mejor, sd = err, r.normalized()
    return sd


def toma_detalle(cual):
    sol_dir = girar_sol((0.55, -0.62, 0.56))
    cams = {"nariz": ((63.5, -8.5, 3.2), (56.0, 0.0, 0.7), 45, 5.5),
            "domo": ((50.0, -22.0, 16.0), (24.0, 0.0, 3.6), 60, 2.5),
            "cola": ((-102.0, -34.0, 9.0), (-56.0, 0.0, 1.2), 45, 3.0),
            "puerto": ((-31.0, -21.5, 33.0), (-31.0, 0.5, 8.6), 36, 3.0)}
    pos, obj, lente, limbo = cams[cual]
    if os.environ.get("CAM"):
        pos, obj = _env_vec("CAM", None), _env_vec("OBJ", None)
        lente = float(os.environ.get("LENTE", lente))
    if cual == "nariz":
        sol_dir = sol_para_destello(pos) or sol_dir
        print("SOL nariz", tuple(round(x, 3) for x in sol_dir))
    elif cual == "cola":
        sol_dir = girar_sol((-0.55, -0.7, 0.45))
        winglets(float(os.environ.get("ALAS", "0")))
        if bpy.data.objects["Casco"].data.shape_keys and "alabeo" in bpy.data.objects["Casco"].data.shape_keys.key_blocks:
            bpy.data.objects["Casco"].data.shape_keys.key_blocks["alabeo"].value = float(os.environ.get("ALABEO_EL", "0.6"))
    elif cual == "puerto":
        sol_dir = girar_sol((-0.10, 0.62, 0.70), float(os.environ.get("GIRO_SOL", "-18")))
    MAT.asignar(brillo_venas=0.10 if cual == "puerto" else 0.3, ima=2.5 if cual == "cola" else 12.0)
    col = coleccion("Cielo")
    mundo(0.0)
    sol(sol_dir, 5.5)
    alto = int(ANCHO * 9 / 16)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = ANCHO, alto
    c = camara(pos, obj, lente=lente)
    centro = centro_para_limbo(c, float(os.environ.get("LIMBO", limbo)), float(os.environ.get("TILT", "-6")))
    rot = rot_para_lugar(c, centro, *_env_vec("LUGAR", (22.0, -108.0)), *_env_vec("PUNTO", (0.1, -0.42)))
    tierra(col, sol_dir, rot=rot, centro=centro)
    if os.environ.get("DIAG"):
        exec(open(os.environ["DIAG_PY"]).read())
    render(ANCHO, alto, MUESTRAS, SALIDA)


if __name__ == "__main__":
    if TOMA in ("heroe", "noche"):
        toma_heroe(TOMA == "noche")
    elif TOMA == "marte":
        toma_marte()
    elif TOMA == "pano":
        toma_pano()
    elif TOMA in ("planta", "perfil", "vientre"):
        toma_ortho(TOMA)
    else:
        toma_detalle(TOMA)
