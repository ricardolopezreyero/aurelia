# RLR · AURELIA-300 — fotos de estudio de la maqueta impresa · Ricardo López Reyero
# Uso: blender -b aurelia_impresion.blend --python maqueta_render.py -- toma ancho muestras salida.png
#   toma: maqueta (en su base, tres cuartos) · cerca (cola: nombre, emblema y puerto) · motores (góndolas, toberas y anillos)
import sys, os, math
import bpy
from mathutils import Vector, Matrix

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR
A = sys.argv[sys.argv.index("--") + 1:]
TOMA, ANCHO, MUESTRAS, SALIDA = A[0], int(A[1]), int(A[2]), A[3]


def pla(nombre, color, rough=0.48, sss=0.0):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.45
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.9, 0.8, 0.6)
        b.inputs["Subsurface Scale"].default_value = 0.6
    return m


def luz(nombre, pos, mira, energia, tam, color=(1, 1, 1)):
    ld = bpy.data.lights.new(nombre, "AREA")
    ld.shape = "RECTANGLE"; ld.size = tam[0]; ld.size_y = tam[1]
    ld.energy = energia; ld.color = color
    ob = bpy.data.objects.new(nombre, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = pos
    d = (Vector(mira) - Vector(pos)).normalized()
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def main():
    sc = bpy.context.scene
    nave = bpy.data.objects["AURELIA_Maqueta"]
    base = bpy.data.objects["Base"]
    nave.data.materials.clear(); base.data.materials.clear()
    nave.data.materials.append(pla("PLA_Blanco", (0.78, 0.77, 0.74, 1), 0.46, 0.08))
    base.data.materials.append(pla("PLA_Grafito", (0.022, 0.023, 0.026, 1), 0.52))
    for p in nave.data.polygons:
        p.use_smooth = False
    M4 = Matrix(nave["exhibir"])
    nave.matrix_world = M4
    # mesa y fondo continuo de estudio
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 0))
    mesa = bpy.context.active_object
    mm = pla("Mesa", (0.055, 0.052, 0.050, 1), 0.62)
    mesa.data.materials.append(mm)
    w = bpy.data.worlds.new("Estudio"); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.006, 0.006, 0.007, 1)
    # luces: caja suave principal, contraluz y relleno cálido
    luz("Principal", (-260, -320, 420), (0, 0, 70), 2.6e6, (260, 180))
    luz("Contra", (300, 380, 260), (0, 0, 80), 1.6e6, (240, 60), (0.92, 0.96, 1.0))
    luz("Relleno", (420, -260, 120), (0, 0, 60), 3.5e5, (200, 200), (1.0, 0.93, 0.85))
    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam); sc.camera = cam
    if TOMA == "maqueta":
        pos = tuple(float(v) for v in os.environ.get("POS", "260,-380,560").split(","))
        mira = tuple(float(v) for v in os.environ.get("MIRA", "22,0,62").split(","))
        lente, alto = float(os.environ.get("LENTE", "70")), 0.62
    elif TOMA == "cerca":
        # con las góndolas la nave apoya 5.6 mm más abajo en la cama y la cola creció 4 mm
        p = M4 @ Vector((-65, 2, 21.0))
        pos, mira, lente, alto = tuple(M4 @ Vector((-46, -62, 118))), tuple(p), 70, 0.62
    else:
        # desde atrás y un poco abajo: las bocas de las toberas, los anillos y sus pilones
        p = M4 @ Vector((-106, 0, 4))
        pos, mira, lente, alto = tuple(M4 @ Vector((-215, -98, -12))), tuple(p), 66, 0.62
    cam.location = pos
    cam.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = lente
    cam_d.dof.use_dof = TOMA != "maqueta"
    cam_d.dof.focus_distance = (Vector(mira) - Vector(pos)).length
    cam_d.dof.aperture_fstop = 8.0
    cam_d.clip_start = 1; cam_d.clip_end = 10000
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device = os.environ.get("DISPOSITIVO", "GPU")   # CPU sólo para probar encuadres
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type = "METAL"; pr.get_devices()
        for d in pr.devices:
            d.use = True
    except Exception:
        pass
    sc.cycles.samples = MUESTRAS
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    r.resolution_x = ANCHO; r.resolution_y = int(ANCHO * alto)
    r.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    r.image_settings.file_format = "PNG"; r.image_settings.color_depth = "16"
    r.filepath = os.path.abspath(SALIDA)
    bpy.ops.render.render(write_still=True)
    print("RENDER", SALIDA)


main()
