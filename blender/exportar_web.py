# RLR · AURELIA-300 — exporta el modelo para el visor web (GLB con Draco)
# Ricardo López Reyero · blender -b aurelia_web.blend --python exportar_web.py -- ../sitio/modelo/aurelia.glb
import bpy, sys, os, json
import numpy as np

_RLR = "Ricardo López Reyero"
salida = sys.argv[sys.argv.index("--") + 1]

# fuera luces y cámaras: el visor pone las suyas
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"):
        bpy.data.objects.remove(o)

# atributo por vértice "_cara" (1 arriba, 0 abajo, 2 borde de salida) a partir del de cara
for nombre in ("Casco", "Winglet_Izq", "Winglet_Der"):
    me = bpy.data.objects[nombre].data
    fa = np.zeros(len(me.polygons), np.float32)
    me.attributes["cara"].data.foreach_get("value", fa)
    acc = np.zeros(len(me.vertices)); cnt = np.zeros(len(me.vertices))
    for p in me.polygons:
        v = fa[p.index]
        for vi in p.vertices:
            if v >= 2:
                acc[vi] += 20.0; cnt[vi] += 10.0
            else:
                acc[vi] += v; cnt[vi] += 1
    val = (acc / np.maximum(cnt, 1)).astype(np.float32)
    a = me.attributes.new("_cara", "FLOAT", "POINT")
    a.data.foreach_set("value", val)
    me.attributes.remove(me.attributes["cara"])

# la ranura del IMA: posición a lo largo de los 40 m (-1 … 1)
me = bpy.data.objects["IMA_Ranura"].data
t = np.zeros(len(me.vertices), np.float32)
me.attributes["tramo"].data.foreach_get("value", t)
a = me.attributes.new("_tramo", "FLOAT", "POINT"); a.data.foreach_set("value", t)

# pivotes de los winglets (para que el sombreador conozca su planta sin rotar)
piv = {o.name: list(o.location) for o in bpy.data.objects if o.name.startswith("Winglet")}
with open(os.path.join(os.path.dirname(salida), "pivotes.json"), "w") as fh:
    json.dump(piv, fh)

bpy.ops.export_scene.gltf(
    filepath=salida, export_format="GLB", export_yup=True,
    export_texcoords=False, export_normals=True, export_attributes=True,
    export_materials="NONE", export_lights=False, export_cameras=False,
    export_apply=True,
    export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
    export_draco_position_quantization=16, export_draco_normal_quantization=12,
    export_draco_generic_quantization=8,
    export_extras=False)
print("GLB", salida, os.path.getsize(salida))
