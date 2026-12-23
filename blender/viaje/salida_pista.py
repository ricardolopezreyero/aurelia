# AURELIA-300 · El viaje · Ricardo López Reyero
"""Despegue. La cámara pierde la carrera junto al borde de la pista."""
import math
import random

import bpy
from mathutils import Vector
import salida as S

_RLR = "Ricardo López Reyero"


def _balizas():
    """Lentes sobre soportes frangibles de borde. Trazo por obturador."""
    ambar = S.MAT.principled("Pie de baliza", **{
        "Base Color": (.87, .29, .035, 1.), "Roughness": .31})[0]
    acero = S.MAT.principled("Base empotrada", **{
        "Base Color": (.12, .15, .18, 1.), "Metallic": .73})[0]
    for luz in list(bpy.data.objects):
        if not luz.name.startswith("Luces_Pista"):
            continue
        for vertice in luz.data.vertices:
            vertice.co *= .45
        x, y, z = luz.location
        for a, b, radio, mat in ((-.40, -.37, .27, acero), (-.37, -.14, .05, ambar),
                                  (-.16, -.07, .145, ambar), (-.085, -.06, .155, acero)):
            pieza = S.TG.cilindro("Baliza", (x, y, z + a), (x, y, z + b), radio,
                                  bpy.context.scene.collection)
            pieza.data.materials.append(mat)
            fila = pieza.modifiers.new("Fila", "ARRAY")
            fila.use_relative_offset = False
            fila.use_constant_offset = True
            fila.constant_offset_displace = (60., 0., 0.)
            fila.count = luz.modifiers["Fila"].count


def _cuneta():
    """Pasto de marisma entre lenguas de agua. Geometría fija en el mundo."""
    azar = random.Random(300)
    mat = bpy.data.materials["Pista"]
    arbol = mat.node_tree
    bs = next(nd for nd in arbol.nodes if nd.type == 'BSDF_PRINCIPLED')
    # El suelo saturado se prolonga en los charcos que hay entre los pastos.
    revestimiento = bs.inputs["Coat Weight"]
    mascara = revestimiento.links[0].from_node
    agua = mascara.inputs[1].links[0].from_socket
    arbol.links.new(agua, revestimiento)
    for nd in arbol.nodes:
        if nd.bl_idname == 'ShaderNodeMix' and abs(nd.inputs[6].default_value[0] - .20) < .001:
            nd.inputs[6].default_value = (.015, .021, .018, 1.)
            nd.inputs[7].default_value = (.12, .11, .053, 1.)

    # El rocío recorta las espigas a contraluz.
    tonos = [S.MAT.principled("Salicornia %d" % i, **{
        "Base Color": tono, "Roughness": .39, "Sheen Weight": .21})[0]
        for i, tono in enumerate(((.054, .068, .023, 1), (.15, .14, .045, 1),
                                  (.28, .19, .058, 1), (.47, .34, .14, 1)))]
    v, caras, indices = [], [], []
    for _ in range(18500):
        x, y = azar.uniform(-490, 170), azar.uniform(-64, -45.3)
        grupo = (.55 + .25 * math.sin(x * .47 + y * 1.2)
                 + .26 * math.sin(x * .92 - y * 1.38))
        if azar.random() > grupo:
            continue
        altura = azar.uniform(.12, .48) * grupo
        for _ in range(9):
            a, b = x + azar.uniform(-.25, .25), y + azar.uniform(-.26, .26)
            alto = altura * azar.uniform(.48, 1.35)
            ancho = azar.uniform(.009, .029)
            sesgo = alto * azar.uniform(-.84, .32)
            i = len(v)
            v.extend(((a - ancho, b, S.G), (a + ancho, b, S.G),
                      (a + sesgo, b + azar.uniform(-.13, .13), S.G + alto)))
            caras.append((i, i + 1, i + 2))
            indices.append(azar.randrange(4))
    me = bpy.data.meshes.new("Marisma inundada")
    me.from_pydata(v, [], caras)
    for mat in tonos:
        me.materials.append(mat)
    me.polygons.foreach_set("material_index", indices)
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)


def _abanico(nombre, largo, radio, potencia, final, n, t0):
    """Rocío en coordenadas de pista. Tras el despegue se corta primero la
    alimentación junto al neumático y la cola de la nube tarda en disiparse.
    """
    mat = bpy.data.materials.new(nombre)
    N = S.MAT.Nodos(mat)
    x, y, z, r = S.X._local(N)
    viaje = N.n("ShaderNodeValue").outputs[0]
    corte = N.n("ShaderNodeValue").outputs[0]
    for f, t, _ in S._tiempos(n):
        seg = t0 + (f - 1) / S.FPS
        viaje.default_value = 36. * seg
        corte.default_value = (seg - final) * 91.
        for valor in (viaje, corte):
            valor.keyframe_insert("default_value", frame=f)
    ruido = N.n("ShaderNodeTexNoise")
    ruido.inputs["Scale"].default_value = 1.24
    ruido.inputs["Detail"].default_value = 3.5
    N._in(ruido.inputs["Vector"], N.xyz(N.m("MULTIPLY", N.m("SUBTRACT", x, viaje), .24), y, z))
    nube = N.suave(ruido.outputs["Fac"], .25, .69)
    nucleo = S.X._gauss(N, r, N.m("ADD", .33, N.m("MULTIPLY", x, radio * .58 / largo)))
    densidad = N.m("MULTIPLY", potencia, nucleo)
    for factor in (nube, N.suave(x, 0., 1.5), N.suave(x, largo, largo * .24),
                   N.suave(N.m("SUBTRACT", x, corte), -4., 3.)):
        densidad = N.m("MULTIPLY", densidad, factor)
    vol = N.n("ShaderNodeVolumePrincipled")
    N._in(vol.inputs["Density"], densidad)
    vol.inputs["Anisotropy"].default_value = .34
    vol.inputs["Emission Color"].default_value = (.96, .79, .62, 1.)
    N._in(vol.inputs["Emission Strength"], N.m("MULTIPLY", densidad, 1.16))
    N._in(N.n("ShaderNodeOutputMaterial").inputs["Volume"], vol.outputs[0])
    return mat


def _salpicaduras(n, t0):
    estelas = []
    for nombre, origen, lados, largo, radio, potencia, final in (
            ("Proa", 31.8, [0.], 27., 4.1, .64, -2.),
            ("Bogies", -27., [-5.2, 5.2], 48., 9., .80, 0.),
            ("Soplido", -59., [-12., 12.], 65., 11., .32, .68)):
        mat = _abanico(nombre, largo, radio, potencia, final, n, t0)
        for y in lados:
            ob = S.X.dominio("Rocío " + nombre, 0., largo, .64, radio,
                             bpy.context.scene.collection, n=16, m=4)
            ob.rotation_euler.z = math.pi
            ob.scale.z = .72
            ob.location = (0., y, S.G + .08)
            ob.data.materials.append(mat)
            estelas.append((ob, origen))
    return estelas


def _condensacion(n, t0):
    S._vortices(n, t0)
    # El hilo recién formado recoge el sol. Conservar la densidad modulada
    # por la turbulencia y la sustentación también en el borde iluminado.
    nt = bpy.data.materials["Núcleos de punta"].node_tree
    scatter = next(nd for nd in nt.nodes if nd.bl_idname == "ShaderNodeVolumeScatter")
    salida = scatter.outputs[0].links[0].to_socket
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (3.8, 3.6, 3.25, 1.)
    nt.links.new(scatter.inputs["Density"].links[0].from_socket, em.inputs["Strength"])
    suma = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(scatter.outputs[0], suma.inputs[0])
    nt.links.new(em.outputs[0], suma.inputs[1])
    nt.links.new(suma.outputs[0], salida)


def carrera(n):
    S._nave()
    t0 = -107. / S.FPS
    bocas = S._aire("pista", 1.5)
    S._calor(n, bocas)
    _condensacion(n, t0)
    ruedas = S._rodadura()
    S._luz("Reflejo de aterrizaje", (33., -.25, S.G + 2.25), (.85, .92, 1.), .52, 850.)
    nave = S.E.mover_nave()
    S._amanecer(-1.3)
    S._nubes()
    S._pista()
    _balizas()
    _cuneta()
    estelas = _salpicaduras(n, t0)
    cam = S._camara(31)
    for f, t, s in S._tiempos(n):
        seg = t0 + (f - 1) / S.FPS
        p = S._trayectoria(nave, ruedas, f, seg)
        for ob, origen in estelas:
            ob.location.x = origen + S.V * seg + .5 * S.A * seg ** 2
            ob.keyframe_insert("location", frame=f)
        # Altura de los ejes al pasar junto al tren. La cámara se abre
        # por la popa al elevarse la nariz, descubriendo las cuatro bocas.
        abrir = S._rampa(.47, 1.14, t)
        pos = (p.x + 90. - 203. * t, -51. - 11. * (1. - S._rampa(0., .47, t)) - 25. * abrir,
               S.G + 1.38 + 1.73 * (1. - S._rampa(.04, .5, t)) + 5.2 * abrir)
        blanco = p + Vector((19. - 53. * s, 0., -.45 - .8 * abrir))
        S._mirar(cam, f, pos, blanco, horizonte=-1.4 * math.sin(math.pi * t))
