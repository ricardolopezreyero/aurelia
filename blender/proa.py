# RLR · AURELIA-300 — la proa vista desde la nave, para el viaje de capitaltorreon.com · Ricardo López Reyero
# blender -b aurelia_alta.blend --python proa.py -- <ancho> <muestras> <salida.exr>
#
# No es una foto: son los «ingredientes» de la proa (color, brillo, rugosidad, normales,
# oclusión y luces propias) vistos desde 1.5 m sobre el casco, delante del Domo. El motor
# del viaje (worker-bot/cliente/viaje.js) la ilumina en cada cuadro con el Sol de verdad,
# la luz que rebota del planeta cercano y la sombra de los eclipses.
#
# Proyección: cámara mirando exactamente hacia adelante (+X), con el horizonte en Y = 0.
# La imagen cubre X ∈ [−XM, XM] e Y ∈ [Y0, Y1] en tangentes (x/z, y/z): el motor sólo
# necesita esos cuatro números para reproyectarla en cualquier pantalla.
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector
import materiales as MAT

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR
A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ANCHO = int(A[0]) if len(A) > 0 else 3600
MUESTRAS = int(A[1]) if len(A) > 1 else 96
SALIDA = A[2] if len(A) > 2 else "/tmp/proa.exr"

CAM = Vector(tuple(float(x) for x in os.environ.get("CAM", "34.5,0,4.9").split(",")))
XM, Y0, Y1 = 0.9, -0.60, -0.12
ALTO = int(round(ANCHO * (Y1 - Y0) / (2 * XM)))


def rugosidad_aov():
    """Cycles no tiene pase de rugosidad: cada material la escribe en un AOV «rugo»."""
    vl = bpy.context.view_layer
    if "rugo" not in [a.name for a in vl.aovs]:
        a = vl.aovs.add(); a.name = "rugo"; a.type = "VALUE"
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        aov = nt.nodes.new("ShaderNodeOutputAOV")
        aov.aov_name = "rugo"
        s = bsdf.inputs["Roughness"]
        if s.is_linked:
            nt.links.new(s.links[0].from_socket, aov.inputs["Value"])
        else:
            aov.inputs["Value"].default_value = s.default_value


def main():
    MAT.asignar(brillo_venas=0.3, ima=12.0)
    sc = bpy.context.scene
    # luces que no son la nave: fuera (sólo queremos sus materiales)
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o)
    w = bpy.data.worlds.new("Negro"); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    w.light_settings.distance = 2.5          # alcance de la oclusión ambiental (m)
    sol = bpy.data.lights.new("Sol", "SUN"); sol.energy = 4.0
    so = bpy.data.objects.new("Sol", sol); sc.collection.objects.link(so)
    so.rotation_euler = Vector((0.3, -0.5, 0.8)).to_track_quat("Z", "Y").to_euler()

    cd = bpy.data.cameras.new("Proa"); cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
    cd.lens = 18.0 / XM; cd.clip_start = 0.05; cd.clip_end = 1000.0
    cd.shift_y = ((Y0 + Y1) / 2) / (2 * XM)
    c = bpy.data.objects.new("Proa", cd); sc.collection.objects.link(c); sc.camera = c
    c.location = CAM
    c.rotation_euler = Vector((1, 0, 0)).to_track_quat("-Z", "Y").to_euler()

    rugosidad_aov()
    vl = bpy.context.view_layer
    vl.use_pass_diffuse_color = True
    vl.use_pass_glossy_color = True
    vl.use_pass_normal = True
    vl.use_pass_ambient_occlusion = True
    vl.use_pass_emit = True

    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"
    sc.cycles.device = "GPU"
    sc.cycles.samples = MUESTRAS
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = ANCHO, ALTO
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.use_compositing = False   # si no, el archivo sólo trae lo que sale del compositor
    try:
        sc.render.image_settings.media_type = "MULTI_LAYER_IMAGE"   # Blender 5
        sc.render.image_settings.file_format = "OPEN_EXR"
    except (AttributeError, TypeError):
        sc.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    sc.render.image_settings.color_depth = "32"
    sc.render.filepath = SALIDA
    bpy.ops.render.render(write_still=True)

    # a numpy: lo empaca en PNG herramientas/proa.py (fuera de Blender)
    import OpenImageIO as oiio
    inp = oiio.ImageInput.open(SALIDA)
    canales = {}                       # Blender 5 guarda cada pase como una parte del EXR
    i = 0
    while inp.seek_subimage(i, 0):
        sp = inp.spec(); px = np.asarray(inp.read_image("float")).reshape(sp.height, sp.width, sp.nchannels)
        for j, n in enumerate(sp.channelnames):
            canales[n.split(".", 1)[1]] = px[:, :, j].astype(np.float32)
        i += 1
    inp.close()
    print("CANALES", sorted(canales))

    def canal(pase, comps):
        return np.stack([canales[pase + "." + k] for k in comps], -1)

    np.savez_compressed(SALIDA.replace(".exr", ".npz"),
                        alfa=canales["Combined.A"],
                        dif=canal("Diffuse Color", "RGB"), bri=canal("Glossy Color", "RGB"),
                        nor=canal("Normal", "XYZ"), ao=canales["Ambient Occlusion.R"],
                        emi=canal("Emission", "RGB"), rugo=canales["rugo.X"],
                        meta=np.array(json.dumps({"XM": XM, "Y0": Y0, "Y1": Y1, "cam": list(CAM)})))
    print("PROA", SALIDA, ANCHO, ALTO)


main()
