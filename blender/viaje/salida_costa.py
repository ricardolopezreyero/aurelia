# AURELIA-300 · El viaje · Rompiente · Ricardo López Reyero
"""Seguimiento lateral del tren derecho y despedida sobre el Golfo."""
import math

import bpy
import numpy as np
from mathutils import Vector

import salida as S

_RLR = "Ricardo López Reyero"
NIVEL = S.G - 3.


def _malla(nombre, puntos, caras, material, suave=True):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(puntos.tolist(), [], caras.tolist())
    me.materials.append(material)
    me.polygons.foreach_set("use_smooth", np.full(len(caras), suave))
    me.update()
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _orilla(y):
    # El promontorio de la pista cede primero a dos caletas y luego a la bahía.
    return (525. - .94 * np.maximum(y - 70., 0.) + 21.*np.sin(y*.031)
            + 9.*np.sin(y*.075) + 2.7*np.sin(y*.19) + 1.1*np.sin(y*.45))


def _paño(nombre, d, y, z, material):
    # d es la distancia horizontal a la marca de agua, positiva hacia el mar.
    x = _orilla(y) + d
    i = np.arange(x.size).reshape(x.shape)[:-1, :-1].ravel()
    w = x.shape[1]
    caras = np.stack([i, i+1, i+w+1, i+w], axis=1)
    puntos = np.stack([x, y, z+NIVEL], axis=-1).reshape(-1, 3)
    ob = _malla(nombre, puntos, caras, material)
    a = ob.data.attributes.new("ribera", 'FLOAT', 'POINT')
    a.data.foreach_set("value", d.astype('f').ravel())
    return ob


def _textura(nombre):
    mat = bpy.data.materials.new(nombre)
    N = S.MAT.Nodos(mat)
    d = N.n("ShaderNodeAttribute", attribute_name="ribera").outputs["Fac"]
    p = N.n("ShaderNodeNewGeometry").outputs["Position"]
    b = N.n("ShaderNodeBsdfPrincipled")
    bruma = S.EM.bruma(N, b.outputs[0], (.7, .56, .5, 1.), 320., 3900., .86)
    N._in(N.n("ShaderNodeOutputMaterial").inputs[0], bruma)
    return mat, N, d, p, b


def _grano(N, vector, escala, octavas=5.):
    r = N.n("ShaderNodeTexNoise")
    N._in(r.inputs["Vector"], vector)
    r.inputs["Scale"].default_value = escala
    r.inputs["Detail"].default_value = octavas
    return r.outputs["Fac"]


def _relieve(N, b, altura, distancia):
    r = N.n("ShaderNodeBump")
    r.inputs["Distance"].default_value = distancia
    N._in(r.inputs["Height"], altura)
    N._in(b.inputs["Normal"], r.outputs[0])


def _agua(n):
    mat, N, d, p, b = _textura("Mar de fondo")
    # Marejada y capilares viajan a velocidades distintas. La huella de la
    # espuma sigue la arena, independiente de la fase del tren de olas.
    m = N.m
    t = N.n("ShaderNodeValue").outputs[0]
    for f in (0, n+1):
        t.default_value = (f-1)/S.FPS
        t.keyframe_insert("default_value", frame=f)
    a = N.v("ADD", N.v("MULTIPLY", p, (1., .34, .25)), N.xyz(m("MULTIPLY", t, 3.6), 0.))
    mar = _grano(N, a, .115, 3.)
    rizos = _grano(N, N.v("ADD", p, N.xyz(t, 0.)), .94, 3.)
    frente = m("ADD", d, m("MULTIPLY", 16., _grano(N, p, .09)))
    fase = m("MULTIPLY_ADD", frente, .43, m("MULTIPLY", t, 1.55))
    ola = m("SINE", fase)
    espuma = m("ADD", m("MULTIPLY", ola, .14), rizos)
    orla = m("MAXIMUM", N.suave(d, 7., -.5), N.suave(espuma, .48, .65))
    blanca = m("MULTIPLY", orla, N.suave(frente, 49., 11.))
    agua = N.mezcla(N.suave(d, 2., 64.), (.027, .19, .16, 1.), (.004, .032, .053, 1.))
    N._in(b.inputs["Base Color"], N.mezcla(blanca, agua, (.92, .95, .93, 1.)))
    N._in(b.inputs["Roughness"], N.mezf(blanca, .145, .63))
    b.inputs["IOR"].default_value = 1.333
    # Atenuar el detalle subpíxel que desestabiliza el reflejo especular.
    lejos = N.n("ShaderNodeCameraData").outputs["View Distance"]
    fino = m("MULTIPLY", N.suave(lejos, 600., 95.), m("MULTIPLY", .13, rizos))
    _relieve(N, b, m("ADD", mar, fino), .67)

    d, y = np.meshgrid(np.r_[-18:65:1.5, 65:1100:4, 1100., 50000.],
                       np.r_[-600., -150:650:1.25, 650:2300:6, 2300., 52000.])
    _paño("Golfo", d, y, d * 0., mat)


def _arena():
    mat, N, d, p, b = _textura("Dunas y arena")
    m = N.m
    manchas = _grano(N, p, .07, 7.)
    granos = _grano(N, p, 2.3)
    matorral = N.suave(m("ADD", d, m("MULTIPLY", manchas, 46.)), 4., -8.)
    arena = N.mezcla(N.suave(d, -13., 0.), (.56, .42, .26, 1.), (.16, .105, .062, 1.))
    pasto = N.mezcla(N.suave(manchas, .36, .65), (.026, .038, .016, 1.), (.19, .15, .056, 1.))
    N._in(b.inputs["Base Color"], N.mezcla(matorral, arena, pasto))
    N._in(b.inputs["Roughness"], N.suave(d, 3., -12.))
    _relieve(N, b, granos, .27)
    d, y = np.meshgrid(np.r_[-3500., -850:-90:6, -90:12:.85], np.r_[-700., -160:670:1.1, 670:3900:6])
    x = d + _orilla(y)
    banco = np.clip(-d/29., -.5, 1.)
    r = np.sin(.102*x+.23*y) + .48*np.sin(.32*x-.45*y) + .27*np.cos(1.84*x+.58*y)
    libre = np.clip(np.maximum(np.abs(y)-46., x-466.) / 22., 0., 1.)
    z = 2.9*banco + libre * (.24*r + np.clip(-d/42., 0., 1.) * (1.36+1.03*r))
    _paño("Barra litoral", d, y, z, mat)
    S.T.plano("Pista", -3100., 465., -46., 46., S.G, S._humedad(S.T.mat_pista(), True))
    S.T.luces_pista(S.G, -2895., 56, 60., fuerza=85.)


def _rocas():
    mat, N, _, p, b = _textura("Basalto húmedo")
    grano = _grano(N, p, 1.7)
    N._in(b.inputs["Base Color"], N.mezcla(grano, (.015, .012, .011, 1.), (.14, .11, .09, 1.)))
    b.inputs["Roughness"].default_value = .36
    _relieve(N, b, grano, .17)
    rng = np.random.default_rng(300)
    k = 720
    y = rng.normal(rng.choice([-37., 32., 45., 162., 172., 258., 411., 534.], k), 10.)
    x = _orilla(y) + rng.normal(2., 7., k)
    r = rng.uniform(.42, 1.52, k)**2
    ang = np.arange(8)*math.pi/4 + rng.uniform(0., math.pi, (k, 1, 1))
    radio = rng.uniform(.76, 1.3, (k, 3, 8)) * np.array([1., .94, .52])[None, :, None]
    p = np.stack((radio*np.cos(ang), radio*np.sin(ang),
                  np.array([-.8, .14, .61])[None, :, None]+rng.uniform(-.17, .17, radio.shape)), axis=-1)
    p = p*r[:, None, None, None] + np.stack((x, y, y*0.+NIVEL), axis=-1)[:, None, None, :]
    caras = [[j+i, j+(i+1)%8, j+(i+1)%8+8, j+i+8] for j in (0, 8) for i in range(8)]
    caras += [[16, 16+i, 17+i, 18+i] for i in (1, 3, 5)]
    f = np.array(caras)[None, :, :] + np.arange(k)[:, None, None]*24
    _malla("Escollos", p.reshape(-1, 3), f.reshape(-1, 4), mat, False)


def _rebotes():
    # Emisores solidarios con la nave: el reflejo no barre las compuertas
    # ni cambia de intensidad con la distancia de la cámara.
    xp = S.TG.X(S.TG.SI.TREN["principal"]["s"])
    for nombre, pos, destino, color, potencia, largo, ancho in (
            ("Reflejo rasante del Golfo",
             (xp-9., -21., S.G-6.), (xp, -5., S.G+4.),
             (1., .68, .39), 38500., 31., 12.),
            ("Agua bajo las compuertas",
             (xp+12., 4., S.G-9.), (xp+2., 0., S.G+5.),
             (1., .79, .58), 27000., 36., 19.),
            ("Cielo de estribor",
             (xp+5., -34., S.G+1.), (xp, -5., S.G+3.),
             (.64, .79, 1.), 18500., 24., 9.)):
        luz = bpy.data.lights.new(nombre, 'AREA')
        luz.shape = 'RECTANGLE'
        luz.size, luz.size_y = largo, ancho
        luz.energy, luz.color = potencia, color
        luz.specular_factor = .42
        o = bpy.data.objects.new(nombre, luz)
        bpy.context.scene.collection.objects.link(o)
        o.location = pos
        o.rotation_euler = (Vector(destino)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        o.visible_glossy = False


def _amanecer_golfo():
    # El disco queda a la izquierda de la nave en el plano de despedida.
    # El cielo y el sol directo comparten azimut y elevación.
    azimut = 13.
    elevacion = 3.
    sd = S.EM.cielo_fisico(elevacion, azimut, altitud=80., fuerza=.46)
    luz = S.E.sol(sd, 2.1)
    luz.data.color = (1., .685, .40)
    bpy.context.scene.view_settings.exposure = -1.18

    # Conservar las nubes compartidas, orientando únicamente en este mundo
    # su máscara de iluminación y la ventana que deja pasar el disco.
    nt = bpy.context.scene.world.node_tree
    anteriores = {nd.as_pointer() for nd in nt.nodes}
    S._nubes()
    a = math.radians(azimut)
    e = math.radians(elevacion)
    direccion = (math.sin(a)*math.cos(e),
                 math.cos(a)*math.cos(e), math.sin(e))
    for nd in nt.nodes:
        if nd.as_pointer() in anteriores:
            continue
        if nd.bl_idname == 'ShaderNodeVectorMath' and nd.operation == 'DOT_PRODUCT':
            if not nd.inputs[1].is_linked:
                nd.inputs[1].default_value = direccion


def _apertura(a, b, t):
    # Quinta suave: velocidad y aceleración nulas en ambos extremos.
    u = max(0., min(1., (t-a)/(b-a)))
    return u*u*u*(10.+u*(-15.+6.*u))


def repliegue(n):
    S._nave()
    t0 = 4.2

    # Mantener la secuencia mecánica original: primero el bogie y después
    # las hojas. El último 30 % queda libre para la despedida.
    curva = [(f, min(1., max(0., (.70-t)/.65)))
             for f, t, _ in S._tiempos(n)]
    S.TG.animar(curva)
    S._aire("pista", 1.5)
    S._vortices(n, t0)
    _rebotes()
    ruedas = S._rodadura()

    # Referencia física del tren desplegado antes de agrupar la nave.
    # Se usa el costado de Y negativa, el mismo de las demás cámaras.
    bpy.context.view_layer.update()
    principal = S.TG.SI.TREN["principal"]
    xp = S.TG.X(principal["s"])
    zp = S.G + principal["rueda_r"]
    centros = [ob.matrix_world.translation.copy()
               for ob, _, _ in ruedas
               if ob.name.startswith("Tren_Principal")
               and ob.matrix_world.translation.y < -.1]
    yp = sum(c.y for c in centros)/len(centros) if centros else -5.
    eje = Vector((xp, yp, zp))

    nave = S.E.mover_nave()
    _amanecer_golfo()
    _arena()
    _agua(n)
    _rocas()
    S.EM.costa((0, 0, 0), (0, 1, S.G + 678.), dist=11000., largo=65000.)

    # El teleobjetivo proporciona escala sin entrar bajo el ala.
    # Sensor horizontal fijo para conservar el encuadre también en 4K.
    cam = S._camara(56.)
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.sensor_width = 36.
    cam.data.dof.use_dof = False

    for f, t, s in S._tiempos(n):
        tiempo = t0 + (f-1)/S.FPS
        p = S._trayectoria(nave, ruedas, f, tiempo)

        # Transformar el eje con el cabeceo real, no con una altura
        # aproximada del vientre. La cámara permanece nivelada con el mar.
        rot = nave.rotation_euler.to_matrix()
        tren = p + rot @ eje
        lateral = S._rampa(-.12, .55, t)
        cierre = _apertura(.22, .69, t)
        salida = _apertura(.52, 1.06, t)
        giro = _apertura(.43, 1.02, t)

        # De tres cuartos delantero a perfil y finalmente tres cuartos
        # trasero. La visual siempre conserva componente Y positiva:
        # el avance hacia +X nunca invierte su dirección en pantalla.
        az = math.radians(-31.+19.*lateral+49.*giro)
        frente = Vector((math.sin(az), math.cos(az), 0.))

        # Durante la hidráulica, mantener un campo vertical de unos 21 m.
        # El retroceso se acumula al final, sin precipitar la lectura
        # de las ruedas ni alejar las hojas mientras empiezan a cerrar.
        distancia = 61.+5.*lateral+32.*salida+218.*salida*salida
        mm = 56.-24.*_apertura(.56, 1.02, t)
        cam.data.lens = mm
        cam.data.keyframe_insert("lens", frame=f)

        # El eje queda ligeramente por encima del centro. Al subir el
        # tren, acompañarlo sólo en parte para no llenar el cuadro de casco.
        detalle = tren + Vector((1.8-1.8*cierre, 0., -.85+1.65*cierre))
        general = p + Vector((8., 0., -9.))
        blanco = detalle.lerp(general, salida)

        # Ángulo rasante de observación durante el repliegue: separar
        # los neumáticos del horizonte sin mirar verticalmente al pozo.
        # En el general, dejar aire bajo la silueta y espacio hacia el mar.
        desnivel = 4.15+1.05*cierre+32.*salida
        pos = blanco - frente*distancia - Vector((0., 0., desnivel))
        S._mirar(cam, f, pos, blanco)
