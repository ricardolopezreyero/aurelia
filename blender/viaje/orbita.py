# AURELIA-300 · El viaje · Ricardo López Reyero
"""Cámaras solidarias con la trayectoria, independientes de la actitud de la nave."""
import math

import bpy
from mathutils import Matrix, Vector

import escena as E
import escena_mov as MOV
import escena_motores as EM
import orbita_plasma
import orbita_muelle
import materiales as MAT
import motores_geo as MG
import planetas
import tren_geo as TG

_RLR = "Ricardo López Reyero"
SOL = Vector((-.84, .42, .34)).normalized()
CG = Vector((-18., 0., 0.))
RAD = math.radians


def _reloj(n):
    for f in range(1, n+1):
        t = (f-1)/(n-1)
        yield f, .42*t + .58*MOV.suave(t)


def _nave(expo, fondo, motor=None, potencia=.4, distancia=1., detalle=False):
    TG.desplegar()
    MG.tomas(1.)
    E.winglets(0.)
    MAT.asignar(brillo_venas=.42 if motor else .09, ima=3.2)
    bpy.context.view_layer.update()
    if motor:
        orbita_plasma.escapes(motor, potencia, detalle)
    # Sólo el hardware y los focos están presentes al crear el padre.
    raiz = E.mover_nave()
    _cielo(fondo)
    sol = E.sol(SOL, 5.2/distancia**2)
    sol.data.angle = RAD(.53/distancia)
    bpy.context.scene.view_settings.exposure = expo
    return raiz


def _cielo(fondo):
    # Coordenadas ecuatoriales del mapa NASA. Un único polo galáctico
    # en todo el viaje, sin trasladar las estrellas al mover la cámara.
    mundo = planetas.estrellas(fondo)
    nt = mundo.node_tree
    env = next(o for o in nt.nodes if o.type == 'TEX_ENVIRONMENT')
    bg = next(o for o in nt.nodes if o.type == 'BACKGROUND')
    def marco(vista, norte):
        z = Vector(vista).normalized()
        x = Vector(norte).cross(z).normalized()
        return Matrix((x, z.cross(x), z))
    origen = marco((0, 110, -58), (.70, .44, .80))
    destino = marco((-.055, -.874, -.485), (-.868, -.198, .456))
    giro = nt.nodes.new('ShaderNodeVectorRotate')
    giro.rotation_type = 'EULER_XYZ'
    giro.inputs['Rotation'].default_value = (destino.transposed() @ origen).to_euler()
    nt.links.new(env.inputs[0].links[0].from_socket, giro.inputs['Vector'])
    nt.links.new(giro.outputs[0], env.inputs[0])
    # Exponer el negativo del cielo aparte de la iluminación del casco.
    rayo = nt.nodes.new('ShaderNodeLightPath')
    fuerza = nt.nodes.new('ShaderNodeMath')
    fuerza.operation = 'MULTIPLY_ADD'
    fuerza.inputs[1].default_value = 25 * fondo
    fuerza.inputs[2].default_value = fondo
    nt.links.new(rayo.outputs['Is Camera Ray'], fuerza.inputs[0])
    nt.links.new(fuerza.outputs[0], bg.inputs[1])


def _reflejo(pos, tono, energia, largo, ancho, mira=CG):
    # Fuente extendida, casi tangencial. Su reflejo barre el borde curvo
    # del casco sin alterar la posición del Sol ni iluminar el planeta.
    luz = bpy.data.lights.new("Rebote · filo", "AREA")
    luz.shape = "RECTANGLE"
    luz.size, luz.size_y = largo, ancho
    luz.energy, luz.color = energia, tono
    luz.diffuse_factor = .15
    o = bpy.data.objects.new(luz.name, luz)
    bpy.context.scene.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector(mira) - o.location).to_track_quat("-Z", "Y").to_euler()


def _actitud(nave, f, grados, centro):
    # El origen del modelo está 18 m por delante del centro de masa.
    rot = Matrix.Rotation(RAD(grados), 3, 'Z')
    nave.rotation_euler = (0., 0., RAD(grados))
    nave.location = Vector(centro) - rot @ CG
    for ruta in ("rotation_euler", "location"):
        nave.keyframe_insert(ruta, frame=f)


def _riel(n, pos, mira, mm, viaje, balance=0.):
    # Desplazamientos en los ejes de la óptica. Ausencia de paneo deliberada:
    # el fondo a infinito queda inmóvil incluso mientras el casco pasa cerca.
    cam = E.camara(pos, mira, mm, rodar=balance)
    M = cam.rotation_euler.to_matrix()
    delta = M @ Vector(viaje)
    for f, u in _reloj(n):
        cam.location = Vector(pos) + delta * (u-.5)
        cam.keyframe_insert("location", frame=f)
    return cam


def _direccion(cam, x, y):
    # Coordenadas respecto al centro en fracciones del ancho y alto completos.
    s = cam.data.sensor_width/cam.data.lens
    return (cam.rotation_euler.to_matrix() @ Vector((s*x, s*y*9/16, -1))).normalized()


def _traslado(obj, n, v):
    medio = obj.location.copy()
    for f in (1, n):
        obj.location = medio - Vector(v)*((f-(n+1)/2)/24/E.ESC)
        obj.keyframe_insert("location", frame=f)


def _potencia(n, inicial, final, inicio, fin):
    chorros = [o for o in bpy.data.objects if o.name.startswith("Chorro_Foco_")]
    luces = [o.data for o in bpy.data.objects if o.name.startswith("Luz_Foco_")]
    if len(chorros) != 2 or len(luces) != 2:
        raise RuntimeError("Se requieren los dos focos de fusión de la nave")
    salida = chorros[0].active_material.node_tree.nodes["fuerza"].outputs[0]
    fuentes = [(l, l.energy) for l in luces]
    base = salida.default_value
    for f, _ in _reloj(n):
        u = MOV.suave((f-inicio)/(fin-inicio))
        k = inicial + u*(final-inicial)
        # Se modifica también la emisión del material compartido. Al apagarse
        # no queda un núcleo diminuto encendido frente a la cámara de detalle.
        salida.default_value = k*base
        salida.keyframe_insert("default_value", frame=f)
        for luz, vatios in fuentes:
            luz.energy = vatios*k
            luz.keyframe_insert("energy", frame=f)
        for chorro in chorros:
            chorro.scale.x = .035 + .965*(1-(1-k)**3)
            chorro.keyframe_insert("scale", frame=f)


def fusion(n):
    _nave(-.30, .012, "fusion", .52)
    MOV.claves_alas(n, 25., 0., .05, 2.2)
    orbita_plasma.encendido_fusion(n)
    pos, mira = (129, -143, 105), (-20, 2, -9)
    cam = _riel(n, pos, mira, 46, (-9, 5, -19), -4)
    # Calcular el limbo con la cámara media, sin depender de frame_start.
    patron = E.camara(pos, mira, 46, rodar=-4)
    centro = E.centro_para_limbo(patron, -2.5, -12.)
    # Florida, Cuba y el banco turquesa de las Bahamas: la costa de donde salió.
    rot = E.rot_para_lugar(patron, centro, 23.6, -78.6, .06, -.27, 16.)
    g = rot.to_matrix().transposed() @ (-centro.normalized())
    bpy.context.scene.camera = cam
    tierra = planetas.planeta("tierra", centro, E.R_T, SOL, lat=math.degrees(math.asin(g.z)),
                              lon=math.degrees(math.atan2(g.y, g.x)))
    for capa in tierra.children:
        capa.rotation_euler = rot
    bpy.data.objects.remove(patron, do_unlink=True)
    _traslado(tierra, n, (3700, 0, 0))
    EM.aurora(centro, .55)


def muelle(n):
    _nave(.55, .031)
    bpy.context.view_layer.update()
    orbita_muelle.construir(n, _riel, _direccion, SOL)


def luna(n):
    _nave(.38, .038, "crucero", .34)
    _reflejo((12, 87, -4), (.63, .77, 1.), 225000., 115., 6.)
    cam = _riel(n, (37,-226,39), (9,0,6), 55, (-13, 5, -17), -9)
    # El teleobjetivo lleva el terminador hasta la aguja de proa.
    centro = _direccion(cam,.215,.085)*104000.
    mundo = planetas._planeta("luna", centro, 17374., SOL, lat=4, lon=11,
                              giro=-23, orbital=True)
    _traslado(mundo, n, (86400,0,0))


def corte(n):
    _nave(.6, .046, "crucero", .26, 1.26, detalle=True)
    _riel(n, (-90,-26,8), (-61,0,1), 62, (-3.4, .65, -3.7))
    _potencia(n, 1., 0., 14, 26)


def _volteo(n, segunda):
    nave = _nave(.68, .06, distancia=1.26)
    _reflejo((-7, 82, -11), (.50, .74, 1.), 165000., 140., 5.)
    _reflejo((46, -68, 19), (.50, .67, 1.), 9000., 70., 14.)
    # Dos extractos de la misma maniobra de 600 s. Avance y fondo comunes.
    # Con el eje óptico fijo, el cambio de lado sólo lo produce la nave.
    base = Vector((-18,-110,58))
    cam = E.camara(base, CG, 34, rodar=-24)
    eje = cam.rotation_euler.to_matrix()
    for f, u in _reloj(n):
        fase = (.64 if segunda else 0.) + .36*u
        _actitud(nave, f, 180*MOV.suave(fase), CG)
        cam.location = base + eje @ Vector((16-32*fase, 2.-4*fase, 15-23*fase))
        cam.keyframe_insert("location", frame=f)


def giro(n):
    _volteo(n, False)


def retorno(n):
    _volteo(n, True)


def frenado(n):
    nave = _nave(.71, .054, "crucero", .46, 1.26)
    for f in (1,n):
        _actitud(nave, f, 180., (0,0,0))
    _riel(n, (-58,-181,63), (1,0,0), 36, (-19, 2, -21))
    _potencia(n, 0., 1., 8, 32)


def marte(n):
    # Ya cortó lejos de Marte y recuperó proa para la entrada.
    _nave(.72, .019, distancia=1.52)
    cam = _riel(n, (-105,-167,71), (24,0,10), 41, (-11, -7, -17), -7)
    centro = _direccion(cam,.278,.025)*142000.
    mundo = planetas._planeta("marte", centro, 33895., SOL, lat=-19., lon=-94., giro=-14, orbital=True)
    _traslado(mundo, n, (5100,0,0))
