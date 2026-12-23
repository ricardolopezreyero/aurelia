# AURELIA-300 · El viaje · Ricardo López Reyero
"""Plasma ópticamente delgado. Integración analítica de perfiles gaussianos."""

import math

import bpy

import escapes as X
import materiales as MAT

_RLR = "Ricardo López Reyero"


def _material(salida, potencia, detalle):
    mat = bpy.data.materials.new("Fusión · líneas de campo")
    # Los focos puntuales se encargan del rebote sobre el vehículo.
    mat.cycles.emission_sampling = "NONE"
    N = MAT.Nodos(mat)
    m = N.m

    def suma(a, b):
        return m("ADD", a, b)

    def por(a, b):
        return m("MULTIPLY", a, b)

    # Una sola evaluación por rayo, en la cara de entrada del dominio. La
    # integral de una gaussiana circular en la sección transversal vuelve a
    # ser gaussiana en la distancia firmada al eje proyectado. Esto conserva
    # los filamentos submétricos aun en un dominio de centenares de metros.
    geo = N.n("ShaderNodeNewGeometry")
    cambio = N.n("ShaderNodeVectorTransform", vector_type="VECTOR",
                 convert_from="WORLD", convert_to="OBJECT")
    N._in(cambio.inputs["Vector"], geo.outputs["Incoming"])
    dx, dy, dz = N.sep(cambio.outputs[0])
    x, y, z = N.sep(N.n("ShaderNodeTexCoord").outputs["Object"])
    d = m("MAXIMUM", .0001, m("SQRT", suma(por(dy, dy), por(dz, dz))))
    ny, nz = m("DIVIDE", dy, d), m("DIVIDE", dz, d)
    b = m("SUBTRACT", por(y, nz), por(z, ny))
    t = m("DIVIDE", suma(por(y, ny), por(z, nz)), d)
    eje = m("SUBTRACT", x, por(dx, t))
    s = m("MAXIMUM", eje, 0.)
    frente = por(eje, d)
    radio = m("SQRT", suma(por(frente, frente), por(b, b)))

    def ancho(base, pendiente):
        return suma(base, por(s, pendiente))

    def linea(color, pico, r, sigma, longitud):
        perfil = X._gauss(N, r, sigma)
        caida = X._exp_dec(N, s, longitud)
        return X._escala(N, color, por(pico, por(perfil, caida)))

    # La emisión de la perla y su corona se miden en el plano perpendicular
    # al observador, sin estirarlas cuando se mira hacia dentro de las copas.
    foco = X._escala(N, (.81, .91, 1.), por(6.5 if detalle else 23.,
                     X._gauss(N, radio, .29 if detalle else .65)))
    corona = X._escala(N, (.34, .41, 1.), por(.92 if detalle else 1.65,
                       X._gauss(N, radio, .87 if detalle else 1.45)))

    # Dos regímenes de confinamiento. El agua añadida en la partida deja
    # una envolvente H-alfa más amplia. En crucero apenas queda una traza.
    blanco = linea((.61, .83, 1.), 4.6 if salida else 2.7, b,
                   ancho(.29 if salida else .16, .006 if salida else .003), 49.)
    violeta = linea((.35, .18, 1.), 1.1 if salida else .56, b,
                    ancho(.63, .041 if salida else .016), 59.)
    radio_externo = ancho(.98, .093 if salida else .044)
    rosa = linea((1., .095, .32) if salida else (.62, .23, 1.),
                 .35 if salida else .064, b, radio_externo, 67.)

    # Hebras en azimuts fijos de la tobera. Su separación en pantalla sale
    # de proyectar cada dirección radial sobre la normal al rayo y al eje.
    hebras = []
    for i in range(8):
        a = math.tau * (i + .19) / 8.
        normal = m("SUBTRACT", por(nz, math.cos(a)), por(ny, math.sin(a)))
        abertura = (.102 if salida else .034) * (.86 + .15 * math.sin(5*a))
        delta = m("SUBTRACT", b, por(normal, ancho(.35, abertura)))
        color = (1., .16, .47) if salida and i % 2 else (.46, .29, 1.)
        hebras.append(linea(color, .16 if salida else .083, delta,
                            ancho(.068, .005 if salida else .002), 62.))

    flujo = X._suma(N, blanco, violeta, rosa, *hebras)
    ventana = por(N.suave(frente, -.42, .25), N.suave(s, 330., 215.))
    oblicuo = m("DIVIDE", 1., m("MAXIMUM", d, .52))
    flujo = N.v("MULTIPLY", flujo, por(ventana, oblicuo))
    em = N.n("ShaderNodeEmission")
    N._in(em.inputs["Color"], X._suma(N, foco, corona, flujo))
    fuerza = N.n("ShaderNodeValue", name="fuerza").outputs[0]
    fuerza.default_value = potencia
    N._in(em.inputs["Strength"], por(fuerza, m("SUBTRACT", 1., geo.outputs["Backfacing"])))
    # La emisión se suma al fondo tal cual, incluso cuando se cruzan las
    # dos plumas. La salida del dominio se atraviesa sin emitir otra vez.
    add = N.n("ShaderNodeAddShader")
    N._in(add.inputs[0], N.n("ShaderNodeBsdfTransparent").outputs[0])
    N._in(add.inputs[1], em.outputs[0])
    N._in(N.n("ShaderNodeOutputMaterial").inputs["Surface"], add.outputs[0])
    return mat


def _material_fusion():
    # Dos haces confinados. La geometría sólo delimita la evaluación:
    # ni el contorno del dominio ni su apertura intervienen en el color.
    mat = bpy.data.materials.new("Fusión · confinamiento magnético")
    mat.cycles.emission_sampling = "NONE"
    N = MAT.Nodos(mat)
    m = N.m

    def suma(a, b):
        return m("ADD", a, b)

    def por(a, b):
        return m("MULTIPLY", a, b)

    def control(nombre, valor):
        q = N.n("ShaderNodeValue", name=nombre).outputs[0]
        q.default_value = valor
        return q

    fuerza = control("fuerza", 0.)
    destello = control("destello", 0.)
    alcance = control("alcance", 0.)

    # Distancia al eje proyectado integrando la sección transversal.
    # La escala del objeto permanece fija durante todo el encendido.
    geo = N.n("ShaderNodeNewGeometry")
    cambio = N.n("ShaderNodeVectorTransform", vector_type="VECTOR",
                 convert_from="WORLD", convert_to="OBJECT")
    N._in(cambio.inputs["Vector"], geo.outputs["Incoming"])
    dx, dy, dz = N.sep(cambio.outputs[0])
    x, y, z = N.sep(N.n("ShaderNodeTexCoord").outputs["Object"])
    d = m("MAXIMUM", .0001, m("SQRT", suma(por(dy, dy), por(dz, dz))))
    ny = m("DIVIDE", dy, d)
    nz = m("DIVIDE", dz, d)
    b = m("SUBTRACT", por(y, nz), por(z, ny))
    t = m("DIVIDE", suma(por(y, ny), por(z, nz)), d)
    eje = m("SUBTRACT", x, por(dx, t))
    s = m("MAXIMUM", eje, 0.)
    frente = por(eje, d)
    radio = m("SQRT", suma(por(frente, frente), por(b, b)))

    # Núcleo submétrico y borde violeta. Sin emisión H-alfa,
    # sin filamentos divergentes y sin pedestal de brillo exterior.
    sigma = suma(.23, por(.0012, s))
    sigma_v = suma(.95, por(.0095, s))
    blanco = X._escala(N, (.72, .89, 1.),
                       por(8.6, X._gauss(N, b, sigma)))
    violeta = X._escala(N, (.305, .115, 1.),
                        por(.62, X._gauss(N, b, sigma_v)))

    # La envolvente óptica alcanza cero antes del borde del dominio.
    # Un frente de propagación suave sustituye al escalado de la pluma.
    inicio = N.suave(frente, -.24, .18)
    fin = N.suave(s, 242., 128.)
    avance = N.suave(m("SUBTRACT", alcance, s), -7., 9.)
    perdida = X._exp_dec(N, s, 83.)
    axial = por(inicio, por(fin, por(avance, perdida)))
    oblicuo = m("DIVIDE", 1., m("MAXIMUM", d, .62))
    chorro = N.v("MULTIPLY", X._suma(N, blanco, violeta),
                 por(fuerza, por(axial, oblicuo)))

    # La perla de ignición es circular en pantalla incluso en escorzo.
    # La corona existe únicamente alrededor de la boca magnética.
    perla = X._escala(N, (.77, .91, 1.),
                      por(suma(por(10.5, fuerza), por(54., destello)),
                          X._gauss(N, radio, .40)))
    anillo = X._escala(N, (.385, .34, 1.),
                       por(suma(por(.72, fuerza), por(5.8, destello)),
                           X._gauss(N, radio, .91)))
    halo = X._escala(N, (.31, .40, 1.),
                     por(por(.91, destello), X._gauss(N, radio, 1.82)))

    em = N.n("ShaderNodeEmission")
    N._in(em.inputs["Color"], X._suma(N, chorro, perla, anillo, halo))
    N._in(em.inputs["Strength"], m("SUBTRACT", 1., geo.outputs["Backfacing"]))
    add = N.n("ShaderNodeAddShader")
    N._in(add.inputs[0], N.n("ShaderNodeBsdfTransparent").outputs[0])
    N._in(add.inputs[1], em.outputs[0])
    N._in(N.n("ShaderNodeOutputMaterial").inputs["Surface"], add.outputs[0])
    return mat


def encendido_fusion(n):
    chorros = [o for o in bpy.data.objects if o.name.startswith("Chorro_Foco_")]
    luces = [o.data for o in bpy.data.objects if o.name.startswith("Luz_Foco_")]
    if len(chorros) != 2 or len(luces) != 2:
        raise RuntimeError("Se requieren dos toberas magnéticas para la fusión")

    nodos = chorros[0].active_material.node_tree.nodes
    fuerza = nodos["fuerza"].outputs[0]
    destello = nodos["destello"].outputs[0]
    alcance = nodos["alcance"].outputs[0]

    def suave(t):
        t = min(1., max(0., t))
        return t*t*t*(10. + t*(-15. + 6.*t))

    # Las luces reales proporcionan el rebote azul sobre el metal.
    # Sin fluctuación aleatoria ni cambios de topología entre fotogramas.
    for luz in luces:
        luz.color = (.46, .63, 1.)
        luz.shadow_soft_size = 1.18

    for f in range(1, n+1):
        # Preionización, descarga breve y estabilización del confinamiento.
        pulso = suave((f-19.)/4.) * (1.-suave((f-23.)/12.))
        estable = suave((f-22.)/20.)
        k = .52*estable + .22*pulso
        longitud = 265.*suave((f-22.)/22.)
        for salida, valor in ((fuerza, k), (destello, pulso),
                              (alcance, longitud)):
            salida.default_value = valor
            salida.keyframe_insert("default_value", frame=f)

        for luz in luces:
            luz.energy = 1150.*estable + 11500.*pulso
            luz.keyframe_insert("energy", frame=f)


def escapes(motor, potencia, detalle=False):
    fusion = motor == "fusion"
    salida = motor == "salida" or fusion
    mat = _material_fusion() if fusion else _material(salida, potencia, detalle)
    col = bpy.context.scene.collection
    for e in [o for o in bpy.data.objects if o.name.startswith("Foco_")]:
        if fusion:
            # Dominio estrecho y casi cilíndrico: menos superficies
            # transparentes superpuestas y margen para la corona inicial.
            ob = X.dominio("Chorro_" + e.name, -8., 275., 9., 17., col)
            ob.visible_shadow = False
        else:
            ob = X.dominio("Chorro_" + e.name, -4., 420., 4., 128. if salida else 66., col)
        ob.data.materials.append(mat)
        ob.visible_diffuse = False
        X._colocar(ob, e)
        luz = bpy.data.lights.new("Luz_" + e.name, "POINT")
        luz.energy = (350. if detalle else 1050.) * potencia
        luz.color = (.77, .68, 1.) if salida else (.49, .65, 1.)
        luz.shadow_soft_size = .48 if detalle else .78
        fuente = bpy.data.objects.new(luz.name, luz)
        fuente.location = e.matrix_world.translation
        col.objects.link(fuente)
