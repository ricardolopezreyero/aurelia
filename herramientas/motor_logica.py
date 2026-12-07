# RLR · AURELIA-300 — lógica para construir y operar los motores · Ricardo López Reyero
# python3 herramientas/motor_logica.py  →  sitio/datos/motor.json
#
# Parte de los números de herramientas/motores.py y saca lo que cada pieza
# tiene que cumplir: energía de un pulso, calor, láseres, perlas, fallas,
# Marte y la logística. Las metas son elecciones (se dicen); lo demás se calcula.
import os, sys, json, math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motores as M  # noqa: E402  (recalcula y reescribe motores.json)

_RLR = "Ricardo López Reyero"
g, MEV = M.g, M.MEV
SALIDA = os.path.join(M.RAIZ, "sitio", "datos", "motor.json")

# ------------------------------------------------------------------ metas de diseño (elecciones)
GANANCIA = 1_000            # energía de fusión / energía del láser, por perla
ETA_LASER = 0.25            # eficiencia de enchufe a luz de los láseres
F_REC = 0.010               # fracción de la energía de fusión que la bobina devuelve como electricidad
ETA_REC_CIRC = 0.90         # de la bobina a los condensadores
HOTEL_MW = 20.0             # nave: vida, luz, cómputo, bombas
ANILLO_R, ANILLO_TUBO = 2.3, 0.42        # m (radio mayor y radio de la coraza)
FOCO_Z = 2.6                              # m detrás del plano del anillo
INTERCEPTA = 0.15                         # fracción de la luz del foco que ve la nave (anillos + popa)
FLUJO_MAX = 10e6                          # W/m² que aguanta una pared enfriada (como un divertor)
RAD_MW = M.Q_RAD / 1e6
INY_V = 2_000.0                           # m/s, velocidad del cañón de perlas (meta)

def r3(x):
    return M.redondea(x, 3)


# ------------------------------------------------------------------ 1. un pulso, modo por modo
D_FOCO = math.hypot(ANILLO_R, FOCO_Z)
pulsos = {}
for modo, p in M.PERLAS.items():
    e = p["e_pulso_gj"] * 1e9                       # J de fusión por pulso y motor
    hz = p["hz"]
    pf_motor = e * hz                               # W de fusión por motor
    chorro = e * M.ETA_CHORRO
    neut = e * M.F_N
    rec = e * F_REC
    luz = e - chorro - neut - rec                   # rayos X y luz que salen del foco
    laser = e / GANANCIA
    laser_red = laser / ETA_LASER
    calor_laser = laser_red - laser
    sobra_elec = rec * ETA_REC_CIRC - laser_red     # por pulso, si cierra
    calor_nave = (luz * INTERCEPTA + calor_laser + rec * (1 - ETA_REC_CIRC)) * hz * 2 + HOTEL_MW * 1e6
    flujo_anillo = luz / (4 * math.pi * D_FOCO ** 2) * hz      # W/m² medio en la cara del anillo
    # para que el calor quepa en los radiadores (la mitad para la luz, la mitad para los láseres)
    luz_max_frac = (RAD_MW * 1e6 * 0.5) / (INTERCEPTA * pf_motor * 2)
    g_min = (pf_motor * 2) * (1 / ETA_LASER - 1) / (RAD_MW * 1e6 * 0.5)
    # perlas y masa
    perla_kg = (p["nucleo_mg"] * 1e-6 + p["hielo_g"] * 1e-3)
    sep = INY_V / hz                                # m entre perlas en vuelo
    pulsos[modo] = dict(
        e_gj=e / 1e9, hz=hz, intervalo_us=1e6 / hz, fusion_tw_motor=pf_motor / 1e12,
        chorro_gj=chorro / 1e9, luz_gj=luz / 1e9, neutrones_mj=neut / 1e6, recuperado_mj=rec / 1e6,
        laser_mj=laser / 1e6, laser_red_mj=laser_red / 1e6, laser_gw=laser * hz * 2 / 1e9,
        laser_red_gw=laser_red * hz * 2 / 1e9, calor_laser_gw=calor_laser * hz * 2 / 1e9,
        sobra_elec_gw=sobra_elec * hz * 2 / 1e9, calor_nave_gw=calor_nave / 1e9,
        veces_radiador=calor_nave / (RAD_MW * 1e6), flujo_anillo_mw_m2=flujo_anillo / 1e6,
        veces_pared=flujo_anillo / FLUJO_MAX, luz_max_frac=luz_max_frac, luz_frac=luz / e,
        ganancia_min=g_min, perla_g=perla_kg * 1e3, perlas_s=hz * 2, kg_s=perla_kg * hz * 2,
        sep_m=sep, tnt_kg=e / 4.184e6)

C = pulsos["crucero"]

# ------------------------------------------------------------------ 2. el anillo
MU0 = 4e-7 * math.pi
B = 20.0
I_ANILLO = 2 * B * ANILLO_R / MU0 / 1.0            # A·vueltas para 20 T en el centro de una espira... (orden)
# energía magnética: inductancia de un anillo grueso L ≈ μ0 R (ln(8R/a) − 2) por vuelta²
L1 = MU0 * ANILLO_R * (math.log(8 * ANILLO_R / 0.30) - 2)
I_CENTRO = 2 * ANILLO_R * 8.0 / MU0                 # A·v para ~8 T en el centro (20 T en el devanado)
E_MAG = 0.5 * L1 * I_CENTRO ** 2
# campo disperso de dipolo: B(r) ≈ μ0 m / (2π r³) en el eje, m = I π R²
MOM = I_CENTRO * math.pi * ANILLO_R ** 2
def b_disperso(r):
    return MU0 * MOM / (2 * math.pi * r ** 3)
R_05MT = (MU0 * MOM / (2 * math.pi * 0.5e-3)) ** (1 / 3)
# fuerza por pulso: el plasma empuja el campo; impulso por pulso = F / hz por motor
IMPULSO = {m: M.PERLAS[m]["empuje_mn"] * 1e6 / 2 / M.PERLAS[m]["hz"] for m in M.PERLAS}
# fluencia de neutrones en el anillo por viaje de crucero
N_VIAJE = M.PERLAS["crucero"]["fusion_tw"] * 1e12 / 2 * M.F_N / (M.E_N * MEV) * M.DIS["t"]
FLUENCIA = N_VIAJE / (4 * math.pi * (D_FOCO * 100) ** 2)          # n/cm² por viaje
VIAJES_ANILLO = 3e18 / FLUENCIA                                    # superconductor HTS ~3e18 n/cm²

# ------------------------------------------------------------------ 3. perlas: cuántas y cuánto
CUENTA = {}
for nombre, f in zip(("salida", "traslado"), M.CERCA["fases"]):
    p = M.PERLAS[nombre]
    CUENTA[nombre] = dict(n=f["t"] * p["hz"] * 2, t=f["prop"] / 1e3, min=f["t"] / 60)
pc = M.PERLAS["crucero"]
n_cru = M.DIS["prop"] / ((pc["nucleo_mg"] * 1e-6 + pc["hielo_g"] * 1e-3))
CUENTA["crucero"] = dict(n=n_cru, t=M.DIS["prop"] / 1e3, min=M.DIS["t"] / 60)
TOLERANCIA = 0.01                                    # ±1 % de masa por perla
# hielo que la fábrica debe congelar por segundo en cada modo, y su frío
HIELO_KG_S = {m: M.PERLAS[m]["hielo_g"] * 1e-3 * M.PERLAS[m]["hz"] * 2 for m in M.PERLAS}
FRIO_MW = {m: v * (334e3 + 2100 * 120 + 4186 * 20) / 1e6 for m, v in HIELO_KG_S.items()}

# ------------------------------------------------------------------ 4. si se apaga un motor a mitad del crucero
def un_motor(reserva_kg, P=M.P_MAX / 2):
    """Freno con un solo motor desde la mitad: la perilla baja la v_e para sacar más empuje.
    Devuelve la aceleración constante alcanzable y cuánto se pasa de Marte."""
    v = M.DIS["vmax"]                               # m/s en la mitad
    d_rest = M.D_DISENO / 2
    mf = M.M_FIN_CRUCERO
    m_mid = mf * math.exp(v / M.VE_CRUCERO) + reserva_kg
    # a constante: 1/m sube lineal con t: dm/dt = −m² a² / (2P)
    def masa_final(a):
        t = v / a
        return 1 / (1 / m_mid + a * a * t / (2 * P))
    lo, hi = 0.05 * g, 1.5 * g
    for _ in range(80):                              # la a más alta que no gasta más que lo que hay
        mid = (lo + hi) / 2
        if masa_final(mid) >= mf:
            lo = mid
        else:
            hi = mid
    a = lo
    frenado = v * v / (2 * a)
    return dict(a_g=a / g, horas=v / a / 3600, pasa_mkm=max(frenado - d_rest, 0) / 1e9, m_mid_t=m_mid / 1e3)


AGUA_VIDA = 200e3
SIN_RESERVA = un_motor(0)
CON_RESERVA = un_motor(AGUA_VIDA - 20e3)            # se guardan 20 t para la gente
# sin perilla (v_e fija), a la mitad de la aceleración: se pasa y regresa
a_med = 0.5 * g
pasa_fijo = (M.DIS["vmax"] ** 2 / (2 * a_med) - M.D_DISENO / 2)
regreso_h = 2 * math.sqrt(pasa_fijo / a_med) / 3600

# ------------------------------------------------------------------ 5. regreso de Marte
G_MARTE = 3.71
APEX_MARTE = 110e3                                   # m: ahí ya puede encender la fusión
EMPUJE_COHETE_MARTE = 4 * 2.6e6                      # N: modo cohete forzado para despegar (meta)
ISP = M.ISP_COHETE * g


def ascenso(m_seca, F=EMPUJE_COHETE_MARTE):
    """Subida vertical en Marte (aire despreciable) hasta un apogeo de 110 km. Busca el propelente."""
    for prop in range(50_000, 2_000_000, 5_000):
        m, v, h = m_seca + prop, 0.0, 0.0
        if F / (m * G_MARTE) < 1.15:
            return None
        quemado, dt = 0.0, 0.05
        while quemado < prop:
            mdot = F / ISP
            a = F / m - G_MARTE
            v += a * dt; h += v * dt; m -= mdot * dt; quemado += mdot * dt
        apex = h + v * v / (2 * G_MARTE)
        if apex >= APEX_MARTE:
            return dict(prop_t=prop / 1e3, v_corte=v, h_corte_km=h / 1e3, tw=F / ((m_seca + prop) * G_MARTE),
                        dv=ISP * math.log((m_seca + prop) / m_seca))
    return None


# ------------------------------------------------------------------ 5a. aterrizar en pista en Marte
# El aire de Marte pesa 1 % del de la Tierra: con sólo las alas la nave tocaría la
# pista a Mach 1.6. Por eso lleva seis cohetes en el vientre, en dos filas de tres
# alrededor del centro de masa. Su empuje sale perpendicular al vientre: con la nariz
# arriba frena y sostiene; casi plana, sólo sostiene. Toca sobre el triciclo, casi
# plana (la cola pegaría arriba de ~6°), y frena con las ruedas.
RHO_MARTE, H_ESC_MARTE, R_MARTE = 0.020, 11_100.0, 3_389.5e3
VIENTRE_N, VIENTRE_F = 6, 1.8e6                       # cohetes del vientre y empuje de cada uno (N)
VIENTRE_TOPE = 0.80                                    # la guía usa hasta 80 %: el resto es para una falla
V_TOQUE = 50.0                                         # m/s al tocar la pista
MU_FRENO = 0.4                                         # ruedas sobre regolito sinterizado


def cn_delta(a):
    """Fuerza normal de un ala delta de poca finura (lineal + vórtice de borde)."""
    return 1.6 * math.sin(a) * math.cos(a) ** 2 + 3.0 * math.sin(a) ** 2 * math.cos(a)


def pista_marte(falla=None, h0=9_000.0, v0=780.0, gam0=-4.0, KZ=0.05, VZM=50.0, EX=1.0, HV=60.0):
    """Desde el final del planeo (9 km, 780 m/s) hasta tocar la pista. falla = segundo
    en que se apaga un cohete (los otros reacomodan: quedan 4 efectivos a 115 %)."""
    m = M.M_FIN_CRUCERO
    x, h = 0.0, h0
    vx, vz = v0 * math.cos(math.radians(gam0)), v0 * math.sin(math.radians(gam0))
    th, t, dt, prop, dv, pico = math.radians(40), 0.0, 0.05, 0.0, 0.0, 0.0
    Tmax = VIENTRE_N * VIENTRE_F
    pista = []
    while h > 0 and t < 900:
        Tm = Tmax if (falla is None or t < falla) else Tmax * 4 / 6 * 1.15
        tope = VIENTRE_TOPE * Tm if falla is None else Tm
        V = math.hypot(vx, vz); gam = math.atan2(vz, vx)
        q = 0.5 * RHO_MARTE * math.exp(-h / H_ESC_MARTE) * V * V
        vz_d = -min(max(KZ * h, 1.2), VZM)
        vx_d = V_TOQUE + (v0 - V_TOQUE) * min(1, max(h - HV, 0) / (h0 - HV)) ** EX
        cent = vx * vx / (R_MARTE + h)
        ax, az = 0.35 * (vx_d - vx), 0.6 * (vz_d - vz) + G_MARTE - cent
        A = q * M.AREA_PLANTA * 0.03
        Fx, Fz = m * ax + A * math.cos(gam), m * az + A * math.sin(gam)
        lim = math.radians(4 + 64 * min(1, max(0, (h - 30) / 600)))    # casi plana cerca del suelo
        th_d = max(min(math.atan2(-Fx, Fz), lim), 0.0)
        th += max(min(th_d - th, math.radians(6) * dt), -math.radians(6) * dt)   # gira a lo más 6°/s
        a = th - gam
        N = q * M.AREA_PLANTA * cn_delta(a) if a > 0 else 0.0
        zb = (-math.sin(th), math.cos(th))
        T = min(max(Fx * zb[0] + Fz * zb[1] - N, 0.0), tope)
        if 0 < T < 0.3 * Tm:
            T = 0.3 * Tm if h < 4_000 else 0.0          # mínimo de 30 %, o apagados
        pico = max(pico, T)
        fx = (T + N) * zb[0] - A * math.cos(gam)
        fz = (T + N) * zb[1] - A * math.sin(gam) - m * G_MARTE + m * cent
        vx += fx / m * dt; vz += fz / m * dt; x += vx * dt; h += vz * dt
        md = T / ISP; m -= md * dt; prop += md * dt; dv += T / m * dt; t += dt
        if abs(t - round(t)) < dt / 2:
            pista.append([round(t), round(h), round(vx, 1), round(vz, 1), round(math.degrees(th), 1), round(T / 1e6, 2)])
    return dict(t=t, km=x / 1e3, v_toque=vx, vz_toque=vz, cabeceo=math.degrees(th), prop_t=prop / 1e3, dv=dv,
                empuje_pico_mn=pico / 1e6, m_toque_t=m / 1e3, curva=pista)


PISTA = pista_marte()
PISTA_FALLAS = {f: pista_marte(falla=f) for f in (30, 60, 120, round(PISTA["t"] * 0.7), round(PISTA["t"] - 15))}
PLANEO_PURO = math.sqrt(2 * PISTA["m_toque_t"] * 1e3 * G_MARTE / (RHO_MARTE * M.AREA_PLANTA * 1.0))
CARRERA_MARTE = V_TOQUE ** 2 / (2 * MU_FRENO * G_MARTE)
SOSTEN_MARTE = PISTA["m_toque_t"] * 1e3 * G_MARTE                    # N que sostienen los cohetes al final
HOVER_S = (M.MARTE_PROP - PISTA["prop_t"] * 1e3) / (SOSTEN_MARTE / ISP)  # segundos de espera con lo que sobra

MARTE_AGUA_SALIDA = 90e3                             # agua para la salida con fusión hasta el muelle de Deimos (estimada)
MARTE_SUBE = ascenso(M.NAVE + 30e3 + MARTE_AGUA_SALIDA)
# para el crucero de regreso, en Marte se cargan agua y núcleos (como en el muelle)


# ------------------------------------------------------------------ 6b. escudo, radiadores, viaje con el calor de hoy, El Volteo
# escudo de sombra: de la cubierta habitada más cercana (~20 m del foco) a 1 mSv por viaje
D_CUBIERTA = 20.0
n_s = M.PERLAS["crucero"]["fusion_tw"] * 1e12 * M.F_N / (M.E_N * MEV)
dosis_sin = n_s / (4 * math.pi * (D_CUBIERTA * 100) ** 2) * M.DOSIS_N          # Sv/s sin escudo
DECADAS = math.log10(dosis_sin * M.DIS["t"] / 1e-3)
ESCUDO_AGUA_M = DECADAS * 0.22                                                    # ~22 cm de agua por cada 10×
ESCUDO_MIXTO_M = DECADAS * 0.14                                                   # tungsteno + carburo de boro + agua
# radiadores que harían falta para el calor de crucero de hoy
Q_M2 = M.EMIS * M.SIGMA * M.RADIADOR_K ** 4
RAD_KM2 = C["calor_nave_gw"] * 1e9 / Q_M2 / 1e6
# viaje si la fusión se limita al calor que sí cabe (misma física de hoy)
P_OK = M.PERLAS["crucero"]["chorro_tw"] * 1e12 / C["veces_radiador"]
def viaje_lento(P, d=M.D_DISENO, mf=M.M_FIN_CRUCERO + 0.0):
    mejor = None
    for ve in range(100_000, 2_000_001, 25_000):
        m0 = mf * 1.25                             # hasta 20 % de la masa en agua
        m = (m0 + mf) / 2
        a = 2 * P / (m * ve)
        t = 2 * math.sqrt(d / a)
        dv = a * t
        if mf * math.exp(dv / ve) <= m0 and (mejor is None or t < mejor[0]):
            mejor = (t, ve, a)
    return dict(dias=mejor[0] / 86400, ve=mejor[1] / 1e3, a_mg=mejor[2] / g * 1e3)
LENTO = viaje_lento(P_OK)
# El Volteo: girar 180° en 8 minutos con cohetes de maniobra en las puntas
I_NAVE = M.DIS["m0"] * 0.75 * 120 ** 2 / 12                                     # losa de 120 m
alfa = 4 * math.pi / 480 ** 2
TORQUE = I_NAVE * alfa
EMPUJE_RCS = TORQUE / 2 / 55

# ------------------------------------------------------------------ 6. logística de un viaje redondo
LH2_PLANTA_KWH_KG = 11.0
logistica = dict(
    lh2_tierra_t=M.CERCA["lh2"] / 1e3, lh2_mwh=M.CERCA["lh2"] * LH2_PLANTA_KWH_KG / 1e3,
    agua_salida_t=M.CERCA["agua_salida"] / 1e3,
    muelle_agua_t=M.AGUA_CRUCERO / 1e3, muelle_nucleos_t=M.COMB_CRUCERO / 1e3,
    muelle_lox_t=M.MARTE_LOX / 1e3, muelle_lh2_t=M.MARTE_LH2 / 1e3,
    marte_agua_t=M.AGUA_CRUCERO / 1e3, marte_nucleos_t=M.COMB_CRUCERO / 1e3,
    marte_subida_t=MARTE_SUBE["prop_t"] if MARTE_SUBE else None, marte_agua_salida_t=MARTE_AGUA_SALIDA / 1e3,
    boro11_t=M.COMB_CRUCERO * 2 / 1e3 * (10 * 11.009 / (10 * 11.009 + 14 * 1.008)),
)

# ------------------------------------------------------------------ 7. lo que falta inventar: meta contra hoy
# (hoy = mejor resultado público que conocemos a diciembre de 2026; la brecha es meta/hoy)
BRECHAS = [
    dict(cosa="Ganancia de una perla protón-boro", meta=f"{GANANCIA:,}", hoy="Ninguna perla p-¹¹B ha encendido; con deuterio-tritio, NIF llegó a ~4 (2025)", brecha="> 250×, y con un combustible mucho más difícil"),
    dict(cosa="Disparos por segundo", meta="10,000 por motor", hoy="NIF: unos pocos al día. Láseres de bombeo por diodo: 10 por segundo a ~100 J", brecha="~1,000× en ritmo y ~10,000× en energía por disparo"),
    dict(cosa="Eficiencia del láser (enchufe → luz)", meta=f"{ETA_LASER*100:.0f} %", hoy="NIF < 1 %; diodos de laboratorio ~10–20 %", brecha="2× sobre lo mejor"),
    dict(cosa="Luz y rayos X que escapan del foco", meta=f"≤ {C['luz_max_frac']*1e6:.0f} por millón de la energía", hoy=f"El diseño de hoy deja salir ~{C['luz_frac']*100:.0f} %", brecha=f"~{C['luz_frac']/C['luz_max_frac']:,.0f}×"),
    dict(cosa="Fábrica de perlas", meta="20,000 por segundo, ±1 % de masa", hoy="Las perlas de NIF se hacen a mano, unas pocas al día; los diseños de plantas piden ~10 por segundo", brecha="~2,000×"),
    dict(cosa="Cañón de perlas", meta=f"20,000 por segundo, a {INY_V/1e3:.0f} km/s, ±20 µm en el foco", hoy="Inyectores de prueba: unas por segundo a ~400 m/s", brecha="~10,000× en ritmo, 5× en velocidad"),
    dict(cosa="Anillo superconductor abierto", meta="20 T, 4.6 m, 10,000 golpes por segundo, en vacío", hoy="CFS–MIT: 20 T en un imán de fusión (2021), cerrado y en tierra", brecha="Forma, tamaño y fatiga nuevos"),
    dict(cosa="Bobina de recuperación", meta=f"{F_REC*100:.0f} % de cada pulso a electricidad, {ETA_REC_CIRC*100:.0f} % hasta los condensadores", hoy="Conversión directa probada en máquinas pulsadas pequeñas", brecha="Escala y ritmo"),
    dict(cosa="Radiadores", meta=f"{RAD_MW:,.0f} MW a 1,250 K con metal líquido", hoy="Estación Espacial: ~0.07 MW a ~300 K", brecha="~4,000×"),
    dict(cosa="Núcleos de decaborano-11", meta=f"{M.COMB_CRUCERO/1e3*2:,.0f} t por viaje redondo", hoy="El boro-11 sobra al enriquecer boro-10 (industria nuclear); el decaborano se hace por kilos", brecha="Escala industrial nueva"),
    dict(cosa="Muelle de agua a 100,000 km", meta="~900 t por viaje entre agua, núcleos y propelentes", hoy="No existe; nadie ha sacado agua de la Luna", brecha="Todo"),
    dict(cosa="Cohetes del vientre", meta="Seis de 1.8 MN, hidrógeno y oxígeno, de 30 a 100 % de empuje", hoy="RS-25: 2.3 MN, de 67 a 109 %; los cohetes que aterrizan hoy bajan hasta ~40 %", brecha="Existen de ese tamaño; falta que bajen más y que su chorro no dañe la pista"),
    dict(cosa="Motor de aire combinado", meta="1.8 MN por motor, 100 vuelos entre revisiones", hoy="Preenfriador probado en tierra a Mach 5 (2019); motor entero nunca encendido", brecha="Integrar y volar"),
]

datos = dict(
    _autor=_RLR,
    metas=dict(ganancia=GANANCIA, eta_laser=ETA_LASER, f_rec=F_REC, eta_rec=ETA_REC_CIRC, hotel_mw=HOTEL_MW,
               intercepta=INTERCEPTA, flujo_max_mw=FLUJO_MAX / 1e6, iny_v=INY_V, radiador_mw=RAD_MW),
    pulsos=pulsos,
    anillo=dict(d_foco=D_FOCO, e_mag_gj=E_MAG / 1e9, r_05mt=R_05MT, impulso_ns={k: v for k, v in IMPULSO.items()},
                fluencia_viaje=FLUENCIA, viajes=VIAJES_ANILLO),
    perlas=dict(cuenta=CUENTA, hielo_kg_s=HIELO_KG_S, frio_mw=FRIO_MW),
    falla=dict(sin_reserva=SIN_RESERVA, con_reserva=CON_RESERVA, pasa_fijo_mkm=pasa_fijo / 1e9, regreso_h=regreso_h),
    marte=MARTE_SUBE, logistica=logistica, brechas=BRECHAS,
    pista_marte=dict(PISTA, fallas={str(k): {kk: vv for kk, vv in v.items() if kk != "curva"} for k, v in PISTA_FALLAS.items()},
                     planeo_puro=PLANEO_PURO, carrera_m=CARRERA_MARTE, cohetes=VIENTRE_N, empuje_mn=VIENTRE_F / 1e6,
                     sosten_mn=SOSTEN_MARTE / 1e6, espera_s=HOVER_S, presupuesto_t=M.MARTE_PROP / 1e3),
    escudo=dict(d_m=D_CUBIERTA, decadas=DECADAS, agua_m=ESCUDO_AGUA_M, mixto_m=ESCUDO_MIXTO_M, sv_s=dosis_sin),
    radiador_km2=RAD_KM2, lento=LENTO, p_ok_gw=P_OK / 1e9,
    volteo=dict(torque_knm=TORQUE / 1e3, rcs_kn=EMPUJE_RCS / 1e3),
)
os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
with open(SALIDA, "w") as fh:
    json.dump(datos, fh, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    for m, p in pulsos.items():
        print(f"{m:9s} {p['e_gj']:.2f} GJ/pulso ({p['tnt_kg']:.0f} kg TNT) cada {p['intervalo_us']:.0f} µs · chorro {p['chorro_gj']:.2f} · luz {p['luz_gj']:.2f} · rec {p['recuperado_mj']:.0f} MJ · láser {p['laser_mj']:.2f} MJ ({p['laser_red_mj']:.1f} MJ de red)")
        print(f"          láser {p['laser_gw']:.1f} GW luz / {p['laser_red_gw']:.1f} GW red · calor láser {p['calor_laser_gw']:.1f} GW · sobra elec {p['sobra_elec_gw']:.1f} GW · calor nave {p['calor_nave_gw']:.1f} GW = {p['veces_radiador']:,.0f}× radiador")
        print(f"          anillo {p['flujo_anillo_mw_m2']:,.0f} MW/m² = {p['veces_pared']:,.0f}× pared · luz máx {p['luz_max_frac']*1e6:.1f} ppm · G mín {p['ganancia_min']:,.0f} · {p['perlas_s']:,} perlas/s · {p['kg_s']:.2f} kg/s · {p['sep_m']*100:.0f} cm entre perlas")
    print(f"Anillo: foco a {D_FOCO:.2f} m · E mag ~{E_MAG/1e9:.2f} GJ · 0.5 mT a {R_05MT:.0f} m · impulso/pulso {IMPULSO} · fluencia {FLUENCIA:.2e} n/cm²/viaje → {VIAJES_ANILLO:,.0f} viajes")
    for k, v in CUENTA.items():
        print(f"Perlas {k}: {v['n']:.3e} en {v['min']:.0f} min ({v['t']:.0f} t) · hielo {HIELO_KG_S[k]:.2f} kg/s · frío {FRIO_MW[k]:.1f} MW")
    print("Un motor sin reserva:", SIN_RESERVA)
    print("Un motor con agua de vida:", CON_RESERVA)
    print(f"Sin perilla, 0.5 g: se pasa {pasa_fijo/1e9:.0f} Mkm y regresa en {regreso_h:.0f} h")
    print("Subida en Marte:", MARTE_SUBE)
    print("Logística:", logistica)
    print(f"Escudo: {dosis_sin:.3g} Sv/s a {D_CUBIERTA} m → {DECADAS:.1f} décadas · agua {ESCUDO_AGUA_M:.1f} m · mixto {ESCUDO_MIXTO_M:.1f} m")
    print(f"Radiador para el calor de hoy: {RAD_KM2:.1f} km² · fusión que cabe: {P_OK/1e9:.1f} GW de chorro → viaje {LENTO}")
    print(f"Volteo: torque {TORQUE/1e3:.0f} kN·m · cohetes de maniobra {EMPUJE_RCS/1e3:.2f} kN por punta")
