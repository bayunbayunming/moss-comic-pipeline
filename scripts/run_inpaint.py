# -*- coding: utf-8 -*-
"""run_inpaint —— 手画遮罩的局部重绘。TulutFootDetailer 只能修「已经检测到的脚」，
检测不到就原样返回（实测 0 像素差异）；要凭空补出脚，必须自己给遮罩。

用法:
  python run_inpaint.py pair9.png --rect 380,980,720,1150 --prompt-file p.txt --out pair9_foot2 --denoise 0.65
"""
import argparse, json, pathlib, time, urllib.request
from PIL import Image, ImageDraw

BASE = pathlib.Path(__file__).parent
import comfy_config
COMFY = comfy_config.get("comfy_host")
CIN = pathlib.Path(comfy_config.get("comfy_input"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--rect", default=None, help="x1,y1,x2,y2 像素（与 --mask-file 二选一）")
    ap.add_argument("--mask-file", default=None, help="现成的遮罩图（白=重绘区），优先于 --rect")
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--neg-file", default=None)
    ap.add_argument("--out", default="inpaint")
    ap.add_argument("--seed", type=int, default=990101)
    ap.add_argument("--denoise", type=float, default=0.65)
    ap.add_argument("--grow", type=int, default=24)
    ap.add_argument("--mode", default="latent", choices=["latent", "inpaint"],
                    help="latent = VAEEncode+SetLatentNoiseMask（默认，实测这栈只吃这条）; inpaint = VAEEncodeForInpaint")
    args = ap.parse_args()

    src = pathlib.Path(args.image).resolve()
    im = Image.open(src).convert("RGB")
    W, H = im.size

    if args.mask_file:
        mimg = Image.open(pathlib.Path(args.mask_file)).convert("L")
        if mimg.size != (W, H):
            mimg = mimg.resize((W, H), Image.NEAREST)
        mp = CIN / (args.out + "_mask.png")
        mimg.convert("RGB").save(mp)
    else:
        x1, y1, x2, y2 = [int(v) for v in args.rect.split(",")]
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).rectangle([x1, y1, x2, y2], fill=255)
        mp = CIN / (args.out + "_mask.png")
        mask.convert("RGB").save(mp)

    ip = CIN / (args.out + "_src.png")
    im.save(ip)

    pos = pathlib.Path(args.prompt_file).read_text(encoding="utf-8").strip()
    neg = pathlib.Path(args.neg_file).read_text(encoding="utf-8").strip() if args.neg_file else ""

    wf = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "moss_image_sft_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "moss_te_heretic_te_int8_convrot.safetensors", "type": "moss_image"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae_small.safetensors"}},
        "40": {"class_type": "LoadImage", "inputs": {"image": ip.name}},
        "42": {"class_type": "LoadImage", "inputs": {"image": mp.name}},
        "43": {"class_type": "ImageToMask", "inputs": {"image": ["42", 0], "channel": "red"}},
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
    if args.mode == "inpaint":
        wf["44"] = {"class_type": "VAEEncodeForInpaint", "inputs": {
            "pixels": ["40", 0], "vae": ["3", 0], "mask": ["43", 0], "grow_mask_by": args.grow}}
    else:
        # 经典路线：整图编码成 latent，再用 SetLatentNoiseMask 只让遮罩区重新采样
        wf["45"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["40", 0], "vae": ["3", 0]}}
        wf["44"] = {"class_type": "SetLatentNoiseMask", "inputs": {"samples": ["45", 0], "mask": ["43", 0]}}
    wf["9"] = {"class_type": "KSampler", "inputs": {
        "model": [ms, 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["44", 0],
        "seed": args.seed, "steps": 40, "cfg": 3.0, "sampler_name": "er_sde", "scheduler": "simple",
        "denoise": args.denoise}}
    wf["30"] = {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["3", 0]}}
    wf["31"] = {"class_type": "SaveImage", "inputs": {"images": ["30", 0], "filename_prefix": "custom/" + args.out}}

    OUT = comfy_config.out_dir()
    req = urllib.request.Request(COMFY + "/prompt", data=json.dumps({"prompt": wf}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        pid = json.load(urllib.request.urlopen(req, timeout=120))["prompt_id"]
    except urllib.error.HTTPError as e:
        print("SUBMIT FAILED:", e.read().decode(errors="replace")[:2000])
        raise SystemExit(1)

    t0 = time.time()
    while time.time() - t0 < 900:
        time.sleep(5)
        h = json.load(urllib.request.urlopen(COMFY + "/history/" + pid, timeout=30))
        if pid in h:
            st = h[pid].get("status", {}).get("status_str")
            if st == "success":
                f = sorted(OUT.glob(args.out + "_*.png"))[-1]
                out = BASE / "test" / (args.out + ".png")
                Image.open(f).convert("RGB").save(out)
                print("ok %ss -> %s" % (int(time.time() - t0), out))
                return
            print("FAILED", st, json.dumps(h[pid].get("status", {}), ensure_ascii=False)[:1200])
            raise SystemExit(1)
    raise SystemExit("timeout")


if __name__ == "__main__":
    main()
