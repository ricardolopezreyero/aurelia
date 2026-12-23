# AURELIA-300 · El viaje · Ricardo López Reyero
"""Entrada sobre Marte. Toda la turbulencia se transporta con el flujo."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

import jezero as J
import escena as E
import escena_trailer as T
import materiales as MAT
import escapes as X
import planetas
import tren_geo as TG

_RLR = "Ricardo López Reyero"


class _Extender(MAT.Nodos):
    """Conservar el sombreado original y sus conexiones."""
    def __init__(self, mat):
        self.nt = mat.node_tree
        self.x = max(n.location.x for n in self.nt.nodes) + 200

    def nodo(self, clase):
        return next(n for n in self.nt.nodes if n.bl_idname == clase)


def _incandescencia():
    N = _Extender(bpy.data.materials["Casco"])
    bs = N.nodo("ShaderNodeBsdfPrincipled")
    uv = N.n("ShaderNodeUVMap", uv_map="planta").outputs[0]
    u, v, _ = N.sep(uv)
    pf = MAT.tex_img(N, MAT.imagen_perfil(), N.xyz(u,.5), "Linear", "EXTEND")
    semiala = N.sep(pf.outputs["Color"])[0]
    y = N.m("ABSOLUTE", N.m("MULTIPLY_ADD", v, 60., -30.))
    distancia = N.m("ABSOLUTE", N.m("SUBTRACT", semiala, y))
    calor = N.m("MULTIPLY", X._exp_dec(N, distancia, .53), X._exp_dec(N, u, .64))
    tinte = bs.inputs["Emission Color"]
    fuerza = bs.inputs["Emission Strength"]
    N._in(tinte, N.mezcla(N.suave(calor,.003,.045), tinte.links[0].from_socket, (1.,.16,.022,1.)))
    N._in(fuerza, N.m("MULTIPLY_ADD", calor, 17., fuerza.links[0].from_socket))


def _filamentos(mat, pulso, cola=False):
    N = _Extender(mat)
    x,y,z = N.sep(N.n("ShaderNodeTexCoord").outputs["Object"])
    t = pulso.outputs[0]
    # Cizalla transversal y estrías largas que corren hacia popa.
    v = N.m("MULTIPLY_ADD", t, -86. if cola else 49., x)
    a = N.m("MULTIPLY_ADD", x, .21, y) if not cola else y
    p = N.xyz(N.m("MULTIPLY",v,.11), a, z)
    ruido = N.n("ShaderNodeTexNoise", noise_dimensions="4D")
    N._in(ruido.inputs["Vector"], p)
    N._in(ruido.inputs["W"], t)
    ruido.inputs["Scale"].default_value = .28 if cola else .47
    ruido.inputs["Detail"].default_value = 4.
    ruido.inputs["Distortion"].default_value = .45
    fibra = N.suave(ruido.outputs["Fac"], .43, .72)
    em = N.nodo("ShaderNodeEmission")
    N._in(em.inputs["Strength"], N.m("MULTIPLY_ADD", fibra, 10. if cola else 1.8, .48 if cola else .10))


def _marte():
    r = 3389500/E.ESC
    mundo = planetas.planeta("marte", Vector((0,0,-r-45000/E.ESC)), r, J.SOL, lat=18.4, lon=63.)
    for ob in mundo.children:
        if ob.name.startswith("Atmósfera"):
            N = _Extender(ob.active_material)
            polvo = N.nodo("ShaderNodeVolumeScatter")
            polvo.inputs["Anisotropy"].default_value = .39
            d = polvo.inputs["Density"]
            N._in(d, N.m("MULTIPLY", d.links[0].from_socket, .45))
        elif ob.name.startswith("Marte"):
            # Recuperar las sombras que pierde MOLA al muestrear en rasante.
            m = ob.data
            p = np.empty((len(m.vertices),3),dtype=np.float32)
            m.vertices.foreach_get("co",p.ravel())
            radio = np.linalg.norm(p,axis=1)
            p *= ((r + 2.45*(radio-r))/radio)[:,None]
            m.vertices.foreach_set("co",p.ravel())
            m.update()
            N = _Extender(ob.active_material)
            dif = N.nodo("ShaderNodeBsdfDiffuse")
            col = dif.inputs["Color"]
            # Reducir la dominante azul de las zonas basálticas de Viking.
            gris = N.n("ShaderNodeRGBToBW")
            N._in(gris.inputs[0], col.links[0].from_socket)
            y = gris.outputs[0]
            suelo = N.mezcla(N.suave(y,.019,.12),(4.2,2.5,1.72,1.),(6.1,2.16,1.15,1.))
            N._in(col,N.v("MULTIPLY",suelo,y))
            surco = N.n("ShaderNodeTexNoise")
            N._in(surco.inputs["Vector"],N.n("ShaderNodeTexCoord").outputs["Object"])
            surco.inputs["Scale"].default_value = .041
            surco.inputs["Detail"].default_value = 6.
            relieve = N.n("ShaderNodeBump")
            relieve.inputs["Distance"].default_value = 3.2
            N._in(relieve.inputs["Height"], surco.outputs["Fac"])
            N._in(dif.inputs["Normal"], relieve.outputs[0])
    return mundo


def _ablacion(n):
    azar = random.Random(300)
    mat = bpy.data.materials.new("Escamas incandescentes")
    N = MAT.Nodos(mat)
    em = N.n("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.,.26,.045,1.)
    em.inputs["Strength"].default_value = 21.
    N._in(N.n("ShaderNodeOutputMaterial").inputs["Surface"], em.outputs[0])
    m = bpy.data.meshes.new("Esquirla")
    m.from_pydata([(1,0,0),(0,1,0),(0,0,1),(0,-1,0),(0,0,-1),(-3,0,0)],[],
                  [(a,b,1+b%4) for a in (0,5) for b in range(1,5)])
    m.materials.append(mat)
    for _ in range(165):
        o = bpy.data.objects.new("Ablación",m)
        bpy.context.scene.collection.objects.link(o)
        f = azar.uniform(-22,n)
        dt = azar.uniform(8,24)
        x = azar.uniform(-53,22)
        p = Vector((x,-.28*(57-x),azar.uniform(-5,-2)))
        v = Vector((-azar.uniform(51,112),-azar.uniform(5,25),azar.uniform(6,35)))
        o.rotation_euler = (-v).to_track_quat("X","Z").to_euler()
        o.visible_shadow = False
        radio = azar.uniform(.017,.064)
        for u,k in ((0,0),(.12,1),(.55,.55),(1,0)):
            J._clave(o,"location",f+u*dt,p+v*u)
            J._clave(o,"scale",f+u*dt,Vector((radio*9,radio,radio))*k)


def entrada(n):
    J._casco(-.36,True)
    TG.desplegar()
    _incandescencia()
    plasma, pulso = T.mat_plasma()
    _filamentos(plasma,pulso)
    T.caja("Onda de choque",-64,64,-34,34,-16,.1,plasma)
    mat, deriva = T.mat_estela()
    _filamentos(mat,deriva,True)
    cola = X.dominio("Gas ionizado",-2,900,8,60,bpy.context.scene.collection)
    cola.data.materials.append(mat)
    cola.location = (-54,0,-4)
    cola.rotation_euler = (0,J.RAD(-33),math.pi)
    _ablacion(n)
    luz = bpy.data.lights.new("Rebote térmico","AREA")
    luz.size, luz.color, luz.energy = 84., (1.,.23,.058), 66000.
    em = bpy.data.objects.new(luz.name,luz)
    bpy.context.scene.collection.objects.link(em)
    em.location = (8,0,-15)
    em.rotation_euler.x = math.pi
    em.visible_camera = False
    nave = E.mover_nave()
    J._sol(True)
    mundo = _marte()
    cam = J._camara(n,31,(-85,-146,50),(-40,-141,41),(-13,0,-9),(-7,0,-7.7))
    for f in range(n+2):
        t = (f-1)/24
        J._clave(nave,"rotation_euler",f,
                 (J.RAD(6-1.3*t+.09*math.sin(8*t)),J.RAD(-33+.24*t+.08*math.sin(12*t)),0))
        J._clave(mundo,"rotation_euler",f,(0,-5000*t/3389500,0))
        J._clave(pulso.outputs[0],"default_value",f,t)
        J._clave(deriva.outputs[0],"default_value",f,t)
        cam(f,(.21*math.sin(21*t),0,.23*math.sin(27*t)+.10*math.cos(52*t)))
