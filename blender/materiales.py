# RLR · AURELIA-300 — materiales físicos (Cycles) · Ricardo López Reyero
# Cada color tiene una razón térmica: blanco perla refleja el Sol, negro obsidiana es
# escudo térmico, el oro bloquea infrarrojo. Todo procedural y en metros: nítido a
# cualquier distancia (juntas de 0.8 mm, escamas de 5 a 30 cm).
import os, math
import numpy as np
import bpy

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR
AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(AQUI, "tex")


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

    def surco(self, dist, ancho):
        """1 dentro de una junta de ancho dado (metros), suave en el borde."""
        return self.m("SUBTRACT", 1.0, self.suave(self.m("ABSOLUTE", dist), ancho * 0.5, ancho * 0.5 + 0.0015))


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
    r = N.v("LENGTH", N.xyz(s, y))
    phi = N.m("ARCTAN2", ay, N.m("MAXIMUM", s, 0.01))
    dphi = math.radians(1.25)
    q = N.m("DIVIDE", phi, dphi)
    rayo_m = N.m("MULTIPLY", N.m("MULTIPLY", N.m("SUBTRACT", q, N.m("ROUND", q)), dphi), r)
    dr_ = 3.2
    qa = N.m("DIVIDE", r, dr_)
    arco_m = N.m("MULTIPLY", N.m("SUBTRACT", qa, N.m("ROUND", qa)), dr_)
    junta_arriba = N.m("MAXIMUM", N.surco(rayo_m, 0.0026), N.surco(arco_m, 0.0026))
    panel = N.ruido(N.xyz(N.m("FLOOR", q), N.m("FLOOR", qa), N.m("COMPARE", y, 0.0, 1e9)))
    lado = N.m("GREATER_THAN", y, 0.0)
    panel = N.ruido(N.xyz(N.m("FLOOR", q), N.m("FLOOR", qa), lado))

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
    celda = N.ruido(N.xyz(N.m("SUBTRACT", xi, gx), N.m("SUBTRACT", ze, gz), 3.0))

    # ---------------- compuertas ras del vientre (tren, escalinata, patas marcianas)
    def caja(cs, cy, hs, hy):
        ds = N.m("SUBTRACT", N.m("ABSOLUTE", N.m("SUBTRACT", s, cs)), hs)
        dy = N.m("SUBTRACT", N.m("ABSOLUTE", N.m("SUBTRACT", y, cy)), hy)
        return N.surco(N.m("MAXIMUM", ds, dy), 0.006)
    puertas = None
    for c in [(23.0, 0.0, 2.4, 0.75), (72.0, 0.0, 4.2, 1.25), (83.0, 7.6, 3.0, 1.1), (83.0, -7.6, 3.0, 1.1),
              (45.0, 10.5, 1.6, 0.9), (45.0, -10.5, 1.6, 0.9), (99.0, 13.0, 1.6, 0.9), (99.0, -13.0, 1.6, 0.9)]:
        cj = caja(*c)
        puertas = cj if puertas is None else N.m("MAXIMUM", puertas, cj)

    # ---------------- puerto de acoplamiento dorsal (bisel de reloj, 12 marcas)
    ps, pr = 105.5, 1.55
    rp = N.v("LENGTH", N.xyz(N.m("SUBTRACT", s, ps), y))
    anillo = N.m("MULTIPLY", arriba, N.m("MULTIPLY", N.suave(rp, 1.20, 1.205), N.m("SUBTRACT", 1.0, N.suave(rp, pr - 0.004, pr))))
    ang = N.m("ARCTAN2", y, N.m("SUBTRACT", s, ps))
    qm = N.m("DIVIDE", ang, math.radians(30))
    marca_m = N.m("MULTIPLY", N.m("MULTIPLY", N.m("SUBTRACT", qm, N.m("ROUND", qm)), math.radians(30)), rp)
    marcas = N.m("MULTIPLY", N.m("MULTIPLY", N.surco(marca_m, 0.022), N.suave(rp, 1.38, 1.385)), N.m("SUBTRACT", 1.0, N.suave(rp, 1.5, 1.505)))
    escotilla = N.m("MULTIPLY", arriba, N.surco(N.m("SUBTRACT", rp, 1.16), 0.006))

    # ---------------- letras AURELIA y emblema (titanio champagne embutido)
    us = N.m("DIVIDE", N.m("SUBTRACT", 101.0, s), 27.0)
    vs = N.m("DIVIDE", N.m("ADD", y, 3.0), 6.0)
    lt = tex_img(N, imagen("letras", "letras.png"), N.xyz(us, vs), "Cubic", "CLIP")
    letras = N.m("MULTIPLY", arriba, N.suave(lt.outputs["Color"], 0.35, 0.65))
    # matrícula AUR-300-01 en grafito, apenas visible
    um = N.m("DIVIDE", N.m("SUBTRACT", s, 36.0), 32.0)
    vm = N.m("DIVIDE", N.m("ADD", y, 4.0), 8.0)
    mt = tex_img(N, imagen("matricula", "matricula.png"), N.xyz(N.m("SUBTRACT", 1.0, um), vm), "Cubic", "CLIP")
    matric = N.m("MULTIPLY", abajo, N.suave(mt.outputs["Color"], 0.35, 0.65))

    # ---------------- ranura de visión de ALON en la base de la nariz
    en_s = N.m("MULTIPLY", N.suave(s, 9.82, 9.835), N.m("SUBTRACT", 1.0, N.suave(s, 9.985, 10.0)))
    en_y = N.m("SUBTRACT", 1.0, N.suave(ay, N.m("MULTIPLY", b, 0.74), N.m("MULTIPLY", b, 0.745)))
    ranura = N.m("MULTIPLY", arriba, N.m("MULTIPLY", en_s, en_y))

    # ---------------- venas de hoja (conductos de calor) bajo los radiadores
    vn = tex_img(N, imagen("venas", "venas.png"), uv, "Cubic", "EXTEND")
    venas = N.m("MULTIPLY", blanco, vn.outputs["Color"])

    # ================= mezcla de superficies en un solo Principled
    var_panel = N.m("SUBTRACT", panel, 0.5)
    var_celda = N.m("SUBTRACT", celda, 0.5)
    c_blanco = N.mezcla(N.m("ADD", 0.5, N.m("MULTIPLY", var_panel, 0.9)), (0.835, 0.826, 0.79, 1), (0.905, 0.895, 0.855, 1))
    c_negro = N.mezcla(N.m("ADD", 0.5, N.m("MULTIPLY", N.m("MULTIPLY", var_celda, abajo), 0.35)), (0.0050, 0.0054, 0.0064, 1), (0.0072, 0.0077, 0.0090, 1))
    c_negro = N.mezcla(N.m("MULTIPLY", grout, 0.5), c_negro, (0.0030, 0.0031, 0.0036, 1))
    c_negro = N.mezcla(matric, c_negro, (0.019, 0.020, 0.023, 1))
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
    # juntas de 0.8 mm: la sombra de la ranura oscurece el blanco
    base = N.mezcla(N.m("MULTIPLY", N.m("MULTIPLY", junta_arriba, blanco), 0.78), base, (0.20, 0.20, 0.19, 1))
    # pátina de calor bronce en el filo
    patina = N.m("MULTIPLY", banda_negra, N.m("SUBTRACT", 1.0, N.suave(dist, 0.02, 0.16)))
    base = N.mezcla(N.m("MULTIPLY", patina, 0.30), base, (0.050, 0.031, 0.015, 1))

    rough = N.mezf(blanco, N.m("ADD", 0.56, N.m("MULTIPLY", N.m("MULTIPLY", var_celda, abajo), 0.16)), N.m("ADD", 0.34, N.m("MULTIPLY", var_panel, 0.07)))
    rough = N.m("ADD", rough, N.m("MULTIPLY", grout, N.m("MULTIPLY", abajo, 0.18)))
    rough = N.m("ADD", rough, N.m("MULTIPLY", N.m("MAXIMUM", N.m("MULTIPLY", junta_arriba, blanco), puertas), 0.25))
    rough = N.mezf(aurora, rough, 0.16)
    rough = N.mezf(anillo, rough, 0.46)
    rough = N.mezf(letras, rough, 0.32)
    rough = N.mezf(ranura, rough, 0.025)
    rough = N.mezf(matric, rough, 0.42)
    rough = N.mezf(N.m("MULTIPLY", patina, 0.6), rough, 0.34)
    metal = N.m("MAXIMUM", N.m("MAXIMUM", letras, anillo), N.m("MULTIPLY", aurora, 0.35))
    metal = N.m("MAXIMUM", metal, N.m("MULTIPLY", patina, 0.18))
    coat = N.m("ADD", N.m("MULTIPLY", blanco, 0.10), ranura)
    # pátina bronce en el filo de ataque (película delgada) y aurora iridiscente
    film = N.m("MULTIPLY", aurora, 520.0)

    # relieve: juntas, escamas, compuertas, marcas, escotilla
    alto = N.m("ADD", N.m("MULTIPLY", junta_arriba, blanco), N.m("MULTIPLY", grout, abajo))
    alto = N.m("MAXIMUM", alto, N.m("MULTIPLY", puertas, abajo))
    alto = N.m("MAXIMUM", alto, N.m("MAXIMUM", marcas, escotilla))
    bump = N.n("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.0012
    bump.invert = True
    N._in(bump.inputs["Height"], alto)
    tang = N.n("ShaderNodeTangent", direction_type="UV_MAP", uv_map="planta")

    bsdf = N.n("ShaderNodeBsdfPrincipled")
    N._in(bsdf.inputs["Base Color"], base)
    N._in(bsdf.inputs["Roughness"], rough)
    N._in(bsdf.inputs["Metallic"], metal)
    N._in(bsdf.inputs["Coat Weight"], coat)
    N._in(bsdf.inputs["Specular IOR Level"], N.mezf(blanco, 0.30, 0.5))
    bsdf.inputs["Coat Roughness"].default_value = 0.2
    N._in(bsdf.inputs["Anisotropic"], N.m("MULTIPLY", blanco, 0.45))
    N._in(bsdf.inputs["Tangent"], tang.outputs[0])
    N._in(bsdf.inputs["Thin Film Thickness"], film)
    bsdf.inputs["Thin Film IOR"].default_value = 1.9
    N._in(bsdf.inputs["Normal"], bump.outputs[0])
    # emisión: aurora tenue, venas doradas, puente de mando detrás del ALON
    em_col = N.mezcla(aurora, PALETA["champagne"], c_aurora)
    em_col = N.mezcla(ranura, em_col, (0.35, 0.75, 1.0, 1))
    em = N.m("ADD", N.m("MULTIPLY", aurora, 0.75), N.m("MULTIPLY", venas, brillo_venas))
    em = N.m("ADD", em, N.m("MULTIPLY", ranura, 0.05))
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
    mat, N, b = principled("ALON_Oro", **{
        "Base Color": (0.80, 0.62, 0.34, 1), "Transmission Weight": 1.0, "IOR": 1.79,
        "Roughness": 0.008, "Thin Film Thickness": 240.0, "Thin Film IOR": 1.45,
        "Specular Tint": (1.0, 0.80, 0.46, 1), "Specular IOR Level": 0.8})
    oro = N.n("ShaderNodeBsdfPrincipled")
    oro.inputs["Base Color"].default_value = (0.92, 0.70, 0.36, 1)
    oro.inputs["Metallic"].default_value = 1.0
    oro.inputs["Roughness"].default_value = 0.025
    lw = N.n("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    fac = N.m("ADD", 0.16, N.m("MULTIPLY", lw.outputs["Fresnel"], 0.5), clamp=True)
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
def material_ceramica_gondola():
    """Cerámica negra de las góndolas: escamas hexagonales de 20 cm como el vientre."""
    mat = bpy.data.materials.get("Ceramica_Gondola") or bpy.data.materials.new("Ceramica_Gondola")
    N = Nodos(mat)
    tc = N.n("ShaderNodeTexCoord")
    vor = N.n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", voronoi_dimensions="3D")
    vor.inputs["Scale"].default_value = 4.2
    N.nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    junta = N.m("SUBTRACT", 1.0, N.suave(vor.outputs["Distance"], 0.012, 0.03))
    rn = N.n("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 0.8
    N.nt.links.new(tc.outputs["Object"], rn.inputs["Vector"])
    var = N.m("MULTIPLY", N.m("SUBTRACT", rn.outputs["Fac"], 0.5), 0.35)
    b = N.n("ShaderNodeBsdfPrincipled")
    col = N.mezcla(junta, (0.0105, 0.011, 0.0125, 1), (0.003, 0.003, 0.0035, 1))
    N.nt.links.new(col, b.inputs["Base Color"])
    N._in(b.inputs["Roughness"], N.m("ADD", 0.52, var))
    b.inputs["Specular IOR Level"].default_value = 0.45
    bump = N.n("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.004
    N.nt.links.new(junta, bump.inputs["Height"])
    N.nt.links.new(bump.outputs[0], b.inputs["Normal"])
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
    # x de Blender baja hacia la salida: el temple crece hacia atrás
    t = N.suave(N.m("MULTIPLY", sx[0], -1.0), 57.0, 58.9)
    N._in(b.inputs["Thin Film Thickness"], N.m("ADD", 180.0, N.m("MULTIPLY", t, 420.0)))
    b.inputs["Thin Film IOR"].default_value = 2.2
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
    labio, _, _ = principled("Labio_Titanio", **{"Base Color": (0.30, 0.29, 0.28, 1), "Metallic": 1.0, "Roughness": 0.32})
    coraza, _, _ = principled("Coraza_Tungsteno", **{"Base Color": (0.055, 0.055, 0.06, 1), "Metallic": 1.0, "Roughness": 0.28})
    lente, _, _ = principled("Lente_Laser", **{"Base Color": (0.02, 0.01, 0.04, 1), "Roughness": 0.02, "Coat Weight": 1.0,
                                                "Specular Tint": (0.6, 0.5, 1.0, 1), "Specular IOR Level": 0.9})
    return dict(gond=gond, tob=tob, pre=pre, interior=interior, labio=labio, coraza=coraza, lente=lente)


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
    for ob in bpy.data.objects:
        n = ob.name
        if ob.type != "MESH":
            continue
        ob.data.materials.clear()
        if n in ("Casco", "Winglet_Izq", "Winglet_Der"):
            m = casco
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
