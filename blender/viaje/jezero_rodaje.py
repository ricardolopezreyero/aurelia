# AURELIA-300 · El viaje · Ricardo López Reyero
"""La pista desde el equipo de recepción, en el último tramo del frenado."""
from math import cos, sin, pi
from random import Random

import bpy
import bmesh
from mathutils import Matrix, Vector

import jezero as J
from jezero import MAT, T, G, CARRERA

_RLR = "Ricardo López Reyero"


def _ocaso():
    # El vector entrante apunta hacia la cámara.
    N = MAT.Nodos(bpy.context.scene.world)
    d = N.v("MULTIPLY", N.n("ShaderNodeNewGeometry").outputs["Incoming"], (-1.,-1.,-1.))
    z = N.sep(d)[2]
    c = N.mezcla(N.suave(z, .0,.48), (.57,.355,.202,1), (.13,.065,.054,1))
    a = N.v("DISTANCE", d, tuple(J.SOL))
    for r, color in ((.41,(.23,.37,.54,1)), (.19,(.42,.97,1.69,1)),
                     (.074,(2.1,3.05,4.6,1)), (.026,(6.,7.,7.,1)),
                     (.0035,(80.,76.,63.,1))):
        c = N.mezcla(N.suave(a, r*.72 if r<.005 else 0., r), color, c)
    fondo = N.n("ShaderNodeBackground")
    N._in(fondo.inputs["Color"], c)
    N._in(N.n("ShaderNodeOutputWorld").inputs[0], fondo.outputs[0])


def _recibimiento():
    # Toda la recepción se agrupa en una sola malla, en metros desde la parada.
    bm = bmesh.new()
    azar = Random(300)
    materiales = []
    def pintura(nombre, tono, brillo=0., metal=0.):
        m = MAT.principled(nombre, **{"Base Color": (*tono,1), "Roughness": .36,
            "Emission Color": (*tono,1), "Emission Strength": brillo, "Metallic": metal})[0]
        materiales.append(m)
        return len(materiales)-1
    blanco = pintura("Tejido térmico", (.84,.84,.78))
    negro = pintura("Sello", (.025,.024,.027))
    oro = pintura("Visera", (.44,.22,.048), metal=.93)
    rojo = pintura("Rescate", (.93,.16,.01))
    metal = pintura("Costillas", (.31,.30,.29), metal=.67)
    vidrio = pintura("Invernadero", (.4,.21,.105), .96,.43)
    luz = pintura("Habitaciones", (1.,.54,.16), 8)
    faro = pintura("Testigo", (.34,.8,1.), 14)
    piedras = [pintura("Basalto "+str(i),(.26*k,.105*k,.053*k))
               for i,k in enumerate((.38,.6,.82,1.1))]
    def acabar(res, mat, suave=True):
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index, f.smooth = mat, suave
    def esfera(p, e, m, n=16):
        tr = Matrix.Translation(p) @ Matrix.Diagonal((*e,1))
        acabar(bmesh.ops.create_uvsphere(bm,u_segments=n,v_segments=n//2,
                                          radius=1,matrix=tr),m)
    def tubo(a,b,r,m,r2=None,n=10):
        a,b = Vector(a),Vector(b)
        tr = Matrix.Translation((a+b)*.5) @ (b-a).to_track_quat("Z","Y").to_matrix().to_4x4()
        acabar(bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=n,
            radius1=r,radius2=r2 or r,depth=(a-b).length,matrix=tr),m,False)
    def caja(p, e, m):
        tr = Matrix.Translation(p) @ Matrix.Diagonal((*e,1))
        acabar(bmesh.ops.create_cube(bm,size=1,matrix=tr),m,False)

    # Hábitats bajo membrana, galerías radiales y ventanas independientes.
    for x,y,r in ((-72,238,32),(-118,213,18),(-38,201,14),(1,260,24)):
        h = r*.78
        esfera((x,y,2),(r,r,h),vidrio,64)
        tubo((x,y,-6),(x,y,3),r*1.05,blanco,n=72)
        tubo((x,y,3),(x,y,5),r*1.025,negro,n=72)
        tubo((x,y,5),(x,y,5.5),r*1.04,blanco,n=72)
        for i in range(32):
            a = i*pi/16
            def p(b,q=1.,z=0.):
                return x+r*q*cos(b),y+r*q*sin(b),z
            if azar.random()<.83:
                tubo(p(a,1.034,4),p(a+.14,1.034,4),.42,luz,n=6)
            for j in range(9):
                def arco(k):
                    b = k*pi/18
                    return p(a,cos(b),2+h*sin(b))
                tubo(arco(j),arco(j+1),.18,blanco,n=6)
                if j in (2,4,6):
                    b = j*pi/18
                    tubo(arco(j),p(a+pi/16,cos(b),2+h*sin(b)),.19,metal,n=6)
        esfera((x,y,h+2),(r*.18,r*.18,.82),blanco)
        esfera((x,y,h+3),(.38,.38,.38),luz)
    for x,y,h in ((-19,225,39),(-143,217,27),(-132,219,24)):
        tubo((x,y,-6),(x,y,h),.82,blanco,.2)
        for z in (h*.67,h*.86):
            tubo((x,y,z),(x,y,z+1),1.4,metal)
        esfera((x,y,h),(.29,.29,.29),luz)

    # Huellas en la costra de polvo, alternando los pies con paso de 65 cm.
    pisadas = []
    suela = pintura("Polvo comprimido", (.148,.056,.021))
    for q in materiales[suela].node_tree.nodes:                 # tierra pisada: mate, sin destello rasante
        if q.bl_idname == "ShaderNodeBsdfPrincipled":
            q.inputs["Roughness"].default_value = 1.
            q.inputs["Metallic"].default_value = 0.
            q.inputs["Specular IOR Level"].default_value = 0.
    # Técnicos de espaldas, mirando desde el arcén hacia el morro.
    for i,(x,y) in enumerate(((34,-68),(35.1,-68.3),(37.4,-67.8))):
        for paso in range(1,32):
            a = .21+.087*i+.017*paso
            lado = .116*(-1)**paso
            u = x+paso*.65*sin(a)+lado*cos(a)
            v = y-paso*.65*cos(a)+lado*sin(a)
            pisadas.append((u,v))
            tr = Matrix.Translation((u,v,-.024)) @ Matrix.Rotation(a+.017*paso,4,'Z')
            for k in range(-2,3):
                huella = tr @ Matrix.Translation((0,k*.064,0))
                huella = huella @ Matrix.Diagonal((.135 if abs(k)==2 else .175,.055,.006,1))
                acabar(bmesh.ops.create_cube(bm,size=1,matrix=huella),suela,False)
        s = (1.,.94,1.03)[i]
        def p(u,v,w):
            return x+u*s,y+v*s,w*s-.03
        esfera(p(0,0,1.21),(.265,.185,.39),blanco)
        esfera(p(0,0,.94),(.215,.166,.15),negro)
        tubo(p(0,0,1.48),p(0,0,1.6),.17,metal)
        esfera(p(0,0,1.71),(.171,.185,.179),blanco,24)
        esfera(p(0,.089,1.714),(.17,.136,.143),oro,24)
        caja(p(0,-.211,1.24),(.34,.18,.51),blanco)
        caja(p(0,-.307,1.35),(.31,.025,.12),negro)
        caja(p(.056,-.324,1.36),(.128,.01,.018),faro)
        tubo(p(-.145,-.235,1.4),p(-.145,-.235,1.83),.008,negro)
        for j in (-1,1):
            a,b = j*.117,j*(.16+.024*i)
            rodilla = p((a+b)*.5,j*.038+.04,.51)
            tubo(p(a,0,.95),rodilla,.112,blanco,.092)
            esfera(rodilla,(.098,.106,.1),negro)
            tubo(rodilla,p(b,j*.06,.19),.096,blanco,.077)
            caja(p(b,j*.06+.06,.078),(.165,.308,.155),negro)
            tubo(p(b,j*.06,.13),p(b,j*.06,.24),.082,metal)
            hombro = p(j*.224,0,1.409)
            saluda = i==2 and j==1
            codo = p(j*.413,.03,1.57) if saluda else p(j*.303,.006,1.128)
            mano = p(j*.475,.04,1.916) if saluda else p(j*.248,.14,.877)
            esfera(hombro,(.102,.115,.114),blanco)
            tubo(hombro,codo,.095,blanco,.078)
            tubo(Vector(hombro).lerp(Vector(codo),.38),Vector(hombro).lerp(Vector(codo),.59),.094,rojo)
            esfera(codo,(.081,.082,.081),negro)
            tubo(codo,mano,.081,blanco,.056)
            esfera(mano,(.066,.065,.101),negro)
    # Las piedras se entierran parcialmente y rompen la silueta de la explanada.
    for _ in range(1750):
        x,y = azar.uniform(-14,90),azar.uniform(-88,-62)
        r = .04+.53*azar.random()**5
        if 32<x<40 and -70<y<-66:
            continue
        if any(abs(x-u)<r+.17 and abs(y-v)<r+.2 for u,v in pisadas):
            continue
        tr = Matrix.Translation((x,y,-.045)) @ Matrix.Rotation(azar.random()*pi,4,'Z')
        tr @= Matrix.Diagonal((r,r*azar.uniform(.4,.85),r*azar.uniform(.25,.81),1))
        res = bmesh.ops.create_icosphere(bm,subdivisions=1+(r>.24),radius=1,matrix=tr)
        for v in res["verts"]:
            v.co.z += r*azar.uniform(-.16,.16)
        acabar(res,azar.choice(piedras),False)
    me = bpy.data.meshes.new("Terminal de Jezero")
    bm.to_mesh(me)
    bm.free()
    for m in materiales:
        me.materials.append(m)
    o = bpy.data.objects.new(me.name,me)
    bpy.context.scene.collection.objects.link(o)
    o.location = (CARRERA,0,G)


def rodaje(n):
    J._casco(.17)
    J.TG.desplegar(tren=1.)
    girar = J._rodadura()
    nave = J.E.mover_nave()
    J._pista()
    _ocaso()
    _recibimiento()
    polvo, fuerza, tiempo = T.mat_polvo()
    nube = T.caja("Sedimento", -130,130,-130,130,-.01,18,polvo)
    cam = J._camara(n,29,(60,-109,G+3.3),(76,-96,G+8.6),
                    (-8,0,G+6),(-4,0,G+9))
    for f in range(n+2):
        t = (f-1)/24
        quedan = max(0.,6.25-t)
        x = CARRERA-.5*J.FRENO*quedan**2
        J._clave(nave,"location",f,(x,0,0))
        girar(f,x)
        k = 1.-J._suave(t/9)
        J._clave(fuerza.outputs[0],"default_value",f,.032+.22*k)
        J._clave(tiempo.outputs[0],"default_value",f,t*.18)
        J._clave(nube,"location",f,(CARRERA-63+t*1.9,t*1.2,G))
        cam(f,(.48*x+.52*CARRERA,0,0))
