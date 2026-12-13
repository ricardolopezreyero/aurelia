# RLR · AURELIA-300 — materiales físicos (Cycles) · Ricardo López Reyero
# Cada color tiene una razón térmica: blanco perla refleja el Sol, negro obsidiana es
# escudo térmico, el oro bloquea infrarrojo. Todo procedural y en metros: nítido a
# cualquier distancia (juntas de 0.8 mm, escamas de 5 a 30 cm).
import os, math
import numpy as np
import bpy
import forma as F
import sistemas as SI

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR
AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(AQUI, "tex")
USO = float(os.environ.get("USO", "0.45"))       # 0 recién salida … 1 muchas misiones
POLVO = float(os.environ.get("POLVO", "0.0"))    # polvo rojizo junto a pozos tras operar en Marte
UMBRAL = float(os.environ.get("UMBRAL", "0.0"))  # umbral de la escalinata encendido (abordaje)
TX_MATRICULA = dict(s0=33.0, s1=61.0, y0=-4.0, y1=4.0)   # igual que herramientas/texturas.py


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


PALETA = {
    "perla": srgb("F2F0EA"), "obsidiana": srgb("121315"),
    "aurora1": srgb("0E7C61"), "aurora2": srgb("1FB5A8"), "aurora3": srgb("3A6FD8"),
    "champagne": srgb("C9A24A"), "impulsor": srgb("CFF6FF"),
    "marfil": srgb("EDE6D8"), "nogal": srgb("6B4A33"), "grafito": srgb("2B2D31"),
}


class Nodos:
    """Pequeño ayudante para armar árboles de nodos legibles."""

    def __init__(self, mat):
        mat.use_nodes = True
        self.nt = mat.node_tree
        self.nt.nodes.clear()
        self.x = 0

    def n(self, tipo, **props):
        nd = self.nt.nodes.new(tipo)
        nd.location = (self.x, 0)
        self.x += 30
        for k, v in props.items():
            setattr(nd, k, v)
        return nd

    def _in(self, sock, val):
        if isinstance(val, (int, float)):
            sock.default_value = val
        elif isinstance(val, tuple):
            sock.default_value = val
        elif val is not None:
            self.nt.links.new(val, sock)

    def m(self, op, a, b=None, c=None, clamp=False):
        nd = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        self._in(nd.inputs[0], a)
        if b is not None:
            self._in(nd.inputs[1], b)
        if c is not None:
            self._in(nd.inputs[2], c)
        return nd.outputs[0]

    def v(self, op, a, b=None):
        nd = self.n("ShaderNodeVectorMath", operation=op)
        self._in(nd.inputs[0], a)
        if b is not None:
            self._in(nd.inputs[1], b)
        return nd.outputs[1] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else nd.outputs[0]

    def mezcla(self, fac, a, b):
        nd = self.n("ShaderNodeMix", data_type="RGBA", blend_type="MIX")
        self._in(nd.inputs["Factor"], fac)
        self._in(nd.inputs[6], a)
        self._in(nd.inputs[7], b)
        return nd.outputs[2]

    def mezf(self, fac, a, b):
        return self.m("ADD", self.m("MULTIPLY", self.m("SUBTRACT", 1.0, fac), a), self.m("MULTIPLY", fac, b))

    def suave(self, x, e0, e1):
        """smoothstep(e0, e1, x) con bordes enlazables."""
        nd = self.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        self._in(nd.inputs["Value"], x)
        self._in(nd.inputs["From Min"], e0)
        self._in(nd.inputs["From Max"], e1)
        return nd.outputs[0]

    def xyz(self, x, y, z=0.0):
        nd = self.n("ShaderNodeCombineXYZ")
        self._in(nd.inputs[0], x); self._in(nd.inputs[1], y); self._in(nd.inputs[2], z)
        return nd.outputs[0]

    def sep(self, vec):
        nd = self.n("ShaderNodeSeparateXYZ")
        self._in(nd.inputs[0], vec)
        return nd.outputs

    def ruido(self, vec):
        nd = self.n("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
        self._in(nd.inputs["Vector"], vec)
        return nd.outputs["Value"]

    def surco(self, dist, ancho, suavizado=0.0015):
        """1 dentro de una junta de ancho dado (metros; puede ser un enlace), suave en el borde."""
        if isinstance(ancho, (int, float)):
            return self.m("SUBTRACT", 1.0, self.suave(self.m("ABSOLUTE", dist), ancho * 0.5, ancho * 0.5 + suavizado))
        m = self.m("MULTIPLY", ancho, 0.5)
        return self.m("SUBTRACT", 1.0, self.suave(self.m("ABSOLUTE", dist), m, self.m("ADD", m, suavizado)))


def imagen(nombre, archivo, no_color=True):
    img = bpy.data.images.get(nombre)
    if img is None:
        img = bpy.data.images.load(os.path.join(TEX, archivo), check_existing=True)
        img.name = nombre
    if no_color:
        img.colorspace_settings.name = "Non-Color"
    return img


def imagen_perfil():
    img = bpy.data.images.get("perfil")
    if img:
        return img
    datos = np.load(os.path.join(TEX, "perfil.npy"))
    n = len(datos)
    img = bpy.data.images.new("perfil", n, 1, alpha=True, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    img.alpha_mode = "CHANNEL_PACKED"
    img.pixels.foreach_set(datos.astype(np.float32).ravel())
    img.pack()
    return img


def tex_img(N, img, vec, interp="Linear", ext="CLIP"):
    nd = N.n("ShaderNodeTexImage", image=img, interpolation=interp, extension=ext)
    N._in(nd.inputs["Vector"], vec)
    return nd


# =========================================================================== CASCO
def material_casco(brillo_venas=0.35):
    mat = bpy.data.materials.get("Casco") or bpy.data.materials.new("Casco")
    N = Nodos(mat)
    uv = N.n("ShaderNodeUVMap", uv_map="planta").outputs[0]
    U = N.sep(uv)
    s = N.m("MULTIPLY", U[0], 120.0)
    y = N.m("SUBTRACT", N.m("MULTIPLY", U[1], 60.0), 30.0)
    ay = N.m("ABSOLUTE", y)
    cara = N.n("ShaderNodeAttribute", attribute_name="cara", attribute_type="GEOMETRY").outputs["Fac"]
    arriba = N.m("COMPARE", cara, 1.0, 0.25)
    abajo = N.m("COMPARE", cara, 0.0, 0.25)

    # perfil del borde de ataque: b(s), d(s), w(s), k(s)
    pf = tex_img(N, imagen_perfil(), N.xyz(N.m("DIVIDE", s, 120.0), 0.5), "Linear", "EXTEND")
    P = N.n("ShaderNodeSeparateColor")
    N._in(P.inputs[0], pf.outputs["Color"])
    b, d, w = P.outputs[0], P.outputs[1], P.outputs[2]
    k = pf.outputs["Alpha"]
    dist = N.m("MULTIPLY", N.m("SUBTRACT", b, ay), k)        # distancia al borde (m)
    # línea aurora: pincelada que va de 2 mm a 15 cm y de vuelta a 2 mm
    medio = N.m("MULTIPLY", w, 0.5)
    lejos = N.m("ABSOLUTE", N.m("SUBTRACT", dist, d))
    aurora = N.m("MULTIPLY", arriba, N.m("SUBTRACT", 1.0, N.suave(lejos, N.m("SUBTRACT", medio, 0.0008), N.m("ADD", medio, 0.0008))))
    banda_negra = N.m("MULTIPLY", arriba, N.m("SUBTRACT", 1.0, N.suave(dist, N.m("SUBTRACT", d, 0.001), N.m("ADD", d, 0.001))))
    blanco = N.m("MULTIPLY", arriba, N.m("MULTIPLY", N.m("SUBTRACT", 1.0, banda_negra), N.m("SUBTRACT", 1.0, aurora)))

    # ---------------- juntas en abanico desde la punta de la nariz (arriba)
    # Medidas físicas: 0.8 mm entre paños de un mismo panel, 1.6 mm entre paneles de
    # radiador (cada dos rayos) y en los arcos. El reborde de 6 mm es sólo sombreado.
    r = N.v("LENGTH", N.xyz(s, y))
    phi = N.m("ARCTAN2", ay, N.m("MAXIMUM", s, 0.01))
    dphi = SI.DPHI
    q = N.m("DIVIDE", phi, dphi)
    kq = N.m("ROUND", q)
    rayo_m = N.m("MULTIPLY", N.m("MULTIPLY", N.m("SUBTRACT", q, kq), dphi), r)
    par = N.m("FLOORED_MODULO", kq, float(SI.RAYOS_POR_PANEL))          # 0 en el borde de un panel
    ancho_rayo = N.mezf(N.m("GREATER_THAN", par, 0.5), 0.0016, 0.0008)
    dr_ = SI.DR
    qa = N.m("DIVIDE", r, dr_)
    arco_m = N.m("MULTIPLY", N.m("SUBTRACT", qa, N.m("ROUND", qa)), dr_)
    junta_arriba = N.m("MAXIMUM", N.surco(rayo_m, ancho_rayo, 0.0005), N.surco(arco_m, 0.0016, 0.0005))
    reborde = N.m("MAXIMUM", N.m("SUBTRACT", 1.0, N.suave(N.m("ABSOLUTE", rayo_m), 0.0, 0.006)),
                  N.m("SUBTRACT", 1.0, N.suave(N.m("ABSOLUTE", arco_m), 0.0, 0.006)))
    lado = N.m("GREATER_THAN", y, 0.0)
    fq, fa = N.m("FLOOR", q), N.m("FLOOR", qa)
    panel = N.ruido(N.xyz(fq, fa, lado))                                 # cada paño
    panel_rad = N.ruido(N.xyz(N.m("FLOOR", N.m("DIVIDE", q, float(SI.RAYOS_POR_PANEL))), fa, N.m("ADD", lado, 7.0)))
    lote = N.ruido(N.xyz(N.m("FLOOR", N.m("DIVIDE", q, 6.0)), N.m("FLOOR", N.m("DIVIDE", qa, 2.0)), N.m("ADD", lado, 13.0)))
    # acabado por conjuntos: el lote manda, el panel matiza (±0.5)
    var_panel = N.m("ADD", N.m("MULTIPLY", N.m("SUBTRACT", lote, 0.5), 0.65), N.m("MULTIPLY", N.m("SUBTRACT", panel_rad, 0.5), 0.35))

    # radiadores: máscara en planta (paneles activos, recortados en el borde de la zona útil)
    rd = tex_img(N, imagen("radiador", "radiador.png"), uv, "Linear", "EXTEND")
    rad_t = rd.outputs["Color"]
    rad = N.m("MULTIPLY", arriba, N.suave(rad_t, 0.35, 0.65))
    corte_rad = N.m("MULTIPLY", arriba, N.m("SUBTRACT", 1.0, N.suave(N.m("ABSOLUTE", N.m("SUBTRACT", rad_t, 0.5)), 0.10, 0.22)))
    # un panel cambiado hace poco: más limpio que sus vecinos
    nuevo = N.m("MULTIPLY", N.m("MULTIPLY", N.m("COMPARE", fa, 27.0, 0.5), N.m("COMPARE", N.m("FLOOR", N.m("DIVIDE", q, 2.0)), 7.0, 0.5)), N.m("MULTIPLY", lado, rad))
    # ondulación muy leve: cada paño se abomba apenas entre sus juntas (0.5–2 m)
    almohada = N.m("MULTIPLY", N.m("MULTIPLY", N.m("SINE", N.m("MULTIPLY", N.m("SUBTRACT", q, fq), math.pi)),
                                   N.m("SINE", N.m("MULTIPLY", N.m("SUBTRACT", qa, fa), math.pi))), N.m("ADD", 0.45, panel))
    ond = N.n("ShaderNodeTexNoise", noise_dimensions="3D")
    ond.inputs["Scale"].default_value = 0.75
    ond.inputs["Detail"].default_value = 1.0
    N._in(ond.inputs["Vector"], N.xyz(s, y, N.m("MULTIPLY", lado, 40.0)))
    almohada = N.m("MULTIPLY", N.m("ADD", almohada, N.m("MULTIPLY", ond.outputs["Fac"], 0.6)), arriba)

    # ---------------- escamas hexagonales del vientre (log-conformes: 5 cm → 30 cm)
    bt = 0.05 / 23.0
    X = N.m("ADD", s, 18.0)
    rho = N.v("LENGTH", N.xyz(X, y))
    xi = N.m("ADD", N.m("DIVIDE", N.m("LOGARITHM", rho, math.e), bt), 0.0)
    ze = N.m("ADD", N.m("DIVIDE", N.m("ARCTAN2", y, X), bt), 20000.0)
    R1, R2 = 1.0, math.sqrt(3.0)
    ax = N.m("SUBTRACT", N.m("FLOORED_MODULO", xi, R1), R1 / 2)
    az = N.m("SUBTRACT", N.m("FLOORED_MODULO", ze, R2), R2 / 2)
    bx = N.m("SUBTRACT", N.m("FLOORED_MODULO", N.m("SUBTRACT", xi, R1 / 2), R1), R1 / 2)
    bz = N.m("SUBTRACT", N.m("FLOORED_MODULO", N.m("SUBTRACT", ze, R2 / 2), R2), R2 / 2)
    la = N.m("ADD", N.m("MULTIPLY", ax, ax), N.m("MULTIPLY", az, az))
    lb = N.m("ADD", N.m("MULTIPLY", bx, bx), N.m("MULTIPLY", bz, bz))
    usa_a = N.m("LESS_THAN", la, lb)
    gx = N.mezf(usa_a, bx, ax)
    gz = N.mezf(usa_a, bz, az)
    hexd = N.m("MAXIMUM", N.m("ABSOLUTE", gx), N.m("ADD", N.m("MULTIPLY", N.m("ABSOLUTE", gx), 0.5), N.m("MULTIPLY", N.m("ABSOLUTE", gz), math.sqrt(3) / 2)))
    borde_hex = N.m("SUBTRACT", 0.5, hexd)                    # 0 en la junta
    grout = N.m("SUBTRACT", 1.0, N.suave(borde_hex, 0.018, 0.034))
    canto_hex = N.m("SUBTRACT", 1.0, N.suave(borde_hex, 0.0, 0.09))   # canto redondeado (sólo luz)
    celda = N.ruido(N.xyz(N.m("SUBTRACT", xi, gx), N.m("SUBTRACT", ze, gz), 3.0))
    # reparaciones por lotes: bloques de ~4 × 3 m con otra rugosidad, sin escalón
    lote_v = N.ruido(N.xyz(N.m("FLOOR", N.m("DIVIDE", s, 4.4)), N.m("FLOOR", N.m("DIVIDE", y, 3.1)), 5.0))
    reparado = N.m("MULTIPLY", N.m("GREATER_THAN", lote_v, 0.86), abajo)

    # ---------------- un solo plano de compuertas, accesos y tapas (sistemas.py)
    def sdf_de(d):
        px = N.m("SUBTRACT", s, d["s"])
        py = N.m("SUBTRACT", y, d["y"])
        if d["tipo"] == "circ":
            return N.m("SUBTRACT", N.v("LENGTH", N.xyz(px, py)), d["r"]), px, py
        qx = N.m("SUBTRACT", N.m("ABSOLUTE", px), d["hs"] - d["rc"])
        qy = N.m("SUBTRACT", N.m("ABSOLUTE", py), d["hy"] - d["rc"])
        fuera = N.v("LENGTH", N.xyz(N.m("MAXIMUM", qx, 0.0), N.m("MAXIMUM", qy, 0.0)))
        dentro = N.m("MINIMUM", N.m("MAXIMUM", qx, qy), 0.0)
        return N.m("SUBTRACT", N.m("ADD", fuera, dentro), d["rc"]), px, py

    sello = {"abajo": None, "arriba": None}
    marco = None; asiento = None; dentro_v = None; umbral = None; ventana = None; cierre = None
    for d in SI.COMPUERTAS:
        sd, px, py = sdf_de(d)
        cara_m = abajo if d["cara"] == "abajo" else arriba
        adentro = N.m("LESS_THAN", sd, 0.0)
        linea = N.m("MAXIMUM", N.surco(sd, 0.006, 0.0008), N.surco(N.m("ADD", sd, 0.035), 0.002, 0.0006))
        if d["parte"] == "y":
            linea = N.m("MAXIMUM", linea, N.m("MULTIPLY", N.surco(py, 0.004, 0.0006), adentro))
        elif d["parte"] == "s":
            linea = N.m("MAXIMUM", linea, N.m("MULTIPLY", N.surco(px, 0.004, 0.0006), adentro))
        if d["nombre"] == "Escalinata":         # extremo de giro atrás y umbral adelante
            giro = N.m("MULTIPLY", N.surco(N.m("SUBTRACT", px, d["hs"] - 0.30), 0.003, 0.0006), adentro)
            linea = N.m("MAXIMUM", linea, giro)
            umbral = N.m("MULTIPLY", N.m("MULTIPLY", N.m("SUBTRACT", 1.0, N.suave(N.m("ABSOLUTE", N.m("ADD", px, d["hs"] - 0.12)), 0.03, 0.04)), adentro), cara_m)
        if d.get("acceso"):                      # visor pequeño, cierre hundido
            v_ = N.m("SUBTRACT", 1.0, N.suave(N.v("LENGTH", N.xyz(N.m("SUBTRACT", px, 0.42), py)), 0.085, 0.09))
            ventana = v_ if ventana is None else N.m("MAXIMUM", ventana, v_)
            cx = N.m("SUBTRACT", N.m("ABSOLUTE", N.m("ADD", px, 0.55)), 0.07)
            cy = N.m("SUBTRACT", N.m("ABSOLUTE", N.m("SUBTRACT", py, -0.30 if d["y"] > 0 else 0.30)), 0.025)
            c_ = N.m("SUBTRACT", 1.0, N.suave(N.m("MAXIMUM", cx, cy), 0.0, 0.002))
            cierre = c_ if cierre is None else N.m("MAXIMUM", cierre, c_)
        linea = N.m("MULTIPLY", linea, cara_m)
        k = d["cara"]
        sello[k] = linea if sello[k] is None else N.m("MAXIMUM", sello[k], linea)
        if d["cara"] == "abajo":
            # marco liso de piezas especiales: las escamas se cortan contra él
            mc = N.m("MULTIPLY", N.m("SUBTRACT", 1.0, N.suave(N.m("ABSOLUTE", N.m("ADD", sd, 0.0)), 0.05, 0.065)), abajo)
            marco = mc if marco is None else N.m("MAXIMUM", marco, mc)
            dv = N.m("MULTIPLY", N.m("SUBTRACT", 1.0, N.suave(sd, 0.6, 2.4)), abajo)
            dentro_v = dv if dentro_v is None else N.m("MAXIMUM", dentro_v, dv)
            if d["nombre"].startswith("Cohete"):  # asiento refractario de la tapa
                a_ = N.m("MULTIPLY", N.m("MULTIPLY", N.suave(sd, 0.004, 0.008), N.m("SUBTRACT", 1.0, N.suave(sd, 0.11, 0.12))), abajo)
                asiento = a_ if asiento is None else N.m("MAXIMUM", asiento, a_)
    puertas = sello["abajo"]
    accesos = sello["arriba"]
    ventana = N.m("MULTIPLY", ventana, arriba)
    cierre = N.m("MULTIPLY", cierre, arriba)
    grout = N.m("MULTIPLY", grout, N.m("SUBTRACT", 1.0, marco))
    canto_hex = N.m("MULTIPLY", canto_hex, N.m("SUBTRACT", 1.0, marco))

    # antenas conformales: parches dieléctricos ras de piel
    antena = None
    for a in SI.ANTENAS:
        ds_ = N.m("SUBTRACT", N.m("ABSOLUTE", N.m("SUBTRACT", s, a["s"])), a["hs"])
        dy_ = N.m("SUBTRACT", N.m("ABSOLUTE", N.m("SUBTRACT", y, a["y"])), a["hy"])
        dd = N.m("MAXIMUM", ds_, dy_)
        an = N.m("SUBTRACT", 1.0, N.suave(dd, 0.0, 0.003))
        antena = an if antena is None else N.m("MAXIMUM", antena, an)
        sl = N.surco(dd, 0.003, 0.0006)
        accesos = N.m("MAXIMUM", accesos, N.m("MULTIPLY", sl, arriba))
    antena = N.m("MULTIPLY", antena, arriba)

    # rótulos de servicio (4–6 cm, sólo se leen de cerca)
    rot_img = imagen("rotulos", "rotulos.png")
    nrot = 8
    def rotulo(k, cs, cy_, cara_m, largo=0.8, abajo_=False):
        u_ = N.m("ADD", N.m("DIVIDE", N.m("SUBTRACT", cs, s) if abajo_ else N.m("SUBTRACT", s, cs), largo), 0.5)
        v_ = N.m("ADD", N.m("DIVIDE", N.m("SUBTRACT", cy_, y), largo / 8.0), 0.5)
        dentro_r = N.m("MULTIPLY", N.m("MULTIPLY", N.m("GREATER_THAN", u_, 0.0), N.m("LESS_THAN", u_, 1.0)),
                       N.m("MULTIPLY", N.m("GREATER_THAN", v_, 0.0), N.m("LESS_THAN", v_, 1.0)))
        vv = N.m("DIVIDE", N.m("ADD", float(nrot - 1 - k), N.m("MINIMUM", N.m("MAXIMUM", v_, 0.0), 1.0)), float(nrot))
        t_ = tex_img(N, rot_img, N.xyz(u_, vv), "Linear", "CLIP")
        return N.m("MULTIPLY", N.m("MULTIPLY", N.suave(t_.outputs["Color"], 0.3, 0.7), dentro_r), cara_m)
    letrero = None
    def suma_rot(m):
        nonlocal letrero
        letrero = m if letrero is None else N.m("MAXIMUM", letrero, m)
    for d in SI.COMPUERTAS:
        cy_ = d["y"]
        if d.get("acceso"):
            suma_rot(rotulo(0, d["s"], cy_ + (-1 if cy_ > 0 else 1) * (d["hy"] + 0.14), arriba))
            suma_rot(rotulo(6, d["s"] + d["hs"] + 0.6, cy_, arriba, 0.6))
        elif d["nombre"].startswith("Cohete"):
            suma_rot(rotulo(1, d["s"] - d["r"] - 0.30, cy_, abajo, 0.6, True))
        elif d["nombre"].startswith("Tren"):
            suma_rot(rotulo(2, d["s"] - d["hs"] - 0.30, cy_, abajo, 0.5, True))
        elif d["nombre"].startswith("Servicio_Agua"):
            suma_rot(rotulo(3, d["s"] - d["hs"] - 0.25, cy_, abajo, 0.4, True))
        elif d["nombre"].startswith("Servicio_Energia"):
            suma_rot(rotulo(4, d["s"] - d["hs"] - 0.40, cy_, abajo, 0.7, True))
        elif d["nombre"].startswith("Servicio_Datos"):
            suma_rot(rotulo(5, d["s"] - d["hs"] - 0.25, cy_, abajo, 0.4, True))
        elif d["nombre"].startswith("Puerto_Carga"):
            suma_rot(rotulo(7, d["s"], cy_ + 0.36, arriba, 0.4))
        elif d["nombre"].startswith("Puerto_Datos"):
            suma_rot(rotulo(5, d["s"], cy_ - 0.26, arriba, 0.4))
    for sg in (1.0, -1.0):                        # «NO PISAR» junto a la charnela
        suma_rot(rotulo(6, 108.0, sg * (F.WINGLET_Y - 0.6), arriba, 0.6))

    # ---------------- puerto de acoplamiento dorsal (bisel de reloj, 12 marcas)
    ps, pr = F.PUERTO["s"], F.PUERTO["r"]
    rp = N.v("LENGTH", N.xyz(N.m("SUBTRACT", s, ps), y))
    anillo = N.m("MULTIPLY", arriba, N.m("MULTIPLY", N.suave(rp, 1.20, 1.205), N.m("SUBTRACT", 1.0, N.suave(rp, pr - 0.004, pr))))
    ang = N.m("ARCTAN2", y, N.m("SUBTRACT", s, ps))
    qm = N.m("DIVIDE", ang, math.radians(30))
    marca_m = N.m("MULTIPLY", N.m("MULTIPLY", N.m("SUBTRACT", qm, N.m("ROUND", qm)), math.radians(30)), rp)
    marcas = N.m("MULTIPLY", N.m("MULTIPLY", N.surco(marca_m, 0.022), N.suave(rp, 1.38, 1.385)), N.m("SUBTRACT", 1.0, N.suave(rp, 1.5, 1.505)))
    marcas = N.m("MULTIPLY", marcas, arriba)            # el bisel vive en el lomo: el vientre comparte UV
    escotilla = N.m("MULTIPLY", arriba, N.surco(N.m("SUBTRACT", rp, 1.16), 0.006))

    # ---------------- letras AURELIA y emblema (titanio champagne embutido)
    us = N.m("DIVIDE", N.m("SUBTRACT", 101.0, s), 27.0)
    vs = N.m("DIVIDE", N.m("ADD", y, 3.0), 6.0)
    lt = tex_img(N, imagen("letras", "letras.png"), N.xyz(us, vs), "Cubic", "CLIP")
    letras = N.m("MULTIPLY", arriba, N.suave(lt.outputs["Color"], 0.35, 0.65))
    # matrícula AUR-300-01 en grafito, entre el tren de nariz y los cohetes delanteros
    M_ = TX_MATRICULA
    um = N.m("DIVIDE", N.m("SUBTRACT", s, M_["s0"]), M_["s1"] - M_["s0"])
    vm = N.m("DIVIDE", N.m("SUBTRACT", y, M_["y0"]), M_["y1"] - M_["y0"])
    mt = tex_img(N, imagen("matricula", "matricula.png"), N.xyz(N.m("SUBTRACT", 1.0, um), vm), "Cubic", "CLIP")
    matric = N.m("MULTIPLY", abajo, N.suave(mt.outputs["Color"], 0.35, 0.65))

    # ---------------- ranura de visión de ALON en la base de la nariz y sus dos ópticas
    en_s = N.m("MULTIPLY", N.suave(s, 9.82, 9.835), N.m("SUBTRACT", 1.0, N.suave(s, 9.985, 10.0)))
    en_y = N.m("SUBTRACT", 1.0, N.suave(ay, N.m("MULTIPLY", b, 0.74), N.m("MULTIPLY", b, 0.745)))
    ranura = N.m("MULTIPLY", arriba, N.m("MULTIPLY", en_s, en_y))
    optica = None; aro_opt = None
    for o in SI.OPTICAS:
        ro = N.v("LENGTH", N.xyz(N.m("SUBTRACT", s, o["s"]), N.m("SUBTRACT", y, o["y"])))
        op = N.m("SUBTRACT", 1.0, N.suave(ro, o["r"] - 0.012, o["r"] - 0.010))
        ar = N.m("MULTIPLY", N.suave(ro, o["r"] - 0.010, o["r"] - 0.008), N.m("SUBTRACT", 1.0, N.suave(ro, o["r"] - 0.001, o["r"])))
        optica = op if optica is None else N.m("MAXIMUM", optica, op)
        aro_opt = ar if aro_opt is None else N.m("MAXIMUM", aro_opt, ar)
    optica = N.m("MULTIPLY", optica, arriba)
    aro_opt = N.m("MULTIPLY", aro_opt, arriba)

    # ---------------- venas de hoja (conductos de calor) bajo los radiadores
    vn = tex_img(N, imagen("venas", "venas.png"), uv, "Cubic", "EXTEND")
    venas = N.m("MULTIPLY", blanco, vn.outputs["Color"])

    # ---------------- historial de uso (USO 0 nueva … 1 muchas misiones; POLVO tras Marte)
    uso = N.n("ShaderNodeValue", label="uso"); uso.name = "uso"; uso.outputs[0].default_value = USO
    polvo_k = N.n("ShaderNodeValue", label="polvo"); polvo_k.name = "polvo"; polvo_k.outputs[0].default_value = POLVO
    umbral_k = N.n("ShaderNodeValue", label="umbral"); umbral_k.name = "umbral"; umbral_k.outputs[0].default_value = UMBRAL
    tramo = N.ruido(N.xyz(N.m("FLOOR", N.m("DIVIDE", s, 7.5)), lado, 21.0))
    patina = N.m("MULTIPLY", banda_negra, N.m("SUBTRACT", 1.0, N.suave(dist, 0.02, N.m("ADD", 0.10, N.m("MULTIPLY", tramo, 0.10)))))
    patina = N.m("MULTIPLY", patina, N.m("MULTIPLY", uso.outputs[0], N.m("ADD", 0.55, N.m("MULTIPLY", tramo, 0.9))))
    # vidriado de reentrada: las escamas de la nariz se ven apenas más satinadas
    vidriado = N.m("MULTIPLY", N.m("MULTIPLY", abajo, N.m("SUBTRACT", 1.0, N.suave(s, 6.0, 30.0))), uso.outputs[0])
    # polvo rojizo de Marte sólo junto a pozos y tapas, barrido hacia atrás
    estela = N.n("ShaderNodeTexNoise", noise_dimensions="3D")
    estela.inputs["Scale"].default_value = 1.0
    estela.inputs["Detail"].default_value = 4.0
    N._in(estela.inputs["Vector"], N.xyz(N.m("MULTIPLY", s, 0.25), N.m("MULTIPLY", y, 3.0), 2.0))
    polvo = N.m("MULTIPLY", N.m("MULTIPLY", dentro_v, N.suave(estela.outputs["Fac"], 0.42, 0.7)), polvo_k.outputs[0])

    # ================= mezcla de superficies en un solo Principled
    var_celda = N.m("SUBTRACT", celda, 0.5)
    c_rad = N.mezcla(N.m("ADD", 0.5, N.m("MULTIPLY", var_panel, 0.95)), (0.852, 0.846, 0.816, 1), (0.902, 0.896, 0.864, 1))
    c_est = N.mezcla(N.m("ADD", 0.5, N.m("MULTIPLY", var_panel, 0.95)), (0.826, 0.816, 0.780, 1), (0.876, 0.866, 0.830, 1))
    c_blanco = N.mezcla(rad, c_est, c_rad)
    c_blanco = N.mezcla(N.m("MULTIPLY", nuevo, 0.6), c_blanco, (0.915, 0.910, 0.880, 1))
    c_blanco = N.mezcla(antena, c_blanco, (0.80, 0.78, 0.72, 1))
    c_blanco = N.mezcla(N.m("MULTIPLY", corte_rad, 0.55), c_blanco, (0.62, 0.61, 0.58, 1))
    c_negro = N.mezcla(N.m("ADD", 0.5, N.m("MULTIPLY", N.m("MULTIPLY", var_celda, abajo), 0.14)), (0.0050, 0.0054, 0.0064, 1), (0.0072, 0.0077, 0.0090, 1))
    c_negro = N.mezcla(N.m("MULTIPLY", reparado, 0.6), c_negro, (0.0095, 0.0098, 0.0108, 1))
    c_negro = N.mezcla(N.m("MULTIPLY", grout, 0.5), c_negro, (0.0030, 0.0031, 0.0036, 1))
    c_negro = N.mezcla(marco, c_negro, (0.0125, 0.0122, 0.0120, 1))
    c_negro = N.mezcla(asiento, c_negro, (0.050, 0.046, 0.042, 1))
    c_negro = N.mezcla(matric, c_negro, (0.019, 0.020, 0.023, 1))
    c_negro = N.mezcla(N.m("MULTIPLY", polvo, 0.85), c_negro, (0.16, 0.07, 0.035, 1))
    # aurora: color estructural según el ángulo de vista (verde → turquesa → azul)
    lw = N.n("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    rampa = N.n("ShaderNodeValToRGB")
    cr = rampa.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = PALETA["aurora1"]
    cr.elements[1].position = 1.0; cr.elements[1].color = PALETA["aurora3"]
    e = cr.elements.new(0.45); e.color = PALETA["aurora2"]
    N._in(rampa.inputs[0], lw.outputs["Facing"])
    c_aurora = rampa.outputs["Color"]

    base = N.mezcla(blanco, c_negro, c_blanco)
    base = N.mezcla(aurora, base, c_aurora)
    base = N.mezcla(anillo, base, (0.56, 0.55, 0.53, 1))
    base = N.mezcla(marcas, base, (0.08, 0.08, 0.08, 1))
    base = N.mezcla(letras, base, (0.80, 0.58, 0.26, 1))
    base = N.mezcla(ranura, base, (0.006, 0.006, 0.007, 1))
    base = N.mezcla(aro_opt, base, (0.30, 0.29, 0.28, 1))
    base = N.mezcla(optica, base, (0.002, 0.003, 0.006, 1))
    base = N.mezcla(ventana, base, (0.004, 0.005, 0.007, 1))
    base = N.mezcla(cierre, base, (0.10, 0.10, 0.10, 1))
    # rótulos: grafito sobre blanco, gris claro sobre negro
    base = N.mezcla(N.m("MULTIPLY", letrero, blanco), base, (0.09, 0.09, 0.095, 1))
    base = N.mezcla(N.m("MULTIPLY", letrero, abajo), base, (0.22, 0.22, 0.21, 1))
    # juntas: la sombra de la ranura oscurece el blanco
    base = N.mezcla(N.m("MULTIPLY", N.m("MULTIPLY", junta_arriba, blanco), 0.70), base, (0.20, 0.20, 0.19, 1))
    base = N.mezcla(N.m("MULTIPLY", accesos, 0.85), base, (0.16, 0.16, 0.155, 1))
    base = N.mezcla(N.m("MULTIPLY", puertas, 0.9), base, (0.0015, 0.0015, 0.0018, 1))
    # pátina de calor bronce en el filo, por tramos
    base = N.mezcla(N.m("MULTIPLY", patina, 0.32), base, (0.050, 0.031, 0.015, 1))

    r_blanco = N.m("ADD", N.mezf(rad, 0.37, 0.31), N.m("MULTIPLY", var_panel, 0.05))
    r_blanco = N.m("ADD", r_blanco, N.m("MULTIPLY", N.m("MULTIPLY", uso.outputs[0], N.m("SUBTRACT", 1.0, nuevo)), 0.02))
    r_blanco = N.mezf(antena, r_blanco, 0.55)
    r_negro = N.m("ADD", 0.56, N.m("MULTIPLY", N.m("MULTIPLY", var_celda, abajo), 0.06))
    r_negro = N.m("ADD", r_negro, N.m("MULTIPLY", reparado, -0.08))
    r_negro = N.m("SUBTRACT", r_negro, N.m("MULTIPLY", vidriado, 0.14))
    r_negro = N.mezf(marco, r_negro, 0.62)
    r_negro = N.mezf(asiento, r_negro, 0.72)
    r_negro = N.mezf(polvo, r_negro, 0.9)
    rough = N.mezf(blanco, r_negro, r_blanco)
    rough = N.m("ADD", rough, N.m("MULTIPLY", grout, N.m("MULTIPLY", abajo, 0.18)))
    rough = N.m("ADD", rough, N.m("MULTIPLY", N.m("MAXIMUM", N.m("MULTIPLY", junta_arriba, blanco), N.m("MAXIMUM", puertas, accesos)), 0.25))
    rough = N.mezf(aurora, rough, 0.16)
    rough = N.mezf(anillo, rough, 0.46)
    rough = N.mezf(letras, rough, 0.32)
    rough = N.mezf(ranura, rough, 0.025)
    rough = N.mezf(optica, rough, 0.01)
    rough = N.mezf(ventana, rough, 0.02)
    rough = N.mezf(matric, rough, 0.42)
    rough = N.mezf(N.m("MULTIPLY", patina, 0.6), rough, 0.30)
    metal = N.m("MAXIMUM", N.m("MAXIMUM", letras, anillo), N.m("MULTIPLY", aurora, 0.35))
    metal = N.m("MAXIMUM", metal, N.m("MULTIPLY", patina, 0.25))
    metal = N.m("MAXIMUM", metal, aro_opt)
    coat = N.m("ADD", N.m("MULTIPLY", blanco, N.mezf(rad, 0.06, 0.16)), N.m("MAXIMUM", ranura, N.m("MAXIMUM", optica, ventana)))
    # película delgada: 520 nm en la aurora; temple de 260–460 nm en la pátina, por tramos
    # la pátina es sólo color y brillo (óxido de temple tenue); la película delgada queda
    # para la línea aurora: en vista rasante una película en el filo pinta bandas de color
    film = N.m("MULTIPLY", aurora, 520.0)

    # relieve: juntas, escamas, compuertas, marcas, escotilla; la ondulación va aparte
    alto = N.m("ADD", N.m("MULTIPLY", junta_arriba, blanco), N.m("MULTIPLY", grout, abajo))
    alto = N.m("MAXIMUM", alto, N.m("MAXIMUM", puertas, accesos))
    alto = N.m("MAXIMUM", alto, N.m("MAXIMUM", marcas, escotilla))
    alto = N.m("MAXIMUM", alto, N.m("MULTIPLY", cierre, 0.6))
    alto = N.m("ADD", alto, N.m("MULTIPLY", N.m("ADD", N.m("MULTIPLY", reborde, blanco), N.m("MULTIPLY", canto_hex, abajo)), 0.18))
    bump0 = N.n("ShaderNodeBump")
    bump0.inputs["Strength"].default_value = 0.22
    bump0.inputs["Distance"].default_value = 0.004
    N._in(bump0.inputs["Height"], almohada)
    bump = N.n("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.0012
    bump.invert = True
    N._in(bump.inputs["Height"], alto)
    N.nt.links.new(bump0.outputs[0], bump.inputs["Normal"])
    tang = N.n("ShaderNodeTangent", direction_type="UV_MAP", uv_map="planta")

    bsdf = N.n("ShaderNodeBsdfPrincipled")
    N._in(bsdf.inputs["Base Color"], base)
    N._in(bsdf.inputs["Roughness"], rough)
    N._in(bsdf.inputs["Metallic"], metal)
    N._in(bsdf.inputs["Coat Weight"], coat)
    N._in(bsdf.inputs["Specular IOR Level"], N.mezf(blanco, 0.30, N.mezf(rad, 0.48, 0.56)))
    bsdf.inputs["Coat Roughness"].default_value = 0.2
    # satinado direccional sólo de cerca: se apaga con la distancia a la cámara
    cam = N.n("ShaderNodeCameraData")
    cerca = N.m("SUBTRACT", 1.0, N.suave(cam.outputs["View Distance"], 8.0, 60.0))
    N._in(bsdf.inputs["Anisotropic"], N.m("MULTIPLY", blanco, N.m("ADD", 0.15, N.m("MULTIPLY", cerca, 0.35))))
    N._in(bsdf.inputs["Tangent"], tang.outputs[0])
    N._in(bsdf.inputs["Thin Film Thickness"], film)
    bsdf.inputs["Thin Film IOR"].default_value = 1.9
    N._in(bsdf.inputs["Normal"], bump.outputs[0])
    # emisión: aurora tenue, venas doradas, puente de mando detrás del ALON, umbral de abordaje
    em_col = N.mezcla(aurora, PALETA["champagne"], c_aurora)
    em_col = N.mezcla(ranura, em_col, (0.35, 0.75, 1.0, 1))
    em_col = N.mezcla(umbral, em_col, (1.0, 0.82, 0.58, 1))
    em = N.m("ADD", N.m("MULTIPLY", aurora, 0.75), N.m("MULTIPLY", venas, brillo_venas))
    em = N.m("ADD", em, N.m("MULTIPLY", ranura, 0.05))
    em = N.m("ADD", em, N.m("MULTIPLY", umbral, N.m("MULTIPLY", umbral_k.outputs[0], 8.0)))
    N._in(bsdf.inputs["Emission Color"], em_col)
    N._in(bsdf.inputs["Emission Strength"], em)
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(bsdf.outputs[0], out.inputs[0])
    mat["brillo_venas"] = brillo_venas
    return mat


# =========================================================================== otros
def principled(nombre, **v):
    mat = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    N = Nodos(mat)
    bsdf = N.n("ShaderNodeBsdfPrincipled")
    for k, val in v.items():
        bsdf.inputs[k].default_value = val
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(bsdf.outputs[0], out.inputs[0])
    return mat, N, bsdf


def material_vidrio_oro():
    """ALON con película de oro: vidrio teñido que deja ver el interior y,
    encima, el reflejo dorado del recubrimiento."""
    # laminado de 4–5 cm: casi neutro de frente; el ámbar sale del recorrido dentro del
    # vidrio (absorción) y el oro del recubrimiento crece con el ángulo (Fresnel)
    mat, N, b = principled("ALON_Oro", **{
        "Base Color": (0.97, 0.93, 0.85, 1), "Transmission Weight": 1.0, "IOR": 1.79,
        "Roughness": 0.006, "Thin Film Thickness": 240.0, "Thin Film IOR": 1.45,
        "Specular Tint": (1.0, 0.86, 0.60, 1), "Specular IOR Level": 0.7})
    oro = N.n("ShaderNodeBsdfPrincipled")
    oro.inputs["Base Color"].default_value = (0.92, 0.70, 0.36, 1)
    oro.inputs["Metallic"].default_value = 1.0
    oro.inputs["Roughness"].default_value = 0.025
    lw = N.n("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    fac = N.m("ADD", 0.05, N.m("MULTIPLY", N.m("POWER", lw.outputs["Fresnel"], 1.4), 0.75), clamp=True)
    absorbe = N.n("ShaderNodeVolumeAbsorption")
    absorbe.inputs["Color"].default_value = (0.86, 0.66, 0.38, 1)
    absorbe.inputs["Density"].default_value = 5.0
    out0 = [n for n in N.nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    N.nt.links.new(absorbe.outputs[0], out0.inputs["Volume"])
    mix = N.n("ShaderNodeMixShader")
    N._in(mix.inputs[0], fac)
    N.nt.links.new(b.outputs[0], mix.inputs[1])
    N.nt.links.new(oro.outputs[0], mix.inputs[2])
    out = [n for n in N.nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    N.nt.links.new(mix.outputs[0], out.inputs[0])
    return mat


def material_champagne():
    mat, N, b = principled("Titanio_Champagne", **{
        "Base Color": (0.80, 0.58, 0.26, 1), "Metallic": 1.0, "Roughness": 0.3, "Anisotropic": 0.55})
    return mat


def material_gema():
    mat, N, b = principled("Ceramica_Pulida", **{
        "Base Color": (0.004, 0.004, 0.005, 1), "Roughness": 0.03, "Specular IOR Level": 0.65,
        "Coat Weight": 1.0, "Coat Roughness": 0.008})
    return mat


def material_cristal_luz(nombre, color, fuerza):
    mat_c, _, _ = principled("Cristal_Punta", **{
        "Base Color": (0.95, 0.97, 1.0, 1), "Transmission Weight": 1.0, "IOR": 1.79, "Roughness": 0.02})
    mat, N, b = principled(nombre, **{"Base Color": (0, 0, 0, 1), "Emission Color": color, "Emission Strength": fuerza})
    return mat_c, mat


def material_ranura(fuerza=26.0):
    mat = bpy.data.materials.get("IMA") or bpy.data.materials.new("IMA")
    N = Nodos(mat)
    t = N.n("ShaderNodeAttribute", attribute_name="tramo", attribute_type="GEOMETRY").outputs["Fac"]
    at = N.m("ABSOLUTE", t)
    perfil = N.m("SUBTRACT", 1.0, N.m("MULTIPLY", N.m("POWER", at, 1.6), 0.78))
    # tres uniones apenas visibles entre los cuatro emisores
    for j in (-0.5, 0.0, 0.5):
        g = N.m("EXPONENT", N.m("MULTIPLY", N.m("POWER", N.m("DIVIDE", N.m("SUBTRACT", t, j), 0.006), 2.0), -1.0))
        perfil = N.m("MULTIPLY", perfil, N.m("SUBTRACT", 1.0, N.m("MULTIPLY", g, 0.35)))
    # pasos opacos de los inyectores en y = ±4 m (tramo ±0.2): ahí no hay emisor
    for j in (-F.FUSION["y"] / F.RANURA["semi"], F.FUSION["y"] / F.RANURA["semi"]):
        perfil = N.m("MULTIPLY", perfil, N.suave(N.m("ABSOLUTE", N.m("SUBTRACT", t, j)), 0.021, 0.026))
    fuerza_n = N.n("ShaderNodeValue", label="encendido")
    fuerza_n.outputs[0].default_value = fuerza
    fuerza_n.name = "encendido"
    em = N.n("ShaderNodeEmission")
    em.inputs["Color"].default_value = PALETA["impulsor"]
    N._in(em.inputs["Strength"], N.m("MULTIPLY", perfil, fuerza_n.outputs[0]))
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(em.outputs[0], out.inputs[0])
    return mat


def materiales_interior():
    nogal, _, _ = principled("Nogal", **{"Base Color": (0.13, 0.066, 0.032, 1), "Roughness": 0.38, "Coat Weight": 0.35})
    nogal_osc, _, _ = principled("Nogal_Oscuro", **{"Base Color": (0.075, 0.038, 0.019, 1), "Roughness": 0.45})
    lana, _, _ = principled("Lana_Marfil", **{"Base Color": (0.80, 0.74, 0.64, 1), "Roughness": 0.95, "Sheen Weight": 0.6})
    # líneas de luz aurora a ras de piso (la única luz que se ve; la cálida es indirecta)
    luz, _, _ = principled("Luz_Aurora_Piso", **{"Base Color": (0, 0, 0, 1), "Emission Color": PALETA["aurora2"], "Emission Strength": 2.5})
    return nogal, nogal_osc, lana, luz


def material_madera_clara():
    m, _, _ = principled("Madera_Clara", **{"Base Color": (0.42, 0.30, 0.19, 1), "Roughness": 0.6})
    return m


def material_metales():
    natural, _, _ = principled("Titanio_Natural", **{
        "Base Color": (0.62, 0.61, 0.58, 1), "Metallic": 1.0, "Roughness": 0.42, "Anisotropic": 0.5})
    grafito, _, _ = principled("Grafito_Metal", **{
        "Base Color": (0.035, 0.036, 0.040, 1), "Metallic": 0.85, "Roughness": 0.42})
    return natural, grafito


# =========================================================================== motores
def hex_metrico(N, u, v, lado_m):
    """Retícula hexagonal métrica (lado_m entre caras paralelas). Devuelve la distancia
    a la junta en metros y un identificador por loseta."""
    R1, R2 = 1.0, math.sqrt(3.0)
    xi = N.m("DIVIDE", u, lado_m)
    ze = N.m("ADD", N.m("DIVIDE", v, lado_m), 5000.0)
    ax = N.m("SUBTRACT", N.m("FLOORED_MODULO", xi, R1), R1 / 2)
    az = N.m("SUBTRACT", N.m("FLOORED_MODULO", ze, R2), R2 / 2)
    bx = N.m("SUBTRACT", N.m("FLOORED_MODULO", N.m("SUBTRACT", xi, R1 / 2), R1), R1 / 2)
    bz = N.m("SUBTRACT", N.m("FLOORED_MODULO", N.m("SUBTRACT", ze, R2 / 2), R2), R2 / 2)
    la = N.m("ADD", N.m("MULTIPLY", ax, ax), N.m("MULTIPLY", az, az))
    lb = N.m("ADD", N.m("MULTIPLY", bx, bx), N.m("MULTIPLY", bz, bz))
    usa_a = N.m("LESS_THAN", la, lb)
    gx = N.mezf(usa_a, bx, ax)
    gz = N.mezf(usa_a, bz, az)
    hexd = N.m("MAXIMUM", N.m("ABSOLUTE", gx), N.m("ADD", N.m("MULTIPLY", N.m("ABSOLUTE", gx), 0.5), N.m("MULTIPLY", N.m("ABSOLUTE", gz), math.sqrt(3) / 2)))
    borde_m = N.m("MULTIPLY", N.m("SUBTRACT", 0.5, hexd), lado_m)
    ident = N.ruido(N.xyz(N.m("SUBTRACT", xi, gx), N.m("SUBTRACT", ze, gz), 9.0))
    return borde_m, ident


def material_ceramica_gondola():
    """Cerámica negra de las góndolas: el mismo lenguaje que el vientre. Escamas
    hexagonales métricas de 20 cm proyectadas en planta (caras de abajo) o en alzado
    (flancos), junta hundida de 3 mm con canto redondeado, lotes de reparación y dos
    registros por góndola (preenfriador tras el labio y zona de cámaras)."""
    mat = bpy.data.materials.get("Ceramica_Gondola") or bpy.data.materials.new("Ceramica_Gondola")
    N = Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    X, Y, Z = N.sep(tc.outputs["Object"])
    nx, ny, nz = N.sep(tc.outputs["Normal"])
    s = N.m("SUBTRACT", 60.0, X)
    abajo = N.m("GREATER_THAN", N.m("ABSOLUTE", nz), 0.55)
    b1, id1 = hex_metrico(N, s, Y, 0.20)
    b2, id2 = hex_metrico(N, s, Z, 0.20)
    borde = N.mezf(abajo, b2, b1)
    ident = N.mezf(abajo, id2, id1)
    junta = N.m("SUBTRACT", 1.0, N.suave(borde, 0.0015, 0.0024))
    canto = N.m("SUBTRACT", 1.0, N.suave(borde, 0.0, 0.016))
    lote = N.ruido(N.xyz(N.m("FLOOR", N.m("DIVIDE", s, 3.1)), N.m("FLOOR", N.m("DIVIDE", Y, 2.3)), 3.0))
    reparado = N.m("GREATER_THAN", lote, 0.82)
    # registros: preenfriador (s 80.4–83.4) y cámaras (s 107.6–110.6), en la cara de abajo
    G = F.GONDOLA
    yc = (G["y0"] + G["y1"]) / 2
    reg = None
    for s0, s1 in ((80.4, 83.4), (107.6, 110.6)):
        ds_ = N.m("SUBTRACT", N.m("ABSOLUTE", N.m("SUBTRACT", s, (s0 + s1) / 2)), (s1 - s0) / 2)
        dy_ = N.m("SUBTRACT", N.m("ABSOLUTE", N.m("SUBTRACT", N.m("ABSOLUTE", Y), yc)), 1.5)
        d_ = N.m("MAXIMUM", ds_, dy_)
        l_ = N.m("MAXIMUM", N.surco(d_, 0.006, 0.0008), N.surco(N.m("ADD", d_, 0.03), 0.002, 0.0006))
        reg = l_ if reg is None else N.m("MAXIMUM", reg, l_)
    reg = N.m("MULTIPLY", reg, abajo)
    var = N.m("SUBTRACT", ident, 0.5)
    b = N.n("ShaderNodeBsdfPrincipled")
    col = N.mezcla(N.m("ADD", 0.5, N.m("MULTIPLY", var, 0.12)), (0.0052, 0.0056, 0.0066, 1), (0.0074, 0.0079, 0.0092, 1))
    col = N.mezcla(N.m("MULTIPLY", reparado, 0.35), col, (0.0090, 0.0093, 0.0103, 1))
    col = N.mezcla(N.m("MULTIPLY", junta, 0.5), col, (0.0030, 0.0031, 0.0036, 1))
    col = N.mezcla(N.m("MULTIPLY", reg, 0.9), col, (0.0015, 0.0015, 0.0018, 1))
    N.nt.links.new(col, b.inputs["Base Color"])
    rough = N.m("ADD", 0.56, N.m("MULTIPLY", var, 0.06))
    rough = N.m("ADD", rough, N.m("MULTIPLY", reparado, -0.05))
    rough = N.m("ADD", rough, N.m("MULTIPLY", N.m("MAXIMUM", junta, reg), 0.2))
    N._in(b.inputs["Roughness"], rough)
    b.inputs["Specular IOR Level"].default_value = 0.5
    alto = N.m("ADD", N.m("MAXIMUM", junta, reg), N.m("MULTIPLY", canto, 0.18))
    bump = N.n("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.0012
    bump.invert = True                                  # mismo signo que el vientre
    # el relieve de 3 mm se apaga con la distancia: lejos sólo queda el tono de la loseta
    # (si no, el muestreo de la retícula de 20 cm se lee como lámina martillada)
    cam = N.n("ShaderNodeCameraData")
    N._in(bump.inputs["Strength"], N.m("MULTIPLY", 0.55, N.m("SUBTRACT", 1.0, N.suave(cam.outputs["View Distance"], 6.0, 22.0))))
    N._in(bump.inputs["Height"], alto)
    N.nt.links.new(bump.outputs[0], b.inputs["Normal"])
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(b.outputs[0], out.inputs[0])
    return mat


def material_labio():
    """Labio de titanio de las tomas: temple paja y azul sólo en el filo, que es lo que
    se calienta; el resto, titanio cepillado."""
    mat = bpy.data.materials.get("Labio_Titanio") or bpy.data.materials.new("Labio_Titanio")
    N = Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    X, Y, Z = N.sep(tc.outputs["Object"])
    s = N.m("SUBTRACT", 60.0, X)
    filo = N.m("SUBTRACT", 1.0, N.suave(s, F.GONDOLA["s0"] + 0.05, F.GONDOLA["s0"] + 0.9))
    b = N.n("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.30, 0.29, 0.28, 1)
    b.inputs["Metallic"].default_value = 1.0
    N._in(b.inputs["Roughness"], N.mezf(filo, 0.32, 0.24))
    b.inputs["Anisotropic"].default_value = 0.4
    N._in(b.inputs["Thin Film Thickness"], N.m("MULTIPLY", filo, N.m("ADD", 240.0, N.m("MULTIPLY", USO, 260.0))))
    b.inputs["Thin Film IOR"].default_value = 2.3
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(b.outputs[0], out.inputs[0])
    return mat


def material_tobera():
    """C/SiC y niobio: oscuro, con el temple azul y paja que deja el calor cerca de la salida."""
    mat = bpy.data.materials.get("Tobera") or bpy.data.materials.new("Tobera")
    N = Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    sx = N.sep(tc.outputs["Object"])
    b = N.n("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.11, 0.105, 0.10, 1)
    b.inputs["Metallic"].default_value = 0.9
    b.inputs["Roughness"].default_value = 0.38
    # temple como color, no como iridiscencia (la película daba anillos de arcoíris en la garganta):
    # bronce apagado en el cuerpo, azul acero hacia la salida
    tg = N.n("ShaderNodeTexCoord")
    g = N.sep(tg.outputs["Generated"])
    t = N.suave(N.m("ADD", N.m("MULTIPLY", g[0], 0.5), N.m("MULTIPLY", g[2], 0.5)), 0.35, 0.95)
    N._in(b.inputs["Base Color"], N.mezcla(t, (0.13, 0.11, 0.085, 1), (0.085, 0.095, 0.12, 1)))
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(b.outputs[0], out.inputs[0])
    return mat


def material_preenfriador():
    """Banco de miles de tubos finos (helio adentro): rayado oscuro y metálico."""
    mat = bpy.data.materials.get("Preenfriador") or bpy.data.materials.new("Preenfriador")
    N = Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    w = N.n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="Z")
    w.inputs["Scale"].default_value = 40.0
    w.inputs["Distortion"].default_value = 0.0
    N.nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    b = N.n("ShaderNodeBsdfPrincipled")
    N.nt.links.new(N.mezcla(w.outputs["Fac"], (0.02, 0.02, 0.022, 1), (0.16, 0.15, 0.14, 1)), b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.35
    bump = N.n("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.6
    N.nt.links.new(w.outputs["Fac"], bump.inputs["Height"])
    N.nt.links.new(bump.outputs[0], b.inputs["Normal"])
    out = N.n("ShaderNodeOutputMaterial")
    N.nt.links.new(b.outputs[0], out.inputs[0])
    return mat


def materiales_motores():
    gond = material_ceramica_gondola()
    tob = material_tobera()
    pre = material_preenfriador()
    interior, _, _ = principled("Toma_Interior", **{"Base Color": (0.006, 0.006, 0.007, 1), "Roughness": 0.85})
    labio = material_labio()
    coraza, _, _ = principled("Coraza_Tungsteno", **{"Base Color": (0.055, 0.055, 0.06, 1), "Metallic": 1.0, "Roughness": 0.28})
    lente, _, _ = principled("Lente_Laser", **{"Base Color": (0.02, 0.01, 0.04, 1), "Roughness": 0.02, "Coat Weight": 1.0,
                                                "Specular Tint": (0.6, 0.5, 1.0, 1), "Specular IOR Level": 0.9})
    return dict(gond=gond, tob=tob, pre=pre, interior=interior, labio=labio, coraza=coraza, lente=lente)


def metal_(t):
    nombre, color, rug = t
    return principled(nombre, **{"Base Color": (*color, 1), "Metallic": 1.0, "Roughness": rug})[0]


def asignar(brillo_venas=0.35, ima=26.0):
    casco = material_casco(brillo_venas)
    vidrio = material_vidrio_oro()
    champ = material_champagne()
    gema = material_gema()
    cristal, roja = material_cristal_luz("Luz_Roja", (1.0, 0.03, 0.015, 1), 60.0)
    _, verde = material_cristal_luz("Luz_Verde", (0.02, 1.0, 0.22, 1), 60.0)
    ranura = material_ranura(ima)
    nogal, nogal_osc, lana, luz = materiales_interior()
    clara = material_madera_clara()
    natural, grafito = material_metales()
    mot = materiales_motores()
    remate, _, _ = principled("Remate_UHTC", **{"Base Color": (0.035, 0.033, 0.032, 1), "Roughness": 0.42, "Specular IOR Level": 0.5})
    flexible, _, _ = principled("Labio_Flexible", **{"Base Color": (0.66, 0.65, 0.62, 1), "Roughness": 0.55, "Sheen Weight": 0.2})
    reverso, _, _ = principled("Reverso_Compuerta", **{"Base Color": (0.09, 0.09, 0.10, 1), "Metallic": 0.7, "Roughness": 0.5})
    nombrados = {
        "Tren_Acero": metal_(("Tren_Acero", (0.62, 0.63, 0.65), 0.22)),
        "Tren_Cromo": metal_(("Tren_Cromo", (0.85, 0.86, 0.88), 0.06)),
        "Tren_Rin": metal_(("Tren_Rin", (0.30, 0.30, 0.32), 0.35)),
        "Llanta": principled("Llanta", **{"Base Color": (0.018, 0.018, 0.018, 1), "Roughness": 0.78})[0],
        "Tren_Faro": principled("Tren_Faro", **{"Base Color": (0.9, 0.9, 0.9, 1), "Emission Color": (1.0, 0.95, 0.85, 1), "Emission Strength": 0.0})[0],
        "Tobera": metal_(("Tobera_Vientre", (0.11, 0.105, 0.10), 0.38)),
        "Titanio_Natural": natural,
    }
    for ob in bpy.data.objects:
        n = ob.name
        if ob.type != "MESH":
            continue
        ob.data.materials.clear()
        if "material" in ob.keys() and ob["material"] in nombrados:
            ob.data.materials.append(nombrados[ob["material"]])
            continue
        if n.endswith(("_Hoja", "_Hoja_a", "_Hoja_b")):
            ob.data.materials.append(casco); ob.data.materials.append(reverso)
            continue
        if n == "Nariz_Gema":
            ob.data.materials.append(gema); ob.data.materials.append(remate)
            continue
        if n in ("Casco", "Winglet_Izq", "Winglet_Der"):
            m = casco
        elif n.endswith("_Asiento") and n.startswith(("Domo", "Oculo")):
            m = grafito
        elif n in ("Puerto_Cara", "Puerto_Tapa"):
            m = natural
        elif n in ("Puerto_Junta", "Puerto_Guias") or n.startswith("Fusion_Alojamientos"):
            m = grafito
        elif n.startswith("Charnela_Labio"):
            m = flexible
        elif n == "Mirador_Sillones":
            m = lana
        elif n == "Mirador_Marcos":
            m = nogal_osc
        elif n == "Mirador_Pasamanos":
            m = natural
        elif n.startswith(("Rampa_", "Tobera_Asiento")):
            m = mot["labio"]
        elif n.endswith("_Pozo") and not n.startswith("Oculo"):
            m = mot["interior"]
        elif n.endswith("_Corte"):
            continue
        elif n.endswith("_Vidrio"):
            m = vidrio
        elif n.endswith("_Aro"):
            m = champ
        elif n == "Nariz_Gema":
            m = gema
        elif n.startswith("Punta_Cristal"):
            m = cristal
        elif n == "Luz_Nav_Izq":
            m = roja
        elif n == "Luz_Nav_Der":
            m = verde
        elif n == "IMA_Ranura":
            m = ranura
        elif n == "Puerto_Bisel":
            m = natural
        elif n in ("Puerto_Marcas", "IMA_Divisor"):
            m = grafito
        elif n.startswith("Gondola_"):
            m = mot["gond"]
        elif n.startswith(("Toma_", "Tapon_")):
            m = mot["interior"]
        elif n.startswith(("Labio_", "Divisor_")):
            m = mot["labio"]
        elif n.startswith("Preenfriador_"):
            m = mot["pre"]
        elif n.startswith("Tobera_"):
            m = mot["tob"]
        elif n.startswith("Fusion_Anillo"):
            m = champ
        elif n.startswith("Fusion_Coraza"):
            m = mot["coraza"]
        elif n.startswith("Fusion_Lentes"):
            m = mot["lente"]
        elif n.startswith("Fusion_Pilon"):
            m = natural
        elif n.startswith("Fusion_Inyector"):
            m = grafito
        elif n == "Oculo_Pozo":
            m = clara
        elif n == "Mirador_Cavidad":
            m = nogal_osc
        elif n.startswith("Mirador_Cubierta"):
            m = nogal
        elif n.startswith("Mirador_Sillon"):
            m = lana
        elif n.startswith("Mirador_Luz"):
            m = luz
        else:
            continue
        ob.data.materials.append(m)
