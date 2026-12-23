# RLR · AURELIA-300 — nubes reales (NASA GIBS, VIIRS/SNPP, 23-oct-2022) · Ricardo López Reyero
import os, io, time, numpy as np, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image; Image.MAX_IMAGE_PIXELS = None
D = os.path.expanduser("~/gibs/t/"); os.makedirs(D, exist_ok=True); PX = 120; G = 15
def baja(a, dia='2022-10-23', suf=''):
    la, lo = a; f = f"{D}{la}_{lo}{suf}.jpg"
    if os.path.exists(f) and os.path.getsize(f) > 500: return f
    u = ("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=VIIRS_SNPP_CorrectedReflectance_TrueColor"
         f"&STYLES=&FORMAT=image/jpeg&CRS=EPSG:4326&BBOX={la-G},{lo},{la},{lo+G}&WIDTH={G*PX}&HEIGHT={G*PX}&TIME={dia}")
    for k in range(6):
        try:
            b = urllib.request.urlopen(u, timeout=90).read(); Image.open(io.BytesIO(b)).verify(); open(f, "wb").write(b); return f
        except Exception as e: err = e; time.sleep(2 + 3*k)
    print("FALLO", a, err, flush=True)
T = [(la, lo) for la in range(90, -90, -G) for lo in range(-180, 180, G)]
with ThreadPoolExecutor(8) as ex: list(ex.map(baja, T))
V = [(la, -180) for la in range(90, -90, -G)]
with ThreadPoolExecutor(8) as ex: list(ex.map(lambda a: baja(a, "2022-10-22", "_v"), V))      # víspera: así casa la línea de fecha
print("bajadas", len(os.listdir(D)), flush=True)
W, H = 360*PX, 180*PX; out = np.zeros((H, W), np.uint8)
base = Image.open(os.path.expanduser("~/tex/tierra_dia_21k.jpg")).convert("RGB")
def lee(f): return np.asarray(Image.open(f).convert("RGB"), np.float32).min(2) / 255
def una(a):
    la, lo = a; f = f"{D}{la}_{lo}.jpg"
    if not os.path.exists(f): return
    m = lee(f)
    if lo == -180 and os.path.exists(f"{D}{la}_{lo}_v.jpg"):
        k = np.clip(np.linspace(1.15, -.15, m.shape[1]), 0, 1); k = k*k*(3-2*k); m = lee(f"{D}{la}_{lo}_v.jpg")*k + m*(1-k)
    s = 60; x, y = (lo+180)*s, (90-la)*s
    b = np.asarray(base.crop((x, y, x+G*s, y+G*s)).resize((G*PX, G*PX), Image.BICUBIC), np.float32).min(2) / 255
    b = np.minimum(b, .55)
    crudo[(90-la)*PX:(90-la+G)*PX, (lo+180)*PX:(lo+180+G)*PX] = np.clip((m - b*.85 - .13) / (.90 - b*.6), 0, 1)
crudo = np.zeros((H, W), np.float16)
base.load()
with ThreadPoolExecutor(4) as ex: list(ex.map(una, T))
# Reflejo del Sol en el mar: mancha lisa y ancha. Se resta el fondo local donde es bajo.
R = 60; ch = crudo.reshape(H//R, R, W//R, R).astype(np.float32).transpose(0, 2, 1, 3).reshape(H//R, W//R, -1)
q = np.percentile(ch, 12, axis=2); q = np.where(q > .42, 0, np.minimum(q, .32))
from scipy.ndimage import gaussian_filter
lat = np.abs(np.linspace(90, -90, H//R))[:, None]; q = gaussian_filter(q * (lat < 40), 1.6, mode=("nearest", "wrap"))
fondo = np.asarray(Image.fromarray(q.astype(np.float32)).resize((W, H), Image.BICUBIC))
def fila(i):
    j = slice(i, min(H, i + 900)); c = np.clip((crudo[j].astype(np.float32) - fondo[j]*1.1) / (1 - fondo[j]), 0, 1)
    out[j] = (np.clip(c ** .92, 0, 1) * 255).astype(np.uint8)
with ThreadPoolExecutor(6) as ex: list(ex.map(fila, range(0, H, 900)))
im = Image.fromarray(out); im.save(os.path.expanduser("~/aurelia/blender/viaje/tex/tierra_nubes_8k.jpg"), quality=93)
im.resize((2400, 1200), Image.BOX).save(os.path.expanduser("~/gibs/nubes_vista.jpg")); print("LISTO", W, H, flush=True)
