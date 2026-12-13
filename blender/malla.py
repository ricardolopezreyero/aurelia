# RLR · AURELIA-300 — malla del casco a partir de forma.py · Ricardo López Reyero
# Devuelve arreglos numpy (vértices, caras, uv, atributos) para Blender o para la web.
import numpy as np
import forma as F

_RLR = "Ricardo López Reyero"


def filas_y(n_lado):
    """Filas de envergadura: densas en el eje (aguja) y en la punta (borde redondo);
    incluye exactamente la charnela de los winglets."""
    v = np.linspace(0, 1, n_lado + 1)
    y = F.SEMI * (0.35 * v + 0.65 * (0.5 - 0.5 * np.cos(np.pi * v)))
    y[-1] = F.SEMI - 0.004
    k = int(np.argmin(np.abs(y - F.WINGLET_Y)))
    y[k] = F.WINGLET_Y
    # fila exacta en el extremo de la ranura del IMA: el canal mide 40 m, no 39.3
    d = np.abs(y - F.RANURA["semi"]); d[k] = 1e9
    y[int(np.argmin(d))] = F.RANURA["semi"]
    lado = y[1:]
    return np.concatenate([-lado[::-1], [0.0], lado])


def columnas_u(n):
    v = np.linspace(0, 1, n + 1)
    return 0.72 * (1 - np.cos(np.pi * v / 2)) + 0.28 * v ** 2


def construir(n_lado=220, n_u=520):
    ys = filas_y(n_lado)
    us = columnas_u(n_u)
    ny, nu = len(ys), len(us)
    sle = np.maximum(F.s_le(ys), F.GEMA)
    ste = F.s_te(ys)
    SS = sle[:, None] + us[None, :] * (ste - sle)[:, None]
    YY = np.repeat(ys[:, None], nu, axis=1)
    ZT = F.superficie(SS, YY, True)
    ZB = F.superficie(SS, YY, False)
    libre = sle > F.GEMA + 1e-6
    ZT[libre, 0] = ZB[libre, 0]
    return dict(ys=ys, us=us, S=SS, Y=YY, ZT=ZT, ZB=ZB)


def perfil_ranura(y, zt, zb):
    """Alto y centro de la ranura del IMA en el borde de salida (mismo perfil en
    render, web e impresión): más alta al centro, se afina hacia los extremos."""
    h = zt - zb
    e = np.abs(y) / F.RANURA["semi"]
    alto = h * (0.30 + 0.06 * (1 - e)) * (1 - 0.15 * e ** 6)
    zc = zb + h * 0.47
    return zc - alto / 2, zc + alto / 2


def a_blender(g, filas=None, ranura=0.0, punta=None):
    """Arma vértices y caras de una franja de filas [i0, i1] (incluidas).
    Arriba y abajo comparten el borde de ataque donde el espesor es cero.
    El borde de salida va con vértices propios (arista viva). Con ranura > 0 el
    borde de salida lleva el canal del IMA hundido esa profundidad (labios, techo,
    fondo y piso); punta = 'ini' | 'fin' cierra la fila exterior de la punta del ala."""
    S, Y, ZT, ZB = g["S"], g["Y"], g["ZT"], g["ZB"]
    ny, nu = S.shape
    i0, i1 = (0, ny - 1) if filas is None else filas
    nr = i1 - i0 + 1
    X = 60.0 - S[i0:i1 + 1]
    Yv = Y[i0:i1 + 1]
    top = np.stack([X, Yv, ZT[i0:i1 + 1]], -1).reshape(-1, 3)
    bot = np.stack([X, Yv, ZB[i0:i1 + 1]], -1).reshape(-1, 3)
    verts = [top, bot]
    idx_t = np.arange(nr * nu).reshape(nr, nu)
    idx_b = idx_t + nr * nu
    libre = (60.0 - X[:, 0]) > F.GEMA + 1e-6
    idx_b = idx_b.copy()
    idx_b[libre, 0] = idx_t[libre, 0]
    caras, tipos = [], []
    for r in range(nr - 1):
        a, b = idx_t[r, :-1], idx_t[r, 1:]
        c, d = idx_t[r + 1, 1:], idx_t[r + 1, :-1]
        caras += np.stack([a, d, c, b], -1).tolist(); tipos += [1] * (nu - 1)
        a, b = idx_b[r, :-1], idx_b[r, 1:]
        c, d = idx_b[r + 1, 1:], idx_b[r + 1, :-1]
        caras += np.stack([a, b, c, d], -1).tolist(); tipos += [0] * (nu - 1)
    # borde de salida: vértices duplicados (arista viva)
    te_t = top.reshape(nr, nu, 3)[:, -1]
    te_b = bot.reshape(nr, nu, 3)[:, -1]
    base = 2 * nr * nu
    verts += [te_t, te_b]
    it = base + np.arange(nr)
    ib = base + nr + np.arange(nr)
    n = base + 2 * nr
    ys = Yv[:, 0]
    en = (np.abs(ys) <= F.RANURA["semi"]) if ranura > 0 else np.zeros(nr, bool)
    U = -np.ones(nr, int); D = U.copy(); Ui = U.copy(); Di = U.copy()
    extra = []
    for r in np.nonzero(en)[0]:
        x, y = te_t[r, 0], te_t[r, 1]
        zd, zu = perfil_ranura(y, te_t[r, 2], te_b[r, 2])
        extra += [(x, y, zu), (x, y, zd), (x + ranura, y, zu - 0.02), (x + ranura, y, zd + 0.02)]
        U[r], D[r], Ui[r], Di[r] = n, n + 1, n + 2, n + 3
        n += 4
    if extra:
        verts.append(np.array(extra))
    for r in range(nr - 1):
        a, b = en[r], en[r + 1]
        if a and b:
            perfil = [(it[r], it[r + 1]), (U[r], U[r + 1]), (Ui[r], Ui[r + 1]),
                      (Di[r], Di[r + 1]), (D[r], D[r + 1]), (ib[r], ib[r + 1])]
            for k in range(len(perfil) - 1):
                p, q = perfil[k], perfil[k + 1]
                caras.append([p[0], p[1], q[1], q[0]]); tipos.append(3 if k == 2 else 2)
        elif b:      # entra a la ranura: polígono de transición + tapa
            caras.append([it[r], it[r + 1], U[r + 1], D[r + 1], ib[r + 1], ib[r]]); tipos.append(2)
            caras.append([U[r + 1], Ui[r + 1], Di[r + 1], D[r + 1]]); tipos.append(2)
        elif a:      # sale de la ranura
            caras.append([it[r], it[r + 1], ib[r + 1], ib[r], D[r], U[r]]); tipos.append(2)
            caras.append([D[r], Di[r], Ui[r], U[r]]); tipos.append(2)
        else:
            caras.append([it[r], it[r + 1], ib[r + 1], ib[r]]); tipos.append(2)
    # punta del ala: cierra la fila exterior (arriba con abajo)
    if punta:
        r = 0 if punta == "ini" else nr - 1
        sgn_ = 1.0 if ys[r] > 0 else -1.0
        T_ = top.reshape(nr, nu, 3)[r]; B_ = bot.reshape(nr, nu, 3)[r]
        mid = (T_ + B_) / 2
        mid[:, 1] += sgn_ * 0.5 * (T_[:, 2] - B_[:, 2])     # canto redondo: sobresale medio espesor
        im = n + np.arange(nu)
        verts.append(mid); n += nu
        tira = []
        for j in range(nu - 1):
            for f in ([idx_t[r, j], idx_t[r, j + 1], im[j + 1], im[j]], [im[j], im[j + 1], idx_b[r, j + 1], idx_b[r, j]]):
                g2 = []
                for v in f:
                    if v not in g2:
                        g2.append(int(v))
                if len(g2) >= 3:
                    tira.append(g2)
        V0 = np.concatenate(verts)
        sgn = 1.0 if ys[r] > 0 else -1.0
        f = tira[len(tira) // 2]
        nrm = np.cross(V0[f[1]] - V0[f[0]], V0[f[2]] - V0[f[0]])
        if nrm[1] * sgn < 0:
            tira = [t[::-1] for t in tira]
        caras += tira; tipos += [2] * len(tira)
    V = np.concatenate(verts)
    usados = np.unique(np.concatenate([np.asarray(c) for c in caras]))
    remap = -np.ones(len(V), int); remap[usados] = np.arange(len(usados))
    V = V[usados]
    Fc = [[int(remap[v]) for v in c] for c in caras]
    T = np.asarray(tipos)
    s_all = 60.0 - V[:, 0]
    UV = np.stack([s_all / F.LARGO, (V[:, 1] + F.SEMI) / (2 * F.SEMI)], -1)
    return V, Fc, T, UV


def soldar_borde(V, Fc, tol=1e-5):
    """Une vértices repetidos (borde de ataque) y limpia caras degeneradas."""
    key = np.round(V / tol).astype(np.int64)
    uniq, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    V2 = V[idx]
    F2 = inv[Fc]
    out, keep = [], []
    for k, f in enumerate(F2):
        g = []
        for v in f:
            if not g or g[-1] != v:
                g.append(int(v))
        if len(g) > 1 and g[0] == g[-1]:
            g.pop()
        if len(g) >= 3:
            out.append(g); keep.append(k)
    return V2, out, np.array(keep)
