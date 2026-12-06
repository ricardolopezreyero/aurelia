# RLR · vistas rápidas de revisión (Workbench) · Ricardo López Reyero
# blender -b aurelia_media.blend --python vista_rapida.py -- carpeta_salida
import bpy, sys, math, os
from mathutils import Vector

out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp"
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "SINGLE"
sc.display.shading.single_color = (0.85, 0.85, 0.82)
sc.display.shading.show_cavity = True
sc.display.shading.show_shadows = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.render.film_transparent = False
sc.world = sc.world or bpy.data.worlds.new("W")
for o in bpy.data.objects:
    if o.name.startswith("Mirador"):
        o.hide_render = True

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam


def mirar(pos, objetivo=(0, 0, 3), orto=None, lente=50):
    cam.location = pos
    d = Vector(objetivo) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if orto:
        cam_d.type = "ORTHO"; cam_d.ortho_scale = orto
    else:
        cam_d.type = "PERSP"; cam_d.lens = lente


vistas = {
    "planta": dict(pos=(0, 0, 300), objetivo=(0, 0, 0), orto=128),
    "perfil": dict(pos=(0, -300, 4), objetivo=(0, 0, 4), orto=128),
    "vientre": dict(pos=(0, 0.01, -300), objetivo=(0, 0, 0), orto=128),
    "frente": dict(pos=(300, 0, 4), objetivo=(0, 0, 4), orto=70),
    "tres_cuartos": dict(pos=(150, -120, 70), objetivo=(-4, 0, 3), lente=50),
    "cola": dict(pos=(-140, 70, 40), objetivo=(-30, 0, 2), lente=50),
    "nariz": dict(pos=(70, -14, 8), objetivo=(55, 0, 1.0), lente=50),
}
sel = sys.argv[sys.argv.index("--") + 2:] if "--" in sys.argv else []
for nombre, v in vistas.items():
    if sel and nombre not in sel:
        continue
    if nombre == "planta":
        cam_d.type = "ORTHO"; cam.location = (0, 0, 300); cam.rotation_euler = (0, 0, 0); cam_d.ortho_scale = 128
    else:
        mirar(v["pos"], v["objetivo"], v.get("orto"), v.get("lente", 50))
    sc.render.filepath = os.path.join(out, f"{nombre}.png")
    bpy.ops.render.render(write_still=True)
print("LISTO", out)
