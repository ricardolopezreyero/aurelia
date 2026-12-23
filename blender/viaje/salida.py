# AURELIA-300 · El viaje · Salida sobre el mar · Ricardo López Reyero
"""Cinco cámaras de estribor. El origen de carrera es el punto de despegue."""
import math
import bpy
from mathutils import Vector

import escena as E
import escena_motores as EM
import escena_trailer as T
import escapes as X
import materiales as MAT
import motores_geo as MG
import tren_geo as TG

_RLR = "Ricardo López Reyero"
G = TG.SUELO
V = 350 / 3.6
A = V ** 2 / (2 * 1500)
FPS = 24


def _rampa(a, b, x):
    u = max(0., min(1., (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def _tiempos(n):
    # Dos asas para que la exposición de los cuadros extremos sea completa.
    for f in range(n + 2):
        t = (f - 1) / (n - 1)
        yield f, t, .32 * t + .68 * _rampa(0, 1, t)


def _camara(mm):
    cam = E.camara((0, -100, 0), (0, 0, 0), lente=mm)
    cam.rotation_mode = 'QUATERNION'
    return cam


def _mirar(cam, f, pos, blanco, horizonte=0.):
    cam.location = pos
    q = (Vector(blanco) - Vector(pos)).to_track_quat('-Z', 'Y')
    if horizonte:
        from mathutils import Quaternion
        q = q @ Quaternion((0, 0, 1), math.radians(horizonte))
    q.make_compatible(cam.rotation_quaternion)
    cam.rotation_quaternion = q
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_quaternion', frame=f)


def _nave(tren=1., escalera=0.):
    MAT.asignar(brillo_venas=0., ima=2.6)
    EM.ocultar_interior()
    E.winglets(25.)
    MG.tomas(0.)
    TG.desplegar(tren=tren, escalera=escalera)
    faro = bpy.data.materials.get("Tren_Faro")
    if faro:
        for b in faro.node_tree.nodes:
            if b.bl_idname == 'ShaderNodeBsdfPrincipled':
                b.inputs["Emission Strength"].default_value = 28.
    bpy.context.view_layer.update()


def _amanecer(expo, altura=3., elev=3.):
    # El disco lo aporta el cielo. Su energía rasante cae en el borde de la
    # aleta de babor. La luz direccional adicional talla el perfil blanco.
    sd = EM.cielo_fisico(elev, 299., altitud=altura, fuerza=.46)
    luz = E.sol(sd, 2.1)
    luz.data.color = (1., .685, .40)
    bpy.context.scene.view_settings.exposure = expo
    return sd


def _humedad(mat, pista):
    """Lámina discontinua de lluvia retenida en depresiones del firme."""
    nt = mat.node_tree
    b = next(o for o in nt.nodes if o.bl_idname == 'ShaderNodeBsdfPrincipled')
    tc = next(o for o in nt.nodes if o.bl_idname == 'ShaderNodeTexCoord')
    # Extender el material existente sin borrar los nodos de pintura y juntas.
    def ruido(escala):
        r = nt.nodes.new("ShaderNodeTexNoise")
        nt.links.new(tc.outputs["Object"], r.inputs["Vector"])
        r.inputs["Scale"].default_value = escala
        r.inputs["Detail"].default_value = 5.
        return r.outputs["Fac"]

    capa = nt.nodes.new("ShaderNodeMapRange")
    capa.interpolation_type = 'SMOOTHSTEP'
    capa.inputs["From Min"].default_value = .40
    capa.inputs["From Max"].default_value = .59
    nt.links.new(ruido(.106), capa.inputs["Value"])
    k = capa.outputs[0]
    if pista:
        # El asfalto comparte malla con la tierra a ambos lados de la pista.
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        mascara = sep.outputs["Y"]
        for op, x in (("ABSOLUTE", None), ("LESS_THAN", 45.), ("MULTIPLY", k)):
            m = nt.nodes.new("ShaderNodeMath")
            m.operation = op
            nt.links.new(mascara, m.inputs[0])
            if op == "LESS_THAN":
                m.inputs[1].default_value = x
            elif op == "MULTIPLY":
                nt.links.new(x, m.inputs[1])
            mascara = m.outputs[0]
        k = mascara
    nt.links.new(k, b.inputs["Coat Weight"])
    b.inputs["Coat IOR"].default_value = 1.333
    b.inputs["Coat Roughness"].default_value = .103
    gota = nt.nodes.new("ShaderNodeBump")
    gota.inputs["Strength"].default_value = .28
    gota.inputs["Distance"].default_value = .004
    nt.links.new(ruido(5.), gota.inputs["Height"])
    nt.links.new(gota.outputs[0], b.inputs["Coat Normal"])
    return mat


def _pista(plataforma=False):
    EM.mar(G - 3., tam=80000.)
    T.plano("Campo", -3500., 465., -3000., 290., G,
            _humedad(T.mat_pista(), True))
    T.luces_pista(G, -3315., 63, 60., fuerza=85.)
    if plataforma:
        T.plano("Plataforma", -350., 350., -220., 220., G + .004,
                _humedad(T.mat_concreto(), False))
        for ob in bpy.data.objects:
            if ob.name.startswith(("Luces_Pista", "Campo")):
                ob.location.y += 270.
    # El fondo es siempre la misma costa, a once kilómetros.
    EM.costa((0, 0, 0), (0, 1, G + 678.), dist=11000., largo=65000.)


def _luz(nombre, xyz, color, radio, energia=0.):
    d = bpy.data.lights.new(nombre, 'POINT')
    d.color = color
    d.shadow_soft_size = radio
    d.energy = energia
    o = bpy.data.objects.new(nombre, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = xyz
    return d


def _operario(x, y):
    piezas = T.figura("Plataforma_Operario", x, y, G)
    uniforme = MAT.principled("Mono", **{"Base Color": (.025, .035, .055, 1)})[0]
    naranja = MAT.principled("Chaleco", **{"Base Color": (.9, .19, .017, 1)})[0]
    plata = T.metal("Reflectante")
    for o in piezas:
        o.data.materials[0] = uniforme
    T.cilindro("Chaleco", (x, y, G + .94), (x, y, G + 1.43), .19, naranja)
    T.cilindro("Banda", (x, y, G + 1.11), (x, y, G + 1.15), .194, plata)
    T.cilindro("Casco_Operario", (x, y, G + 1.64), (x, y, G + 1.747), .124, naranja)


def escala(n):
    _nave(escalera=1.)
    b = bpy.data.materials["Casco"].node_tree.nodes.get("umbral")
    if b:
        b.outputs[0].default_value = 1.
    _amanecer(-1.55)
    _nubes()
    _pista(True)
    _operario(-7., -2.)
    _operario(11., -5.9)
    _luz("Peldaños", (-10., 0, G + 3.7), (1., .57, .26), 1.3, 350.)
    # Furgón que despeja la plataforma. La luz de aviso se refleja en el firme.
    carro = T.vehiculo("Servicio", 0, -10., G, gira=0)
    _plataforma(n, carro)
    baliza = _luz("Destello", (2.4, 0, 2.55), (1., .31, .035), .19)
    bpy.data.objects[baliza.name].parent = carro
    cam = _camara(32)
    for f, t, s in _tiempos(n):
        carro.location.x = -3. + 13. * t + 8. * t * t
        carro.keyframe_insert("location", frame=f)
        baliza.energy = 9. + 130. * (.5 + .5 * math.cos(f * .34)) ** 8
        baliza.keyframe_insert("energy", frame=f)
        _mirar(cam, f, (-65 + 31 * s, -51 + 8 * s, G + .72 + 2.7 * s),
               (-3 + 10 * s, 0, G + 6.2))


def _calor(n, bocas):
    """El índice de refracción de la capa turbulenta fluctúa con el flujo.
    Una sección vertical por góndola; los rayos de sombra no ven una pared.
    """
    mat = bpy.data.materials.new("Aire caliente")
    N = MAT.Nodos(mat)
    x, _, z = N.sep(N.n("ShaderNodeTexCoord").outputs["Object"])
    d = N.m("SUBTRACT", 0., x)
    k = N.m("MULTIPLY", N.suave(d, 0., 5.), N.suave(d, 40., 12.))
    k = N.m("MULTIPLY", k, N.suave(N.m("ABSOLUTE", z), 3.6, .75))
    r = N.n("ShaderNodeTexNoise", noise_dimensions='4D')
    r.inputs["Detail"].default_value = 3.
    r.inputs["Scale"].default_value = 1.
    N._in(r.inputs["Vector"], N.xyz(N.m("MULTIPLY", x, .93), z))
    for f in (0, n + 1):
        r.inputs["W"].default_value = f * .20
        r.inputs["W"].keyframe_insert("default_value", frame=f)
    refr = N.n("ShaderNodeBsdfRefraction")
    refr.inputs["Roughness"].default_value = 0.
    offset = N.m("MULTIPLY", N.m("SUBTRACT", r.outputs["Fac"], .5), .004)
    N._in(refr.inputs["IOR"], N.m("ADD", 1., N.m("MULTIPLY", k, offset)))
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(refr.outputs[0], out.inputs[0])
    for lado in (-1, 1):
        pares = [o.matrix_world.translation for o in bocas if lado * o.matrix_world.translation.y > 0]
        if not pares:
            continue
        me = bpy.data.meshes.new("Cizalla")
        me.from_pydata([(-40., 0, -4.), (0, 0, -4.), (0, 0, 4.), (-40., 0, 4.)],
                       [], [(0, 1, 2, 3)])
        o = bpy.data.objects.new("Cizalla", me)
        bpy.context.scene.collection.objects.link(o)
        o.location = sum(pares, Vector()) / len(pares)
        me.materials.append(mat)
        o.visible_diffuse = o.visible_glossy = o.visible_shadow = False


def _aire(modo, fuerza, curva=None):
    bocas = [o for o in bpy.data.objects if o.name.startswith("Escape_Aire_")]
    if not bocas:
        return []
    if modo == "pista":
        # Evitar caras coplanares a 9 m y solapes de los chorros adyacentes
        # (ejes a 4.50 m). El gas se hace invisible antes de tocar la malla.
        mat = X.mat_aire(modo, fuerza)
        mat.cycles.volume_step_rate = .52
        N = _ampliar(mat.node_tree)
        x, _, _, r = X._local(N)
        em = next(nd for nd in N.nt.nodes if nd.type == 'EMISSION')
        cola = N.suave(x, 33.8, 17.)
        orla = N.suave(r, 2.18, 1.24)
        k = N.m("MULTIPLY", N.nt.nodes["fuerza"].outputs[0], cola)
        N._in(em.inputs["Strength"], N.m("MULTIPLY", k, orla))
        for boca in bocas:
            gas = X.dominio("Gases_" + boca.name, -.12, 34., 2.22, 2.22,
                            bpy.context.scene.collection, m=3)
            gas.data.materials.append(mat)
            X._colocar(gas, boca)
    else:
        mat = X.escapes_aire(modo, fuerza)[0].data.materials[0]
    val = mat.node_tree.nodes["fuerza"].outputs[0]
    for boca in bocas:
        p = boca.matrix_world.translation - Vector((1.2, 0, 0))
        luz = _luz("Retorno azul", p, (.38, .58, 1.), 1.1, fuerza * 72.)
        if curva:
            for f, k in curva:
                luz.energy = k * fuerza * 72.
                luz.keyframe_insert("energy", frame=f)
    if curva:
        for f, k in curva:
            val.default_value = k * fuerza
            val.keyframe_insert("default_value", frame=f)
    return bocas


def _mat_toberas(n):
    """Un único campo emisivo continuo, en metros desde el labio."""
    mat = bpy.data.materials.new("Toberas · Encendido atmosférico")
    mat.cycles.volume_step_rate = .32
    N = MAT.Nodos(mat)
    x, y, z, r = X._local(N)

    mul = lambda a, b: N.m("MULTIPLY", a, b)
    add = lambda a, b: N.m("ADD", a, b)
    sub = lambda a, b: N.m("SUBTRACT", a, b)
    div = lambda a, b: N.m("DIVIDE", a, b)

    def producto(*factores):
        resultado = factores[0]
        for factor in factores[1:]:
            resultado = mul(resultado, factor)
        return resultado

    def cae(v, inicio, fin):
        return sub(1., N.suave(v, inicio, fin))

    # +X local apunta aguas abajo; x=0 coincide con el labio.
    # Ninguna componente emite fuera de [-1.30, 22.0] ni a r >= 1.60.
    # El dominio cerrado se prolonga hasta [-2.30, 26.0], con radio 2.10.
    d = N.m("MAXIMUM", x, 0.)
    mascara = producto(N.suave(x, -1.30, -.64),
                       cae(x, 12., 22.),
                       cae(r, 1.06, 1.60))

    encendido = N.n("ShaderNodeValue")
    encendido.name = "Encendido"
    potencia = encendido.outputs[0]
    tiempo = N.n("ShaderNodeValue")
    tiempo.name = "Advección"
    segundos = tiempo.outputs[0]
    for f, t, _ in _tiempos(n):
        potencia.default_value = .025 + .975 * _rampa(.08, .76, t)
        potencia.keyframe_insert("default_value", frame=f)
        segundos.default_value = (f - 1) / FPS
        segundos.keyframe_insert("default_value", frame=f)

    # La llama gana longitud durante el arranque, sin una frontera móvil.
    longitud = add(2.15, mul(4.65, potencia))
    axial = X._exp_dec(N, d, longitud)

    # Turbulencia transportada por el flujo. El ruido no cambia de semilla.
    # Las coordenadas anisótropas estiran las estructuras longitudinalmente.
    ruido = N.n("ShaderNodeTexNoise")
    ruido.inputs["Scale"].default_value = 1.
    ruido.inputs["Detail"].default_value = 2.
    ruido.inputs["Roughness"].default_value = .48
    p = N.xyz(sub(mul(x, .34), mul(segundos, 1.65)),
              mul(y, 1.72), mul(z, 1.72))
    N._in(ruido.inputs["Vector"], p)
    turbulencia = sub(ruido.outputs["Fac"], .5)
    mezcla = N.suave(d, .35, 8.)

    # Perfil gaussiano sin meseta ni anillo periférico. El dardo se
    # estrecha desde el labio; la perturbación no desplaza su nacimiento.
    radio = add(.235, mul(.535, X._exp_dec(N, d, 8.6)))
    radio = mul(radio, add(1., producto(.25, mezcla, turbulencia)))
    u = div(r, radio)
    perfil = X._gauss(N, u, 1.)

    # Núcleo azul blanco alojado parcialmente dentro de la tobera.
    # Su máximo queda detrás del plano del labio, no delante de él.
    foco_x = X._gauss(N, add(x, .24), .94)
    foco_r = X._gauss(N, r, .55)
    foco = producto(8.4, foco_x, foco_r)

    # Compresiones oblicuas continuas: interferencia de dos ondas.
    # Sólo modulan el dardo existente; no hay discos emisivos separados.
    fase = add(mul(d, 1.91), mul(.027, mul(d, d)))
    lateral = mul(u, 2.55)
    onda_a = N.m("COSINE", add(fase, lateral))
    onda_b = N.m("COSINE", sub(fase, lateral))
    rombo = mul(.5, add(onda_a, onda_b))
    contraste = producto(.105, N.suave(d, .35, 1.55),
                         X._exp_dec(N, d, 7.2), rombo)
    compresion = add(1., contraste)

    # El flujo principal permanece conectado al foco en todo momento.
    # La caída exponencial precede al fundido terminal de seguridad.
    arranque = N.suave(x, -.82, .12)
    grano = add(1., producto(.19, mezcla, turbulencia))
    dardo = producto(1.16, arranque, perfil, axial, compresion, grano)

    # Difusión azul muy tenue, también convergente y sin máximo anular.
    # Se extingue con rapidez para conservar negro entre motores.
    ancho = add(.43, mul(.47, X._exp_dec(N, d, 7.)))
    velo = producto(.115, arranque, X._gauss(N, r, ancho),
                    X._exp_dec(N, d, 4.9))

    color = X._suma(N,
                    X._escala(N, (.68, .84, 1.), foco),
                    X._escala(N, (.205, .465, 1.), dardo),
                    X._escala(N, (.12, .31, 1.), velo))

    # Una sola clausura volumétrica. Sin superficie, absorción ni
    # dispersión múltiple: el negro exterior es exactamente transparente.
    em = N.n("ShaderNodeEmission")
    N._in(em.inputs["Color"], color)
    N._in(em.inputs["Strength"], producto(1.28, potencia, mascara))
    salida = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(em.outputs[0], salida.inputs["Volume"])
    return mat


def _calor_toberas(n, bocas):
    """Refracción residual de la estela, sin interceptar los dominios."""
    mat = bpy.data.materials.new("Toberas · Aire refractado")
    N = MAT.Nodos(mat)
    x, _, z = N.sep(N.n("ShaderNodeTexCoord").outputs["Object"])
    mul = lambda a, b: N.m("MULTIPLY", a, b)
    sub = lambda a, b: N.m("SUBTRACT", a, b)

    d = sub(0., x)
    # La lámina está del lado de cámara. Por paralaje, la visual
    # del labio la cruza varios metros aguas abajo.
    k = mul(N.suave(d, 4., 10.), sub(1., N.suave(d, 19., 32.)))
    k = mul(k, sub(1., N.suave(N.m("ABSOLUTE", z), .52, 2.35)))

    reloj = N.n("ShaderNodeValue").outputs[0]
    fuerza = N.n("ShaderNodeValue").outputs[0]
    for f, t, _ in _tiempos(n):
        reloj.default_value = (f - 1) / FPS
        reloj.keyframe_insert("default_value", frame=f)
        fuerza.default_value = _rampa(.12, .84, t)
        fuerza.keyframe_insert("default_value", frame=f)

    ruido = N.n("ShaderNodeTexNoise", noise_dimensions='4D')
    ruido.inputs["Scale"].default_value = 1.
    ruido.inputs["Detail"].default_value = 2.
    ruido.inputs["Roughness"].default_value = .46
    p = N.xyz(sub(mul(d, .62), mul(reloj, 1.45)), mul(z, 2.25), 0.)
    N._in(ruido.inputs["Vector"], p)
    N._in(ruido.inputs["W"], mul(reloj, .53))

    # Variación pequeña y continua para no licuar el contorno de la nave.
    perturbacion = mul(sub(ruido.outputs["Fac"], .5), .00165)
    delta = mul(mul(k, fuerza), perturbacion)
    refr = N.n("ShaderNodeBsdfRefraction")
    refr.inputs["Roughness"].default_value = 0.
    N._in(refr.inputs["IOR"], N.m("ADD", 1., delta))
    salida = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(refr.outputs[0], salida.inputs["Surface"])

    for lado in (-1, 1):
        pares = [o.matrix_world.translation.copy() for o in bocas
                 if lado * o.matrix_world.translation.y > 0.]
        if not pares:
            continue
        centro = sum(pares, Vector()) / len(pares)
        # La cámara está en Y negativo. Dejar aire entre la lámina y
        # la pared del dominio más cercano evita cruces refractivos.
        centro.y = min(p.y for p in pares) - 2.32
        me = bpy.data.meshes.new("Toberas · Cizalla")
        me.from_pydata([(-35., 0., -2.85), (0., 0., -2.85),
                        (0., 0., 2.85), (-35., 0., 2.85)],
                       [], [(0, 1, 2, 3)])
        me.update()
        ob = bpy.data.objects.new("Toberas · Cizalla", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = centro
        me.materials.append(mat)
        ob.visible_shadow = False
        ob.visible_diffuse = False
        ob.visible_glossy = False


def _encendido_toberas(n):
    """Cuatro motores, cuatro dominios independientes y un material."""
    bocas = sorted((o for o in bpy.data.objects
                    if o.name.startswith("Escape_Aire_")),
                   key=lambda o: o.matrix_world.translation.y)
    if not bocas:
        return
    mat = _mat_toberas(n)
    col = bpy.context.scene.collection
    for boca in bocas:
        # Ejes separados 4.50 m: quedan 30 cm libres entre dominios.
        # El soporte radial termina 50 cm antes de la pared.
        gas = X.dominio("Toberas · " + boca.name,
                        -2.30, 26., 2.10, 2.10, col, n=48, m=2)
        gas.data.materials.append(mat)
        X._colocar(gas, boca)
        gas.visible_shadow = False
        gas.visible_diffuse = False
        gas.visible_glossy = True
        gas.visible_transmission = True

        # Retorno real sobre el metal y la película de agua. Su fuente
        # queda junto al labio y no dibuja una segunda bola aguas abajo.
        p = boca.matrix_world.translation - Vector((.42, 0., 0.))
        luz = _luz("Toberas · Retorno azul", p, (.32, .56, 1.), .72)
        for f, t, _ in _tiempos(n):
            k = .025 + .975 * _rampa(.08, .76, t)
            luz.energy = 118. * k
            luz.keyframe_insert("energy", frame=f)

    _calor_toberas(n, bocas)


def toberas(n):
    _nave()
    _encendido_toberas(n)
    _amanecer(-1.35)
    _nubes()
    _pista()
    cam = _camara(55)
    for f, t, s in _tiempos(n):
        _mirar(cam, f, (-115 + 7 * s, -29 - 8 * s, G + 1.6 + .6 * s),
               (-60., -.4 - 1.6 * s, G + 5.3))


def _vortices(n, t0):
    """Filamentos de condensación, sólo al despegar en aire húmedo.
    El gas se enfría en el núcleo del vórtice y vuelve a evaporarse.
    """
    mat = bpy.data.materials.new("Núcleos de punta")
    N = MAT.Nodos(mat)
    x, y, z, r = X._local(N)
    radio = N.m("ADD", .11, N.m("MULTIPLY", .008, x))
    nucleo = X._gauss(N, r, radio)
    longitud = N.m("MULTIPLY", N.suave(x, 0., 3.), N.suave(x, 81., 11.))
    tiempo = N.n("ShaderNodeValue").outputs[0]
    factor = N.n("ShaderNodeValue").outputs[0]
    for f, _, _ in _tiempos(n):
        t = t0 + (f - 1) / FPS
        tiempo.default_value = t * 33.
        tiempo.keyframe_insert("default_value", frame=f)
        factor.default_value = .56 * _rampa(-.4, 1.5, t) * (1. - _rampa(6., 10., t))
        factor.keyframe_insert("default_value", frame=f)
    remolino = N.n("ShaderNodeTexNoise")
    remolino.inputs["Scale"].default_value = 1.6
    N._in(remolino.inputs["Vector"], N.xyz(N.m("SUBTRACT", N.m("MULTIPLY", x, .31), tiempo), y, z))
    vapor = N.n("ShaderNodeVolumeScatter")
    vapor.inputs["Anisotropy"].default_value = .38
    N._in(vapor.inputs["Density"], N.m("MULTIPLY", N.m("MULTIPLY", nucleo, longitud),
                                       N.m("MULTIPLY", factor, remolino.outputs["Fac"])))
    N._in(N.n("ShaderNodeOutputMaterial").inputs["Volume"], vapor.outputs[0])
    for lado in ("Izq", "Der"):
        punta = bpy.data.objects.get("Punta_Cristal_" + lado)
        if punta is None:
            continue
        ob = X.dominio("Condensación_" + lado, 0., 82., .24, 1.75, bpy.context.scene.collection)
        ob.data.materials.append(mat)
        ob.location = punta.matrix_world.translation
        # Aguas abajo, la estela va algo por encima del eje de la aeronave.
        ob.rotation_euler = (0., math.radians(-2.), math.pi)
        ob.visible_shadow = False


def _trayectoria(nave, ruedas, f, t):
    # Tiempo respecto al último contacto. Rotación alrededor del eje de los
    # bogies con compensación de cabeceo mientras las ruedas siguen en pista.
    th = math.radians(5.2 * _rampa(-2., .3, t) + 6.8 * _rampa(0., 4.6, t))
    xp = TG.X(TG.SI.TREN["principal"]["s"])
    zp = G + TG.SI.TREN["principal"]["rueda_r"]
    c, s = math.cos(th), math.sin(th)
    distancia = V * t + .5 * A * t * t
    aire = max(t, 0.)
    h = 19. * (aire - 4. * (1. - math.exp(-aire / 4.)))
    nave.location = (distancia + xp * (1. - c) + zp * s, 0., h - xp * s + zp * (1. - c))
    nave.rotation_euler.y = -th
    nave.keyframe_insert("location", frame=f)
    nave.keyframe_insert("rotation_euler", frame=f)
    for nombre in ("Tren_Principal_D_Bogie", "Tren_Principal_I_Bogie"):
        bogie = bpy.data.objects.get(nombre)
        if bogie:
            # El bogie nivela el cabeceo además de la rotación del muñón.
            # Tras despegar se alinea con la nave antes de la retracción.
            ang = bpy.data.objects[nombre.replace("_Bogie", "_Munon")]["abajo"]
            if t < 4.:
                bogie.rotation_euler.y = -ang + th * (1. - _rampa(0., 1.5, t))
                bogie.keyframe_insert("rotation_euler", frame=f)
    for rueda, radio, contacto in ruedas:
        # La nariz deja de rodar antes. El freno detiene el giro al guardarse.
        dt = max(0., t - contacto)
        d = distancia if not dt else (V * contacto + .5 * A * contacto ** 2
                                      + (V + A * contacto) * 1.3 * (1. - math.exp(-dt / 1.3)))
        rueda.rotation_euler.y = d / radio
        rueda.keyframe_insert("rotation_euler", frame=f)
    return nave.location.copy()


def _rodadura():
    ruedas = []
    for o in bpy.data.objects:
        if o.name.startswith("Tren_") and "_Llanta" in o.name:
            nariz = o.name.startswith("Tren_Nariz")
            clave = "nariz" if nariz else "principal"
            ruedas.append((o, TG.SI.TREN[clave]["rueda_r"], -2. if nariz else 0.))
    return ruedas


def carrera(n):
    from salida_pista import carrera as construir
    construir(n)


def repliegue(n):
    from salida_costa import repliegue as construir
    construir(n)


def _bruma_alta(tierra):
    """Perspectiva aérea de la capa baja a lo largo de la visual rasante."""
    for ob in tierra.children:
        nt = ob.data.materials[0].node_tree
        superficie = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
        destino = superficie.outputs[0].links[0].to_socket
        cam = nt.nodes.new("ShaderNodeCameraData")
        k = nt.nodes.new("ShaderNodeMapRange")
        k.inputs["From Min"].default_value = 350.
        k.inputs["From Max"].default_value = 4750.
        k.inputs["To Min"].default_value = .10
        k.inputs["To Max"].default_value = .89
        nt.links.new(cam.outputs["View Distance"], k.inputs["Value"])
        bruma = nt.nodes.new("ShaderNodeEmission")
        bruma.inputs["Color"].default_value = (.28, .46, .73, 1.)
        bruma.inputs["Strength"].default_value = .65
        mezcla = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(k.outputs[0], mezcla.inputs[0])
        nt.links.new(superficie.outputs[0], mezcla.inputs[1])
        nt.links.new(bruma.outputs[0], mezcla.inputs[2])
        nt.links.new(mezcla.outputs[0], destino)


def hipersonico(n):
    from salida_altura import hipersonico as construir
    construir(n)


def _ampliar(nt):
    """Usar el vocabulario de materiales sin borrar el árbol de origen."""
    N = MAT.Nodos.__new__(MAT.Nodos)
    N.nt, N.x = nt, 400
    return N


def _nubes():
    """Dos bancos a distinta altura sobre el cielo físico del Golfo.

    La componente vertical comprime los cirros hacia el horizonte. La luz
    sigue entrando por el disco solar, incluso detrás de los velos altos.
    """
    nt = bpy.context.scene.world.node_tree
    N = _ampliar(nt)
    fondo = next(b for b in nt.nodes if b.type == 'BACKGROUND')
    cielo = fondo.inputs[0].links[0].from_socket
    direccion = N.n("ShaderNodeTexCoord").outputs["Generated"]
    x, y, z = N.sep(direccion)
    mul = lambda a, b: N.m('MULTIPLY', a, b)
    add = lambda a, b: N.m('ADD', a, b)
    umbral = N.suave(z, .005, .066)
    sol = N.v('DOT_PRODUCT', direccion, (-.8734, .4841, .05234))
    luz = N.suave(sol, -.2, 1.)
    tono = N.mezcla(luz, (2.35, 1.24, .78, 1.), (6.1, 2.86, 1.24, 1.))
    sombra = N.mezcla(luz, (.31, .41, .61, 1.), (1.05, .76, .71, 1.))

    def ruido(p, escala, detalle, rugosidad):
        r = N.n("ShaderNodeTexNoise")
        N._in(r.inputs["Vector"], p)
        r.inputs["Scale"].default_value = escala
        r.inputs["Detail"].default_value = detalle
        r.inputs["Roughness"].default_value = rugosidad
        return r.outputs["Fac"]

    dist = N.m('DIVIDE', 1., add(.082, N.m('MAXIMUM', z, .0)))
    cirros = ruido(N.xyz(mul(mul(x, dist), .54), mul(y, dist), 5.6), 2.4, 7., .61)
    velo = mul(mul(umbral, .44), N.suave(cirros, .50, .68))
    fondo_alto = N.mezcla(velo, cielo, tono)
    # En la capa baja, el lado iluminado de cada cúmulo mira al oeste.
    p = N.xyz(mul(x, 1.9), mul(y, 2.3), mul(z, 5.6))
    masa = ruido(p, 3.7, 7., .58)
    vecino = ruido(N.v("ADD", p, (-.038, .021, -.047)), 3.7, 5., .58)
    relieve = add(N.m("SUBTRACT", masa, vecino), mul(z, .32))
    base = N.mezcla(N.suave(relieve, -.055, .108), tono, sombra)
    cobertura = mul(umbral, N.suave(masa, add(.475, mul(.38, z)), add(.55, mul(.38, z))))
    color = N.mezcla(mul(.81, cobertura), fondo_alto, base)
    N._in(fondo.inputs[0], N.mezcla(N.suave(sol, .9991, .99998), color, cielo))


def _luz_rebote(x, y, z, ancho, potencia, tinte):
    d = bpy.data.lights.new("Rebote plataforma", 'AREA')
    d.shape, d.size, d.size_y = 'RECTANGLE', ancho, ancho * .36
    d.color, d.energy = tinte, potencia
    d.specular_factor = .38
    o = bpy.data.objects.new(d.name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = (x, y, z)
    o.rotation_euler.x = math.pi
    o.visible_glossy = False


def _plataforma(n, carro):
    """Servicio de madrugada. Ámbar a bordo, luz fría desde la plataforma."""
    def emisor(nombre, tinte, fuerza):
        return MAT.principled(nombre, **{"Emission Color": (*tinte, 1.),
                                         "Emission Strength": fuerza})[0]

    frio = (.54, .76, 1.)
    calido = (1., .53, .20)
    diodo = emisor("Balizaje frío", frio, 72.)
    guia = emisor("Guía ámbar", calido, 26.)
    rojo = emisor("Obstáculo", (1., .023, .005), 110.)
    metal = T.metal("Acero de tierra", (.22, .265, .30), .52)
    col = bpy.context.scene.collection

    def caja(c, dims, mat, padre=None):
        ob = TG.caja("Equipo de tierra", c, dims, col)
        ob.data.materials.append(mat)
        ob.parent = padre
        return ob

    for x, y, lado in ((-34, -16, 24), (-10, -10, 22), (19, -5, 16)):
        _luz_rebote(x, y, G + .38, lado, 16500., frio)
    for x, y in ((-38, -19), (-25, -14), (-14, -7.5), (2, -8), (21, -4)):
        z = TG.zb(60 - x, y)
        caja((x, y, z - .038), (.85, .24, .105), diodo)
        _luz("Servicio", (x, y, z - .50), frio, .58, 920.)
    _luz("Acceso", (-15., -1., G + 5.8), calido, .7, 900.)
    _luz("Inspección", (-23., -8., G + 2.), calido, 1.4, 460.)
    _luz("Rodaje", (32.7, 0., G + 2.75), (1., .94, .84), .32, 1350.)
    for k in range(26):
        pel = bpy.data.objects["Escalinata_Peldano_" + str(k)]
        for lado in (-1., 1.):
            caja((0., lado * 1.11, .012), (.20, .05, .065), guia, pel)

    # Remolque de energía con lanzadera y bobinas.
    carcasa = MAT.principled("Generador", **{"Base Color": (.84, .34, .045, 1)})[0]
    rueda = T.metal("Goma", (.022, .023, .022), .9)
    caja((-34, -12, G + .88), (4., 1.9, 1.16), carcasa)
    for i in range(11):
        caja((-35.65 + .12*i, -12.96, G + 1.00), (.065, .06, .68), metal)
    for x in (-35.3, -32.7):
        for y in (-11, -13):
            TG.cilindro("Neumático", (x, y - .15, G + .36), (x, y + .15, G + .36),
                        .36, col).data.materials.append(rueda)
    for signo in (-1, 1):
        caja((-3.118, signo * .99, .76), (.055, .23, .156), rojo, carro)
        caja((3.21, signo * .94, .86), (.09, .32, .14), diodo, carro)
        caja((2.30, signo * 1.184, 1.70), (1.39, .03, .65), metal, carro)
        caja((-.9, signo * 1.208, 1.42), (.024, .02, 1.88), metal, carro)
    _operario(-29., -12.6)
    # Torre en el extremo oriental, cabina acristalada y corona de antenas.
    x, y = 294., 91.
    caja((x, y, G + 13.), (5., 5., 26.), metal)
    caja((x, y, G + 26.), (13., 13., 2.), metal)
    caja((x, y, G + 29.), (11., 11., 4.), metal)
    caja((x, y, G + 31.), (14., 14., .68), metal)
    for i in range(-3, 4):
        caja((x - 5.54, y + i*1.45, G + 29.4), (.1, 1.24, 1.55), guia if i % 3 else metal)
        caja((x + i*1.45, y - 5.54, G + 29.4), (1.24, .1, 1.55), guia if i%2 else metal)
    for dx, altura in ((-4, 35), (2, 40)):
        caja((x+dx, y, G + (altura+31)/2), (.23, .23, altura-31), metal)
        caja((x+dx, y, G + altura), (.52, .52, .6), rojo)
    for j in range(3):
        y = 24. + 45.*j
        caja((325., y, G + 6.), (39., 42., 12.), metal)
        for i in range(-8, 9):
            caja((305.4, y + 2.26*i, G + 9.), (.25, 1.9, 1.15), guia if (j+i)%4 else metal)
            caja((305.4, y + 2.26*i, G + 4.), (.25, .16, 8.), rueda)
    for i in range(6):
        caja((188., -52. + 29.*i, G + 6.), (.22, .22, 12.), metal)
        caja((188., -52. + 29.*i, G + 12.), (.7, 1.32, .45), diodo)
