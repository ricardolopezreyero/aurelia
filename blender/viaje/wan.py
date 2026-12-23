# RLR · AURELIA-300 — interiores: de foto a clip con Wan 2.2 · Ricardo López Reyero
import json, os, sys, time, math
import torch
from PIL import Image
from diffusers import WanImageToVideoPipeline, UniPCMultistepScheduler
_RLR = "Ricardo López Reyero"
R = os.path.expanduser("~/aurelia/"); OUT = os.path.expanduser("~/int/"); os.makedirs(OUT, exist_ok=True)
D = json.load(open(R + "blender/viaje/interiores.json"))
ids = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] else [d["id"] for d in D]
SEM = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "18").split(",")]
W, H = (int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "1280x720").split("x"))
N = int(sys.argv[4]) if len(sys.argv) > 4 else 65
PASOS = int(sys.argv[5]) if len(sys.argv) > 5 else 40
p = WanImageToVideoPipeline.from_pretrained(os.path.expanduser("~/wan"), torch_dtype=torch.bfloat16)
p.vae.to(torch.float32)
p.scheduler = UniPCMultistepScheduler.from_config(p.scheduler.config, flow_shift=5.0)
p.enable_model_cpu_offload()
BASE_NEG = "low quality, blurry, jpeg artifacts, cartoon, oversaturated, "
for d in D:
    if d["id"] not in ids: continue
    im = Image.open(R + d["imagen"]).convert("RGB")
    a = W / H
    if im.width / im.height > a: w = int(im.height * a); im = im.crop(((im.width - w)//2, 0, (im.width - w)//2 + w, im.height))
    else: h = int(im.width / a); im = im.crop((0, (im.height - h)//2, im.width, (im.height - h)//2 + h))
    im = im.resize((W, H), Image.LANCZOS)
    for s in SEM:
        t = time.time(); c = f"{OUT}{d['id']}_{s}/"; os.makedirs(c, exist_ok=True)
        v = p(image=im, prompt=d["prompt"], negative_prompt=BASE_NEG + d["negativo"], height=H, width=W, num_frames=N,
              guidance_scale=3.5, guidance_scale_2=3.5, num_inference_steps=PASOS, generator=torch.Generator("cpu").manual_seed(s), output_type="pil").frames[0]
        for i, f in enumerate(v): f.save(f"{c}w_{i:04d}.png")
        print("LISTO", d["id"], s, len(v), round(time.time() - t), "s", flush=True)
