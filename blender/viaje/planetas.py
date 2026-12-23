# AURELIA-300 · El viaje · cuerpos celestes · Ricardo López Reyero
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

import escena as E
import materiales as MAT

_RLR = "Ricardo López Reyero"
TEX = Path(__file__).resolve().parent / "tex"
_RADIOS = {"tierra": 6371000., "luna": 1737400., "marte": 3389500.}
_ALTURAS = {"tierra": "tierra_altura.tif", "luna": "luna_altura_16.tif",
            "marte": "marte_altura_23k.tif"}


def leer_tiff(ruta):
    """Canal cero, norte en la fila cero. Mantener las cotas negativas de MOLA/LOLA."""
    try:
        import OpenImageIO as oiio
    except ImportError:
        import tifffile
        a = tifffile.imread(str(ruta))
        return a if a.ndim == 2 else a[..., 0]
    f = oiio.ImageInput.open(str(ruta))
    if not f:
        raise OSError(f"{ruta}: {oiio.geterror()}")
    try:
        a = f.read_image(0, 0, 0, 1, f.spec().format)
        if a is None:
            raise OSError(f"{ruta}: {f.geterror()}")
        return a[..., 0]
    finally:
        f.close()


def _imagen(nombre, reserva, datos=False):
    p = TEX / nombre
    if p.is_file():
        try:
            im = bpy.data.images.load(str(p), check_existing=True)
            if not im.size[0] or not im.size[1]:
                raise RuntimeError(f"Imagen ilegible: {p}")
            if datos:
                im.colorspace_settings.name = "Non-Color"
            return im
        except RuntimeError as exc:
            print("[viaje] aviso:", exc)
    print(f"[viaje] aviso: sin {nombre}, se usa tex/{reserva}")
    return MAT.imagen("Viaje_" + reserva, reserva, datos)


def _alturas(nombre):
    ruta = TEX / _ALTURAS[nombre]
    try:
        if nombre == "tierra" and not ruta.is_file():
            # NASA Earth Observatory / Jesse Allen, GEBCO (BODC), 0–6400 m.
            # GeoTIFF de Blue Marble convertido a PNG sin alterar las muestras.
            # https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/topography-bathymetry-maps/
            ruta = TEX / "gebco_08_rev_elev_5400x2700.png"
            if ruta.is_file():
                try:
                    return leer_tiff(ruta).astype(np.float32) * (6400. / 255.)
                except ImportError:
                    pass
                im = bpy.data.images.load(str(ruta), check_existing=True)
                im.colorspace_settings.name = "Non-Color"
                w, h = im.size
                pix = np.empty(w * h * 4, dtype=np.float32)
                im.pixels.foreach_get(pix)
                return pix.reshape(h, w, 4)[::-1, :, 0] * 6400.
        if ruta.is_file():
            a = leer_tiff(ruta)
            if a.dtype == np.uint16:
                # Algunos exportadores conservan los bits del int16 sin SampleFormat.
                a = a.view(np.int16)
            if a.size and a.shape[1] > 1:
                return a
    except (OSError, ValueError, ImportError, RuntimeError) as exc:
        print("[viaje] aviso:", exc)
    print(f"[viaje] aviso: sin {ruta.name}, esfera de reserva con mapa de color")
    return None


def _orientacion(centro, lat, lon, giro):
    """Norte sobre +Z proyectado, salvo en los polos de cámara. Longitud este positiva."""
    a, b = map(math.radians, (lat, lon))
    g = Vector((math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)))
    norte = Vector((-math.sin(a) * math.cos(b), -math.sin(a) * math.sin(b), math.cos(a)))
    vista = -centro.normalized()
    arriba = Vector((0, 0, 1)) if abs(vista.z) < .9999 else Vector((0, 1, 0))
    n = (arriba - vista * arriba.dot(vista)).normalized()
    n = Matrix.Rotation(math.radians(giro), 3, vista) @ n
    local = Matrix((g, norte, g.cross(norte)))
    mundo = Matrix((vista, n, vista.cross(n)))
    return (mundo.transposed() @ local).to_euler(), g


def _muestrear(mapa, p):
    """Bilineal en centros de pixel. Misma costura de ±180° que el material."""
    h, w = mapa.shape
    x = (np.arctan2(p[:, 1], p[:, 0]) / (2 * np.pi) + .5) * w - .5
    y = ((.5 - np.arcsin(np.clip(p[:, 2], -1, 1)) / np.pi) * h - .5).clip(0, h - 1)
    i, j = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    tx, ty = x - i, y - j
    k, l = (i + 1) % w, np.minimum(j + 1, h - 1)
    a = mapa[j, i] * (1 - tx) + mapa[j, k] * tx
    b = mapa[l, i] * (1 - tx) + mapa[l, k] * tx
    z = a * (1 - ty) + b * ty
    return np.where(np.isfinite(z) & (np.abs(z) < 30000.), z, 0.)


def _relieve(ob, mapa, radio, escala, frente, distancia):
    # Proyección estereográfica: concentrar triángulos en el casquete visible.
    # En una órbita baja, el hemisferio delantero de la malla llega al horizonte.
    # Queda fija para toda la toma, incluidas las sombras detrás del terminador.
    k = math.sqrt(max(.004, (distancia - radio) / (distancia + radio)))
    g = np.asarray(frente, dtype=np.float64)
    g /= np.linalg.norm(g)
    co = np.empty((len(ob.data.vertices), 3), dtype=np.float32)
    ob.data.vertices.foreach_get("co", co.ravel())
    for i in range(0, len(co), 131072):
        bloque = co[i:i + 131072]
        p = bloque.astype(np.float64)
        p /= np.linalg.norm(p, axis=1)[:, None]
        c = (p @ g)[:, None]
        a, b = 1 + c, k*k * (1 - c)
        p = (2*k * (p - c*g) + (a - b)*g) / (a + b)
        bloque[:] = p * (radio + escala * _muestrear(mapa, p))[:, None]
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()


def _superficie(nombre, sol, orbital=False):
    if nombre == "tierra":
        mat = E.material_tierra(sol, noche=True)
        for nodo in mat.node_tree.nodes:
            if nodo.bl_idname == "ShaderNodeTexImage":
                if nodo.image.name == "tierra_dia":
                    nodo.image = _imagen("tierra_dia_21k.jpg", "tex-tierra-dic-8k.jpg")
                elif nodo.image.name == "tierra_noche":
                    nodo.image = _imagen("tierra_noche_13k.jpg", "tex-tierra-noche-8k.jpg")
            elif nodo.bl_idname == "ShaderNodeBsdfPrincipled":
                nodo.inputs["Specular IOR Level"].default_value = .13   # el mar conserva su azul
        return mat
    if nombre == "luna":
        img = _imagen("luna_color_16k.tif", "tex-luna-lro-8k.jpg")
    else:
        img = _imagen("marte_color_23k.jpg", "tex-marte.jpg")
    mat = bpy.data.materials.new("Regolito · " + nombre)
    N = MAT.Nodos(mat)
    t = N.n("ShaderNodeTexCoord")
    x, y, z = N.sep(N.v("NORMALIZE", t.outputs["Object"]))
    u = N.m("ADD", .5, N.m("DIVIDE", N.m("ARCTAN2", y, x), 2 * math.pi))
    v = N.m("ADD", .5, N.m("DIVIDE", N.m("ARCSINE", z), math.pi))
    color = MAT.tex_img(N, img, N.xyz(u, v), "Cubic", "REPEAT")
    dif = N.n("ShaderNodeBsdfDiffuse")
    albedo = color.outputs["Color"]
    if orbital and nombre == "marte":
        # Viking lleva azul en las arenas oscuras. Reconstruir el ocre a
        # partir de luminancia lineal, con neutros en el hielo y en basalto.
        gris = N.n("ShaderNodeRGBToBW")
        N._in(gris.inputs[0], albedo)
        y = gris.outputs[0]
        polvo = N.suave(y, .009, .11)
        hielo = N.suave(y, .22, .55)
        tono = N.mezcla(polvo, (1.24, .97, .79, 1), (1.92, .75, .43, 1))
        tono = N.mezcla(hielo, tono, (1., .99, .96, 1))
        albedo = N.v("MULTIPLY", tono, N.m("MULTIPLY", y, 1.32))
    N._in(dif.inputs["Color"], albedo)
    dif.inputs["Roughness"].default_value = .75
    N._in(N.n("ShaderNodeOutputMaterial").inputs["Surface"], dif.outputs[0])
    return mat


def _aire(nombre, radio, escala):
    # Distancia en el marco local del planeta. Puede trasladarse con el suelo.
    mat = bpy.data.materials.new("Limbos · " + nombre)
    N = MAT.Nodos(mat)
    r = N.v("LENGTH", N.n("ShaderNodeTexCoord").outputs["Object"])
    h = N.m("MAXIMUM", N.m("SUBTRACT", r, radio), 0.)
    def capa(color, altura, extincion, g):
        d = N.m("EXPONENT", N.m("DIVIDE", h, -altura * escala))
        s = N.n("ShaderNodeVolumeScatter")
        s.inputs["Color"].default_value = (*color, 1.)
        s.inputs["Anisotropy"].default_value = g
        N._in(s.inputs["Density"], N.m("MULTIPLY", d, extincion / escala))
        return s.outputs[0]
    if nombre == "marte":
        aire = capa((1., .62, .42), 11000., 9.e-6, .6)
    else:
        add = N.n("ShaderNodeAddShader")
        N._in(add.inputs[0], capa((5.8/33.1, 13.5/33.1, 1.), 8000., 33.1e-6, 0.))
        N._in(add.inputs[1], capa((1., 1., 1.), 1200., 4.e-6, .76))
        aire = add.outputs[0]
    N._in(N.n("ShaderNodeOutputMaterial").inputs["Volume"], aire)
    return mat


def _esfera(padre, nombre, radio, rot, nivel):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=nivel, radius=radio,
                                          location=(0, 0, 0), calc_uvs=False)
    ob = bpy.context.object
    ob.name = nombre
    ob.parent = padre
    ob.rotation_euler = rot
    ob.data.polygons.foreach_set("use_smooth", np.ones(len(ob.data.polygons), dtype=bool))
    return ob


def planeta(nombre, centro, radio, sol, giro=0., lat=0., lon=0., atmosfera=True):
    """Devuelve el pivote animable. Centro en escena, lat/lon hacia el origen, ángulos en grados."""
    return _planeta(nombre, centro, radio, sol, giro, lat, lon, atmosfera)


def _planeta(nombre, centro, radio, sol, giro=0., lat=0., lon=0., atmosfera=True, orbital=False):
    centro = Vector(centro)
    escala = radio / _RADIOS[nombre]
    rot, g = _orientacion(centro, lat, lon, giro)
    raiz = bpy.data.objects.new("Órbita · " + nombre, None)
    bpy.context.scene.collection.objects.link(raiz)
    raiz.location = centro
    mapa = _alturas(nombre)
    ancho = bpy.context.scene.render.resolution_x
    nivel = 8 + int(ancho >= 1100) + int(ancho >= 2400) if mapa is not None else 8
    suelo = _esfera(raiz, nombre.title(), 1. if mapa is not None else radio, rot, nivel)
    if mapa is not None:
        # Compensar la pérdida de contraste del microrelieve a escala de disco.
        realce = {"marte": 3.5, "luna": 1.35}.get(nombre, 1.) if orbital else 1.
        _relieve(suelo, mapa, radio, escala * realce, g, centro.length)
    suelo.data.materials.append(_superficie(nombre, Vector(sol).normalized(), orbital))
    if nombre == "tierra":
        mat = E.material_nubes()
        for nodo in mat.node_tree.nodes:
            if nodo.bl_idname == "ShaderNodeTexImage":
                nodo.image = _imagen("tierra_nubes_8k.jpg", "tex-tierra-nubes-4k.jpg", True)
        nubes = _esfera(raiz, "Nubes · 9.2 km", radio + 9200. * escala, rot, 8)
        nubes.data.materials.append(mat)
        nubes.visible_shadow = True
    if atmosfera and nombre != "luna":
        aire = _esfera(raiz, "Atmósfera · " + nombre, radio + 100000. * escala, rot, 7)
        aire.data.materials.append(_aire(nombre, radio, escala))
        aire.visible_shadow = False
    return raiz


def estrellas(fuerza=.035):
    """Entorno celeste fijo en coordenadas del mundo. Sin vínculo a cámara ni nave."""
    if fuerza <= 0:
        return E.mundo(0.)
    mundo = bpy.data.worlds.new("Cielo inercial")
    bpy.context.scene.world = mundo
    N = MAT.Nodos(mundo)
    env = N.n("ShaderNodeTexEnvironment", image=_imagen("estrellas_16k.exr", "via-lactea-8k.jpg"),
              interpolation="Linear")
    N._in(env.inputs[0], N.n("ShaderNodeTexCoord").outputs["Generated"])
    bg = N.n("ShaderNodeBackground")
    N._in(bg.inputs[0], env.outputs[0])
    bg.inputs[1].default_value = fuerza
    N._in(N.n("ShaderNodeOutputWorld").inputs["Surface"], bg.outputs[0])
    return mundo
