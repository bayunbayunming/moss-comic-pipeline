# -*- coding: utf-8 -*-
"""regen_patch —— 裁下来重画再贴回。MOSS 在这个栈上不会「无中生有」地 inpaint
（实测遮罩位置正确也不长东西），所以只能把那一块当独立小图生成，再羽化贴回原位。

用法:
  python regen_patch.py test/pair9.png --rect 40,900,620,1200 --prompt-file p.txt --out pair9_foot4 --seed 990401
生成尺寸自动取 16 的倍数，比例跟随 rect。
"""
import argparse, json, pathlib, time, urllib.request
from PIL import Image, ImageDraw, ImageFilter

BASE = pathlib.Path(__file__).parent
import comfy_config
COMFY = comfy_config.get("comfy_host")
OUTDIR = comfy_config.out_dir()


def snap16(v, lo=256, hi=1536):
    v = max(lo, min(hi, v))
    return int(round(v / 16) * 16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image"); ap.add_argument("--rect", required=True)
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--neg-file", default=None)
    ap.add_argument("--out", default="patch")
    ap.add_argument("--seed", type=int, default=990401)
    ap.add_argument("--feather", type=int, default=28)
    args = ap.parse_args()

    src = pathlib.Path(args.image).resolve()
    im = Image.open(src).convert("RGB")
    W, H = im.size
    x1, y1, x2, y2 = [int(v) for v in args.rect.split(",")]
    bw, bh = x2 - x1, y2 - y1
    gw = snap16(int(bw * 1.6)); gh = snap16(int(bh * 1.6))
    print("gen canvas %dx%d for rect %dx%d" % (gw, gh, bw, bh))

    pos = pathlib.Path(args.prompt_file).read_text(encoding="utf-8").strip()
    neg = pathlib.Path(args.neg_file).read_text(encoding="utf-8").strip() if args.neg_file else ""

    wf = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "moss_image_sft_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "moss_te_heretic_te_int8_convrot.safetensors", "type": "moss_image"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae_small.safetensors"}},
        "8": {"class_type": "EmptyLatentImage", "inputs": {"width": gw, "height": gh, "batch_size": 1}},
        "30": {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["3", 0]}},
    }
    mref, cref, nid = ["1", 0], ["2", 0], 10
    for name, s in [("EK's_Moss_AIO-POSE+NSFW-mk2-000014.safetensors", 0.8),
                    ("MOSS-Image-NSFW-Uncensored-LoRA-ComfyUI.safetensors", 0.7)]:
        nid += 1
        wf[str(nid)] = {"class_type": "LoraLoader", "inputs": {
            "model": mref, "clip": cref, "lora_name": name, "strength_model": s, "strength_clip": 0.0}}
        mref, cref = [str(nid), 0], [str(nid), 1]
    wf[str(nid + 1)] = {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": [str(nid), 0], "shift": 5.0}}
    ms = str(nid + 1)
    wf["6"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": cref, "text": pos}}
    wf["7"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": cref, "text": neg}}
    wf["9"] = {"class_type": "KSampler", "inputs": {
        "model": [ms, 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["8", 0],
        "seed": args.seed, "steps": 40, "cfg": 3.0, "sampler_name": "er_sde", "scheduler": "simple", "denoise": 1.0}}
    wf["31"] = {"class_type": "SaveImage", "inputs": {"images": ["30", 0], "filename_prefix": "custom/" + args.out}}

    req = urllib.request.Request(COMFY + "/prompt", data=json.dumps({"prompt": wf}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        pid = json.load(urllib.request.urlopen(req, timeout=120))["prompt_id"]
    except urllib.error.HTTPError as e:
        print("SUBMIT FAILED:", e.read().decode(errors="replace")[:1500]); raise SystemExit(1)

    t0 = time.time(); patch = None
    while time.time() - t0 < 900:
        time.sleep(5)
        h = json.load(urllib.request.urlopen(COMFY + "/history/" + pid, timeout=30))
        if pid in h:
            if h[pid].get("status", {}).get("status_str") == "success":
                patch = Image.open(sorted(OUTDIR.glob(args.out + "_*.png"))[-1]).convert("RGB")
                break
            print("FAILED", json.dumps(h[pid].get("status", {}), ensure_ascii=False)[:800]); raise SystemExit(1)

    if patch is None:
        raise SystemExit("timeout")

    patch = patch.resize((bw, bh), Image.LANCZOS)
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rectangle([args.feather, args.feather, bw - args.feather, bh - args.feather], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(args.feather / 1.6))

    out = im.copy()
    out.paste(patch, (x1, y1), mask)
    p = BASE / "test" / (args.out + ".png")
    out.save(p)
    print("ok %ss -> %s" % (int(time.time() - t0), p))


if __name__ == "__main__":
    main()
