# RLR · AURELIA-300 — música y sonido del tráiler, sintetizados aquí mismo · Ricardo López Reyero
# No usa grabaciones: acordes con osciladores, ruido filtrado y una reverberación sintética.
# generar(marcas, dur, ruta) escribe un WAV estéreo de 48 kHz, 16 bits.
import math, wave
import numpy as np

SR = 48000
_RLR = "Ricardo López Reyero"
RNG = np.random.default_rng(181218)


def nota(n):
    """'D3' → Hz"""
    idx = {"C": -9, "C#": -8, "Db": -8, "D": -7, "D#": -6, "Eb": -6, "E": -5, "F": -4, "F#": -3, "Gb": -3,
           "G": -2, "G#": -1, "Ab": -1, "A": 0, "A#": 1, "Bb": 1, "B": 2}
    nom, oct_ = n[:-1], int(n[-1])
    return 440.0 * 2 ** ((idx[nom] + 12 * (oct_ - 4)) / 12)


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def env_adsr(n, a, r, sostenido=1.0):
    e = np.ones(n) * sostenido
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na) ** 1.6 * sostenido
    e[-nr:] *= np.linspace(1, 0, nr) ** 1.4
    return e


def sierra_suave(f, dur, brillo=6.0, fase=None):
    """Sierra sumando armónicos, con los agudos apagados (como un filtro paso bajo)."""
    t = t_(dur)
    s = np.zeros_like(t)
    kmax = int(min(28, 9000 / f))
    ph = RNG.uniform(0, 2 * np.pi) if fase is None else fase
    for k in range(1, kmax + 1):
        s += np.sin(2 * np.pi * f * k * t + ph * k) / k * math.exp(-k / brillo)
    return s


def colchon(notas, dur, brillo=5.0, a=1.6, r=2.2, ancho=0.6):
    """Acorde de cuerdas sintéticas: tres voces desafinadas por nota, abiertas en estéreo."""
    n = int(dur * SR)
    L, R = np.zeros(n), np.zeros(n)
    for i, nm in enumerate(notas):
        f = nota(nm)
        for j, c in enumerate((-7, 0, 7)):
            v = sierra_suave(f * 2 ** (c / 1200), dur, brillo)[:n]
            p = 0.5 + ancho * 0.5 * ((j - 1) * 0.8 + (i % 2 - 0.5) * 0.4)
            L += v * math.cos(p * math.pi / 2)
            R += v * math.sin(p * math.pi / 2)
    e = env_adsr(n, a, r)
    k = 1.0 / (len(notas) * 3)
    return np.stack([L * e * k, R * e * k])


def campana(nm, dur=3.0, fuerza=1.0):
    f = nota(nm)
    t = t_(dur)
    s = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / d) for m, a, d in ((1, 1, 1.4), (2.76, 0.35, 0.6), (5.4, 0.15, 0.25), (2, 0.25, 0.9)))
    s *= np.minimum(1, t / 0.004)
    return np.stack([s, s]) * 0.22 * fuerza


def golpe(dur=3.0, f0=90.0, f1=32.0, fuerza=1.0):
    """Boom grave: barrido de seno que cae, más un soplo de ruido."""
    t = t_(dur)
    f = f1 + (f0 - f1) * np.exp(-t / 0.18)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 1.1)
    ruido = paso_bajo(RNG.standard_normal(len(t)), 900.0) * np.exp(-t / 0.35) * 0.6
    s = (s + ruido) * np.minimum(1, t / 0.002)
    return np.stack([s, s]) * 0.9 * fuerza


def latido(dur=0.6, f=52.0, fuerza=1.0):
    t = t_(dur)
    s = np.sin(2 * np.pi * (f + 40 * np.exp(-t / 0.03)) * t) * np.exp(-t / 0.16)
    return np.stack([s, s]) * 0.55 * fuerza


def paso_bajo(x, fc, orden=2):
    """Filtro en frecuencia (FFT); x 1D o (2, n)."""
    n = x.shape[-1]
    X = np.fft.rfft(x, axis=-1)
    fr = np.fft.rfftfreq(n, 1 / SR)
    h = 1 / np.sqrt(1 + (fr / fc) ** (2 * orden))
    return np.fft.irfft(X * h, n=n, axis=-1)


def paso_alto(x, fc, orden=2):
    n = x.shape[-1]
    X = np.fft.rfft(x, axis=-1)
    fr = np.fft.rfftfreq(n, 1 / SR)
    h = 1 / np.sqrt(1 + (fc / np.maximum(fr, 1e-3)) ** (2 * orden))
    return np.fft.irfft(X * h, n=n, axis=-1)


def rugido(dur, fc=400.0, grave=1.0, estereo=0.3):
    """Ruido café para motores: grave, con algo de textura."""
    n = int(dur * SR)
    out = []
    for _ in range(2):
        b = np.cumsum(RNG.standard_normal(n))
        b = paso_alto(b, 18.0)
        b = paso_bajo(b, fc)
        b /= np.abs(b).max() + 1e-9
        out.append(b)
    L, R = out
    M = (L + R) / 2
    return np.stack([M * (1 - estereo) + L * estereo, M * (1 - estereo) + R * estereo]) * grave


def subida(dur, f0=200.0, f1=2400.0):
    """Ruido que sube antes del encendido."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    w = RNG.standard_normal((2, n))
    partes = 12
    out = np.zeros((2, n))
    for i in range(partes):
        a, b = i * n // partes, (i + 1) * n // partes
        fc = f0 * (f1 / f0) ** (i / (partes - 1))
        seg = paso_bajo(w[:, a:b], fc, 3)
        out[:, a:b] = seg
    env = (t / dur) ** 2.2
    return out / (np.abs(out).max() + 1e-9) * env * 0.5


def reverb(x, dur=3.2, mezcla=0.35, decaimiento=1.3):
    n_ir = int(dur * SR)
    t = np.arange(n_ir) / SR
    ir = RNG.standard_normal((2, n_ir)) * np.exp(-t / decaimiento * 3)
    ir = paso_bajo(ir, 5500.0)
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
    n = x.shape[1] + n_ir
    m = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:, :x.shape[1]]
    return x * (1 - mezcla) + y * mezcla * 1.6


def poner(pista, sonido, t0, ganancia=1.0):
    a = int(t0 * SR)
    if a >= pista.shape[1]:
        return
    b = min(pista.shape[1], a + sonido.shape[1])
    pista[:, a:b] += sonido[:, : b - a] * ganancia


def envolvente(n, puntos):
    """puntos [(t, valor), ...] → curva lineal de largo n."""
    ts = np.array([p[0] for p in puntos]) * SR
    vs = np.array([p[1] for p in puntos])
    return np.interp(np.arange(n), ts, vs)


def generar(M, dur, ruta):
    """M: marcas en segundos del montaje: inicio, despegue, acelera, atmosfera, fusion, crucero, volteo,
    marte, entrada, aterrizaje, toque, final."""
    n = int(dur * SR)
    mus = np.zeros((2, n))
    sfx = np.zeros((2, n))

    # --- colchón armónico, sección por sección (re menor)
    acordes = [
        (M["inicio"], M["despegue"], ["D2", "A2", "D3", "F3"], 3.5),
        (M["despegue"], M["acelera"], ["D2", "A2", "D3", "F3", "A3"], 4.0),
        (M["acelera"], M["atmosfera"], ["Bb1", "F2", "D3", "F3", "C4"], 4.5),
        (M["atmosfera"], M["fusion"], ["F2", "C3", "F3", "A3", "G4"], 5.0),
        (M["fusion"], M["volteo"], ["D2", "A2", "F3", "A3", "E4"], 6.0),
        (M["volteo"], M["marte"], ["Bb1", "F2", "D3", "A3", "D4"], 6.5),
        (M["marte"], M["entrada"], ["G1", "D2", "Bb2", "D3", "A3"], 5.5),
        (M["entrada"], M["aterrizaje"], ["A1", "E2", "C#3", "E3", "A3"], 5.0),
        (M["aterrizaje"], M["toque"], ["Bb1", "F2", "D3", "F3", "C4"], 5.5),
        (M["toque"], dur, ["D2", "A2", "D3", "E3", "A3", "F4"], 4.5),
    ]
    for i, (a, b, notas, brillo) in enumerate(acordes):
        largo = (b - a) + 1.8
        c = colchon(notas, largo, brillo=brillo, a=1.2 if i else 2.5, r=2.0 if i < len(acordes) - 1 else 3.5)
        poner(mus, c, max(0.0, a - 0.6), 0.55)

    # --- pedal grave de re que respira
    t = np.arange(n) / SR
    pedal = (np.sin(2 * np.pi * nota("D1") * t) + 0.4 * np.sin(2 * np.pi * nota("D2") * t)) * (0.75 + 0.25 * np.sin(2 * np.pi * t / 7.0))
    pedal *= envolvente(n, [(0, 0), (2.5, 0.35), (M["fusion"], 0.4), (M["toque"], 0.5), (dur - 3.0, 0.45), (dur, 0)])
    mus += np.stack([pedal, pedal]) * 0.35

    # --- latido desde la fusión, que se acelera en el crucero
    k = M["fusion"] + 0.9
    paso = 1.0
    while k < M["marte"] - 0.4:
        poner(mus, latido(fuerza=0.9), k)
        k += paso
        paso = max(0.5, paso * 0.975)
    # tambores bajos en la entrada y el aterrizaje
    k = M["entrada"]
    while k < M["toque"] - 0.3:
        poner(mus, latido(dur=0.8, f=44.0, fuerza=1.2), k)
        k += 0.5

    # --- un motivo de campana sobre el crucero y en Marte
    motivo = ["D5", "A4", "F5", "E5", "D5", "C5", "A4", "E5"]
    k, i = M["crucero"] + 0.2, 0
    while k < M["entrada"] - 1.0:
        poner(mus, campana(motivo[i % len(motivo)], fuerza=0.8), k)
        k += 1.5
        i += 1
    for j, nm in enumerate(["D5", "A5", "F5", "E5"]):
        poner(mus, campana(nm, 4.0, fuerza=1.1), M["toque"] + 0.6 + j * 0.55)

    # --- en tierra, antes de despegar: viento bajo y tres notas que abren
    if "tierra" in M:
        d = M["despegue"] - M["tierra"] + 1.0
        v = paso_bajo(RNG.standard_normal((2, int(d * SR))), 380.0)
        v *= envolvente(v.shape[1], [(0, 0.0), (1.5, 0.22), (d - 1.2, 0.26), (d, 0.0)])
        poner(sfx, v, M["tierra"], 0.5)
        for j, nm in enumerate(["A4", "D5", "F5"]):
            poner(mus, campana(nm, 5.0, fuerza=0.55), M["tierra"] + 1.6 + j * 1.45)

    # --- sonido: rugido de la pista, que pasa frente a la cámara
    d = M["acelera"] - M["despegue"] + 1.5
    r = rugido(d, fc=520.0, grave=1.0)
    r *= envolvente(r.shape[1], [(0, 0.15), (d * 0.55, 1.0), (d * 0.8, 0.85), (d, 0.0)])
    poner(sfx, r, M["despegue"] - 0.2, 1.7)
    r2 = rugido(M["atmosfera"] - M["acelera"], fc=260.0, grave=1.0)
    r2 *= envolvente(r2.shape[1], [(0, 0.5), (r2.shape[1] / SR * 0.5, 0.35), (r2.shape[1] / SR, 0.0)])
    poner(sfx, r2, M["acelera"], 0.9)
    # silencio de la atmósfera, subida y encendido
    poner(sfx, subida(M["fusion"] - M["atmosfera"] + 0.0), M["atmosfera"], 0.55)
    poner(sfx, golpe(4.0, fuerza=1.2), M["fusion"])
    poner(mus, campana("D6", 4.0, fuerza=0.6), M["fusion"] + 0.02)
    # El Volteo: un soplo suave
    poner(sfx, paso_bajo(RNG.standard_normal((2, int(2.4 * SR))), 700.0) * np.hanning(int(2.4 * SR)) * 0.18, M["volteo"] - 0.4)
    # plasma de la entrada
    d = M["aterrizaje"] - M["entrada"] + 0.6
    p = rugido(d, fc=900.0, grave=1.0, estereo=0.5)
    p *= envolvente(p.shape[1], [(0, 0.0), (0.4, 0.8), (d * 0.6, 1.0), (d, 0.0)]) * (0.85 + 0.15 * np.sin(2 * np.pi * 9 * np.arange(p.shape[1]) / SR))
    poner(sfx, p, M["entrada"] - 0.3, 0.55)
    # cohetes del aterrizaje y el toque
    d = M["toque"] - M["aterrizaje"] + 0.3
    c = rugido(d, fc=650.0, grave=1.0)
    c *= envolvente(c.shape[1], [(0, 0.0), (0.5, 0.9), (d - 0.4, 1.0), (d, 0.0)])
    poner(sfx, c, M["aterrizaje"], 0.75)
    poner(sfx, golpe(3.0, f0=70.0, f1=30.0, fuerza=0.8), M["toque"])

    # --- mezcla
    mus = reverb(mus, dur=3.6, mezcla=0.38, decaimiento=1.6)
    sfx = reverb(sfx, dur=1.6, mezcla=0.15, decaimiento=0.6)
    mus /= np.abs(mus).max() + 1e-9
    sfx /= np.abs(sfx).max() + 1e-9
    mezcla = mus * 0.62 + sfx * 0.5
    final = envolvente(n, [(0, 0.0), (0.4, 1.0), (dur - 2.5, 1.0), (dur, 0.0)])
    mezcla *= final
    # compresión suave y techo a -1 dB
    mezcla = np.tanh(mezcla * 1.4) / np.tanh(1.4)
    mezcla *= 10 ** (-1 / 20) / (np.abs(mezcla).max() + 1e-9)
    datos = (mezcla.T * 32767).astype("<i2")
    with wave.open(ruta, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(datos.tobytes())
    return ruta
