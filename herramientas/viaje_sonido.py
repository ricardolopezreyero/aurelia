# RLR · AURELIA-300 — sonido de «El viaje»: efectos al cuadro + música + máster · Ricardo López Reyero
"""Los efectos se sintetizan aquí y caen en el cuadro exacto que marca blender/viaje/planes.json.
La música llega de tres piezas (ACE-Step 1.5, licencia MIT) acomodadas por marcas.
En el vacío no hay ruido exterior: lo que suena viaja por la estructura o es música.

    python3 herramientas/viaje_sonido.py efectos.wav                 sólo efectos
    python3 herramientas/viaje_sonido.py final.wav musica.json       mezcla completa a −14 LUFS
"""
import json, math, re, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
import trailer_musica as TM
from trailer_musica import SR, nota, t_, paso_bajo, paso_alto, poner, envolvente, rugido, golpe, campana, reverb

_RLR = "Ricardo López Reyero"
FPS, DUR = 24, 120.0
PLANES = {p["id"]: p for p in json.loads((RAIZ / "blender/viaje/planes.json").read_text())}
RNG = np.random.default_rng(300)


def en(toma, cuadro=1):
    """Segundo de la línea de tiempo en que cae un cuadro local (desde 1)."""
    return (PLANES[toma]["inicio"] + cuadro - 1) / FPS


def dura(toma):
    return PLANES[toma]["cuadros"] / FPS


def ruido(d, a=None, b=None):
    x = RNG.standard_normal((2, int(d * SR)))
    if b: x = paso_bajo(x, b)
    if a: x = paso_alto(x, a)
    return x / (np.abs(x).max() + 1e-9)


def curva(x, *p):
    return x * envolvente(x.shape[-1], p)


def paneo(x, a, b):
    """De −1 (izquierda) a 1 (derecha), potencia constante."""
    p = (np.linspace(a, b, x.shape[-1]) + 1) * math.pi / 4
    m = x.mean(0) if x.ndim == 2 else x
    return np.stack([m * np.cos(p), m * np.sin(p)]) * 1.3


def turbina(d, f0, f1, puntos):
    """Silbido de compresor que sube de vueltas, con álabes desafinados."""
    n = int(d * SR); f = f0 * (f1 / f0) ** (np.linspace(0, 1, n) ** .7)
    f *= 1 + .002 * np.sin(2 * np.pi * 5.3 * np.arange(n) / SR)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = sum(a * np.sin(ph * k + k) for k, a in ((1, 1), (1.997, .5), (3.01, .28), (4.98, .12)))
    return curva(np.stack([s, np.roll(s, 190)]) * .3, *puntos)


def metal(f, d=1.6, fuerza=1.0):
    """Golpe de estructura: modos inarmónicos amortiguados."""
    t = t_(d); s = 0
    for m, a, q in ((1, 1, .5), (1.61, .7, .32), (2.74, .5, .2), (4.1, .3, .12), (6.3, .2, .06)):
        s = s + a * np.sin(2 * np.pi * f * m * t + m) * np.exp(-t / (q * d))
    s = s * np.minimum(1, t / .002) + paso_bajo(RNG.standard_normal(len(t)), 2500) * np.exp(-t / .02) * .5
    return np.stack([s, np.roll(s, 70)]) * .3 * fuerza


def servo(d, f=310., fuerza=1.0):
    """Hidráulico: bomba, líquido y un leve zumbido que cede al llegar al tope."""
    n = int(d * SR); t = np.arange(n) / SR
    z = np.sin(2 * np.pi * np.cumsum(f * (1 + .18 * np.sin(np.pi * t / d))) / SR) + .4 * np.sin(2 * np.pi * 2.01 * f * t)
    x = np.stack([z, np.roll(z, 90)]) * .12 + ruido(d, 500, 2600) * .3
    return curva(x, (0, 0), (.12, 1), (d - .15, .8), (d, 0)) * fuerza


def respiro(d=1.8, fuerza=1.0):
    return curva(ruido(d, 350, 1700), (0, 0), (d * .4, 1), (d * .55, .15), (d * .75, .7), (d, 0)) * .5 * fuerza


def cohete(d, puntos, fc=750.):
    x = rugido(d, fc=fc, estereo=.55) + ruido(d, 900, 5200) * .16
    crepita = np.abs(RNG.standard_normal(x.shape[1])) ** 6; crepita = paso_bajo(crepita, 1800); crepita /= crepita.max()
    return curva(x + crepita * .25 * ruido(d, 300, 6000), *puntos)


def efectos():
    n = int(DUR * SR); E = np.zeros((2, n))          # aire y mecánica
    S = np.zeros((2, n))                              # estructura, con más sala
    P = lambda x, t, g=1.: poner(E, x, max(0, t), g)
    Q = lambda x, t, g=1.: poner(S, x, max(0, t), g)
    # ——— Plataforma: amanecer, agua, el carro de servicio que cruza
    d = dura("escala")
    P(curva(ruido(d + 1.5, 60, 520), (0, 0), (1.2, .5), (d, .55), (d + 1.5, 0)), 0, .34)
    P(paneo(curva(rugido(d, fc=170) + ruido(d, 250, 900) * .16, (0, .12), (d * .55, .9), (d, .1)), -.5, .75), 0, .30)
    for k in range(18):                               # gotas del ala sobre el agua
        t = RNG.uniform(.4, d - .2); f = RNG.uniform(1500, 3300); g = t_(.09)
        s = np.sin(2 * np.pi * (f + 900 * g / .09) * g) * np.exp(-g / .018)
        P(paneo(s, *([RNG.uniform(-.8, .8)] * 2)), t, .05)
    # ——— Toberas: cuatro compresores y el aire que tiembla
    a = en("toberas"); d = dura("toberas")
    P(turbina(d + 6.5, 190, 1500, ((0, .05), (d, .75), (d + 3, .6), (d + 6.5, 0))), a - .6, .22)
    P(cohete(d + .3, ((0, .0), (.3, .22), (d * .75, 1), (d + .3, .9)), 520), a, .95)
    Q(golpe(2.2, 70, 34, .9), a + .45, .7)
    # ——— Carrera: juntas cada vez más juntas, despegue en el cuadro 108
    a = en("carrera"); d = dura("carrera"); suelta = en("carrera", 108)
    P(paneo(cohete(d + .8, ((0, .5), (d * .5, 1.), (d * .8, .95), (d + .8, .35)), 640), .55, -.55), a - .1, 1.45)
    x = 0.; t = a
    while t < suelta:
        v = 350 / 3.6 - 3.15 * (suelta - t); P(metal(88, .16, .8), t, .24); P(metal(82, .14, .7), t + 5.2 / v, .16); t += 25. / v
    P(curva(ruido(suelta - a + .5, 1200, 9000), (0, .4), (suelta - a, .75), (suelta - a + .5, 0)), a, .13)   # agua de las llantas
    Q(golpe(3.2, 85, 30, 1.15), suelta, .95)
    # ——— Repliegue: viento, patas que suben, trabas
    a = en("repliegue"); d = dura("repliegue")
    P(curva(ruido(d + .8, 120, 1500), (0, .5), (d * .5, .85), (d + .8, .1)), a - .1, .40)
    P(cohete(d + 1, ((0, .8), (d, .45), (d + 1, 0)), 330), a, .75)
    P(servo(3.4, 260), a + .15, .5)
    for t in (3.65, 3.95, 4.3): Q(metal(118 - 9 * t, .9, 1.1), a + t, .55)
    # ——— Hipersónico: agudos que se van filtrando y las rampas que sellan
    a = en("hipersonico"); d = dura("hipersonico")
    P(curva(ruido(d + .6, 1800, 7500), (0, .7), (d, .12), (d + .6, 0)), a, .16)
    P(turbina(d, 1500, 2300, ((0, .5), (d * .8, .35), (d * .95, 0), (d, 0))), a, .10)
    P(cohete(d + .3, ((0, .55), (d * .82, .7), (d * .95, .05), (d + .3, 0)), 260), a, .85)
    Q(metal(74, 1.6, 1.2), en("hipersonico", 114), .7)
    # ——— Manos: casi silencio
    a = en("manos"); d = dura("manos")
    P(curva(ruido(d + .3, 40, 260), (0, .2), (.4, .8), (d, .8), (d + .3, 0)), a - .1, .13)
    P(respiro(1.9), a + .5, .15); P(respiro(1.9), a + 2.5, .12)
    P(curva(ruido(.5, 900, 4200), (0, 0), (.2, 1), (.5, 0)), a + 1.4, .035)
    # ——— Fusión: el casco lo cuenta, afuera no hay aire
    a = en("fusion"); on = en("fusion", 19)
    P(TM.subida(1.5), on - 1.45, .45)
    Q(golpe(5., 95, 24, 1.3), on + .12, 1.25)
    r = np.stack([sum(np.sin(2 * np.pi * f * (1 + e) * t_(9.4) + f) for f in (36.7, 55.1, 73.5, 110.2)) for e in (0, .003)]) * .16
    Q(curva(r * (1 + .25 * np.sin(2 * np.pi * 6.1 * t_(9.4))), (0, 0), (1.6, 1), (5.2, .8), (9.4, 0)), on, .75)
    # ——— Mirador, muelle
    a = en("azul"); Q(curva(ruido(5.2, 40, 300), (0, 0), (.6, 1), (5.2, .1)), a, .12)
    Q(metal(61, 1.8, .8), en("muelle") - .12, .5)
    a = en("muelle")
    Q(curva(ruido(4.8, 150, 1100), (0, 0), (.5, .9), (4., .7), (4.8, 0)), a, .12); Q(servo(1.5, 180), a + .6, .35)
    for t in (2.3, 2.62): Q(metal(142, 1.3, 1.1), a + t, .5)
    # ——— Luna: sólo la nave a 1 g
    a = en("luna"); d = dura("luna")
    Q(curva(np.stack([np.sin(2 * np.pi * 55 * t_(d)), np.sin(2 * np.pi * 55.3 * t_(d))]) * .4, (0, 0), (1.5, 1), (d, .7)), a, .28)
    # ——— Corte y Volteo: se apaga el armónico y queda la respiración
    a = en("corte"); c = en("corte", 14)
    z = np.stack([np.sin(2 * np.pi * np.cumsum(110 * np.exp(-np.maximum(0, t_(2.4) - (c - a)) * 1.1)) / SR)] * 2)
    Q(curva(z * .5, (0, .8), (c - a, .8), (c - a + .9, 0), (2.4, 0)), a, .5)
    Q(metal(48, 2.2, .7), c + .45, .45)
    P(curva(ruido(9.4, 40, 210), (0, 0), (1, .7), (8.6, .7), (9.4, 0)), a + 1.8, .09)
    for t in (.8, 3.2, 5.7): P(respiro(2.1), en("giro") + t, .12)
    P(curva(ruido(.8, 1100, 4800), (0, 0), (.35, 1), (.8, 0)), en("suspension") + 2.2, .035)
    # ——— Reencendido
    on = en("frenado", 8)
    P(TM.subida(1.), on - .95, .32); Q(golpe(4., 80, 26, 1.2), on + .1, 1.)
    Q(curva(np.tile(r[:, :int(4.4 * SR)], 1), (0, 0), (1, 1), (3.6, .7), (4.4, 0)), on, .6)
    a = en("ocre"); P(curva(ruido(4.2, 40, 280), (0, 0), (.6, .8), (4.2, .2)), a, .10); Q(campana("A6", 1.2, .5), a + 1.9, .10)
    a = en("puente")
    for k, f in enumerate(("E5", "A5")): Q(campana(f, 1.4, .8), a + 1.6 + .34 * k, .16)
    P(curva(ruido(5.1, 40, 300), (0, .4), (4., .8), (5.1, .6)), a, .10)
    # ——— Entrada: el escudo empuja
    a = en("entrada"); d = dura("entrada")
    x = rugido(d + .9, fc=880, estereo=.6) * (1 + .3 * np.sin(2 * np.pi * 8.7 * t_(d + .9)[:int((d + .9) * SR)]))
    P(curva(x + ruido(d + .9, 1400, 6500) * .22, (0, .15), (1., .8), (d * .7, 1), (d, .8), (d + .9, 0)), a - .4, 1.25)
    Q(golpe(3.4, 72, 28, 1.1), a, .85)
    for t in np.cumsum(RNG.uniform(.25, .7, 11)): Q(metal(RNG.uniform(60, 130), .6, .7), a + float(t), .18)
    # ——— Planeo y encendido de los seis cohetes
    a = en("planeo"); on = a + 3.15
    P(curva(ruido(4.2, 200, 1900), (0, .5), (2.8, .8), (3.2, .3), (4.2, 0)), a - .1, .30)
    Q(golpe(3., 105, 32, 1.25), on, 1.1)
    P(cohete(en("contacto", 74) - on, ((0, 0), (.1, 1), (.85, .75), (4.8, .9), (en("contacto", 61) - on - .1, 1.), (en("contacto", 74) - on, 0)), 900), on, 1.35)
    # ——— Tren abajo
    a = en("despliegue")
    P(servo(3.2, 235), a + .2, .55)
    for t in (.35, 2.9, 3.2): Q(metal(104, .9, 1.1), a + t, .6)
    # ——— Polvo a contraluz
    a = en("sustentacion"); P(curva(ruido(5.6, 2200, 10500), (0, 0), (1.4, .8), (4.2, .9), (5.6, 0)), a, .17)
    # ——— Contacto: seco y grave
    q = en("contacto", 61)
    P(golpe(2.2, 120, 38, 1.35), q, 1.55); P(metal(66, .8, 1.3), q + .015, .8)
    g = t_(.55); ch = np.sin(2 * np.pi * np.cumsum(930 - 500 * g / .55 + 60 * RNG.standard_normal(len(g))) / SR) * np.exp(-g / .16)
    P(paneo(ch + ruido(.55, 1500, 6000)[0] * np.exp(-g / .2), -.2, .3), q, .32)
    P(golpe(1.4, 90, 40, .9), q + 20 / 24, .8); P(metal(92, .5, 1.), q + 20 / 24, .4)
    P(curva(rugido(5.2, fc=300) + ruido(5.2, 300, 1500) * .3, (0, .9), (1.4, .7), (2.6, .5), (5.2, 0)), q + .05, .8)
    # ——— Rodaje: se detiene, cae el polvo, última respiración
    a = en("rodaje")
    P(curva(ruido(8., 50, 420), (0, .5), (3., .6), (6.4, .45), (8., 0)), a, .17)
    Q(metal(58, 1.6, .5), a + 6.2, .28)
    P(curva(ruido(1.7, 400, 3800), (0, 0), (.15, 1), (1.7, 0)), a + 6.15, .10)
    P(respiro(1.5), 118.2, .10)
    return reverb(E, 1.3, .10, .5) + reverb(S, 2.8, .30, 1.2)


def leer(ruta):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, "<f4").reshape(-1, 2).T.astype(np.float64)


def escribir(ruta, x):
    d = (np.clip(x.T, -1, 1) * 32767).round().astype("<i2")
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())


def medir(ruta):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(ruta), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    e = e[e.rfind("Summary"):]
    return float(re.search(r"I:\s*(-?[\d.]+)", e)[1]), float(re.search(r"Peak:\s*(-?[\d.]+)", e)[1])


def nivel(x, ms=120):
    """Volumen por ventanas, estirado a cada muestra."""
    k = int(ms / 1000 * SR); e = np.convolve((x ** 2).mean(0), np.ones(k) / k, "same")
    return np.sqrt(e)


def musica(plan):
    """plan: [{archivo, desde, hasta, en, ganancia, entra, sale}] en segundos."""
    M = np.zeros((2, int(DUR * SR)))
    for p in plan:
        x = leer(p["archivo"])[:, int(p["desde"] * SR):int(p["hasta"] * SR)]
        x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * .11 * 10 ** (p.get("ganancia", 0) / 20)
        L = x.shape[1] / SR; a, b = p.get("entra", .05), p.get("sale", .05)
        e = np.sin(np.clip(np.arange(x.shape[1]) / SR / a, 0, 1) * math.pi / 2) * np.sin(np.clip((L - np.arange(x.shape[1]) / SR) / b, 0, 1) * math.pi / 2)
        t0 = p["en"]; poner(M, x * e, t0)
    return M


def maestro(x, ruta, objetivo=-14.0, techo=-1.3):
    """Compresión suave, limitador con anticipación y ajuste por medición hasta cumplir la norma."""
    x = paso_alto(x, 24.); g = 1.0
    e = nivel(x, 60); u = np.percentile(e, 80); x = x * (1 / (1 + np.maximum(0, e / u - 1) * .35))
    for _ in range(7):
        y = x * g; c = 10 ** (techo / 20); pico = np.abs(y).max(0)
        k = int(.004 * SR); q = 1 << int(math.ceil(math.log2(2 * k)))
        m = pico.copy(); s = 1
        while s < 2 * k: m = np.maximum(m, np.roll(m, s)); s *= 2
        m = np.roll(m, -k); r = np.minimum(1, c / (m + 1e-9)); v = np.hanning(2 * k); r = np.convolve(r, v / v.sum(), "same")
        z = np.clip(y * r, -c, c); escribir(ruta, z); I, P = medir(ruta)
        if abs(I - objetivo) < .15 and P <= -1.0: break
        g *= 10 ** ((objetivo - I) / 20)
        if P > -1.0: techo -= P + 1.05
    return I, P


if __name__ == "__main__":
    sal = Path(sys.argv[1]); E = efectos()
    if len(sys.argv) < 3:
        E = E / np.abs(E).max() * .8; escribir(sal, E); print("efectos", sal, medir(sal)); sys.exit()
    cfg = json.loads(Path(sys.argv[2]).read_text()); M = musica(cfg["musica"])
    E = E / np.abs(E).max() * 10 ** (cfg.get("efectos_db", -4) / 20)
    # La música cede cuando manda el motor y se calla antes del contacto.
    ec = nivel(E, 250); M = M * (1 / (1 + 2.2 * np.maximum(0, ec / (np.percentile(ec, 97) + 1e-9) - .35)))
    M *= envolvente(M.shape[1], [tuple(p) for p in cfg.get("volumen", [[0, 1], [DUR, 1]])])
    x = (M + E) * envolvente(M.shape[1], [(0, 0), (.25, 1), (DUR - 1.2, 1), (DUR, 0)])
    print("máster", sal, "LUFS %.1f · pico real %.1f dBTP" % maestro(x, sal))
