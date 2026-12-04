# -*- coding: utf-8 -*-
"""run_prompt —— 从文本文件读一页提示词跑单张（POS/NEG 两段）。

文本格式：
    [POS]
    ...正向...
    [NEG]
    ...负面...

两种用法：

1) 旧行为（存到 test/<tag>.png，文件名是 ASCII）
    python run_prompt.py prompts_custom/cage_dog.txt --seed 880001 [--stack nsfw|aio|lineart]

2) 归档模式（按《命名方案》落到中文三层目录，参数写进元数据）
    python run_prompt.py prompts_custom/xxx.txt --seed 771103 --stack aio --no-screen \
        --book "纳西妲温室" --page "p01_捧花微笑" --test "t01_初试_两格斜分" --name "闭眼捧花"

   归档结构：
        归档/<本子>/<页>/<测试>/01_<图名>.png
                                01_<图名>.json      sidecar（这一张的参数）
                                元数据.json          这次测试共用的参数 + 全部图
                                提示词.txt           本次跑的提示词留档
"""
import argparse
import datetime
import json
import pathlib
import re
import shutil
import sys
import time
import urllib.request

from PIL import Image, PngImagePlugin

BASE = pathlib.Path(__file__).parent
sys.path.insert(0, str(BASE))
from bw_screen import screen  # noqa: E402  同目录，不再跨项目
import comfy_config  # noqa: E402

COMFY = comfy_config.get("comfy_host")

STACKS = {
    "nsfw": [("MOSS-Image-NSFW-Uncensored-LoRA-ComfyUI.safetensors", 0.7)],
    "aio": [("EK's_Moss_AIO-POSE+NSFW-mk2-000014.safetensors", 0.8),
            ("MOSS-Image-NSFW-Uncensored-LoRA-ComfyUI.safetensors", 0.7)],
    "lineart": [("moss_Lineart.safetensors", 1.0),
                ("MOSS-Image-NSFW-Uncensored-LoRA-ComfyUI.safetensors", 0.7)],
}

# Windows 文件名非法字符
BAD_CHARS = re.compile(r'[\\/:*?"<>|]')


def safe_name(s: str, maxlen: int = 20) -> str:
    """把用户给的中文名清洗成合法文件名：去非法字符、截长。"""
    s = BAD_CHARS.sub("_", (s or "").strip())
    s = s.strip(" .")            # Windows 不容许结尾的空格和点
    return s[:maxlen] or "未命名"


def next_index(folder: pathlib.Path) -> int:
    """扫该文件夹里已有的 `NN_xxx.png`，返回下一个空闲两位序号。"""
    n = 0
    if folder.exists():
        for p in folder.glob("*.png"):
            m = re.match(r"^(\d+)_", p.name)
            if m:
                n = max(n, int(m.group(1)))
    return n + 1


OUT_ROOT = comfy_config.out_root(BASE)


def pick_output(entry, out_dir, tag):
    """从 /history/<pid> 里取出这次实际写入的文件路径。

    history 的 outputs 形如：
        {"31": {"images": [{"filename": "xxx_00007_.png",
                            "subfolder": "custom", "type": "output"}]}}
    优先取 type=="output" 的那张；拿不到再退回按 tag 排序（并打一行警告）。
    """
    try:
        imgs = []
        for node in (entry.get("outputs") or {}).values():
            for im in (node.get("images") or []):
                if im.get("type") == "output" and im.get("filename"):
                    imgs.append(im)
        if imgs:
            im = imgs[-1]
            sub = im.get("subfolder") or ""
            p = OUT_ROOT / sub / im["filename"] if sub else OUT_ROOT / im["filename"]
            if p.exists():
                return p
            # 路径算错时，退回按文件名在 out_dir 里找
            q = out_dir / im["filename"]
            if q.exists():
                return q
            print("注意：history 说写了 %s，但在磁盘上没找到" % im["filename"])
    except Exception as e:
        print("注意：读 history.outputs 失败（%s），退回按文件名猜" % e)

    files = sorted(out_dir.glob(tag + "_*.png"))
    if files:
        print("警告：没拿到 history 里的真实文件名，按排序取 %s —— 可能是旧图，请核对" % files[-1].name)
        return files[-1]
    return None


def parse(path):
    txt = path.read_text(encoding="utf-8")
    pos = neg = ""
    m = re.search(r"\[POS\](.*?)(?:\[NEG\](.*))?$", txt, re.S)
    if m:
        pos = m.group(1).strip()
        neg = (m.group(2) or "").strip()
    return pos, neg


def archive(src_png: pathlib.Path, args, prompt_file: pathlib.Path,
            lora_list, black, mid, elapsed) -> pathlib.Path:
    """把 ComfyUI 出来的 ASCII 临时图落成中文归档结构，并写元数据。

    为什么要「先存 ASCII 再改名」：ComfyUI 的 SaveImage 用中文 prefix 有编码风险，
    所以流程是 —— 模型存 tmp 名 → 这里改名 + 移动到中文目录。
    """
    root = pathlib.Path(args.outroot)
    target = root / safe_name(args.book, 24) / safe_name(args.page, 24) / safe_name(args.test, 24)
    if target.exists():
        print("注意：%s 已存在，序号接着往后编" % target)
    target.mkdir(parents=True, exist_ok=True)

    idx = next_index(target)
    fname = "%02d_%s.png" % (idx, safe_name(args.name))
    dst = target / fname

    # 1) 写 PNG 之前先补 tEXt 标签（这样即使 sidecar 丢了也能查回来）
    meta = PngImagePlugin.PngInfo()
    meta.add_text("book", args.book or "")
    meta.add_text("page", args.page or "")
    meta.add_text("test", args.test or "")
    meta.add_text("seed", str(args.seed))
    meta.add_text("prompt_file", prompt_file.name)
    Image.open(src_png).convert("RGB").save(dst, pnginfo=meta)

    # 2) 这一张的 sidecar
    entry = {
        "文件": fname,
        "seed": args.seed,
        "耗时秒": elapsed,
        "黑占比": round(black, 2),
        "灰占比": round(mid, 2),
    }
    (target / (dst.stem + ".json")).write_text(
        json.dumps(entry, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3) 测试级的 元数据.json（已存在就追加）
    mpath = target / "元数据.json"
    if mpath.exists():
        data = json.loads(mpath.read_text(encoding="utf-8"))
    else:
        data = {
            "本子": args.book,
            "页": args.page,
            "测试": args.test,
            "创建时间": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "提示词文件": "提示词.txt",
            "模型": {
                "unet": "moss_image_sft_int8_convrot.safetensors",
                "clip": "moss_te_heretic_te_int8_convrot.safetensors",
                "clip_type": "moss_image",
                "vae": "flux2-vae_small.safetensors",
            },
            "LoRA": lora_list,
            "采样": {"sampler": "er_sde", "scheduler": "simple",
                     "steps": 40, "cfg": 3.0, "shift": 5.0},
            "尺寸": "1024x1536",
            "网点": not args.no_screen,
            "图": [],
        }
    data["图"].append(entry)
    data["更新时间"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    mpath.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    # 4) 提示词留档（每次覆盖成最新的那份，够用且不占地方）
    shutil.copyfile(prompt_file, target / "提示词.txt")

    print("归档 -> %s" % dst)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--seed", type=int, default=880001)
    ap.add_argument("--stack", default="nsfw")
    ap.add_argument("--tag", default=None, help="旧模式用的 ASCII 前缀；归档模式可忽略")
    ap.add_argument("--no-screen", action="store_true")
    ap.add_argument("--color", action="store_true", help="保留彩色，不转灰度")
    # ---- 归档模式四个参数，给齐才启用 ----
    ap.add_argument("--book", default=None, help="本子简称，如「纳西妲温室」")
    ap.add_argument("--page", default=None, help="页文件夹，如「p01_捧花微笑」")
    ap.add_argument("--test", default=None, help="本次测试名，如「t01_初试_两格斜分」")
    ap.add_argument("--name", default=None, help="这张图的特征名，如「闭眼捧花」")
    ap.add_argument("--outroot", default=str(BASE / "归档"), help="归档根目录")
    args = ap.parse_args()

    archived = all([args.book, args.page, args.test, args.name])

    src = pathlib.Path(args.file)
    pos, neg = parse(src)
    # ComfyUI 侧一律用 ASCII 前缀（tag），中文名在归档阶段才加上
    tag = args.tag or (re.sub(r"[^0-9A-Za-z_.-]", "", src.stem) or "run") + "_%d" % args.seed
    print("file=%s pos_words=%d neg_items=%d stack=%s%s" % (
        src.name, len(pos.split()), len([x for x in neg.split(",") if x.strip()]),
        args.stack, "  归档模式" if archived else ""))

    wf = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "moss_image_sft_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "moss_te_heretic_te_int8_convrot.safetensors", "type": "moss_image"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae_small.safetensors"}},
        "8": {"class_type": "EmptyLatentImage", "inputs": {"width": 1024, "height": 1536, "batch_size": 1}},
        "30": {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["3", 0]}},
    }
    mref, cref, nid = ["1", 0], ["2", 0], 10
    lora_list = []
    for name, s in STACKS[args.stack]:
        nid += 1
        wf[str(nid)] = {"class_type": "LoraLoader", "inputs": {
            "model": mref, "clip": cref, "lora_name": name, "strength_model": s, "strength_clip": 0.0}}
        mref, cref = [str(nid), 0], [str(nid), 1]
        lora_list.append({"file": name, "strength": s, "strength_clip": 0})
    wf[str(nid + 1)] = {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": [str(nid), 0], "shift": 5.0}}
    wf["6"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": cref, "text": pos}}
    wf["7"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": cref, "text": neg}}
    wf["9"] = {"class_type": "KSampler", "inputs": {
        "model": [str(nid + 1), 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["8", 0],
        "seed": args.seed, "steps": 40, "cfg": 3.0, "sampler_name": "er_sde", "scheduler": "simple", "denoise": 1.0}}
    wf["31"] = {"class_type": "SaveImage", "inputs": {"images": ["30", 0], "filename_prefix": "custom/" + tag}}

    OUT = comfy_config.out_dir(BASE)
    OUT.mkdir(parents=True, exist_ok=True)
    DST = BASE / "test"
    DST.mkdir(exist_ok=True)

    req = urllib.request.Request(COMFY + "/prompt", data=json.dumps({"prompt": wf}).encode(),
                                 headers={"Content-Type": "application/json"})
    pid = json.load(urllib.request.urlopen(req, timeout=120))["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < 900:
        time.sleep(5)
        h = json.load(urllib.request.urlopen(COMFY + "/history/" + pid, timeout=30))
        if pid in h:
            st = h[pid].get("status", {}).get("status_str")
            # 从 history.outputs 里取「这次真的写了哪个文件」，不再按文件名排序猜。
            # 为什么不猜：SaveImage 的编号是「目录现存最大号+1」，重启/删文件/并发都会让它重来，
            # 新的 _00001_ 字典序排在旧的 _00010_ 前面，sorted()[-1] 就会拿到旧图（静默交旧图）。
            src_path = pick_output(h[pid], OUT, tag)
            if src_path and st == "success":
                elapsed = int(time.time() - t0)
                src_img = Image.open(src_path).convert("RGB")
                if args.color:
                    im = src_img
                    black = mid = 0.0
                else:
                    im = src_img.convert("L")
                    px = list(im.getdata())
                    tot = len(px)
                    black = 100 * sum(1 for v in px if v < 40) / tot
                    mid = 100 * sum(1 for v in px if 40 <= v <= 200) / tot
                    im = im.convert("RGB")

                if archived:
                    dst = archive(src_path, args, src, lora_list, black, mid, elapsed)
                else:
                    dst = DST / (tag + ".png")
                    im.save(dst)

                print("ok %ss black=%.1f mid=%.1f -> %s" % (elapsed, black, mid, dst))

                if not args.no_screen:
                    bw = screen(dst)
                    bwp = dst.with_name(dst.stem + "_bw.png")
                    bw.save(bwp)
                    q = list(bw.getdata())
                    print("bw black=%.1f%% -> %s" % (100 * sum(1 for v in q if v == 0) / len(q), bwp))
                return
            if st and st != "success":
                raise SystemExit("failed: " + str(st))
    raise SystemExit("timeout")


if __name__ == "__main__":
    main()

