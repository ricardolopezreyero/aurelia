# AURELIA-300 · El viaje · Ricardo López Reyero
"""Dársena de transferencia. Unidades en metros, eje del atraque en Z."""
import math

import bpy
from mathutils import Vector

import forma
import materiales as MAT
import planetas

_RLR = "Ricardo López Reyero"


def _piel(nombre, color, metal=.45, rugosidad=.36, potencia=0., manta=False):
    m, nodos, p = MAT.principled("Dársena · " + nombre, **{
        "Base Color": (*color, 1.), "Metallic": metal, "Roughness": rugosidad,
        "Emission Color": (*color, 1.), "Emission Strength": potencia})
    if manta:
        # Pliegues largos de la lámina tensada sobre el barril y arrugas finas.
        co = nodos.n("ShaderNodeTexCoord").outputs["Object"]
        ruido = nodos.n("ShaderNodeTexNoise")
        nodos._in(ruido.inputs["Vector"], nodos.v("MULTIPLY", co, (2.5, 2.5, .94)))
        ruido.inputs["Scale"].default_value = 1.8
        ruido.inputs["Detail"].default_value = 3.
        pliegue = nodos.n("ShaderNodeBump")
        nodos._in(pliegue.inputs["Height"], ruido.outputs["Fac"])
        pliegue.inputs["Distance"].default_value = .16
        nodos._in(p.inputs["Normal"], pliegue.outputs[0])
    return m


class _Taller:
    """Agrupar por acabado. Ningún operador de interfaz por pieza ni por junta."""
    def __init__(self):
        self.lotes = {}

    def lote(self, material):
        return self.lotes.setdefault(material, ([], [], []))

    def tubo(self, a, b, r, mat, lados=12, final=None):
        puntos, caras, suaves = self.lote(mat)
        a, b = Vector(a), Vector(b)
        eje = (b-a).normalized()
        u = eje.orthogonal().normalized()
        v = eje.cross(u)
        k = len(puntos)
        for i in range(lados):
            fase = math.tau*i/lados
            d = u*math.cos(fase) + v*math.sin(fase)
            puntos.extend((a+d*r, b+d*(r if final is None else final)))
            j = k+2*i
            l = k+2*((i+1) % lados)
            caras.append((j, l, l+1, j+1))
            suaves.append(True)
        caras.extend((tuple(reversed(range(k, k+2*lados, 2))), tuple(range(k+1, k+2*lados, 2))))
        suaves.extend((False, False))

    def caja(self, centro, tam, mat):
        puntos, caras, suaves = self.lote(mat)
        k = len(puntos)
        x, y, z = centro
        a, b, c = (d/2 for d in tam)
        for h in (-c, c):
            puntos.extend(((x-a,y-b,z+h), (x+a,y-b,z+h), (x+a,y+b,z+h), (x-a,y+b,z+h)))
        for cara in ((3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)):
            caras.append(tuple(i+k for i in cara))
            suaves.append(False)

    def montar(self):
        for material, (puntos, caras, suaves) in self.lotes.items():
            malla = bpy.data.meshes.new(material.name)
            malla.from_pydata(puntos, [], caras)
            malla.materials.append(material)
            malla.polygons.foreach_set("use_smooth", suaves)
            malla.update()
            ob = bpy.data.objects.new(material.name, malla)
            bpy.context.scene.collection.objects.link(ob)


def _foco(pos, destino, color, potencia, diametro):
    luz = bpy.data.lights.new("Proyector de servicio", "AREA")
    luz.shape = 'DISK'
    luz.size = diametro
    luz.color = color
    luz.energy = potencia
    ob = bpy.data.objects.new(luz.name, luz)
    ob.location = pos
    ob.rotation_euler = (Vector(destino)-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(ob)


def _astillero():
    acero = _piel("Titanio", (.34,.39,.45), .72, .29)
    claro = _piel("Cerámica", (.68,.7,.72), .18)
    sombra = _piel("Grafito", (.035,.047,.065), .6)
    cobre = _piel("Cobre", (.74,.34,.09), .72, .26)
    kapton = _piel("Poliimida", (.73,.35,.085), .78, .31, manta=True)
    plata = _piel("Aluminizado", (.61,.63,.65), .64, .34, manta=True)
    pila = _piel("Fotovoltaico", (.028,.063,.16), .32, .24)
    azul = _piel("Arco", (.44,.76,1.), 0., potencia=8.)
    ambar = _piel("Trabajo", (1.,.48,.14), 0., potencia=6.)
    cabina = _piel("Camarotes", (1.,.73,.45), 0., potencia=1.7)
    testigo = _piel("Atraque", (.035,.96,.67), 0., potencia=3.)
    obra = _Taller()
    tubo, caja = obra.tubo, obra.caja

    def columna(x, y, z0, z1, radio, mat, final=None):
        tubo((x,y,z0), (x,y,z1), radio, mat, 64, final)

    def celosia(inicio, fin, y, z):
        # Tramo de 6 m con guías, nudos, tubos de retorno y raíles de mantenimiento.
        for s in (-1,1):
            for t in (-1,1):
                tubo((inicio,y+2*s,z+2*t), (fin,y+2*s,z+2*t), .19, claro)
                tubo((inicio,y+2.26*s,z+2*t), (fin,y+2.26*s,z+2*t), .065, acero)
            tubo((inicio,y+.7*s,z), (fin,y+.7*s,z), .49, cobre, 24)
        for i, x in enumerate(range(inicio,fin,6)):
            v = 2 if i%2 else -2
            for s in (-1,1):
                tubo((x,y+2*s,z+v), (x+6,y+2*s,z-v), .135, acero)
                tubo((x,y+v,z+2*s), (x+6,y-v,z+2*s), .12, acero)
                tubo((x,y+2*s,z-2), (x,y+2*s,z+2), .115, acero)
                tubo((x,y-2,z+2*s), (x,y+2,z+2*s), .12, acero)
                tubo((x,y+.7*s,z), (x+.32,y+.7*s,z), .59, sombra, 24)
                for t in (-1,1):
                    caja((x,y+2*s,z+2*t), (.66,.59,.59), acero)
                    caja((x,y+2.31*s,z+2*t), (.39,.05,.32), cobre)
            if i%3 == 1:
                caja((x+1.2,y-2,z+2.34), (2.2,.58,.33), sombra)
                caja((x+1.2,y-2.31,z+2.34), (1.88,.07,.145), ambar if i%2 else azul)
                caja((x+1.2,y-2,z-1.5), (2.4,.52,1.), claro)
                for j in range(8):
                    caja((x+.44+j*.2,y-2.28,z-1.5), (.1,.06,.64), sombra)

    celosia(-132,6,0,22)
    # Segunda vía de carga a 150 m, vista de cerca en el travelling.
    celosia(-132,-24,-150,43)
    for i in (-2,2):
        tubo((-132+i,0,22), (-132+i,-150,43), .49, acero)
    for j in range(25):
        i = 2 if j%2 else -2
        tubo((-132+i,-6*j,22+.84*j), (-132-i,-6*j-6,22.84+.84*j), .19, acero)

    x = 60.-forma.PUERTO["s"]
    junta = bpy.data.objects["Puerto_Junta"]
    z = max((junta.matrix_world @ v.co).z for v in junta.data.vertices)
    columna(x,0,z,20,1.07,acero)
    columna(x,0,z+.22,19.9,1.33,plata)
    for h, r, mat in ((z+.15,1.37,cobre), (z+.5,1.44,testigo), (z+.84,1.48,acero),
                      (z+3.5,1.64,acero), (17,1.93,cobre), (19.2,2.22,claro)):
        columna(x,0,h,h+.22,r,mat)
    for j in range(14):
        a = j*math.tau/14
        i,k = math.cos(a), math.sin(a)
        tubo((x+1.4*i,1.4*k,z+.85), (x+2*i,2*k,20), .105, acero if j%2 else cobre)
    for s in (-1,1):
        tubo((x,s*1.65,16), (x+6*s,s*2,20), .3, claro)

    # Botellas con fondos elipsoidales, montura inferior, flejes y purga alta.
    for i, x in enumerate((-69,-55,-41)):
        h = (42,46,42)[i]
        aislante = kapton if i == 1 else plata
        columna(x,0,23,26,3.85,acero)
        columna(x,0,25,h,5.72,aislante)
        for j in range(8):
            a, b = (math.pi*k/16 for k in (j,j+1))
            columna(x,0,h+2.8*math.sin(a),h+2.8*math.sin(b),
                    5.72*math.cos(a),aislante,max(.018,5.72*math.cos(b)))
        for u in (25,26,29,h-7,h-1,h):
            columna(x,0,u,u+.22,5.87,acero if u%2 else claro)
        for j in range(16):
            a = j*math.tau/16
            dx,dy = math.cos(a), math.sin(a)
            tubo((x+5.73*dx,5.73*dy,25),(x+5.73*dx,5.73*dy,h),.066,acero)
        columna(x,0,h+2.7,h+3.4,.87,acero)
        columna(x,0,h+3.4,h+3.58,.32,ambar)
        for j in (-1,1):
            # Línea de transferencia y abrazaderas.
            xx = x+j*2.3
            via = [(xx,-1.4,22),(xx,-4.8,22),(xx,-6.05,23.25),(xx,-6.05,h-1),
                   (xx,-5,h+1),(x,-.5,h+3)]
            for a,b in zip(via, via[1:]):
                tubo(a,b,.24,cobre if j==1 else claro,20)
            for u in range(24,h-1,3):
                tubo((xx,-6.05,u), (xx,-6.05,u+.24), .32, acero,20)
                tubo((xx,-6.05,u), (xx,-4.9,u), .1, acero)

    # Galería presurizada, miradores y remolcador acoplado de cuatro plazas.
    tubo((-35,0,29),(5,0,29),4.6,claro,80)
    for u in range(-33,6,6):
        tubo((u,0,29),(u+.6,0,29),4.85,acero,80)
        tubo((u+.6,0,29),(u+.77,0,29),4.77,cobre,80)
        columna(u,0,24,26,1.,acero)
    caja((-15,-4.53,29),(38,.32,1.65),sombra)
    for j in range(31):
        caja((-33+1.2*j,-4.72,29),(.82,.086,.8), (cabina,cabina,sombra,azul,cabina)[j%5])
    for z in (26.5,31.5):
        tubo((-33,-4,z),(4.5,-4,z),.17,cobre)
    tubo((5,0,29),(7.5,0,29),4.6,plata,64,1.77)
    tubo((7.5,0,29),(9,0,29),1.89,acero,48)
    tubo((9,0,29),(9.25,0,29),1.93,testigo,48)
    for a,b,r,rf,mat in ((9.25,10,1.8,1.8,sombra),(10,14,2.98,2.98,kapton),
                         (14,14.65,3.19,3.19,acero),(14.65,16,3.1,2.85,claro),
                         (16,17,2.85,2.39,sombra),(17,19,2.39,1.29,claro),(19,19.38,1.3,1.3,acero)):
        tubo((a,0,29),(b,0,29),r,mat,48,rf)
    for j in range(10):
        a = math.tau*j/10
        tubo((16.45,2.46*math.cos(a),29+2.46*math.sin(a)),
             (16.65,2.74*math.cos(a),29+2.74*math.sin(a)),.31,cabina,16)
    for s in (-1,1):
        tubo((12,0,29),(12,10*s,29),.16,acero)
        for j in range(5):
            caja((12,s*(4.8+1.51*j),29),(3.8,1.44,.15),pila)

    # Intercambiadores blancos y campos solares por detrás de la galería.
    for x in (-29,-22,-15):
        columna(x,0,33,53,.34,acero)
        for j in range(11):
            caja((x,-.4,34.6+1.68*j),(6.74,.32,1.58),claro)
            for k in (-2.55,2.55):
                caja((x+k,-.58,34.6+1.68*j),(.12,.09,1.58),acero)
    columna(-5,0,32,55,1.1,plata)
    for h in (38,49):
        tubo((-17.6,0,h),(4,0,h),.49,acero)
        for j in range(6):      # sin llegar a la Tierra: no le tapan el limbo
            x = -15.4+3.15*j+(2.3 if j>2 else 0)
            caja((x,0,h),(3.1,.26,9.55),cobre)
            for k in range(6):
                caja((x,-.16,h-3.94+1.57*k),(2.95,.12,1.48),pila)

    # Manipulador de gran alcance. Juntas a la vista y dos latiguillos de potencia.
    brazo = [(-21,-2,22),(-21,-10,26),(-8,-17,24),(4,-16,17),(5,-14,14)]
    for a,b in zip(brazo,brazo[1:]):
        tubo(a,b,.68,claro,24)
        for s in (-1,1):
            d = Vector((.34*s,-.76,.12))
            tubo(Vector(a)+d,Vector(b)+d,.1,cobre)
    for x,y,h in brazo:
        tubo((x,y+1,h),(x,y-1,h),1.24,sombra,32)
        tubo((x,y-1,h),(x,y-1.2,h),.92,cobre,32)
        tubo((x,y-1.2,h),(x,y-1.3,h),.54,acero,32)
    for s in (-1,1):
        tubo((5,-14,14),(5+s,-14,13),.21,acero)
        tubo((5+s,-14,13),(5+.75*s,-14,12),.17,claro)
    for x, color, mat in ((-61,(1.,.53,.26),ambar),(-34,(.54,.75,1.),azul),(-12,(1.,.6,.34),ambar)):
        caja((x,-2.8,20),(2.5,1.65,1.),sombra)
        caja((x,-3.67,20),(2.23,.12,.55),mat)
        _foco((x,-3,19.4),(x+5,-8,3),color,640,2.)
    _foco((-45,-38,25),(-39,0,25),(.47,.69,1.),3600,22.)
    _foco((-80,-172,51),(-72,-150,43),(.47,.72,1.),950,9.)
    obra.montar()


def construir(n, riel, direccion, sol):
    _astillero()
    # El teleobjetivo acerca el disco sin desplazar el muelle de los 100 000 km.
    cam = riel(n, (-182,-290,108), (-10,0,14), 98, (-10,1.3,-11), -4)
    centro = cam.location + direccion(cam,.312,.138)*106371.
    planetas.planeta("tierra",centro,6371.,sol,lat=18.,lon=-108.,giro=-17.)
