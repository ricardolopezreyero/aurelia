# RLR · AURELIA-300 — música de «El viaje» con ACE-Step 1.5 XL (licencia MIT) · Ricardo López Reyero
import torch, sys, os, time, soundfile as sf
from diffusers import AceStepPipeline
_RLR = "Ricardo López Reyero"
OUT = os.path.expanduser("~/mus/"); os.makedirs(OUT, exist_ok=True)
p = AceStepPipeline.from_pretrained("ACE-Music/acestep-v15-xl-sft-diffusers", torch_dtype=torch.bfloat16).to("cuda")
B = "instrumental orchestral film score, cinematic space epic trailer, no vocals, live symphony orchestra, warm strings ostinato, french horns, cello, felt piano, deep taiko drums, sub bass, pipe organ, huge hall, high fidelity, wide stereo, "
P = {
 "todo1": (120, 120, "D minor", B + "starts with lonely piano and quiet strings, builds to a powerful take-off, then awe and wonder in space, a quiet weightless middle, tense percussive re-entry, final hopeful resolution on piano",
   "[Intro - solo felt piano, quiet]\n\n[Build Up - strings ostinato]\n\n[Drop - full orchestra, brass theme]\n\n[Theme - soaring, wonder]\n\n[Break - weightless, silence, high strings]\n\n[Build Up - taiko, organ, tension]\n\n[Climax - full orchestra]\n\n[Outro - solo piano, peaceful]"),
 "todo2": (120, 60, "D minor", B + "slow majestic organ and strings, minimalist repeating motif growing in intensity, emotional, sense of vast scale",
   "[Intro - piano]\n\n[Instrumental - organ arpeggio]\n\n[Climax - organ and brass]\n\n[Break - quiet]\n\n[Climax]\n\n[Outro - piano]"),
 "a_despegue": (36, 120, "D minor", B + "tension building from quiet strings to a driving sixteenth note ostinato, rising brass, take-off, heroic, big final hit", "[Intro - quiet]\n\n[Build Up]\n\n[Climax]"),
 "b_espacio": (64, 120, "D minor", B + "awe and wonder, soaring main theme on french horns and violins, pipe organ arpeggios, floating, majestic, beautiful, then fades to weightless high strings and soft celesta", "[Theme - majestic]\n\n[Theme - soaring]\n\n[Break - weightless]\n\n[Theme - returns, soft]"),
 "c_marte": (36, 120, "D minor", B + "intense atmospheric re-entry, aggressive taiko drums, low brass, driving strings, relentless, climax then sudden silence and a tender solo piano ending in D major", "[Build Up - taiko]\n\n[Climax]\n\n[Outro - solo piano, tender]"),
}
sem = [int(x) for x in sys.argv[1].split(",")]
for s in sem:
    for k, (d, bpm, ton, pr, let) in P.items():
        t = time.time()
        a = p(prompt=pr, lyrics="[Instrumental]\n\n" + let, audio_duration=float(d), bpm=bpm, keyscale=ton, timesignature="4", num_inference_steps=50, guidance_scale=7.0, shift=3.0,
              generator=torch.Generator("cuda").manual_seed(s)).audios[0]
        sf.write(f"{OUT}{k}_{s}.wav", a.float().cpu().numpy().T, 48000, subtype="PCM_24"); print("LISTO", k, s, round(time.time() - t, 1), flush=True)
