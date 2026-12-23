# AURELIA-300 · El viaje · Ricardo López Reyero
"""Desde blender/ con aurelia_alta.blend cargado. Rango local inclusivo, desde 1."""
import argparse
import importlib
import json
import sys
from pathlib import Path

_RLR = "Ricardo López Reyero"
AQUI = Path(__file__).resolve().parent


def leer_planes():
    filas = json.loads((AQUI / "planes.json").read_text(encoding="utf-8"))
    cursor, planes = 0, {}
    for fila in filas:
        nombre = fila["id"]
        fundido = fila["entrada"]["cuadros"]
        if (nombre in planes or fila["inicio"] != cursor - fundido
                or not 0 <= fundido < fila["cuadros"]
                or (fila["entrada"]["tipo"] == "corte") != (fundido == 0)):
            raise ValueError(f"Revisar la entrada de {nombre}")
        cursor = fila["inicio"] + fila["cuadros"]
        planes[nombre] = fila
    if cursor != 2880 or planes["fusion"]["inicio"] != 720 or planes["entrada"]["inicio"] != 2160:
        raise ValueError("Duración incorrecta de algún acto")
    return planes


def argumentos(argv):
    planes = leer_planes()
    p = argparse.ArgumentParser(prog="viaje.py")
    p.add_argument("toma", choices=[k for k, v in planes.items() if v["tipo"] == "3d"])
    p.add_argument("ancho", type=int)
    p.add_argument("muestras", type=int)
    p.add_argument("carpeta", type=Path)
    p.add_argument("rango", nargs="?", metavar="a-b")
    p.add_argument("--paso", type=int, default=1)
    op = p.parse_args(argv)
    plano = planes[op.toma]
    n = plano["cuadros"]
    try:
        a, b = map(int, op.rango.split("-")) if op.rango else (1, n)
    except ValueError:
        p.error("Usa el formato a-b, por ejemplo 1-24")
    if not 1 <= a <= b <= n or op.paso < 1 or op.muestras < 1 or op.ancho < 16:
        p.error(f"Se necesitan cuadros entre 1 y {n}, paso positivo, muestras positivas y ancho ≥16")
    return op, plano, a, b


def dispositivo(bpy, sc):
    backend = "METAL" if sys.platform == "darwin" else "OPTIX"
    pref = bpy.context.preferences.addons["cycles"].preferences
    try:
        pref.compute_device_type = backend
        activos = [d for d in pref.get_devices_for_type(backend) if d.type == backend]
    except (TypeError, RuntimeError) as exc:
        print("[viaje] aviso:", exc)
        activos = []
    if not activos:
        print(f"[viaje] aviso: {backend} no disponible, Cycles en CPU")
        sc.cycles.device = "CPU"
        return "CPU"
    for d in pref.devices:
        d.use = d.type == backend
    sc.cycles.device = "GPU"
    print("[viaje]", backend, [d.name for d in activos])
    return backend


def preparar(bpy, escena, op, n):
    # Sustituye sólo la preparación que fija Metal en los lanzadores antiguos.
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    gpu = dispositivo(bpy, sc)
    c = sc.cycles
    c.samples = op.muestras
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .012
    c.adaptive_min_samples = min(8, op.muestras)
    c.seed = 300
    c.use_animated_seed = False
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_use_gpu = gpu != "CPU"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.max_bounces, c.glossy_bounces, c.transmission_bounces = 7, 3, 6
    c.transparent_max_bounces, c.volume_bounces = 16, 0
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 6.
    c.volume_biased = True
    c.volume_step_rate, c.volume_max_steps = .65, 512
    r.resolution_x, r.resolution_y = op.ancho, round(op.ancho * 9 / 16)
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1.
    r.film_transparent = False
    r.fps, r.fps_base = 24, 1.
    r.use_motion_blur, r.motion_blur_shutter = True, .5
    r.use_persistent_data = r.use_file_extension = True
    r.use_stamp = r.use_sequencer = False
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode, r.image_settings.color_depth = "RGB", "16"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.frame_start, sc.frame_end = 1, n
    sc.frame_set(1)
    escena.resplandor()
    return sc


def main(argv):
    op, plano, a, b = argumentos(argv)
    import bpy
    sys.path[:0] = [str(AQUI), str(AQUI.parent)]
    modulo, funcion = plano["fuente"].split(".")
    # Los módulos originales interpretan sys.argv al importarse.
    originales = sys.argv
    try:
        sys.argv = originales[:1]
        import escena
        import tren_geo
        construir = getattr(importlib.import_module(modulo), funcion)
    finally:
        sys.argv = originales
    if not bpy.data.objects.get("Casco"):
        raise RuntimeError("Carga aurelia_alta.blend antes de viaje.py")
    op.carpeta.mkdir(parents=True, exist_ok=True)
    tren_geo.FIJAR, tren_geo.CACHE = True, str(Path.home() / ".cache" / "aurelia-pozos")
    n = plano["cuadros"]
    sc = preparar(bpy, escena, op, n)
    previas = set(bpy.data.actions)
    construir(n)
    for accion in bpy.data.actions:
        if accion in previas:
            continue
        for capa in accion.layers:
            for tira in capa.strips:
                for bolsa in tira.channelbags:
                    for curva in bolsa.fcurves:
                        for k in curva.keyframe_points:
                            k.interpolation = "LINEAR"
                        curva.update()
    # El tren ya abrió los pozos que necesita esta toma. Congelar el corte
    # antes de restringir el reloj, con la misma evaluación para todos los nodos.
    sc.frame_set(1)
    tren_geo.fijar_pozos()
    sc.frame_start, sc.frame_end = a, b
    sc.frame_step = min(op.paso, n)
    sc.frame_set(a)
    sc.render.filepath = str(op.carpeta.resolve() / "c_####")
    print(f"[viaje] {op.toma} {a}-{b}/{n} paso {op.paso}", flush=True)
    if "FINISHED" not in bpy.ops.render.render(animation=True):
        raise RuntimeError("Render interrumpido")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
