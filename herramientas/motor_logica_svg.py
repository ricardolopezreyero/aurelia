# RLR · AURELIA-300 — diagramas de la página /motor · Ricardo López Reyero
# python3 herramientas/motor_logica_svg.py  (después de motor_logica.py)
# pulso-energia.svg · pulso-ciclo.svg · motor-estados.svg
import os, sys, json

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from motores_svg import Svg, C, f  # noqa: E402

RAIZ = os.path.dirname(AQUI)
D = json.load(open(os.path.join(RAIZ, "sitio", "datos", "motor.json")))
P = D["pulsos"]["crucero"]
MET = D["metas"]


def num(x, d=0):
    return f"{x:,.{d}f}"


# ============================================================================ energía de un pulso
def energia():
    s = Svg(1200, 560, "Adónde va la energía de un pulso de crucero")
    s.add(f'<rect width="1200" height="560" fill="{C["fondo"]}"/>')
    e = P["e_gj"]
    partes = [("chorro", P["chorro_gj"], C["violeta"], "Chorro dirigido", f"{num(P['chorro_gj'], 2)} GJ · 80 %", "empuja la nave"),
              ("luz", P["luz_gj"], C["fuego"], "Rayos X y luz", f"{num(P['luz_gj'], 2)} GJ · {P['luz_frac']*100:.0f} %", "salen en todas direcciones"),
              ("rec", P["recuperado_mj"] / 1e3, C["laser"], "Recuperada como electricidad", f"{num(P['recuperado_mj'])} MJ · 1 %", "bobina del anillo"),
              ("neu", P["neutrones_mj"] / 1e3, C["tenue"], "Neutrones", f"{num(P['neutrones_mj'], 1)} MJ · 0.1 %", "atraviesan casi todo")]
    x0, x1, top, alto = 70, 470, 70, 380
    s.texto(x0, 44, f"Un pulso de crucero: {num(e, 2)} GJ de fusión, cada {P['intervalo_us']:.0f} µs, en cada motor", 17, C["linea"], peso=500)
    s.add(f'<rect x="{x0}" y="{top}" width="40" height="{alto}" fill="#ffffff" opacity=".92" rx="3"/>')
    s.texto(x0 + 20, top + alto + 26, "foco", 13, C["tenue"], "middle")
    y = top
    ys = []
    for k, v, col, nom, cif, nota in partes:
        h = max(alto * v / e, 3)
        yd = 70 + len(ys) * 112
        hd = max(h, 3)
        s.add(f'<path d="M{x0+40},{f(y)} C{x0+200},{f(y)} {x1-160},{f(yd)} {x1},{f(yd)} L{x1},{f(yd+hd)} C{x1-160},{f(yd+hd)} {x0+200},{f(y+h)} {x0+40},{f(y+h)} Z" fill="{col}" opacity=".55"/>')
        s.add(f'<rect x="{x1}" y="{f(yd)}" width="10" height="{f(hd)}" fill="{col}"/>')
        s.texto(x1 + 24, yd + 16, nom, 15, C["linea"], peso=500)
        s.texto(x1 + 24, yd + 36, cif, 14, col)
        s.texto(x1 + 24, yd + 55, nota, 12.5, C["tenue"], extra='font-style="italic"')
        ys.append((k, yd, hd))
        y += h
    # destino del calor
    bx = 830
    s.texto(bx, 92, "A la nave le toca, por segundo (dos motores):", 14, C["linea"], peso=500)
    filas = [("Luz que pega en anillos y popa (15 %)", P["luz_gj"] * 0.15 * P["hz"] * 2, C["fuego"]),
             ("Calor de los láseres", P["calor_laser_gw"], C["laser"]),
             ("Radiadores del lomo pueden sacar", MET["radiador_mw"] / 1e3, C["campo"])]
    mx = max(v for _, v, _ in filas)
    for i, (t, v, col) in enumerate(filas):
        yy = 118 + i * 74
        w = max(320 * v / mx, 2)
        s.add(f'<rect x="{bx}" y="{yy}" width="{f(w)}" height="20" fill="{col}" opacity=".85" rx="2"/>')
        s.texto(bx, yy + 40, t, 12.5, C["tenue"])
        etiqueta = f"{num(v)} GW" if v >= 1 else f"{num(v*1e3)} MW"
        s.texto(bx + max(w, 2) + 8 if w < 250 else bx + w - 6, yy + 15, etiqueta, 13, C["linea"] if w < 250 else C["fondo"], "start" if w < 250 else "end", 500)
    s.texto(bx, 350, f"Sobran unas {num(P['veces_radiador'])} veces.", 16, C["fuego"], peso=500)
    s.texto(bx, 374, "Para que quepa, tendría que escapar del foco", 13, C["tenue"])
    s.texto(bx, 393, f"≤ {num(P['luz_max_frac']*1e6)} por millón como luz, y el láser", 13, C["tenue"])
    s.texto(bx, 412, f"necesitaría una ganancia de ~{P['ganancia_min']/1e6:.1f} millones.", 13, C["tenue"])
    s.texto(bx, 450, f"Metas usadas: ganancia {num(MET['ganancia'])}, láser al {MET['eta_laser']*100:.0f} %,", 12, C["tenue"], extra='font-style="italic"')
    s.texto(bx, 467, "radiadores de 300 MW a 1,250 K.", 12, C["tenue"], extra='font-style="italic"')
    # lazo del láser
    s.texto(x0, 500, f"El lazo eléctrico sí cierra: la bobina devuelve {num(P['recuperado_mj'])} MJ y el láser pide {num(P['laser_red_mj'], 1)} MJ de red para entregar {num(P['laser_mj'], 2)} MJ de luz.", 13.5, C["laser"])
    s.texto(x0, 524, "Lo que no cierra es el calor.", 13.5, C["linea"], peso=500)
    s.guardar("pulso-energia.svg", "Diagrama: adónde va la energía de un pulso de crucero y cuánto calor le toca a la nave")


# ============================================================================ ciclo de 100 µs
def ciclo():
    s = Svg(1200, 430, "Cien microsegundos: el ciclo de un pulso de crucero")
    s.add(f'<rect width="1200" height="430" fill="{C["fondo"]}"/>')
    x0, x1, y = 70, 1130, 210
    T = P["intervalo_us"]
    def X(t):
        return x0 + (x1 - x0) * t / T
    s.texto(x0, 44, f"Un pulso cada {T:.0f} µs por motor. Lo que pasa en ese tiempo, en orden", 17, C["linea"], peso=500)
    s.linea([(x0, y), (x1, y)], C["tenue"], 1.4)
    for t in range(0, int(T) + 1, 10):
        s.linea([(X(t), y - 5), (X(t), y + 5)], C["tenue"], 1)
        s.texto(X(t), y + 24, f"{t}", 11.5, C["tenue"], "middle")
    s.texto(x1, y + 44, "µs", 11.5, C["tenue"], "end")
    tramos = [
        (0, 0.6, C["laser"], "Láser", "8 haces llegan juntos al foco", -2),
        (0.6, 1.4, "#ffffff", "Quemado", "la perla enciende y quema", 1),
        (1.4, 8, C["plasma"], "Empuje", "el plasma aplasta el campo y rebota", -1),
        (8, 30, C["campo"], "Recupera", "la bobina recarga condensadores", 1),
        (30, 60, C["he"], "Se limpia", "el campo vuelve; se miden lentes y coraza", -1),
        (60, 92, C["agua"], "Llega la siguiente", "rastreo de la perla y ajuste de los haces", 1),
        (92, 100, C["laser"], "Disparo", "los láseres se cargan y apuntan", -1),
    ]
    for a, b, col, nom, nota, lado in tramos:
        w = max(X(b) - X(a), 4)
        s.add(f'<rect x="{f(X(a))}" y="{y-12}" width="{f(w)}" height="24" fill="{col}" opacity=".8" rx="2"/>')
        cx = X(a) + w / 2
        ty = y - 46 if lado == -1 else y - 112 if lado == -2 else y + 74
        tx = {"Láser": 150, "Quemado": 120, "Empuje": 300, "Recupera": 340}.get(nom, cx)
        s.linea([(cx, y - 12 if lado < 0 else y + 12), (cx, ty + (26 if lado < 0 else -16)), (tx, ty + (26 if lado < 0 else -16))], col, 1)
        s.texto(tx, ty, nom, 14, C["linea"], "middle", 500)
        s.texto(tx, ty + 18, nota, 12, C["tenue"], "middle")
    s.texto(x0, 360, f"La perla siguiente viaja a {MET['iny_v']/1e3:.0f} km/s: cuando estalla la anterior está a {P['sep_m']*100:.0f} cm del foco.", 13.5, C["linea"])
    s.texto(x0, 382, "Sólo sobrevive si del foco escapa casi nada de luz: es la misma meta que pide el calor de la nave.", 13.5, C["tenue"])
    s.guardar("pulso-ciclo.svg", "Diagrama del ciclo de cien microsegundos de un pulso de crucero")


# ============================================================================ estados del motor
def estados():
    s = Svg(1200, 520, "Estados del motor de fusión")
    s.add(f'<rect width="1200" height="520" fill="{C["fondo"]}"/>')
    cajas = [
        ("frio", 60, 70, "Frío", "anillos sin carga · en el hangar"),
        ("cargado", 330, 70, "Cargado", "anillos a 20 T · perlas de salida"),
        ("armado", 600, 70, "Armado", "arriba de 100 km · cono despejado"),
        ("ensayo", 870, 70, "Ensayo", "10 → 2,000 pulsos/s en 30 s"),
        ("empuje", 870, 250, "Empuje", "la perilla manda: hielo, ritmo, energía"),
        ("volteo", 600, 250, "El Volteo", "10 min apagado · la nave gira 180°"),
        ("apagado", 330, 250, "Apagado", "lejos de Marte · anillos en espera"),
        ("seguro", 60, 250, "Seguro", "anillos descargados · revisión"),
    ]
    pos = {}
    for k, x, y, t, nota in cajas:
        w, h = 250, 86
        col = C["violeta"] if k in ("empuje", "ensayo") else C["campo"] if k in ("armado", "cargado", "volteo") else C["tenue"]
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#121419" stroke="{col}" stroke-width="1.4"/>')
        s.texto(x + 18, y + 34, t, 17, C["linea"], peso=500)
        s.texto(x + 18, y + 60, nota, 12.5, C["tenue"])
        pos[k] = (x, y, w, h)
    def der(a, b):
        xa, ya, wa, ha = pos[a]; xb, yb, wb, hb = pos[b]
        s.flecha([(xa + wa + 4, ya + ha / 2), (xb - 6, yb + hb / 2)], C["linea"], 1.6)
    def izq(a, b):
        xa, ya, wa, ha = pos[a]; xb, yb, wb, hb = pos[b]
        s.flecha([(xa - 4, ya + ha / 2), (xb + wb + 6, yb + hb / 2)], C["linea"], 1.6)
    der("frio", "cargado"); der("cargado", "armado"); der("armado", "ensayo")
    xa, ya, wa, ha = pos["ensayo"]
    s.flecha([(xa + wa / 2, ya + ha + 4), (xa + wa / 2, 244)], C["linea"], 1.6)
    izq("empuje", "volteo"); izq("volteo", "apagado"); izq("apagado", "seguro")
    xv, yv, wv, hv = pos["volteo"]
    s.flecha([(xv + wv / 2 + 40, yv + hv + 4), (xv + wv / 2 + 40, yv + hv + 34), (870 + 60, yv + hv + 34), (870 + 60, yv + hv + 6)], C["tenue"], 1.2)
    s.texto(xv + wv / 2 + 165, yv + hv + 54, "y vuelve a encender para frenar", 12, C["tenue"], "middle")
    # fallas
    s.texto(60, 436, "Si algo falla", 15, C["fuego"], peso=500)
    fallas = ["Perla rota o fuera de lugar → no se dispara; se salta ese pulso (la nave ni lo siente)",
              "Un haz de láser cae → los otros 7 cubren con más energía; se cambia el módulo en vuelo",
              "Un motor se apaga → el otro baja la perilla y frena con el agua de vida como reserva",
              "El anillo pierde la superconducción → ese motor se apaga solo y descarga su energía en resistencias"]
    for i, t in enumerate(fallas):
        s.texto(60, 456 + i * 18, "· " + t, 12.5, C["tenue"])
    s.guardar("motor-estados.svg", "Diagrama de los estados del motor de fusión, del hangar al apagado, y qué hace ante fallas")


energia()
ciclo()
estados()
