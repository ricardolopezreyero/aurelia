# RLR · AURELIA-300 — exporta el modelo para el visor web (GLB con Draco)
# Ricardo López Reyero · blender -b aurelia_web.blend --python exportar_web.py -- ../sitio/modelo/aurelia.glb
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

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
# ángulo con que cada rampa sella su toma (grados, giro sobre la bisagra delantera)
piv["_rampas"] = {o.name: float(o["cerrada"]) for o in bpy.data.objects if o.name.startswith("Rampa_") and "cerrada" in o.keys()}
with open(os.path.join(os.path.dirname(salida), "pivotes.json"), "w") as fh:
    json.dump(piv, fh)

# la punta de la gema: el remate de UHTC va en su propia malla (otro material en el visor)
g = bpy.data.objects.get("Nariz_Gema")
if g is not None and len(g.data.materials) == 0 and any(p.material_index == 1 for p in g.data.polygons):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(g.data)
    quitar = [f for f in bm.faces if f.material_index == 1]
    V = {}; caras = []
    for f in quitar:
        caras.append([V.setdefault(v.index, len(V)) for v in f.verts])
    bm.verts.ensure_lookup_table()
    co = [None] * len(V)
    for vi, k in V.items():
        co[k] = tuple(bm.verts[vi].co)
    bmesh.ops.delete(bm, geom=quitar, context="FACES_ONLY")
    bm.to_mesh(g.data); bm.free()
    me = bpy.data.meshes.new("Nariz_Remate"); me.from_pydata(co, [], caras)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    r = bpy.data.objects.new("Nariz_Remate", me); r.matrix_world = g.matrix_world.copy()
    g.users_collection[0].objects.link(r)

# las formas clave del casco (alabeo de elevones) no viajan; la del labio de la charnela sí
for o in bpy.data.objects:
    if o.type == "MESH" and o.data.shape_keys and not o.name.startswith("Charnela_Labio"):
        o.shape_key_clear()


# ------------------------------------------------------------------ detalle cercano
def detalle_cercano():
    import motores_geo as MG
    col = bpy.data.collections.new("Cerca")
    bpy.context.scene.collection.children.link(col)
    antes = set(bpy.data.objects)
    MG.construir(col, detalle=True)
    finos = []
    for o in list(bpy.data.objects):
        if o in antes:
            continue
        base = o.name.split(".")[0]
        if o.type == "MESH" and (base.startswith(("Fusion_Anillo", "Fusion_Coraza", "Fusion_Pilon")) or (base.startswith("Tobera_") and "Asiento" not in base)):
            if bpy.data.objects.get(base) is not None:
                o.name = base + "_Cerca"; finos.append(o); continue
        bpy.data.objects.remove(o)
    return col, finos


# ------------------------------------------------------------------ oclusión por vértice
def oclusion(objetivos, k=28, dmax=6.0):
    """Oclusión ambiental horneada (color por vértice gris) con rayos contra toda la nave."""
    dg = bpy.context.evaluated_depsgraph_get()
    V, P = [], []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.endswith("_Cerca") or o.name.startswith(("IMA_Ranura", "Mirador", "Domo_Vidrio", "Oculo_Vidrio")):
            continue
        me = o.evaluated_get(dg).to_mesh()
        mw = o.matrix_world
        b = len(V)
        V += [mw @ v.co for v in me.vertices]
        P += [[b + i for i in p.vertices] for p in me.polygons]
        o.evaluated_get(dg).to_mesh_clear()
    arbol = BVHTree.FromPolygons(V, P, all_triangles=False, epsilon=0.0)
    rng = np.random.default_rng(181218)
    u1, u2 = rng.random(k), rng.random(k)
    loc = [Vector((math.cos(2 * math.pi * b) * math.sqrt(a), math.sin(2 * math.pi * b) * math.sqrt(a), math.sqrt(1 - a))) for a, b in zip(u1, u2)]
    for o in objetivos:
        me = o.data
        mw = o.matrix_world; mn = mw.to_3x3().inverted().transposed()
        vals = np.ones(len(me.vertices), np.float32)
        for i, v in enumerate(me.vertices):
            n = (mn @ v.normal).normalized()
            p = mw @ v.co + n * 0.03
            t = n.orthogonal().normalized(); bt = n.cross(t)
            occ = 0.0
            for d in loc:
                w = t * d.x + bt * d.y + n * d.z
                hit = arbol.ray_cast(p, w, dmax)
                if hit[0] is not None:
                    occ += 1.0 - hit[3] / dmax
            vals[i] = 1.0 - occ / k
        vals = 0.30 + 0.70 * np.clip(vals, 0, 1) ** 1.2
        a = me.color_attributes.new("AO", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.column_stack([vals, vals, vals, np.ones_like(vals)]).astype(np.float32).ravel())
        me.color_attributes.active_color = a
        print("AO", o.name, round(float(vals.mean()), 3))


cerca_col, finos = detalle_cercano()
ao_pref = ("Gondola_", "Fusion_Anillo", "Fusion_Coraza", "Toma_", "Tobera_", "Labio_", "Preenfriador_", "Fusion_Pilon", "Rampa_")
oclusion([o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(ao_pref)])


def exportar(ruta, solo):
    bpy.ops.object.select_all(action="DESELECT")
    for o in solo:
        o.select_set(True)
    opciones = dict(
        filepath=ruta, export_format="GLB", export_yup=True, use_selection=True,
        export_texcoords=False, export_normals=True, export_attributes=True,
        export_materials="NONE", export_lights=False, export_cameras=False,
        export_apply=True, export_morph=True, export_morph_normal=True,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
        export_draco_position_quantization=16, export_draco_normal_quantization=12,
        export_draco_generic_quantization=8, export_extras=False)
    try:
        bpy.ops.export_scene.gltf(**opciones, export_vertex_color="ACTIVE")
    except TypeError:
        bpy.ops.export_scene.gltf(**opciones)
    print("GLB", ruta, os.path.getsize(ruta))


nave = [o for o in bpy.data.objects if o not in finos and o.name not in [c.name for c in cerca_col.objects]]
exportar(salida, nave)
exportar(os.path.join(os.path.dirname(salida), "aurelia-cerca.glb"), finos)
