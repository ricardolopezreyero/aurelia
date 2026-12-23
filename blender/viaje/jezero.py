# RLR · AURELIA-300 · El viaje — llegada a Jezero · Ricardo López Reyero
"""El reloj de cada toma se reconstruye completo, incluso para un solo cuadro."""
import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import escena as E
import escena_motores as EM
import escena_trailer as T
import materiales as MAT
import motores_geo as MG
import tren_geo as TG
import planetas

_RLR = "Ricardo López Reyero"
TEX = Path(__file__).resolve().parent / "tex"
SOL = Vector((-.84, .42, .166)).normalized()
G = TG.SUELO
RAD = math.radians
# Salida de herramientas/motor_logica.py. Importar directamente motores.py
# reescribiría los datos del sitio. La curva tabulada tiene una muestra por s.
PISTA = json.loads((TEX.parents[2] / "sitio/datos/motor.json").read_text())["pista_marte"]
CARRERA = PISTA["carrera_m"]
FRENO = 50**2 / (2 * CARRERA)


def _suave(x):
    x = min(1., max(0., x))
    return x*x*(3-2*x)


def _clave(o, ruta, f, valor):
    setattr(o, ruta, valor)
    o.keyframe_insert(data_path=ruta, frame=f)


def _camara(n, mm, desde, hasta, mira, fin=None):
    """Trayectorias relativas en ejes de pista. El trípode acompaña la traslación."""
    c = E.camara(desde, mira, mm)
    def mover(f, origen):
        t = (f-1)/(n-1)
        u = .32*t + .68*_suave(t)
        pos = Vector(desde).lerp(Vector(hasta), u)
        obj = Vector(mira).lerp(Vector(fin or mira), u)
        _clave(c, "location", f, Vector(origen)+pos)
        q = (obj-pos).to_track_quat("-Z", "Y")
        _clave(c, "rotation_euler", f, q.to_euler("XYZ", c.rotation_euler))
    return mover


def _casco(expo, entrada=False):
    MAT.asignar(brillo_venas=.12 if entrada else 0., ima=2.)
    EM.ocultar_interior()
    MG.tomas(1.)
    E.winglets(0 if entrada else 25)
    bpy.context.scene.view_settings.exposure = expo


def _sol(alto=False):
    luz = E.sol(SOL, 3.3 if alto else 4.2)
    luz.data.angle = RAD(.35)
    luz.data.color = (1., .91, .83) if alto else (1., .78, .58)
    if alto:
        E.mundo(0.)
    else:
        T.cielo_marte(SOL)
        mundo = bpy.context.scene.world.node_tree
        fondo = next(x for x in mundo.nodes if x.bl_idname == "ShaderNodeBackground")
        fondo.inputs["Strength"].default_value = .62


def entrada(n):
    import jezero_entrada
    jezero_entrada.entrada(n)


def _avisar(nombre, causa):
    print(f"[Jezero] AVISO {nombre}: {causa}. Respaldo local de blender/tex y terreno procedural.")


def _recorte():
    try:
        cfg = json.loads((TEX/"jezero.json").read_text())
        lado, zmin, zmax = (float(cfg[k]) for k in ("lado_m", "min", "max"))
        if not (lado > 0 and zmax > zmin):
            raise ValueError("límites incompatibles")
    except (OSError, ValueError, KeyError, TypeError) as e:
        _avisar("jezero.json", e)
        return 45000., None, None
    try:
        # OpenImageIO entrega la fila norte primero. Un DTM entero sin signo
        # normalizado se expande con min/max. El firmado o flotante lleva metros.
        a = planetas.leer_tiff(str(TEX/"jezero_altura.tif"))
        tipo = a.dtype
        a = a.astype(np.float32, copy=False)
        if tipo.kind == "u":
            a = zmin + (zmax-zmin)*a/np.iinfo(tipo).max
        elif tipo.kind == "f" and np.nanmin(a) >= 0 and np.nanmax(a) <= 1:
            a = zmin + (zmax-zmin)*a
        np.nan_to_num(a, copy=False, nan=(zmin+zmax)*.5)
        np.clip(a, zmin, zmax, out=a)
    except Exception as e:
        _avisar("jezero_altura.tif", e)
        a = None
    try:
        foto = bpy.data.images.load(str(TEX/"jezero_orto.tif"), check_existing=True)
        foto.colorspace_settings.name = "Non-Color"
        if not foto.size[0]:
            raise ValueError("ortofoto ilegible")
    except Exception as e:
        _avisar("jezero_orto.tif", e)
        foto = None
    return lado, a, foto


def _rampa(x):
    k = np.clip(x, 0., 1.)
    return k*k*(3.-2.*k)


def _malla(lado, a, lejos):
    # Más muestras en la franja de la pista. El DTM conserva su escala vertical.
    # Una retícula extensa evita que aparezcan los bordes del recorte en el aire.
    def eje(d, m):
        u = np.linspace(-1., 1., 2*m+1)
        return d*u + (68000-d)*u**5
    x, y = np.meshgrid(eje(9000 if lejos else 4200, 700), eje(4200 if lejos else 1400, 550))
    z = (72*np.sin(x/1370+y/3550)*np.cos(y/1325-x/2430)
         + 24*np.sin(y/416+.4*np.sin(x/95))*np.cos(x/580)
         + 5*np.sin(x/84)*np.sin(y/163))
    if a is not None:
        h, w = a.shape
        u = np.clip((.5 + x/lado)*w-.5, 0., w-1.0001)
        v = np.clip((.5 - y/lado)*h-.5, 0., h-1.0001)
        i, j = u.astype(np.int32), v.astype(np.int32)
        xi, eta = u-i, v-j
        relieve = ((1-eta)*((1-xi)*a[j,i]+xi*a[j,i+1])
                   + eta*((1-xi)*a[j+1,i]+xi*a[j+1,i+1]))
        relieve -= relieve[len(y)//2, x.shape[1]//2]
        peso = _rampa((.5-np.maximum(abs(x), abs(y))/lado)/.09)
        z += peso*(relieve-z)
    # Excavación de la explanada, arcenes, colonia y curvatura al horizonte.
    distancia = np.hypot(np.maximum(abs(x)-3250., 0.), np.maximum(abs(y)-88., 0.))
    base = np.hypot(np.maximum(abs(x-800)-255, 0), np.maximum(abs(y-505)-180, 0))
    if lejos:
        z *= 1.65
        distancia = base = 1000.
    z = G-.025 + (z-(x*x+y*y)/6779000.)*_rampa(distancia/720)*_rampa(base/530)
    m, n = x.shape
    puntos = np.stack((x,y,z), axis=-1).astype(np.float32)
    p = np.arange(n*m, dtype=np.int32).reshape(m,n)[:-1,:-1]
    caras = np.stack((p,p+1,p+1+n,p+n), axis=-1)
    me = bpy.data.meshes.new("Jezero · levantamiento")
    me.vertices.add(n*m)
    me.vertices.foreach_set("co", puntos.ravel())
    me.loops.add(caras.size)
    me.polygons.add(p.size)
    me.polygons.foreach_set("loop_start", np.arange(0, caras.size, 4, dtype=np.int32))
    me.loops.foreach_set("vertex_index", caras.ravel())
    me.polygons.foreach_set("use_smooth", np.ones(p.size, dtype=bool))
    me.update(calc_edges=True)
    return me


def _regolito(lado, foto, lejos):
    # Se conserva el microrelieve del tráiler y se registra la misma ortofoto
    # en la malla y el material. La imagen global sólo aporta tono de respaldo.
    mat = T.mat_regolito()
    nt = mat.node_tree
    bs = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    salida = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    base = bs.inputs["Base Color"].links[0].from_socket
    tc = nt.nodes.new("ShaderNodeTexCoord")
    uv = nt.nodes.new("ShaderNodeVectorMath")
    uv.operation = "MULTIPLY_ADD"
    nt.links.new(tc.outputs["Object"], uv.inputs[0])
    if foto:
        uv.inputs[1].default_value = (1/lado, 1/lado, 0)
        uv.inputs[2].default_value = (.5,.5,0)
    else:
        foto = MAT.imagen("Mapa Jezero", "tex-marte.jpg", False)
        uv.inputs[1].default_value = (1/1500000, 1/750000, 0)
        uv.inputs[2].default_value = (.5+77.45/360, .5+18.44/180, 0)
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image, img.extension = foto, "CLIP"
    nt.links.new(uv.outputs[0], img.inputs[0])
    mezcla = nt.nodes.new("ShaderNodeMix")
    mezcla.data_type = "RGBA"
    mezcla.blend_type = "MULTIPLY"
    # Fundir los últimos metros del recorte sin teselar la ortofoto.
    borde = nt.nodes.new("ShaderNodeVectorMath")
    borde.operation = "LENGTH"
    relativo = nt.nodes.new("ShaderNodeVectorMath")
    relativo.operation = "MULTIPLY_ADD"
    relativo.inputs[1].default_value = (2.,2.,0.)
    relativo.inputs[2].default_value = (-1.,-1.,0.)
    nt.links.new(uv.outputs[0], relativo.inputs[0])
    nt.links.new(relativo.outputs[0], borde.inputs[0])
    mascara = nt.nodes.new("ShaderNodeMapRange")
    mascara.interpolation_type = "SMOOTHSTEP"
    mascara.inputs["From Min"].default_value = .84
    mascara.inputs["To Min"].default_value = 1.
    mascara.inputs["To Max"].default_value = 0.
    nt.links.new(borde.outputs[1], mascara.inputs[0])
    nt.links.new(mascara.outputs[0], mezcla.inputs[0])
    nt.links.new(base, mezcla.inputs[6])
    tono = nt.nodes.new("ShaderNodeMapRange")
    tono.inputs["From Max"].default_value = .85
    tono.inputs["To Min"].default_value = .14 if lejos else .37
    tono.inputs["To Max"].default_value = 1.85 if lejos else 1.38
    nt.links.new(img.outputs["Color"], tono.inputs[0])
    nt.links.new(tono.outputs[0], mezcla.inputs[7])
    nt.links.new(mezcla.outputs[2], bs.inputs["Base Color"])
    # El color de la neblina coincide con el fondo de cielo_marte al ras.
    cam = nt.nodes.new("ShaderNodeCameraData")
    k = nt.nodes.new("ShaderNodeMapRange")
    k.interpolation_type = "SMOOTHSTEP"
    k.inputs["From Min"].default_value = 7400 if lejos else 600
    k.inputs["From Max"].default_value = 29200 if lejos else 21300
    nt.links.new(cam.outputs["View Distance"], k.inputs["Value"])
    bruma = nt.nodes.new("ShaderNodeEmission")
    bruma.inputs["Color"].default_value = (.53,.37,.25,1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(k.outputs[0], mx.inputs[0])
    nt.links.new(bs.outputs[0], mx.inputs[1])
    nt.links.new(bruma.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], salida.inputs[0])
    return mat


class _Detalle(MAT.Nodos):
    def __init__(self, mat):
        self.nt = mat.node_tree
        self.x = 1200


def _losas(mat):
    N = _Detalle(mat)
    bs = next(n for n in N.nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    tono = bs.inputs["Base Color"].links[0].from_socket
    p = N.n("ShaderNodeTexCoord").outputs["Object"]
    x, y, _ = N.sep(p)
    mul = lambda a,b: N.m("MULTIPLY",a,b)
    suma = lambda a,b: N.m("ADD",a,b)
    ay = N.m("ABSOLUTE", y)
    pavimento = N.m("SUBTRACT",1.,N.suave(ay,43.,46.))
    def grano(escala,vec):
        ruido = N.n("ShaderNodeTexNoise")
        ruido.inputs["Scale"].default_value = escala
        ruido.inputs["Detail"].default_value = 3
        N._in(ruido.inputs[0],vec)
        return ruido.outputs[0]
    fino = grano(24.,p)
    arena = grano(3.7,p)
    # Losas de ocho por seis metros, sellado y árido en el labio.
    u,v = mul(x,.125),mul(suma(y,3.),1/6)
    def junta(a):
        d = N.m("PINGPONG",mul(a,2.),1.)
        return N.surco(d,.014,.009)
    corte = mul(pavimento,N.m("MAXIMUM",junta(u),junta(v)))
    manchas = N.ruido(N.xyz(N.m("FLOOR",u), N.m("FLOOR",v)))
    linea = N.surco(suma(ay,-5.2),1.3,1.25)
    marcas = mul(linea,grano(1.4,N.xyz(mul(x,.042),mul(y,4.))))
    escala = suma(.45,suma(mul(.44,arena),mul(.65,fino)))
    escala = suma(escala,mul(pavimento,suma(mul(.21,manchas),mul(-.52,marcas))))
    color = N.v("MULTIPLY",tono,escala)
    N._in(bs.inputs["Base Color"],N.mezcla(mul(corte,.8),color,(.024,.013,.012,1)))
    relieve = N.n("ShaderNodeBump")
    relieve.inputs["Strength"].default_value = .54
    relieve.inputs["Distance"].default_value = .012
    N._in(relieve.inputs["Height"],suma(suma(fino,mul(arena,1.4)),mul(-1.9,corte)))
    N._in(bs.inputs["Normal"],relieve.outputs[0])
    N._in(bs.inputs["Roughness"],suma(.47,mul(.43,arena)))


def _gravilla():
    # Una malla compacta, con piedras de tamaños distintos semienterradas.
    rng = np.random.default_rng(300)
    n = 32000
    x = rng.uniform(-425,1040,n)
    y = rng.uniform(46,79,n)*rng.choice((-1.,1.),n)
    x[:8000],y[:8000] = rng.uniform(-180,135,8000),rng.uniform(-32,-6,8000)
    r = .012+.19*rng.random(n)**4
    r[:8000] *= .14
    xyz = np.stack((x,y,np.where(abs(y)<61,G,G-.025)),axis=-1)
    lados = np.array([[1,0,0],[0,1,0],[-1,0,0],[0,-1,0],[0,0,1],[0,0,-1]])
    v = lados[None,:,:]*rng.uniform(.45,1.35,(n,6,3))+rng.normal(0,.16,(n,6,3))
    v[:,:,2] *= .64
    v = xyz[:,None,:]+v*r[:,None,None]
    caras = [(k,(k+1)%4,4) for k in range(4)]+[((k+1)%4,k,5) for k in range(4)]
    indices = (np.array(caras)[None,:,:]+6*np.arange(n)[:,None,None]).astype(np.int32)
    m = bpy.data.meshes.new("Escoria")
    m.vertices.add(6*n)
    m.vertices.foreach_set("co",v.astype(np.float32).ravel())
    m.loops.add(indices.size)
    m.polygons.add(8*n)
    m.polygons.foreach_set("loop_start",np.arange(0,indices.size,3,dtype=np.int32))
    m.loops.foreach_set("vertex_index",indices.ravel())
    for valor in (.11,.19,.29,.38):
        m.materials.append(MAT.principled("Grava", **{"Base Color":(valor,.48*valor,.28*valor,1.)})[0])
    m.polygons.foreach_set("material_index",np.repeat(rng.integers(4,size=n,dtype=np.int32),8))
    m.update(calc_edges=True)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(m.name,m))


def _pista(lejos=False):
    _sol()
    lado, dem, foto = _recorte()
    suelo = bpy.data.objects.new("Delta", _malla(lado, dem, lejos))
    bpy.context.scene.collection.objects.link(suelo)
    suelo.data.materials.append(_regolito(lado, foto, lejos))
    if lejos:
        # El delta está al oeste del umbral. En el tramo alto el eje óptico
        # corta el terreno varios kilómetros por delante y al norte.
        suelo.location = (-23900, 3850, 0)
        return
    mat = T.mat_pista(asfalto=((.095,.055,.036,1),(.19,.12,.079,1)),
                      tierra_c=((.28,.112,.05,1),(.42,.21,.098,1)),
                      pintura_c=(.62,.51,.39,1))
    _losas(mat)
    _gravilla()
    T.plano("Regolito sinterizado", -3200,3200,-61,61,G,mat)
    T.luces_pista(G,-3180,107,60,y=45.5,fuerza=14)
    T.colonia(G)


def _cohetes():
    bpy.context.view_layer.update()
    chorro, luces = T.cohetes_vientre()
    # Celdas de compresión y una vaina estriada, cada vez más abierta.
    mat = next(o for o in bpy.data.objects if o.name.startswith("Chorro_Vientre")).active_material
    N = MAT.Nodos(mat)
    x,y,z = N.sep(N.n("ShaderNodeTexCoord").outputs["Object"])
    mul = lambda a,b: N.m("MULTIPLY", a,b)
    suma = lambda a,b: N.m("ADD",a,b)
    d = mul(z,-1.)
    chorro = N.n("ShaderNodeValue")
    reloj = N.n("ShaderNodeValue").outputs[0]
    flujo = N.n("ShaderNodeTexNoise")
    N._in(flujo.inputs["Vector"], N.xyz(x,y,suma(mul(d,.26),mul(reloj,-3.3))))
    flujo.inputs["Scale"].default_value = 2.8
    flujo.inputs["Detail"].default_value = 3.
    fac = flujo.outputs[0]
    fase = suma(mul(d,2.7),mul(fac,1.6))
    onda = N.m("COSINE", fase)
    radio = suma(suma(.81,mul(d,.215)),mul(.12,onda))
    u = N.m("DIVIDE", N.v("LENGTH", N.xyz(x,y)),radio)
    piel = N.surco(suma(u,-.84),.09,.14)
    eje = N.m("SUBTRACT",1.,N.suave(u,.04,.76))
    celdas = N.m("POWER", mul(.5,suma(1.,onda)),3.)
    vena = mul(eje,suma(.45,mul(1.48,celdas)))
    vaina = mul(piel,suma(.09,mul(.44,N.suave(fac,.3,.68))))
    fondo = mul(N.suave(d,0.,.18), N.m("EXPONENT",mul(-.23,d)))
    intensidad = mul(mul(chorro.outputs[0],4.4),mul(fondo,suma(vena,vaina)))
    emision = N.n("ShaderNodeEmission")
    N._in(emision.inputs["Color"],N.mezcla(eje,(.24,.43,1.,1.),(.91,.91,1.,1.)))
    N._in(emision.inputs["Strength"],intensidad)
    N._in(N.n("ShaderNodeOutputMaterial").inputs["Volume"],emision.outputs[0])
    if len(luces) != 6:
        raise ValueError("La llegada necesita las seis campanas de aurelia_alta")
    # El material de las seis gargantas también se apaga al tocar tierra.
    boca = next(o for o in bpy.data.objects if o.name.startswith("Boca_Vientre"))
    bs = next(x for x in boca.active_material.node_tree.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled")
    def empuje(f, k):
        _clave(reloj,"default_value",f,f/24)
        _clave(chorro.outputs[0], "default_value", f, .63*k)
        _clave(bs.inputs["Emission Strength"], "default_value", f, 27*k)
        for l in luces:
            _clave(l.data, "energy", f, 6000*k)
    return empuje


def _aproximacion(n, inicio, cam):
    empuje = _cohetes()
    if inicio == 133:
        TG.desplegar(tren=0, cohetes=1)
    else:
        TG.animar([(f, _suave((f-5)/(n-11))) for f in range(n+2)], cohetes=1)
    nave = E.mover_nave()
    _pista(inicio == 133)
    if inicio == 133:
        next(x for x in bpy.context.scene.world.node_tree.nodes if x.bl_idname == "ShaderNodeBackground").inputs["Strength"].default_value = .35
    curva = np.asarray(PISTA["curva"], dtype=float)
    velocidades = curva[:,2]
    camino = (velocidades[:-1]+velocidades[1:])*.5
    x = -np.r_[np.cumsum(camino[::-1])[::-1],0]-(PISTA["t"]-curva[-1,0])*50
    for f in range(n+2):
        t = (f-1)/24
        dt = inicio+t
        altura, cabeceo, mn = (np.interp(dt, curva[:,0], curva[:,k]) for k in (1,4,5))
        pos = (float(np.interp(dt, curva[:,0], x)), 0, float(altura))
        _clave(nave, "location", f, pos)
        _clave(nave, "rotation_euler", f, (0,-RAD(cabeceo),0))
        k = .63*_suave((t-3.15)/.20) if inicio == 133 else mn/5.3
        empuje(f, float(k))
        cam(f, pos)


def planeo(n):
    _casco(.06)
    cam = _camara(n,32,(12,-104,102),(75,-114,58),(-6,0,-4),(-4,0,-4))
    _aproximacion(n,133,cam)


def despliegue(n):
    _casco(-.38)
    # Por dentro del labio de la góndola derecha, detrás de la fila de proa.
    cam = _camara(n,24,(-9,-5.2,-15),(-12,-2.6,-13),(-24,-1.5,-7.5),(-26,-.6,-10.4))
    _aproximacion(n,240,cam)


def _polvo():
    """El tiempo local en cada punto es el que pasó desde el barrido de la tobera.

    El dominio queda quieto sobre la pista. Al cortar empuje cesa la inyección
    delante, pero el polvo ya levantado sigue abriéndose hacia los arcenes.
    """
    mat = bpy.data.materials.new("Jezero · onda de polvo")
    mat.cycles.volume_step_rate = .72
    N = MAT.Nodos(mat)
    x,y,z = N.sep(N.n("ShaderNodeTexCoord").outputs["Object"])
    t = N.n("ShaderNodeValue").outputs[0]
    suma = lambda a,b: N.m("ADD",a,b)
    mul = lambda a,b: N.m("MULTIPLY",a,b)
    neg = lambda a: N.m("SUBTRACT",1.,a)
    ay = N.m("ABSOLUTE", y)
    # El centro del frente empieza debajo de cada una de las dos filas.
    def fila(x0, ancho):
        paso = mul(suma(x,-x0), .02)
        edad = N.m("SUBTRACT", t, paso)
        radio = suma(ancho, mul(16., edad))
        borde = N.m("SUBTRACT", ay, radio)
        ancho_onda = suma(6., mul(6., N.m("MAXIMUM", edad, 0)))
        r = N.m("DIVIDE", borde, ancho_onda)
        onda = mul(neg(N.suave(r, 0., 1.)), suma(.14,mul(.86,N.suave(r,-1.1,0.))))
        alto = suma(1.65, mul(4.35, N.m("MAXIMUM",edad,0.)))
        columna = neg(N.suave(N.m("DIVIDE",z,alto), .05, 1.6))
        activa = mul(N.suave(paso,-9.7,-7.9), neg(N.suave(paso,0.,.50)))
        disipacion = mul(N.suave(edad,-.09,.15), neg(N.suave(edad,.1,3.25)))
        return mul(mul(onda,columna), mul(activa,disipacion))
    arena = suma(fila(-4.,7.), fila(-32.,4.))
    ruido = N.n("ShaderNodeTexNoise", noise_dimensions="4D")
    ruido.inputs["Scale"].default_value = .24
    ruido.inputs["Detail"].default_value = 5
    N._in(ruido.inputs["Vector"], N.xyz(suma(x,mul(t,-1.2)),suma(ay,mul(t,-11.)),mul(z,1.8)))
    N._in(ruido.inputs["W"], mul(t,.64))
    densidad = mul(.245, mul(arena,N.suave(ruido.outputs["Fac"], .39,.63)))
    densidad = mul(densidad,neg(N.suave(z,10.,15.)))
    vol = N.n("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (.85,.47,.22,1.)
    vol.inputs["Anisotropy"].default_value = .55
    N._in(vol.inputs["Density"],densidad)
    N._in(N.n("ShaderNodeOutputMaterial").inputs["Volume"],vol.outputs[0])
    T.caja("Regolito en suspensión",-525,34,-92,92,-.05,16,mat).location.z = G
    return t


def _rodadura():
    ruedas = []
    for o in bpy.data.objects:
        if "_Llanta" in o.name and o.name.startswith("Tren_"):
            nariz = o.name.startswith("Tren_Nariz")
            radio = TG.SI.TREN["nariz" if nariz else "principal"]["rueda_r"]
            ruedas.append((o,nariz,radio))
    apoyo_nariz = 50*(20/24)-.5*FRENO*(20/24)**2
    def girar(f, distancia):
        for o,nariz,r in ruedas:
            # La rueda de proa apoya veinte cuadros después de las principales.
            ang = max(0., distancia-(apoyo_nariz if nariz else 0.))/r
            _clave(o,"rotation_euler",f,(0,ang,0))
    return girar


def _final(n, t0, cam, expo, impacto=None):
    _casco(expo)
    empuje = _cohetes()
    girar = _rodadura()
    bogies = [(o,o.rotation_euler.y) for o in TG.piezas_moviles() if o.name.endswith("_Bogie")]
    nave = E.mover_nave()
    _pista()
    polvo = _polvo()
    for f in range(n+2):
        t = t0+(f-1)/24
        # Corregir alrededor del eje del bogie, no alrededor de la mitad del ala.
        th = RAD(.90)*(1.-_suave(t/(20/24)))
        z = 26.*math.sin(th)+(G+.78)*(1.-math.cos(th))+max(0.,-1.2*t)
        x = 50*t-.5*FRENO*max(0.,t)**2
        pos = (x,0,z)
        _clave(nave,"location",f,pos)
        _clave(nave,"rotation_euler",f,(0,-th,0))
        for b, ang in bogies:
            _clave(b,"rotation_euler",f,(0,ang+th,0))
        empuje(f,1.-_suave(t/.5))
        _clave(polvo,"default_value",f,t)
        girar(f,x)
        if impacto:
            impacto(f,t,nave)
        cam(f,pos)


def sustentacion(n):
    cam = _camara(n,35,(96,-91,-10),(65,-103,-6.7),(-16,0,-1),(-15,0,-1.5))
    _final(n,-5.5,cam,-.33)


def contacto(n):
    import jezero_contacto
    jezero_contacto.contacto(n)


def rodaje(n):
    import jezero_rodaje
    jezero_rodaje.rodaje(n)


