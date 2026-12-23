# RLR · AURELIA-300 — clip de Wan (16 cps, 720p) → 24 cps y mayor resolución · Ricardo López Reyero
# subir.py clip_semilla cuadros W H [escalas=1]
import sys, os, glob, torch, numpy as np
from PIL import Image
from spandrel import ModelLoader
c, n, W, H = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); _RLR = "Ricardo López Reyero"
R = os.path.expanduser("~/"); F = sorted(glob.glob(f"{R}int/{c}/w_*.png")); out = f"{R}fin/{c.rsplit('_',1)[0]}/"; os.makedirs(out, exist_ok=True)
film = torch.jit.load(R + "up/film.pt", map_location="cuda").eval().half()
esr = ModelLoader().load_from_file(R + "up/esr.safetensors").model.eval().half().cuda()
T = [torch.from_numpy(np.asarray(Image.open(f).convert("RGB"))).permute(2, 0, 1)[None].half().cuda() / 255 for f in F]
h, w = T[0].shape[2:]; ph, pw = (-h) % 64, (-w) % 64
P = lambda t: torch.nn.functional.pad(t, (0, pw, 0, ph), mode="replicate")
with torch.inference_mode():
    for i in range(n):
        x = i * (len(F) - 1) / (n - 1); a = min(int(x), len(F) - 2); k = x - a
        if k < .02: y = T[a]
        elif k > .98: y = T[a + 1]
        else: y = film(P(T[a]), P(T[a + 1]), torch.full((1, 1), k, device="cuda", dtype=torch.float16))[:, :, :h, :w].clamp(0, 1)
        g = esr(y).clamp(0, 1)
        g = torch.nn.functional.interpolate(g.float(), (H, W), mode="area" if g.shape[2] > H else "bicubic").clamp(0, 1)
        b = torch.nn.functional.interpolate(y.float(), (H, W), mode="bicubic", align_corners=False).clamp(0, 1)
        z = (.72 * g + .28 * b)[0].permute(1, 2, 0)      # conserva algo del grano original, menos «plástico»
        Image.fromarray((z.cpu().numpy() * 255 + .5).astype(np.uint8)).save(f"{out}c_{i+1:04d}.png", compress_level=1)
print("LISTO", c, n)
