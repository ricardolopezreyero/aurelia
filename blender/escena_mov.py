# RLR · AURELIA-300 — las tomas fijas, en movimiento, para el tráiler · Ricardo López Reyero
# blender -b aurelia_alta.blend --python escena_mov.py -- <toma> <ancho> <muestras> <carpeta/> [a-b]
# Arma la misma escena que la foto fija (escena.py, escena_motores.py, escena_trailer.py) y, en vez
# de una foto, anima la cámara (órbita rígida alrededor de la nave, acercamiento, subida, giro) y lo
# que en ese momento se mueve de verdad: winglets que se aplanan, fusión que enciende, la nave que avanza.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import escena as E

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TOMA = A[0] if A else "arriba"
ANCHO = int(A[1]) if len(A) > 1 else 960
MUESTRAS = int(A[2]) if len(A) > 2 else 32
SALIDA = A[3] if len(A) > 3 else f"/tmp/mov_{TOMA}/"
CUADROS = A[4] if len(A) > 4 else ""
FPS = 24
env = os.environ.get

# yaw: grados de órbita alrededor de la vertical que pasa por la nave · dolly: metros hacia la nave
# subir: metros · rodar: grados de giro de cámara · avanza: m/s de la nave y la cámara juntas
# alas: (de, a, t0, t1) grados de winglets · enciende: (t0, t1) la fusión crece y alumbra
MOV = {
    "tierra":  dict(mod="trailer", fn="toma_escala", seg=7.0, dolly=9.0, yaw=-2.5, subir=0.2),
    "pista":   dict(mod="motores", fn="toma_pista", seg=4.6, yaw=7.0, avanza=120.0,
                    env=dict(CAM="-120,-78,-30", OBJ="-60,0,-5", LENTE="30")),
    "hiper":   dict(mod="motores", fn="toma_hipersonico", seg=4.2, yaw=-6.0, rodar=1.2,
                    env=dict(SOLF="1.5", EXPO="-0.8")),
    "arriba":  dict(mod="escena", fn="toma_heroe", seg=5.4, yaw=6.0, dolly=-10.0, alas=(25.0, 0.0, 0.5, 4.0)),
    "fusion":  dict(mod="motores", fn="toma_salida", seg=5.2, yaw=-4.0, dolly=8.0, enciende=(0.15, 1.3)),
    "crucero": dict(mod="motores", fn="toma_crucero", seg=4.8, yaw=5.0, dolly=-6.0),
    "domo":    dict(mod="escena", fn="toma_detalle", arg="domo", seg=4.6, yaw=7.0, dolly=2.5, subir=0.6),
    "marte":   dict(mod="escena", fn="toma_marte", seg=5.2, yaw=-3.0, dolly=28.0),
}


def suave(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def avance(p):
    """Casi lineal: entre cortes la cámara nunca se detiene; sólo un leve arranque."""
    return 0.15 * suave(p) + 0.85 * p


def claves_alas(n, de, a, t0, t1):
    izq, der = bpy.data.objects.get("Winglet_Izq"), bpy.data.objects.get("Winglet_Der")
    labios = [bpy.data.objects.get(x) for x in ("Charnela_Labio_Izq", "Charnela_Labio_Der")]
    for f in range(1, n + 1):
        t = (f - 1) / FPS
        g = de + (a - de) * suave((t - t0) / (t1 - t0))
        for o, sg in ((izq, 1), (der, -1)):
            if o:
                o.rotation_euler = (math.radians(g) * sg, 0, 0)
                o.keyframe_insert("rotation_euler", frame=f)
        for o in labios:
            if o and o.data.shape_keys:
                kb = o.data.shape_keys.key_blocks["plegado"]
                kb.value = max(0.0, min(1.0, g / 25.0))
                kb.keyframe_insert("value", frame=f)


def claves_fusion(n, t0, t1):
    """La fusión enciende: el chorro crece desde el foco y la luz sube con él."""
    chorros = [o for o in bpy.data.objects if o.name.startswith("Chorro_Foco_")]
    luces = [o for o in bpy.data.objects if o.name.startswith("Luz_Foco_") and o.type == "LIGHT"]
    base = {o.name: o.data.energy for o in luces}
    for f in sorted({1, n} | set(range(1, n + 1, 2))):
        t = (f - 1) / FPS
        k = suave((t - t0) / (t1 - t0))
        s = 0.03 + 0.97 * (1 - (1 - k) ** 2.2)
        for o in chorros:
            o.scale = (s, s, s)
            o.keyframe_insert("scale", frame=f)
        for o in luces:
            o.data.energy = base[o.name] * (k ** 0.7)
            o.data.keyframe_insert("energy", frame=f)


def animar(sc):
    m = MOV[TOMA]
    n = int(round(float(env("SEG", m["seg"])) * FPS))
    bpy.context.view_layer.update()            # las matrices de la cámara y la nave, al día
    c = sc.camera
    M0 = c.matrix_world.copy()
    nave = bpy.data.objects.get("Aurelia")
    piv = Vector(m["pivote"]) if "pivote" in m else (nave.matrix_world.translation.copy() if nave else Vector((0, 0, 0)))
    adelante = (nave.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized() if nave else Vector((1, 0, 0))
    N0 = nave.matrix_world.copy() if nave else None
    yaw, dolly, subir = float(env("YAW", m.get("yaw", 0.0))), float(env("DOLLY", m.get("dolly", 0.0))), m.get("subir", 0.0)
    rodar, vel = m.get("rodar", 0.0), m.get("avanza", 0.0)
    prev = c.rotation_euler.copy()
    for f in range(1, n + 1):
        p = (f - 1) / max(1, n - 1)
        pe = avance(p)
        R = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(yaw * pe), 4, "Z") @ Matrix.Translation(-piv)
        M = R @ M0
        fwd = -(M.to_3x3() @ Vector((0, 0, 1)))
        loc = M.translation + fwd.normalized() * dolly * pe + Vector((0, 0, subir * pe))
        rot = M.to_3x3()
        if rodar:
            rot = rot @ Matrix.Rotation(math.radians(rodar * pe), 3, "Z")
        if vel:
            d = adelante * vel * (f - 1) / FPS
            loc = loc + d
            nave.matrix_world = Matrix.Translation(d) @ N0
            nave.keyframe_insert("location", frame=f)
        c.location = loc
        c.rotation_euler = rot.to_euler("XYZ", prev)
        prev = c.rotation_euler.copy()
        c.keyframe_insert("location", frame=f)
        c.keyframe_insert("rotation_euler", frame=f)
    if "alas" in m:
        claves_alas(n, *m["alas"])
    if "enciende" in m:
        claves_fusion(n, *m["enciende"])
    # ajustes de animación: menos rebotes que la foto fija, desenfoque de movimiento, 8 bits
    cy = sc.cycles
    cy.samples = MUESTRAS
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = float(env("RUIDO", "0.015"))
    cy.max_bounces, cy.glossy_bounces, cy.transmission_bounces = 8, 4, 8
    cy.transparent_max_bounces, cy.volume_bounces = 16, 0
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.fps = FPS
    sc.render.resolution_x, sc.render.resolution_y = ANCHO, int(ANCHO * 9 / 16)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.render.use_persistent_data = True
    sc.frame_start, sc.frame_end = 1, n
    if CUADROS:
        a, b = (int(x) for x in CUADROS.split("-"))
        sc.frame_start, sc.frame_end = a, b
    sc.render.filepath = os.path.join(SALIDA, "c_")
    os.makedirs(SALIDA, exist_ok=True)
    bpy.ops.render.render(animation=True)
    print("RENDER", SALIDA, n, "cuadros")


if __name__ == "__main__":
    m = MOV[TOMA]
    for k, v in m.get("env", {}).items():
        os.environ.setdefault(k, v)
    E.ANIMAR = animar
    if m["mod"] == "escena":
        mod = E
    elif m["mod"] == "motores":
        import escena_motores as mod
    else:
        import escena_trailer as mod
    fn = getattr(mod, m["fn"])
    fn(m["arg"]) if "arg" in m else fn()
