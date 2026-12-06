# RLR · AURELIA-300 — corte longitudinal a escala con las 22 cubiertas
# Ricardo López Reyero · python3 herramientas/corte.py
import os, sys, json
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, "blender"))
import forma as F

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

# Cubiertas (numeración de la tabla del documento). En crucero la nariz es «arriba».
CUBIERTAS = [
    ("P", "Puente de mando", "Pilotos al mando con piloto de IA; la ranura de visión de ALON en la base de la nariz y todo lo demás por cámaras.", 8.0, 21.0),
    ("1", "Ejecutiva", "Cabina Principal (85 m²), Cabina Secundaria (55 m²) y la Sala de Decisiones (45 m²) entre ambas, con acceso directo al puente.", 21.0, 24.5),
    ("2", "Mirador", "El Domo Estelar como ventanal panorámico: bar y sala de estar para 90 y 6 miradores privados para dos.", 24.5, 45.0),
    ("3", "Santuario y Biblioteca", "Sala de silencio para 40 bajo el óculo de estrellas; biblioteca y salón de trabajo para 50.", 45.0, 52.0),
]
resto = [
    ("4", "Comedor", "Restaurante de 150 lugares con cocina abierta, dos turnos por comida."),
    ("5", "Auditorio y Café", "Cine, charlas y música en vivo para 110; café para 40, abierto las 24 horas."),
    ("6", "Jardín", "Plantas vivas, sendero circular, casa de té y huerto de hierbas, para 60."),
    ("7", "Suites", "18 suites de 20 m² con tina para dos (cubiertas 7 y 8)."),
    ("8", "Suites", "18 suites de 20 m² con tina para dos (cubiertas 7 y 8)."),
] + [(str(n), "Cabinas", "110 cabinas dobles de 11 m² y 40 individuales de 7 m², todas con baño propio (cubiertas 9 a 15).") for n in range(9, 16)] + [
    ("16", "Termas", "Alberca caliente a 38 °C, poza fría a 12 °C, vapor, sauna de cedro y regaderas de lluvia, para 60."),
    ("17", "Movimiento y Club infantil", "Gimnasio, estudio de yoga y danza, 4 salas de masaje y 2 mesas de ping pong, para 50; club infantil para 30."),
    ("18", "Clínica y Farmacia", "6 camas, quirófano, sala de aislamiento, sillón dental y farmacia."),
    ("19", "Granja", "Cultivo vertical aeropónico, cuarto de hongos y biorreactor de proteína (cubiertas 19 y 20)."),
    ("20", "Granja", "Cultivo vertical aeropónico, cuarto de hongos y biorreactor de proteína (cubiertas 19 y 20)."),
    ("21", "Tripulación", "41 camarotes y sala de descanso."),
    ("22", "Servicios", "Cocina central, cámaras frías, despensa, lavandería y planta de agua."),
]
s0, s1 = 52.0, 106.0
paso = (s1 - s0) / len(resto)
for i, (n, nom, txt) in enumerate(resto):
    CUBIERTAS.append((n, nom, txt, s0 + i * paso, s0 + (i + 1) * paso))
CUBIERTAS.append(("R", "Popa y motores", "Láseres y condensadores, la fábrica y los cañones de perlas, el escudo de sombra, núcleos de combustible e hidrógeno y oxígeno líquidos. Detrás del borde de salida, los dos anillos de fusión.", 106.0, 120.0))

W, H = 1200, 200
MX, MY = 50, 34
esc = (W - 2 * MX) / F.LARGO           # px por metro (misma escala en las dos direcciones)
s = np.linspace(0, F.LARGO, 600)
zt = F.superficie(s, np.zeros_like(s), True)
zb = F.superficie(s, np.zeros_like(s), False)
zmax = float(zt.max())
X = lambda ss: MX + ss * esc
Y = lambda zz: MY + (zmax - zz) * esc

top = " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(s, zt))
bot = " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(s[::-1], zb[::-1]))
casco = f"M{top} L{bot} Z"

partes = []
partes.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Corte longitudinal de AURELIA-300 con sus 22 cubiertas" data-author="RLR" data-rev="181218">')
partes.append(f'<defs><clipPath id="cc"><path d="{casco}"/></clipPath>'
              '<linearGradient id="gc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F2F0EA" stop-opacity=".10"/><stop offset="1" stop-color="#F2F0EA" stop-opacity=".03"/></linearGradient></defs>')
partes.append(f'<path d="{casco}" fill="url(#gc)"/>')
partes.append('<g clip-path="url(#cc)">')
for n, nom, txt, a, b in CUBIERTAS:
    clase = "cub" + (" esp" if n in ("P", "R") else "")
    partes.append(f'<rect class="{clase}" data-n="{n}" data-nombre="{nom}" data-texto="{txt}" data-s0="{a:.1f}" data-s1="{b:.1f}" x="{X(a):.2f}" y="0" width="{(b - a) * esc:.2f}" height="{H}"/>')
# núcleo central: elevadores, escalera y refugio contra tormentas solares
zc = 0.5 * (F.superficie(np.array([70.0]), np.array([0.0]), True)[0] + F.superficie(np.array([70.0]), np.array([0.0]), False)[0])
partes.append(f'<rect class="nucleo" x="{X(21):.1f}" y="{Y(zc) - 0.9 * esc:.1f}" width="{(106 - 21) * esc:.1f}" height="{1.8 * esc:.1f}"/>')
partes.append('</g>')
partes.append(f'<path d="{casco}" fill="none" class="borde"/>')
# domo, óculo, ranura de los láseres
d0, d1 = F.DOMO["s0"], F.DOMO["s0"] + F.DOMO["largo"]
sd = np.linspace(d0, d1, 60)
zd = F.superficie(sd, np.zeros_like(sd), True) + 0.45 * np.sin(np.pi * (sd - d0) / (d1 - d0)) ** 0.6
partes.append('<polyline class="domo" points="' + " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(sd, zd)) + '"/>')
so = F.OCULO["s"]; zo = F.superficie(np.array([so]), np.array([0.0]), True)[0]
partes.append(f'<line class="domo" x1="{X(so - 1.5):.1f}" y1="{Y(zo) - 1:.1f}" x2="{X(so + 1.5):.1f}" y2="{Y(zo) - 1:.1f}"/>')
partes.append(f'<line class="ima" x1="{X(120) + 1:.1f}" y1="{Y(0.9):.1f}" x2="{X(120) + 1:.1f}" y2="{Y(0.25):.1f}"/>')
# etiquetas de número (arriba) y extremos
for n, nom, txt, a, b in CUBIERTAS:
    if n in ("P", "R") or (b - a) * esc < 13:
        continue
    partes.append(f'<text class="num" x="{X((a + b) / 2):.1f}" y="{MY - 10}">{n}</text>')
partes.append(f'<text class="ext" x="{MX - 8}" y="{Y(0.35) + 4:.1f}" text-anchor="end">Nariz</text>')
partes.append(f'<text class="ext" x="{W - MX + 10}" y="{Y(0.35) + 4:.1f}">Cola</text>')
# regla de 10 m
partes.append(f'<g class="regla"><line x1="{X(0):.1f}" y1="{H - 12}" x2="{X(10):.1f}" y2="{H - 12}"/><text x="{X(10) + 6:.1f}" y="{H - 8}">10 m</text></g>')
partes.append("</svg>")
with open(os.path.join(RAIZ, "sitio", "img", "corte.svg"), "w") as fh:
    fh.write("\n".join(partes))
print("corte listo", len(CUBIERTAS), "tramos; px/m", round(esc, 2))
