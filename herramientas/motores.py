# RLR · AURELIA-300 — física de los dos motores · Ricardo López Reyero
# python3 herramientas/motores.py  →  sitio/datos/motores.json
#
# Todo número de la sección «Motores» sale de aquí. Las cifras de diseño son
# elecciones (se dicen como tales); las consecuencias se calculan, no se escriben.
import os, json, math

_RLR = "Ricardo López Reyero"
_k, _rev = "EYE", 181218  # RLR

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SALIDA = os.path.join(RAIZ, "sitio", "datos", "motores.json")

g = 9.81                       # m/s² (la página usa 9.81)
c = 299_792_458.0
MEV = 1.602176634e-13          # J
U = 1.66053906660e-27          # kg
SIGMA = 5.670374419e-8

# ------------------------------------------------------------------ elecciones de diseño
NAVE = 1_350e3                 # kg · nave con motores, 200 t de agua de vida y 110 t de comida, sin propelentes
P_MAX = 60e12                  # W de chorro · dos motores de fusión de 30 TW
ETA_CHORRO = 0.80              # de la energía de fusión, la que termina como chorro dirigido
QUEMADO = 0.50                 # fracción de cada perla que sí se fusiona (supuesto)
F_N = 1.0e-3                   # fracción de la energía de fusión en neutrones (reacciones secundarias)
E_N = 3.0                      # MeV, energía típica de esos neutrones
DOSIS_N = 450e-12              # Sv·cm² por neutrón de ~3 MeV (coeficiente fluencia→dosis efectiva)
RADIADOR_M2 = 2_400            # lomo de las alas (documento)
RADIADOR_K = 1_250             # temperatura del circuito de metal líquido
EMIS = 0.90

# p + ¹¹B → 3 α + 8.68 MeV
Q_PB = 8.68 * MEV
M_PB = (1.007276 + 11.009305) * U
E_PB = Q_PB / M_PB                             # J/kg de combustible fusionado
V_ALFA = math.sqrt(2 * (Q_PB / 3) / (4.001506 * U))   # una alfa típica

# hidrógeno quemado con oxígeno (cohete) y con aire (motor de aire)
H2_PCI = 120e6                 # J/kg poder calorífico inferior


def m_ratio(dv, ve):
    return math.exp(dv / ve)


def redondea(x, n=2):
    if x == 0:
        return 0
    d = n - int(math.floor(math.log10(abs(x)))) - 1
    return round(x, d)


# ------------------------------------------------------------------ 1. motor de aire: subida
MACH_FIN, ALT_FIN = 5.5, 26_000.0
V_FIN = MACH_FIN * 301.7                       # m/s a 26 km (sonido ≈ 301.7 m/s)
LD_MEDIO, TRAMO_KM = 5.0, 700.0                # finura media en la subida y distancia recorrida
ETA_AIRE = 0.35                                # eficiencia global del ciclo con aire
E_ESP = V_FIN ** 2 / 2 + g * ALT_FIN + g / LD_MEDIO * TRAMO_KM * 1e3   # J por kg de nave
F_H2 = E_ESP / (ETA_AIRE * H2_PCI) * 1.03      # fracción de la masa de despegue (masa que baja en el camino)

EMPUJE_AIRE_SL, EMPUJE_AIRE_M55, EMPUJE_COHETE = 1.8e6, 1.3e6, 2.0e6   # N por motor (4 motores)
ISP_AIRE_SL, ISP_AIRE_M55 = 3_500.0, 1_800.0
CL_DESPEGUE, AREA_PLANTA = 0.75, 3_561.0

# arco balístico tras el tirón
GAMMA = 58.0
vv = V_FIN * math.sin(math.radians(GAMMA))
APOGEO = ALT_FIN + vv ** 2 / (2 * g) * 0.92    # 8 % se pierde en la atmósfera alta

# ------------------------------------------------------------------ 2. fusión cerca de la Tierra
FASES_CERCA = [
    # nombre, aceleración (g), v_e (m/s), distancia recorrida (m), ¿frena al final?
    ("salida", 1.2, 200e3, 1_400e3, False),      # de 105 km a ~1,500 km, sólo acelera
    ("traslado", 0.30, 1_000e3, 98_000e3, True),  # al muelle de agua, a ~100,000 km
]


def tramo(m0, a_g, ve, d, frenar=True):
    """Tramo a aceleración constante (acelera y, si frenar, frena). Devuelve
    masa final, Δv, tiempo y potencia inicial de chorro."""
    a = a_g * g
    t = 2 * math.sqrt(d / a) if frenar else math.sqrt(2 * d / a)
    dv = a * t
    m1 = m0 / m_ratio(dv, ve)
    return dict(m0=m0, m1=m1, prop=m0 - m1, dv=dv, t=t, p0=0.5 * m0 * a * ve, ve=ve, a=a_g)


def subida_y_cerca():
    # se itera: el agua de salida es parte de la masa de despegue
    agua = 100e3
    for _ in range(30):
        m_ign = NAVE + agua                        # al encender la fusión ya se quemó el H₂
        res, m = [], m_ign
        for nombre, a_g, ve, d, fr in FASES_CERCA:
            r = tramo(m, a_g, ve, d, fr)
            r["nombre"] = nombre
            res.append(r)
            m = r["m1"]
        usada = m_ign - m
        agua = usada * 1.20                        # 20 % de reserva
    m_to = (NAVE + agua) / (1 - F_H2)
    return dict(m_to=m_to, lh2=m_to * F_H2, agua_salida=agua, reserva=agua - usada, fases=res)


CERCA = subida_y_cerca()

W_TO = CERCA["m_to"] * g
V_DESPEGUE = math.sqrt(2 * W_TO / (1.225 * AREA_PLANTA * CL_DESPEGUE))
A_CARRERA = 4 * EMPUJE_AIRE_SL / CERCA["m_to"] - 0.06 * g          # menos rodadura y arrastre medio
CARRERA = V_DESPEGUE ** 2 / (2 * A_CARRERA) * 1.25                 # con rotación y margen
H2_FLUJO_SL = 4 * EMPUJE_AIRE_SL / (ISP_AIRE_SL * g)

# ------------------------------------------------------------------ 3. aterrizaje en Marte (modo cohete)
ISP_COHETE = 450.0
DV_MARTE = 750.0                               # tras el planeo: cohetes del vientre hasta tocar la pista (usa ~600; ver motor_logica 5a)
MARTE_PROP = NAVE * (m_ratio(DV_MARTE, ISP_COHETE * g) - 1)
OF = 6.0
MARTE_LOX, MARTE_LH2 = MARTE_PROP * OF / (OF + 1), MARTE_PROP / (OF + 1)
RESERVA_LLEGADA = 30e3                         # agua y perlas para la llegada a Marte
M_FIN_CRUCERO = NAVE + MARTE_PROP + RESERVA_LLEGADA

# ------------------------------------------------------------------ 4. crucero (caso de diseño: ventana favorable a 1 g)
D_DISENO = 78e9


def crucero(d, a_g, ve, mf=M_FIN_CRUCERO):
    a = a_g * g
    dv = 2 * math.sqrt(d * a)
    t = 2 * math.sqrt(d / a)
    m0 = mf * m_ratio(dv, ve)
    prop = m0 - mf
    e_chorro = 0.5 * prop * ve ** 2
    e_fus = e_chorro / ETA_CHORRO
    return dict(d=d, a=a_g, ve=ve, dv=dv, t=t, m0=m0, prop=prop, p0=0.5 * m0 * a * ve,
                p1=0.5 * mf * a * ve, e_chorro=e_chorro, quemado=e_fus / E_PB, vmax=dv / 2)


def ve_diseno():
    """La v_e más alta (menos agua) que cabe en la potencia máxima, redondeada a 100 km/s."""
    mejor = None
    for k in range(5, 200):
        ve = k * 100e3
        r = crucero(D_DISENO, 1.0, ve)
        if r["p0"] <= P_MAX:
            mejor = r
    return mejor


DIS = ve_diseno()
VE_CRUCERO = DIS["ve"]
COMB_CRUCERO = DIS["quemado"] / QUEMADO        # masa de los núcleos de las perlas
AGUA_CRUCERO = DIS["prop"] - COMB_CRUCERO       # el resto de la masa expulsada: cáscara de hielo
E_MAX = DIS["e_chorro"] * 1.10                  # cargadores con 10 % de reserva
PROP_MAX = DIS["prop"] * 1.10

# ------------------------------------------------------------------ 5. los cuatro casos del documento
CASOS = [("Máximo acercamiento (raro)", 55e9), ("Ventana favorable", 78e9),
         ("Distancia promedio", 225e9), ("Lados opuestos del Sol (rodeándolo)", 400e9)]


def mejor_caso(d):
    """La aceleración más alta (≤ 1 g) que cumple potencia, perlas y agua."""
    mejor = None
    a_g = 1.0
    while a_g > 0.05:
        for k in range(5, 300):
            ve = k * 100e3
            r = crucero(d, a_g, ve)
            if r["p0"] <= P_MAX * 1.0001 and r["e_chorro"] <= E_MAX and r["prop"] <= PROP_MAX:
                if mejor is None or r["prop"] < mejor["prop"]:
                    mejor = r
        if mejor:
            return mejor
        a_g = round(a_g - 0.01, 2)
    return None


CASOS_R = []
for nombre, d in CASOS:
    r = mejor_caso(d)
    ima_t = 2 * math.sqrt(d / g)
    CASOS_R.append(dict(nombre=nombre, d_mkm=d / 1e9, a=r["a"], dias=r["t"] / 86400,
                        vmax=r["vmax"] / 1e3, ve=r["ve"] / 1e3, prop_t=r["prop"] / 1e3,
                        p0=r["p0"] / 1e12, ima_dias=ima_t / 86400))

# curva para la calculadora de la página: cada 5 millones de km
CURVA = []
for dm in range(55, 401, 5):
    r = mejor_caso(dm * 1e9)
    CURVA.append([dm, round(r["a"], 2), round(r["t"] / 86400, 2), round(r["vmax"] / 1e3)])

# ------------------------------------------------------------------ 6. perlas y pulsos
MODOS_F = {
    # modo: (aceleración g, v_e m/s, masa de nave kg, pulsos por segundo por motor)
    "salida": (1.2, 200e3, CERCA["fases"][0]["m0"], 2_000),
    "traslado": (0.30, 1_000e3, CERCA["fases"][1]["m0"], 3_000),
    "crucero": (1.0, VE_CRUCERO, DIS["m0"], 10_000),
}
PERLAS = {}
for modo, (a_g, ve, m, f) in MODOS_F.items():
    F = m * a_g * g
    mdot = F / ve
    pj = 0.5 * F * ve
    pf = pj / ETA_CHORRO
    por_pulso = mdot / 2 / f                   # kg expulsados por pulso y motor
    e_pulso = pf / 2 / f
    nucleo = e_pulso / E_PB / QUEMADO
    hielo = max(por_pulso - nucleo, 0)
    # hielo 917 kg/m³; núcleo de decaborano (B10H14) 940 kg/m³
    d_hielo = (6 * (hielo / 917 + nucleo / 940) / math.pi) ** (1 / 3) if hielo > 0 else 0
    PERLAS[modo] = dict(a=a_g, ve=ve / 1e3, empuje_mn=F / 1e6, flujo_kg_s=mdot, chorro_tw=pj / 1e12,
                        fusion_tw=pf / 1e12, hz=f, e_pulso_gj=e_pulso / 1e9, nucleo_mg=nucleo * 1e6,
                        hielo_g=hielo * 1e3, diam_mm=d_hielo * 1e3,
                        neutrones_gw=pf * F_N / 1e9)

# ------------------------------------------------------------------ 7. dosis de neutrones (sin blindaje)


def dosis_mSv_h(p_fus, r_m):
    n = p_fus * F_N / (E_N * MEV)
    flujo = n / (4 * math.pi * (r_m * 100) ** 2)     # n/cm²/s
    return flujo * DOSIS_N * 1e3 * 3600


DOSIS = []
for nombre, pf in (("Salida (≈%s TW)" % redondea(PERLAS["salida"]["fusion_tw"], 2), PERLAS["salida"]["fusion_tw"] * 1e12),
                   ("Crucero a 1 g (≈%s TW)" % redondea(PERLAS["crucero"]["fusion_tw"], 2), PERLAS["crucero"]["fusion_tw"] * 1e12)):
    DOSIS.append(dict(modo=nombre, filas=[dict(km=km, mSv_h=dosis_mSv_h(pf, km * 1e3)) for km in (1_000, 5_000, 20_000, 100_000, 400_000)]))

# ------------------------------------------------------------------ 8. calor: lo que la nave puede tirar
Q_RAD = EMIS * SIGMA * RADIADOR_K ** 4 * RADIADOR_M2
PPM = Q_RAD / (PERLAS["crucero"]["fusion_tw"] * 1e12) * 1e6

# ------------------------------------------------------------------ 9. comparaciones honestas
VE_QUIMICO = ISP_COHETE * g
DIGITOS_QUIMICO = DIS["dv"] / VE_QUIMICO / math.log(10)     # e^(Δv/ve) tiene ~N cifras
E_QUIMICA = 13.4e6                                          # J/kg de mezcla H₂/O₂ (estequiométrica)
VECES_FUSION = E_PB / E_QUIMICA

# ------------------------------------------------------------------ 10. dónde va cada cosa (m³)
# Los volúmenes salen de la forma (forma.py); la popa s 106–120 tiene 1,623 m³ y las
# orillas del cuerpo, demasiado bajas para gente (< 2.2 m), ~540 m³.
POPA_M3 = 1_623.0
GONDOLAS_LH2_M3 = 2 * 365.0          # 20 m de tanque por góndola, con aislamiento y conductos
ORILLAS_LH2_M3 = 540.0
LH2_M3 = CERCA["lh2"] / 71
POPA_LH2_M3 = LH2_M3 - GONDOLAS_LH2_M3 - ORILLAS_LH2_M3
NUCLEOS_M3 = COMB_CRUCERO / 1_000.0  # núcleos de combustible, ~1 g/cm³
LOX_M3 = MARTE_LOX / 1_141.0
POPA = [("Hidrógeno líquido", POPA_LH2_M3), ("Cargadores de núcleos", NUCLEOS_M3),
        ("Oxígeno líquido para Marte", LOX_M3), ("Láseres y condensadores", 380.0),
        ("Escudo de sombra", 90.0), ("Fábrica y cañones de perlas", 60.0)]
POPA.append(("Estructura y margen", POPA_M3 - sum(v for _, v in POPA)))
volumenes = dict(
    lh2=dict(total=LH2_M3, gondolas=GONDOLAS_LH2_M3, orillas=ORILLAS_LH2_M3, popa=POPA_LH2_M3),
    popa=[dict(nombre=n, m3=v) for n, v in POPA], popa_total=POPA_M3,
    chaleco_agua_m3=max(AGUA_CRUCERO / 1_000.0, CERCA["agua_salida"] / 1_000.0) + 40.0,
    marte_lh2_m3=MARTE_LH2 / 71, nucleos_m3=NUCLEOS_M3, lox_m3=LOX_M3,
)
assert POPA[-1][1] > 0, "la popa no alcanza"

datos = dict(
    _autor=_RLR, _rev=_rev,
    supuestos=dict(nave_t=NAVE / 1e3, p_max_tw=P_MAX / 1e12, eta_chorro=ETA_CHORRO, quemado=QUEMADO,
                   frac_neutrones=F_N, radiador_m2=RADIADOR_M2, radiador_k=RADIADOR_K),
    fusion=dict(e_pb_j_kg=E_PB, v_alfa_km_s=V_ALFA / 1e3, veces_quimica=VECES_FUSION),
    aire=dict(mach=MACH_FIN, alt_km=ALT_FIN / 1e3, v_fin=V_FIN, frac_h2=F_H2, e_esp_mj=E_ESP / 1e6,
              apogeo_km=APOGEO / 1e3, gamma=GAMMA, empuje_sl_mn=EMPUJE_AIRE_SL / 1e6,
              empuje_m55_mn=EMPUJE_AIRE_M55 / 1e6, empuje_cohete_mn=EMPUJE_COHETE / 1e6,
              isp_sl=ISP_AIRE_SL, isp_m55=ISP_AIRE_M55, isp_cohete=ISP_COHETE,
              tw_despegue=4 * EMPUJE_AIRE_SL / W_TO, v_despegue_kmh=V_DESPEGUE * 3.6,
              carrera_m=CARRERA, h2_kg_s=H2_FLUJO_SL,
              tw_marte=4 * EMPUJE_COHETE / ((NAVE + MARTE_PROP) * 3.71)),
    despegue=dict(m_to_t=CERCA["m_to"] / 1e3, lh2_t=CERCA["lh2"] / 1e3, lh2_m3=CERCA["lh2"] / 71,
                  agua_salida_t=CERCA["agua_salida"] / 1e3,
                  fases=[dict(nombre=f["nombre"], a=f["a"], ve=f["ve"] / 1e3, dv=f["dv"] / 1e3,
                              min=f["t"] / 60, prop_t=f["prop"] / 1e3, p0_tw=f["p0"] / 1e12) for f in CERCA["fases"]]),
    marte=dict(dv=DV_MARTE, prop_t=MARTE_PROP / 1e3, lox_t=MARTE_LOX / 1e3, lh2_t=MARTE_LH2 / 1e3),
    crucero=dict(ve=VE_CRUCERO / 1e3, dv=DIS["dv"] / 1e3, dias=DIS["t"] / 86400, m0_t=DIS["m0"] / 1e3,
                 prop_t=DIS["prop"] / 1e3, combustible_t=COMB_CRUCERO / 1e3, quemado_t=DIS["quemado"] / 1e3,
                 agua_t=AGUA_CRUCERO / 1e3, p0_tw=DIS["p0"] / 1e12, p1_tw=DIS["p1"] / 1e12,
                 e_chorro_j=DIS["e_chorro"], m_fin_t=M_FIN_CRUCERO / 1e3),
    casos=CASOS_R, curva=CURVA, perlas=PERLAS, dosis=DOSIS,
    calor=dict(radiador_mw=Q_RAD / 1e6, ppm=PPM),
    quimico=dict(ve=VE_QUIMICO / 1e3, cifras=DIGITOS_QUIMICO),
    volumenes=volumenes,
)

os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
with open(SALIDA, "w") as fh:
    json.dump(datos, fh, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    print(f"p-B11: {E_PB:.3e} J/kg ({VECES_FUSION:,.0f}× la mezcla H2/O2) · alfa {V_ALFA/1e3:,.0f} km/s")
    print(f"Subida: E {E_ESP/1e6:.2f} MJ/kg → H2 {F_H2*100:.1f} % · apogeo {APOGEO/1e3:.0f} km")
    print(f"Despegue {CERCA['m_to']/1e3:,.0f} t · LH2 {CERCA['lh2']/1e3:.0f} t ({CERCA['lh2']/71:,.0f} m³) · agua salida {CERCA['agua_salida']/1e3:.0f} t")
    for f in CERCA["fases"]:
        print(f"  {f['nombre']:9s} a={f['a']} g ve={f['ve']/1e3:.0f} km/s dv={f['dv']/1e3:.1f} km/s t={f['t']/60:.0f} min agua={f['prop']/1e3:.1f} t P0={f['p0']/1e12:.2f} TW")
    print(f"Pista: T/W {4*EMPUJE_AIRE_SL/W_TO:.2f} · despega a {V_DESPEGUE*3.6:.0f} km/h · carrera {CARRERA:,.0f} m · H2 {H2_FLUJO_SL:.0f} kg/s · T/W Marte {4*EMPUJE_COHETE/((NAVE+MARTE_PROP)*3.71):.2f}")
    print(f"Marte: {MARTE_PROP/1e3:.0f} t LOX/LH2 ({MARTE_LOX/1e3:.0f}+{MARTE_LH2/1e3:.0f})")
    d = DIS
    print(f"Crucero diseño: ve {d['ve']/1e3:,.0f} km/s · m0 {d['m0']/1e3:,.0f} t · prop {d['prop']/1e3:.0f} t (núcleos {COMB_CRUCERO/1e3:.0f} t, hielo {AGUA_CRUCERO/1e3:.0f} t) · quemado {d['quemado']/1e3:.0f} t · P {d['p0']/1e12:.1f}→{d['p1']/1e12:.1f} TW")
    for r in CASOS_R:
        print(f"  {r['nombre'][:28]:28s} {r['d_mkm']:5.0f} Mkm  a={r['a']:.2f} g  {r['dias']:.1f} d (IMA {r['ima_dias']:.1f})  ve={r['ve']:,.0f}  prop={r['prop_t']:.0f} t  P0={r['p0']:.1f} TW")
    for k, v in PERLAS.items():
        print(f"  perla {k:9s}: F {v['empuje_mn']:.1f} MN, {v['chorro_tw']:.2f} TW chorro, {v['hz']} Hz, {v['e_pulso_gj']:.2f} GJ/pulso, núcleo {v['nucleo_mg']:.0f} mg, hielo {v['hielo_g']:.2f} g (Ø {v['diam_mm']:.0f} mm), neutrones {v['neutrones_gw']:.1f} GW")
    for dd in DOSIS:
        print("  dosis", dd["modo"], ", ".join(f"{f['km']:,} km: {f['mSv_h']:.3g} mSv/h" for f in dd["filas"]))
    print(f"Calor: radiadores {Q_RAD/1e6:.0f} MW = {PPM:.1f} ppm de la potencia de fusión")
    print("Popa:", ", ".join(f"{n} {v:.0f}" for n, v in POPA), f"· LH2 popa {POPA_LH2_M3:.0f} m³ · chaleco {volumenes['chaleco_agua_m3']:.0f} m³")
    print(f"Química: ve {VE_QUIMICO/1e3:.1f} km/s → razón de masas con ~{DIGITOS_QUIMICO:.0f} cifras")
