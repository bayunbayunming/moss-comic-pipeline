# -*- coding: utf-8 -*-
"""run_img2img —— 整张图当底 + 原提示词，图生图重采样。
不是裁块、不是 inpaint：模型能看到完整场景，低 denoise 下只重排细节，脚有机会被补出来。

用法:
  python run_img2img.py pair9.png prompts_custom/hutao_furina_pair9.txt --out pair9_i2i --denoise 0.45 --seed 880801
"""
import argparse, json, pathlib, re, time, urllib.request
from PIL import Image

BASE = pathlib.Path(__file__).parent
import comfy_config
COMFY = comfy_config.get("comfy_host")
CIN = pathlib.Path(comfy_config.get("comfy_input"))
OUTDIR = comfy_config.out_dir()


def parse(path):
    txt = pathlib.Path(path).read_text(encoding="utf-8")
    m = re.search(r"\[POS\](.*?)(?:\[NEG\](.*))?$", txt, re.S)
    return (m.group(1).strip(), (m.group(2) or "").strip()) if m else (txt.strip(), "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("prompt_file")
    ap.add_argument("--out", default="i2i")
    ap.add_argument("--denoise", type=float, default=0.45)
    ap.add_argument("--seed", type=int, default=880801)
    args = ap.parse_args()

    src = pathlib.Path(args.image).resolve()
    CIN.mkdir(parents=True, exist_ok=True)
    inp = CIN / ("i2i_" + src.name)
    Image.open(src).convert("RGB").save(inp)

    pos, neg = parse(args.prompt_file)

    wf = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "moss_image_sft_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "moss_te_heretic_te_int8_convrot.safetensors", "type": "moss_image"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae_small.safetensors"}},
        "40": {"class_type": "LoadImage", "inputs": {"image": inp.name}},
        "41": {"class_type": "VAEEncode", "inputs": {"pixels": ["40", 0], "vae": ["3", 0]}},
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
        "model": [ms, 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["41", 0],
        "seed": args.seed, "steps": 40, "cfg": 3.0, "sampler_name": "er_sde", "scheduler": "simple",
        "denoise": args.denoise}}
    wf["31"] = {"class_type": "SaveImage", "inputs": {"images": ["30", 0], "filename_prefix": "custom/" + args.out}}

    req = urllib.request.Request(COMFY + "/prompt", data=json.dumps({"prompt": wf}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        pid = json.load(urllib.request.urlopen(req, timeout=120))["prompt_id"]
    except urllib.error.HTTPError as e:
        print("SUBMIT FAILED:", e.read().decode(errors="replace")[:1500]); raise SystemExit(1)

    t0 = time.time()
    while time.time() - t0 < 900:
        time.sleep(5)
        h = json.load(urllib.request.urlopen(COMFY + "/history/" + pid, timeout=30))
        if pid in h:
            if h[pid].get("status", {}).get("status_str") == "success":
                f = sorted(OUTDIR.glob(args.out + "_*.png"))[-1]
                p = BASE / "test" / (args.out + ".png")
                Image.open(f).convert("RGB").save(p)
                print("ok %ss denoise=%.2f -> %s" % (int(time.time() - t0), args.denoise, p))
                return
            print("FAILED", json.dumps(h[pid].get("status", {}), ensure_ascii=False)[:900]); raise SystemExit(1)
    raise SystemExit("timeout")


if __name__ == "__main__":
    main()
