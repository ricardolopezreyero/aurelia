# AURELIA-300 · El viaje · Estratosfera · Ricardo López Reyero
"""Última vista del Golfo. Las nubes y el relieve viajan con el planeta."""
import math

import bpy
import numpy as np
from mathutils import Vector

import materiales as MAT
import planetas
import salida as S

_RLR = "Ricardo López Reyero"
_RADIO = 63710.


def _ampliar(arbol):
    # Conservar las conexiones del material original.
    n = MAT.Nodos.__new__(MAT.Nodos)
    n.nt, n.x = arbol, 1100
    return n


def _estratosfera():
    # La atenuación cenital sólo afecta al ojo, sin apagar el rebote del cielo.
    n = _ampliar(bpy.context.scene.world.node_tree)
    fondo = next(o for o in n.nt.nodes if o.bl_idname == "ShaderNodeBackground")
    z = n.sep(n.n("ShaderNodeTexCoord").outputs["Generated"])[2]
    ojo = n.n("ShaderNodeLightPath").outputs["Is Camera Ray"]
    alto = n.suave(z, -.041, .155)
    n._in(fondo.inputs["Strength"], n.mezf(n.m("MULTIPLY", alto, ojo), .46, .018))


def _choque():
    # El frente libre no tiene una silueta óptica visible desde esta cámara.
    # La compresión se representa exclusivamente en la capa límite del ala.
    n = _ampliar(bpy.data.materials["Casco"].node_tree)
    uv = n.n("ShaderNodeUVMap", uv_map="planta").outputs[0]
    u, v, _ = n.sep(uv)
    pf = MAT.tex_img(n, MAT.imagen_perfil(), n.xyz(u, .5), "Linear", "EXTEND")
    ancho = n.sep(pf.outputs["Color"])[0]
    y = n.m("ABSOLUTE", n.m("MULTIPLY", n.m("SUBTRACT", v, .5), 60.))
    d = n.m("ABSOLUTE", n.m("SUBTRACT", ancho, y))

    # Distancias en metros sobre la planta. Dos escalas de difusión,
    # sin geometría exterior, refracción ni transparencias superpuestas.
    def gauss(distancia, radio):
        q = n.m("DIVIDE", distancia, radio)
        return n.m("EXPONENT", n.m("MULTIPLY", -1., n.m("MULTIPLY", q, q)))

    nariz = n.suave(u, .235, .008)
    ataque = n.suave(u, .76, .12)
    calor = n.m("MULTIPLY", ataque, n.mezf(nariz, .68, 1.35))
    radio = n.mezf(nariz, .135, .235)
    filo = n.m("MULTIPLY", gauss(d, radio), calor)
    velo = n.m("MULTIPLY", gauss(d, n.mezf(nariz, .72, 1.65)), calor)

    # El velo frío permanece tenue; el núcleo incandescente es más fino
    # que el borde original y alcanza su máxima intensidad en la nariz.
    vista = n.n("ShaderNodeLightPath").outputs["Is Camera Ray"]
    salida = next(o for o in n.nt.nodes if o.bl_idname == "ShaderNodeOutputMaterial")
    superficie = salida.inputs[0].links[0].from_socket
    for peso, color, intensidad in (
            (velo, (.48, .72, 1., 1.), .32),
            (filo, (1., .215, .048, 1.), 5.8)):
        luz = n.n("ShaderNodeEmission")
        luz.inputs[0].default_value = color
        k = n.m("MULTIPLY", peso, intensidad)
        n._in(luz.inputs[1], n.m("MULTIPLY", k, vista))
        suma = n.n("ShaderNodeAddShader")
        n._in(suma.inputs[0], superficie)
        n._in(suma.inputs[1], luz.outputs[0])
        superficie = suma.outputs[0]
    n._in(salida.inputs[0], superficie)


def _manto(ob):
    # Abanico logarítmico fijo. Los vértices más próximos distan unos 75 m
    # reales. Añadir margen de sombra al oeste y al norte del encuadre.
    ny, nx = 1460, 1230
    r = np.geomspace(340., 7100., ny, dtype=np.float32)[:, None]
    a = np.radians(np.linspace(-11., 109., nx, dtype=np.float32))[None, :]
    x, y = r*np.cos(a), r*np.sin(a)
    az = np.random.default_rng(532)
    tabla = az.standard_normal((1024, 1024), dtype=np.float32)

    def ruido(escala):
        p, q = (x*.8+y*.6)/escala, (y*.8-x*.6)/escala
        i, j = np.floor(p).astype(np.int32), np.floor(q).astype(np.int32)
        p -= i
        q -= j
        p, q = p*p*(3.-2.*p), q*q*(3.-2.*q)
        def fila(k):
            return (1.-p)*tabla[k % 1024, i % 1024]+p*tabla[k % 1024, (i+1) % 1024]
        return (1.-q)*fila(j)+q*fila(j+1)

    # Unidades planetarias de 100 m. Separar la distribución de bancos,
    # la altura de los estratos y la morfología de los cúmulos.
    def suave(t, a, b):
        u = np.clip((t-a)/(b-a), 0., 1.)
        return u*u*(3.-2.*u)

    # Lóbulos compactos de pendiente nula en la base y en la coronación.
    # La posición, anchura y altura de cada célula son deterministas.
    # El soporte no sobrepasa las nueve celdas consultadas.
    def lobulos(escala, angulo, semilla):
        c, s = math.cos(angulo), math.sin(angulo)
        p = (c*x+s*y)/escala
        q = (c*y-s*x)/escala
        i = np.floor(p).astype(np.int32)
        j = np.floor(q).astype(np.int32)
        p -= i
        q -= j
        rng = np.random.default_rng(semilla)
        centros = rng.random((512, 512, 4), dtype=np.float32)
        masa = np.zeros_like(x)
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                a, b = (j+dj) & 511, (i+di) & 511
                dx = p-di-.15-.70*centros[a, b, 0]
                dy = q-dj-.15-.70*centros[a, b, 1]
                radio = .64+.34*centros[a, b, 2]
                t = np.maximum(0., 1.-(dx*dx+dy*dy)/(radio*radio))
                peso = .42+.78*centros[a, b, 3]
                masa += peso*t*t*(.72+.28*t)
        # Saturación continua: las intersecciones se funden sin costuras.
        return 1.-np.exp(-1.48*masa)

    bancos = .54*ruido(218.)+.29*ruido(94.)+.15*ruido(43.)
    estrato = suave(bancos, -.63, .38)
    desarrollo = suave(bancos+.24*ruido(57.), -.18, .62)

    # El filtrado depende del radio geográfico, no de la cámara.
    # Cada octava desaparece antes de que la malla deje de resolverla.
    grande = lobulos(53., .39, 823)
    medio = lobulos(24., -.72, 827)
    fino = lobulos(11., 1.13, 829)
    grande *= 1.-suave(r, 3300., 5900.)
    medio *= 1.-suave(r, 1800., 3400.)
    fino *= 1.-suave(r, 820., 1750.)

    # Torres agrupadas sobre un colchón estratiforme de relieve bajo.
    # Las células menores crecen preferentemente encima de las mayores.
    grupo = .24+.76*desarrollo
    familia = .28+.72*grande
    copas = grupo*(19.*grande+10.*familia*medio
                   +4.2*(.23+.77*medio)*fino)
    base = 14.5+5.2*estrato+1.7*ruido(124.)+.68*ruido(49.)
    h = base+copas
    campo = (bancos+.27*(grande-.38)+.15*(medio-.34)
             +.065*(fino-.31))
    detalle = (grupo*(.50*grande+.34*medio+.16*fino)).astype(np.float32)

    # Un último filtro binomial en el espacio de la malla elimina cualquier
    # pliegue de interpolación sin aplanar los grupos convectivos.
    for eje in (0, 1):
        centro = [slice(None), slice(None)]
        antes = centro.copy()
        despues = centro.copy()
        centro[eje] = slice(1, -1)
        antes[eje] = slice(None, -2)
        despues[eje] = slice(2, None)
        h[tuple(centro)] = (.25*h[tuple(antes)]+.5*h[tuple(centro)]
                            +.25*h[tuple(despues)])
    z = np.sqrt((_RADIO+h)**2-r*r)
    # La esfera heredada está orientada según latitud y longitud. Deshacer
    # ese giro en los vértices para que las UV de VIIRS coincidan con la costa.
    p = np.stack((x, y, z), axis=-1).reshape(-1, 3)
    p = p @ np.asarray(ob.rotation_euler.to_matrix(), dtype=np.float32)
    k = np.arange(nx*ny, dtype=np.int32).reshape(ny, nx)[:-1, :-1].ravel()
    caras = np.stack((k, k+nx, k+nx+1, k+1), axis=1)
    me = bpy.data.meshes.new("Crestas de convección")
    me.vertices.add(len(p))
    me.vertices.foreach_set("co", p.ravel())
    me.loops.add(caras.size)
    me.polygons.add(len(k))
    me.polygons.foreach_set("loop_start", np.arange(0, caras.size, 4, dtype=np.int32))
    me.loops.foreach_set("vertex_index", caras.ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(k), dtype=bool))
    a = me.attributes.new("convección", "FLOAT", "POINT")
    a.data.foreach_set("value", np.ascontiguousarray(campo, dtype=np.float32).ravel())
    a = me.attributes.new("coronas", "FLOAT", "POINT")
    a.data.foreach_set("value", np.ascontiguousarray(detalle, dtype=np.float32).ravel())
    me.update()
    mat = ob.data.materials[0].copy()
    mat.name = "Alisios · Dispersión estratosférica"
    ob.data = me
    ob.name = "Alisios · Golfo"
    me.materials.append(mat)

    n = _ampliar(mat.node_tree)
    dif = next(o for o in n.nt.nodes if o.bl_idname == "ShaderNodeBsdfPrincipled")
    sat = next(o for o in n.nt.nodes if o.bl_idname == "ShaderNodeRGBToBW").outputs[0]
    mezcla = next(o for o in n.nt.nodes if o.bl_idname == "ShaderNodeMixShader")
    pos = n.n("ShaderNodeTexCoord").outputs["Object"]
    distancia = n.n("ShaderNodeCameraData").outputs["View Distance"]
    cerca = n.suave(distancia, 2350., 650.)
    penacho = n.n("ShaderNodeAttribute", attribute_name="convección").outputs["Fac"]
    corona = n.n("ShaderNodeAttribute", attribute_name="coronas").outputs["Fac"]

    # Ruido tridimensional anclado al planeta. El detalle fino sólo afecta
    # a la difusión superficial: nunca desplaza la silueta de las nubes.
    def ruido_optico(escala, octavas, rugosidad):
        tex = n.n("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = escala
        tex.inputs["Detail"].default_value = octavas
        tex.inputs["Roughness"].default_value = rugosidad
        n._in(tex.inputs["Vector"], pos)
        return tex.outputs["Fac"]

    vapor = ruido_optico(.086, 3., .47)
    micro = ruido_optico(.315, 2., .42)
    borde = n.m("SUBTRACT", vapor, .5)
    erosion = n.m("MULTIPLY", borde, n.mezf(cerca, .18, .48))

    # VIIRS guía la composición, pero no puede cerrar todos los claros.
    cobertura = n.m("ADD", penacho, n.m("MULTIPLY", sat, .39))
    cobertura = n.m("ADD", cobertura, erosion)
    opacidad = n.suave(cobertura, -.185, .075)
    # En la visual rasante se superponen ópticamente numerosos bancos.
    lejania = n.suave(distancia, 1850., 4700.)
    opacidad = n.mezf(lejania, opacidad, .985)
    n._in(mezcla.inputs[0], opacidad)

    # Relieve óptico de baja amplitud, sin el aspecto mineral del bump
    # anterior. Se extingue antes de llegar al límite angular del píxel.
    b = n.n("ShaderNodeBump")
    b.inputs["Distance"].default_value = .32
    n._in(b.inputs["Strength"], n.m("MULTIPLY", cerca, .21))
    altura = n.m("ADD", vapor, n.m("MULTIPLY", micro, .20))
    n._in(b.inputs["Height"], altura)
    n._in(dif.inputs["Normal"], b.outputs[0])

    # Las sombras reciben luz azul del cielo y dispersión interna.
    # La variación de densidad es continua desde la base hasta la corona.
    espesor = n.suave(cobertura, -.16, .52)
    cima = n.suave(corona, .025, .59)
    albedo = n.mezcla(cima, (.65, .70, .77, 1.), (.91, .89, .85, 1.))
    n._in(dif.inputs["Base Color"], albedo)
    dif.inputs["Roughness"].default_value = 1.
    dif.inputs["Specular IOR Level"].default_value = 0.
    relleno = n.mezcla(cima, (.235, .36, .59, 1.), (.48, .59, .77, 1.))
    n._in(dif.inputs["Emission Color"], relleno)
    fuerza = n.mezf(espesor, .43, .76)
    n._in(dif.inputs["Emission Strength"], fuerza)


def _bruma_golfo(tierra):
    # Perspectiva aérea exclusiva de esta toma. La misma asíntota cromática
    # para agua y nubes conserva la continuidad del horizonte esférico.
    for ob in tierra.children:
        if not hasattr(ob.data, "materials") or not ob.data.materials:
            continue
        nube = ob.name.startswith("Alisios")
        if not nube:
            mat = ob.data.materials[0].copy()
            ob.data.materials[0] = mat
        else:
            mat = ob.data.materials[0]
        n = _ampliar(mat.node_tree)
        dif = next((o for o in n.nt.nodes
                    if o.bl_idname == "ShaderNodeBsdfPrincipled"), None)
        if dif is None or not dif.outputs[0].is_linked:
            continue
        destino = dif.outputs[0].links[0].to_socket
        distancia = n.n("ShaderNodeCameraData").outputs["View Distance"]

        if not nube:
            # Conservar la cartografía y el relieve heredados. El Golfo
            # debe quedar sustancialmente más oscuro que la base nubosa.
            base = dif.inputs["Base Color"]
            original = (base.links[0].from_socket if base.is_linked
                        else tuple(base.default_value))
            agua = n.mezcla(.46, original, (.006, .032, .080, 1.))
            n._in(base, agua)

        # Transmitancia exponencial con recorrido óptico creciente.
        # La componente lejana funde las últimas crestas con el cielo,
        # sin una línea de corte a una distancia fija.
        recorrido = n.m("MAXIMUM", 0., n.m("SUBTRACT", distancia, 330.))
        tau = n.m("MULTIPLY", recorrido, .000405 if nube else .00046)
        rasante = n.suave(distancia, 1900., 5250.)
        tau = n.m("ADD", tau, n.m("MULTIPLY", rasante, 1.25))
        transmitancia = n.m("EXPONENT", n.m("MULTIPLY", tau, -1.))
        k = n.m("SUBTRACT", 1., n.m("MULTIPLY", transmitancia, .957))

        # Bruma azul más saturada a media distancia, blanquecina al limbo.
        tono = n.mezcla(n.suave(distancia, 1250., 5050.),
                        (.225, .405, .73, 1.), (.78, 1.02, 1.43, 1.))
        bruma = n.n("ShaderNodeEmission")
        n._in(bruma.inputs[0], tono)
        bruma.inputs[1].default_value = 1.
        mezcla = n.n("ShaderNodeMixShader")
        n._in(mezcla.inputs[0], k)
        n._in(mezcla.inputs[1], dif.outputs[0])
        n._in(mezcla.inputs[2], bruma.outputs[0])
        n._in(destino, mezcla.outputs[0])


def hipersonico(n):
    S._nave(tren=0.)
    S._aire("hipersonico", 1.4, [(f, 1.-S._rampa(.84, .95, t)) for f, t, _ in S._tiempos(n)])
    _choque()
    nave = S.E.mover_nave()
    sd = S._amanecer(-.83, altura=26000., elev=7.)
    _estratosfera()
    cam = S._camara(40)
    tierra = planetas.planeta("tierra", (0., 0., -63970.), _RADIO, sd,
                              lat=20.45, lon=-91.68, giro=14., atmosfera=False)
    _manto(next(o for o in tierra.children if o.name.startswith("Nubes")))
    _bruma_golfo(tierra)
    rampas = [o for o in bpy.data.objects if o.name.startswith("Rampa_")]
    for f, t, s in S._tiempos(n):
        nave.rotation_euler = (math.radians(-4.+5.*s), math.radians(-6.-4.*s), 0.)
        nave.keyframe_insert("rotation_euler", frame=f)
        S.MG.tomas(S._rampa(.87, 1., t))
        for o in rampas:
            o.keyframe_insert("rotation_euler", frame=f)
        pos = Vector((-162.+49.*s, -102.-23.*s, 10.+11.*s))
        S._mirar(cam, f, pos, (-19.+8.*s, 0., 2.5), horizonte=1.8*(1.-s))
        # Las traslaciones de la cámara se compensan a escala 1:100.
        seg = (f-1)/S.FPS
        tierra.location = pos*.99+Vector((-16.25*seg, 0., -63961.-2.*seg))
        tierra.keyframe_insert("location", frame=f)
