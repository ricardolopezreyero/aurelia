# RLR · AURELIA-300 — Jezero y la Luna para «El viaje» · Ricardo López Reyero
import json, os, numpy as np
from osgeo import gdal; gdal.UseExceptions(); gdal.SetConfigOption("GDAL_NUM_THREADS", "ALL_CPUS"); gdal.SetCacheMax(20 << 30)
from concurrent.futures import ThreadPoolExecutor
T = os.path.expanduser("~/aurelia/blender/viaje/tex/"); os.chdir(os.path.expanduser("~/tex"))
CX, CY, L = 4590881.0, 1093298.0, 27600.0     # el toque: piso del cráter, al sureste del delta
B = (CX - L/2, CY - L/2, CX + L/2, CY + L/2)
def rec(src, px, alg="bilinear", nd=None):
    n = int(L / px)
    d = gdal.Translate("", src, format="MEM", projWin=(B[0], B[3], B[2], B[1]), width=n, height=n, resampleAlg=alg)
    b = d.GetRasterBand(1); a = b.ReadAsArray(); return a, b.GetNoDataValue()
def dtm():
    a, na = rec("jez_ctx_dtm.tif", 2.5, "cubicspline"); a = np.where(a < -1e5, np.nan, a)
    h, nh = rec("jez_hi_dtm.tif", 2.5, "average"); h = np.where(h < -1e5, np.nan, h)
    ok = np.isfinite(h) & np.isfinite(a)
    des = np.nanmedian((h - a)[ok]); a = a + des
    m = np.where(np.isfinite(h), h, a); m = np.where(np.isfinite(m), m, np.nanmedian(m)).astype(np.float32)
    n = m.shape[0]; d = gdal.GetDriverByName("GTiff").Create(T + "jezero_altura.tif", n, n, 1, gdal.GDT_Float32, ["TILED=YES", "COMPRESS=DEFLATE", "PREDICTOR=3"])
    d.GetRasterBand(1).WriteArray(m); d = None
    json.dump({"lado_m": L, "min": float(m.min()), "max": float(m.max()), "fuente": "USGS/NASA Mars 2020 TRN, HiRISE 1 m y CTX 20 m", "_RLR": "Ricardo López Reyero"}, open(T + "jezero.json", "w"), ensure_ascii=False)
    return "dtm", n, float(m.min()), float(m.max()), float(des), float(np.isfinite(h).mean())
def orto():
    a, _ = rec("jez_ctx_orto.tif", 1.0, "cubic"); h, _ = rec("jez_hi_orto.tif", 1.0, "average")
    ok = (h > 0) & (a > 0); k = h[ok][::997].astype(float); c = a[ok][::997].astype(float)
    a2 = np.clip((a.astype(np.float32) - c.mean()) * k.std() / c.std() + k.mean(), 1, 255)
    m = np.where(h > 0, h, np.where(a > 0, a2, k.mean())).astype(np.uint8)
    n = m.shape[0]; d = gdal.GetDriverByName("GTiff").Create(T + "jezero_orto.tif", n, n, 1, gdal.GDT_Byte, ["TILED=YES", "COMPRESS=LZW"])
    d.GetRasterBand(1).WriteArray(m); d = None
    return "orto", n, float(k.mean()), float(k.std())
def luna():
    a = np.fromfile("ldem64.img", "<f4").reshape(11520, 23040) * 1000.0
    a = np.roll(a, 11520, axis=1)            # de 0–360° a −180–180°
    d = gdal.GetDriverByName("GTiff").Create(T + "luna_altura_16.tif", 23040, 11520, 1, gdal.GDT_Float32, ["TILED=YES", "COMPRESS=DEFLATE", "PREDICTOR=3"])
    d.GetRasterBand(1).WriteArray(a); d = None
    return "luna", float(a.min()), float(a.max())
with ThreadPoolExecutor(3) as ex:
    for f in [ex.submit(x) for x in (dtm, orto, luna)]: print(f.result(), flush=True)
