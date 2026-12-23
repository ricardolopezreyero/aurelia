# AURELIA-300 · El viaje · Ricardo López Reyero
"""La cámara de pista adelanta al bogie durante la transferencia de carga."""
import math
import random

import bpy
from mathutils import Vector

import jezero as J

_RLR = "Ricardo López Reyero"
G = J.G


def _ruedas():
    """Surcos circunferenciales en la banda y pernos solidarios a cada llanta."""
    caucho, N, bs = J.MAT.principled("Banda de aterrizaje", Roughness=.73)
    co = N.n("ShaderNodeTexCoord").outputs["Object"]
    x, y, z = N.sep(co)
    r = N.v("LENGTH", N.xyz(x,z))
    centro = N.m("ABSOLUTE",y)
    canales = N.m("MAXIMUM",N.surco(N.m("SUBTRACT",centro,.096),.021,.005),
                  N.surco(centro,.024,.004))
    flanco = N.m("MAXIMUM",N.surco(N.m("SUBTRACT",r,.56),.012,.006),
                 N.surco(N.m("SUBTRACT",r,.69),.015,.005))
    juntas = N.m("MAXIMUM",canales,flanco)
    grano = N.n("ShaderNodeTexNoise")
    N._in(grano.inputs["Vector"],co)
    grano.inputs["Scale"].default_value = 38.
    pista = N.m("MULTIPLY",N.suave(r,.731,.78),grano.outputs[0])
    color = N.mezcla(pista,(.023,.021,.020,1),(.082,.057,.04,1))
    N._in(bs.inputs["Base Color"],N.mezcla(juntas,color,(.008,.007,.006,1)))
    surcos = N.n("ShaderNodeBump",invert=True)
    N._in(surcos.inputs["Height"],juntas)
    surcos.inputs["Distance"].default_value = .01
    N._in(bs.inputs["Normal"],surcos.outputs[0])
    brida = J.MAT.metal_(("Brida de freno",(.19,.18,.17),.41))
    acero = J.MAT.metal_(("Pernos",(.49,.47,.46),.33))
    for o in list(bpy.data.objects):
        if not o.name.startswith("Tren_Principal") or "_Llanta" not in o.name:
            continue
        o.active_material = caucho
        if o.location.y > 0:
            continue
        def disco(x,z,y,radio,lados,mat):
            p = J.TG.cilindro("Buje",(x,-.188,z),(x,-y,z),radio,
                              bpy.context.scene.collection,v=lados)
            p.parent = o
            p.data.materials.append(mat)
            for cara in p.data.polygons:
                cara.use_smooth = False
            bisel = p.modifiers.new("Redondeado","BEVEL")
            bisel.width, bisel.segments = .004, 2
        disco(0,0,.205,.34,48,brida)
        disco(0,0,.225,.155,40,acero)
        for i in range(12):
            a = i*math.pi/6
            disco(.257*math.cos(a),.257*math.sin(a),.23,.032,6,acero)


def _reflejos(nave):
    # La rampa se modeló alrededor de su bisagra, con X local de −3.4 a 0.
    # El temple de Labio_Titanio usa la X del casco y cubría así toda la placa.
    titanio = J.MAT.principled("Titanio de rampa", **{
        "Base Color": (.135, .145, .16, 1), "Metallic": .78, "Roughness": .39})[0]
    for o in bpy.data.objects:
        if o.name.startswith("Rampa_"):
            o.active_material = titanio
    # Dos fuentes extensas pintan el cromo aun tras extinguirse los chorros.
    def area(nombre, pos, mira, color, vatios, ancho, alto):
        luz = bpy.data.lights.new(nombre, "AREA")
        luz.shape = "RECTANGLE"
        luz.size, luz.size_y = ancho, alto
        luz.color, luz.energy = color, vatios
        o = bpy.data.objects.new(nombre, luz)
        bpy.context.scene.collection.objects.link(o)
        o.parent = nave
        o.location = pos
        o.rotation_euler = (Vector(mira)-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        return luz

    area("Rebote de pista", (-26,-12,G+.35), (-25,-4,G+4),
         (1,.60,.37), 3900, 15, 5)
    area("Contraluz de poniente", (-34,1,G+3.4), (-26,-5,G+1.3),
         (1,.53,.25), 5800, 6, 2)
    area("Faros del tren", (-21,-6,G+4.7), (-26,-5,G),
         (.72,.84,1), 1650, 1.2,.45)
    area("Cielo en el acero", (-19,-14,G+2.2), (-26,-5,G+2),
         (.68,.81,1), 3100, 7, 2)


def _humo():
    """En el sistema del eje, el suelo retrocede a 50 m/s. Ensanchar la
    bocanada con la edad y dejar sólo arena parda tras el patinaje inicial."""
    mat = bpy.data.materials.new("Caucho y limos")
    N = J.MAT.Nodos(mat)
    t = N.n("ShaderNodeValue").outputs[0]
    suma = lambda a,b: N.m("ADD",a,b)
    mul = lambda a,b: N.m("MULTIPLY",a,b)
    resta = lambda a,b: N.m("SUBTRACT",a,b)
    x,y,z = N.sep(N.n("ShaderNodeTexCoord").outputs["Object"])
    edad = mul(resta(.8,x), .021)
    salida = resta(t,edad)
    r = suma(.32,mul(edad,4.))
    lateral = resta(N.m("ABSOLUTE",y), 5.2)
    distancia = N.v("LENGTH", N.xyz(mul(lateral,.72),resta(z,mul(r,.39))))
    ruido = N.n("ShaderNodeTexNoise")
    N._in(ruido.inputs["Vector"],N.xyz(mul(suma(x,mul(42.,t)),.48),y,mul(z,1.6)))
    ruido.inputs["Scale"].default_value = 1.55
    ruido.inputs["Detail"].default_value = 4
    grumo = N.suave(ruido.outputs[0],.25,.72)
    velo = resta(1.,N.suave(N.m("DIVIDE",distancia,r),.15,suma(.87,mul(.53,grumo))))
    vida = mul(N.suave(salida,-.02,.055),resta(1.,N.suave(edad,.09,.34)))
    goma = resta(1.,N.suave(salida,.07,.36))
    vol = N.n("ShaderNodeVolumePrincipled")
    vol.inputs["Anisotropy"].default_value = .25
    N._in(vol.inputs["Color"], N.mezcla(goma,(.78,.42,.22,1),(.87,.89,.96,1)))
    N._in(vol.inputs["Density"],mul(mul(vida,velo),mul(grumo,suma(.45,mul(2.65,goma)))))
    N._in(N.n("ShaderNodeOutputMaterial").inputs["Volume"],vol.outputs[0])
    cajas = [J.T.caja("Resaca de neumáticos",-16,.8,y-3,y+3,-.06,3.4,mat)
             for y in (-5.2,5.2)]
    return t,cajas


def _grava():
    azar = random.Random(300)
    mat = J.MAT.principled("Sílice a contraluz", **{
        "Base Color": (.36,.21,.1,1), "Emission Color": (1,.48,.14,1),
        "Emission Strength": 6.})[0]
    for k in range(95):
        t0 = azar.random()**1.65*2.4
        x0 = -26.7+50*t0-.5*J.FRENO*t0*t0
        y0 = -5.65+azar.uniform(-.23,.22)
        vx, vy, vz = azar.uniform(3,24), azar.uniform(-6,1), azar.uniform(.5,4.1)
        r = azar.uniform(.006,.024)
        p = J.TG.caja("Esquirla",(x0,y0,G-.1),(r,r*.7,r),bpy.context.scene.collection)
        p.data.materials.append(mat)
        # Sólo hacen falta las claves en el intervalo visible de cada grano.
        f0 = 61+24*t0
        for dt in (-.04,0.,.065,.13,.2,.29,.4):
            h = vz*dt-1.855*dt*dt
            f = f0+24*dt
            J._clave(p,"location",f,(x0+vx*dt,y0+vy*dt,G+h))
            s = J._suave(dt/.04)*(1.-J._suave((dt-.13)/.27))
            J._clave(p,"scale",f,(s,s,s))


def contacto(n):
    cam = J._camara(n,41,(-34,-29,G+1.1),(-17,-16,G+1.6),
                    (-26,-5,G+4.45),(-26.6,-5,G+1.65))
    def ras(f,pos):
        t = max(0., (f-61)/24)
        sacudida = .065*math.exp(-5*t)*math.sin(29*t)
        cam(f,(pos[0],0,sacudida))

    def impacto(f,t,nave):
        nonlocal reloj, cajas, pistones
        if f == 0:
            _ruedas()
            _reflejos(nave)
            reloj,cajas = _humo()
            _grava()
            pistones = [o for o in bpy.data.objects
                        if o.name.startswith("Tren_Principal") and o.name.endswith("_Piston")]
        # El fuselaje baja lo mismo que se acorta el vástago en vertical.
        c = .39*J._suave(t/.23)*(1.-J._suave((t-.23)/.51))
        pos = nave.location.copy()
        for p in pistones:
            J._clave(p,"location",f,(0,0,c))
        pos.z -= c*math.cos(pistones[0].parent.rotation_euler.y+nave.rotation_euler.y)
        J._clave(nave,"location",f,pos)
        J._clave(reloj,"default_value",f,t)
        for caja in cajas:
            J._clave(caja,"location",f,(pos.x-26,0,G))

    reloj = cajas = pistones = None
    J._final(n,-2.5,ras,-.22,impacto)
    # A ras de pista la cámara queda dentro de la nube: aligerarla para que mande la rueda.
    arbol = bpy.data.materials["Jezero · onda de polvo"].node_tree
    vol = next(q for q in arbol.nodes if q.bl_idname == "ShaderNodeVolumePrincipled")
    menos = arbol.nodes.new("ShaderNodeMath")
    menos.operation = "MULTIPLY"
    menos.inputs[1].default_value = .30
    arbol.links.new(vol.inputs["Density"].links[0].from_socket, menos.inputs[0])
    arbol.links.new(menos.outputs[0], vol.inputs["Density"])
