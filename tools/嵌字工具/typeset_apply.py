# -*- coding: utf-8 -*-
"""typeset_apply —— 按嵌字任务单把字落到图上（agent 侧执行）。

配合 typeset_editor.html 使用：
    1. 在工具里「划区交给我」模式画框、填台词，导出「嵌字任务单.json」
    2. 把底图和任务单放到一起，跑：
       python typeset_apply.py 嵌字任务单.json --image 底图.png -o 出图.png

任务单格式（typeset-job/1）：
{
  "schema": "typeset-job/1",
  "image": "底图.png",
  "width": 1024, "height": 1536,
  "fontDir": "…/_fonts",
  "boxes": [
    {"id":1, "text":"别看那里", "bbox":[x1,y1,x2,y2],
     "font":"ZCOOLKuaiLe-Regular.ttf", "size":46, "lineGap":1.08, "stroke":2,
     "vertical":true, "bubble":"none|round|ellipse|burst", "rotate":0,
     "fill":"white|black", "align":"center|left"}
  ]
}

设计要点：
- 竖排 = 一字一行（日式气泡）
- 描边 = 在字周围画一圈反向色，保证压在任何背景上都读得清
- 气泡先画底，再压字
- 旋转围绕框中心
"""
import argparse
import json
import math
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

BASE = pathlib.Path(__file__).parent
def _resolve_font_dir():
    """字体目录：环境变量 > settings.json > 同级的 fonts/ 或 _fonts/ > 本机旧路径。"""
    import os
    env = os.environ.get("MOSS_FONT_DIR")
    if env:
        return pathlib.Path(env)
    here = pathlib.Path(__file__).resolve().parent
    for cand in (here, here.parent):
        f = cand / "settings.json"
        if f.exists():
            try:
                import json as _json
                v = _json.loads(f.read_text(encoding="utf-8-sig")).get("font_dir")
                if v:
                    p = pathlib.Path(v)
                    return p if p.is_absolute() else (cand / p)
            except Exception:
                pass
    for cand in (here / "fonts", here.parent / "fonts", here / "_fonts", here.parent / "_fonts"):
        if cand.exists():
            return cand
    return here / "fonts"


DEFAULT_FONT_DIR = _resolve_font_dir()
SYSTEM_FONTS = {
    "msyh": r"C:\Windows\Fonts\msyh.ttc",
    "simhei": r"C:\Windows\Fonts\simhei.ttf",
    "simsun": r"C:\Windows\Fonts\simsun.ttc",
    "kaiti": r"C:\Windows\Fonts\simkai.ttf",
}


def _cmap_of(path):
    """读字体 cmap（失败返回 None）。缓存避免重复解析。"""
    key = str(path)
    if key in _CMAP_CACHE:
        return _CMAP_CACHE[key]
    cm = None
    try:
        from fontTools.ttLib import TTFont
        f = TTFont(key, fontNumber=0, lazy=True)
        cm = set(f.getBestCmap().keys())
        f.close()
    except Exception:
        cm = None
    _CMAP_CACHE[key] = cm
    return cm


_CMAP_CACHE = {}


def _can_render(path, text):
    """这个字体能不能画出 text 里的所有字符（不含空白）。"""
    cm = _cmap_of(path)
    if cm is None:
        return True          # 读不到 cmap 就假定能用
    need = {ord(c) for c in text if not c.isspace()}
    return need <= cm


# 日文假名 → 日系字体优先；汉字 → 中文字体优先
DEFAULT_FONT = "ZCOOLKuaiLe-Regular.ttf"   # 之前一直用的那支（站酷快乐体，台词首选）
CJK_FONTS = ["ZCOOLKuaiLe-Regular.ttf", "ZCOOLXiaoWei-Regular.ttf", "ZCOOLQingKeHuangYou-Regular.ttf",
             "MaShanZheng-Regular.ttf", "ZhiMangXing-Regular.ttf", "LongCang-Regular.ttf"]
JP_FONTS = ["ZenMaruGothic-Regular.ttf", "HachiMaruPop-Regular.ttf", "MochiyPopOne-Regular.ttf",
            "YuseiMagic-Regular.ttf", "DotGothic16-Regular.ttf"]


def _has_kana(text):
    return any(0x3040 <= ord(c) <= 0x30FF for c in text)


def pick_font(name, size, font_dir, text=""):
    """按名字找字体，并检查它真能画出这段字；不能就换同族字体，最后退回系统字体。

    为什么要查：中文字体常常不含假名、日文字体不含简体汉字，
    直接用了就会整排变成「豆腐块」（缺字方框）。
    """
    cands = []
    # 1) 用户指定的字体
    if name:
        p = pathlib.Path(name)
        cands.append(p if p.is_absolute() else font_dir / p)
        cands.append(pathlib.Path(r"C:\Windows\Fonts") / p)
    # 2) 同族备选：有假名先试日系，否则先试中文
    order = (JP_FONTS + CJK_FONTS) if _has_kana(text) else (CJK_FONTS + JP_FONTS)
    for n in order:
        cands.append(font_dir / n)
    # 3) 系统字体
    for k in ("msyh", "simhei", "simsun"):
        cands.append(pathlib.Path(SYSTEM_FONTS[k]))

    for c in cands:
        try:
            if not c.exists():
                continue
            if text and not _can_render(c, text):
                continue
            return ImageFont.truetype(str(c), size)
        except Exception:
            continue
    # 兜底：不管能不能画出所有字
    for c in cands:
        try:
            if c.exists():
                return ImageFont.truetype(str(c), size)
        except Exception:
            continue
    return ImageFont.load_default()


def wrap(text, font, max_w, draw):
    """横排折行：超出框宽就断。"""
    out = []
    for para in text.split("\n"):
        line = ""
        for ch in para:
            if draw.textlength(line + ch, font=font) > max_w and line:
                out.append(line)
                line = ch
            else:
                line += ch
        out.append(line)
    return out or [""]


def _rgba(hexstr, alpha255):
    """#rrggbb + 0-255 alpha → (r,g,b,a)"""
    h = (hexstr or "#ffffff").lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except Exception:
        r = g = b = 255
    return (r, g, b, int(alpha255))


def _jitter_path(pts, close=True):
    return pts


def bubble_polygon(kind, box, seed=7):
    """返回多边形点列（PIL 没有贝塞尔，全部用密集点近似）。"""
    import random
    rnd = random.Random(seed)
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    cx, cy = x1 + w / 2, y1 + h / 2
    pts = []
    if kind in ("ellipse", "double"):
        for k in range(96):
            a = 2 * math.pi * k / 96
            pts.append((cx + w / 2 * math.cos(a), cy + h / 2 * math.sin(a)))
    elif kind == "wave":
        # 手绘椭圆：半径带正弦扰动
        for k in range(96):
            a = 2 * math.pi * k / 96
            r = 1 + 0.035 * math.sin(a * 7) + 0.02 * math.sin(a * 13 + 1.7)
            pts.append((cx + w / 2 * r * math.cos(a), cy + h / 2 * r * math.sin(a)))
    elif kind == "rough":
        seg = 18
        jit = min(6.0, max(2.0, min(w, h) * 0.012))
        for i in range(seg): pts.append((x1 + w * i / seg + rnd.uniform(-jit, jit), y1 + rnd.uniform(-jit, jit)))
        for i in range(seg): pts.append((x2 + rnd.uniform(-jit, jit), y1 + h * i / seg + rnd.uniform(-jit, jit)))
        for i in range(seg): pts.append((x2 - w * i / seg + rnd.uniform(-jit, jit), y2 + rnd.uniform(-jit, jit)))
        for i in range(seg): pts.append((x1 + rnd.uniform(-jit, jit), y2 - h * i / seg + rnd.uniform(-jit, jit)))
    elif kind in ("cloud", "thought"):
        bumps = 11
        for i in range(bumps * 8):
            a = 2 * math.pi * i / (bumps * 8)
            r = 1.0 + 0.10 * abs(math.sin(a * bumps / 2))
            pts.append((cx + w / 2 * r * math.cos(a), cy + h / 2 * r * math.sin(a)))
    elif kind in ("burst", "spike"):
        n = 24 if kind == "spike" else 16
        deep = 0.72 if kind == "spike" else 0.80
        for k in range(n * 2):
            a = math.pi * k / n
            r = deep if k % 2 else 1.0
            pts.append((cx + w / 2 * r * math.cos(a), cy + h / 2 * r * math.sin(a)))
    elif kind == "round":
        r = min(w, h) * 0.12
        for i in range(24): pts.append((x1 + r + (w - 2 * r) * i / 24, y1))
        for i in range(12):
            a = -math.pi / 2 + (math.pi / 2) * i / 12
            pts.append((x2 - r + r * math.cos(a), y1 + r + r * math.sin(a)))
        for i in range(24): pts.append((x2, y1 + r + (h - 2 * r) * i / 24))
        for i in range(12):
            a = (math.pi / 2) * i / 12
            pts.append((x2 - r + r * math.cos(a), y2 - r + r * math.sin(a)))
        for i in range(24): pts.append((x2 - r - (w - 2 * r) * i / 24, y2))
        for i in range(12):
            a = math.pi / 2 + (math.pi / 2) * i / 12
            pts.append((x1 + r + r * math.cos(a), y2 - r + r * math.sin(a)))
        for i in range(24): pts.append((x1, y2 - r - (h - 2 * r) * i / 24))
        for i in range(12):
            a = math.pi + (math.pi / 2) * i / 12
            pts.append((x1 + r + r * math.cos(a), y1 + r + r * math.sin(a)))
    else:
        pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    return pts


def draw_bubble(layer, box, item):
    """把气泡画到独立图层上（支持底色/透明度/边框色/边框粗细/11 种样式）。"""
    kind = item.get("bubble", "none")
    if kind in ("", "none"):
        return
    d = ImageDraw.Draw(layer)
    fill = _rgba(item.get("bFill", "#ffffff"), 255 * float(item.get("bAlpha", 0.95)))
    line = _rgba(item.get("bLine", "#111111"), 255)
    lw = int(item.get("bW", 3))
    pts = bubble_polygon(kind, [int(round(v)) for v in box])
    d.polygon(pts, fill=fill, outline=(line if lw > 0 else None), width=max(1, lw))
    if kind == "double":
        ins = max(6, lw * 3)
        x1, y1, x2, y2 = box
        inner = bubble_polygon("ellipse", [int(x1 + ins), int(y1 + ins), int(x2 - ins), int(y2 - ins)])
        d.polygon(inner, outline=line, width=max(1, int(lw * 0.6)))
    if kind == "thought":
        x1, y1, x2, y2 = [int(round(v)) for v in box]
        w, h = x2 - x1, y2 - y1
        r0 = min(w, h) * 0.09
        for px, py, r in ((x1 + w * 0.26, y2 + r0 * 1.4, r0),
                          (x1 + w * 0.14, y2 + r0 * 2.6, r0 * 0.7),
                          (x1 + w * 0.04, y2 + r0 * 3.6, r0 * 0.45)):
            d.ellipse([px - r, py - r, px + r, py + r], fill=fill,
                      outline=(line if lw > 0 else None), width=max(1, int(lw * 0.8)))


# ---------- 竖排标点 ----------
# 竖排里标点不能像横排那样待在格子正中：
#   括弧类整体转 90°（「」→ 竖着的括号）
#   、。， 挪到格子右上角
#   … 竖排是三个竖着排的点
ROTATE_PUNCT = set("「」『』（）()【】〔〕《》〈〉[]{}＜＞")
TOPRIGHT_PUNCT = set("、。，．,.：；:;")
EXCL_PUNCT = set("！？!?")
DOTS = set("…⋯‥")


def draw_char_cell(base, ch, font, size, cell_x, cell_y, fg, bg, stroke, mode="auto"):
    """把一个字画进 size×size 的格子（cell_x = 格子中心 x，cell_y = 格子顶部 y），按竖排规则处理标点。"""
    if mode != "off" and ch in DOTS:
        dot = max(2, size // 12)
        d = ImageDraw.Draw(base)
        for k in range(3):
            py = cell_y + int(size * (0.28 + 0.24 * k))
            cx = cell_x
            if stroke > 0:
                d.ellipse([cx - dot - stroke, py - dot - stroke, cx + dot + stroke, py + dot + stroke], fill=bg)
            d.ellipse([cx - dot, py - dot, cx + dot, py + dot], fill=fg)
        return

    tile = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    bb = td.textbbox((0, 0), ch, font=font)
    ox = (size * 2 - (bb[2] - bb[0])) / 2 - bb[0]
    oy = (size * 2 - (bb[3] - bb[1])) / 2 - bb[1]

    if mode != "off" and ch in ROTATE_PUNCT:
        if stroke > 0:
            for dx in range(-stroke, stroke + 1):
                for dy in range(-stroke, stroke + 1):
                    if dx or dy:
                        td.text((ox + dx, oy + dy), ch, font=font, fill=bg)
        td.text((ox, oy), ch, font=font, fill=fg)
        tile = tile.rotate(-90, resample=Image.BICUBIC, center=(size, size))
        base.alpha_composite(tile, (int(cell_x - size), int(cell_y - size / 2)))
        return

    if mode != "off" and (ch in TOPRIGHT_PUNCT or ch in EXCL_PUNCT):
        ox += size * 0.42
        oy -= size * 0.18
    if stroke > 0:
        for dx in range(-stroke, stroke + 1):
            for dy in range(-stroke, stroke + 1):
                if dx or dy:
                    td.text((ox + dx, oy + dy), ch, font=font, fill=bg)
    td.text((ox, oy), ch, font=font, fill=fg)
    base.alpha_composite(tile, (int(cell_x - size), int(cell_y - size)))


def draw_text_block(img, box, item, font_dir):
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    w, h = x2 - x1, y2 - y1
    text = item.get("text") or ""
    if not text:
        return
    size = int(item.get("size", 46))
    gap = float(item.get("lineGap", 1.08))
    stroke = int(item.get("stroke", 2))
    vertical = bool(item.get("vertical"))
    align = item.get("align", "center")
    fill_white = item.get("fill", "white") == "white"
    rotate = float(item.get("rotate", 0) or 0)

    # 自动缩字号：字放不进框时按比例缩，避免溢出被裁
    if vertical:
        n = len([c for c in text.replace("\n", "") if c.strip()])
        need_h = n * size * gap
        if need_h > h and n:
            size = max(10, int(h / (n * gap)))
    else:
        font_probe = pick_font(item.get("font") or DEFAULT_FONT, size, font_dir, text)
        lines_probe = wrap(text, font_probe, w - 12, ImageDraw.Draw(Image.new("RGBA", (1, 1))))
        need_h = len(lines_probe) * size * gap
        if need_h > h:
            size = max(10, int(h / (len(lines_probe) * gap)))

    font = pick_font(item.get("font") or DEFAULT_FONT, size, font_dir, text)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fg = (255, 255, 255, 255) if fill_white else (17, 17, 17, 255)
    bg = (17, 17, 17, 255) if fill_white else (255, 255, 255, 255)

    if vertical:
        chars = [c for c in text.replace("\n", "") if c.strip()]
        lh = size * gap
        total_h = len(chars) * lh
        tx = (w - size) / 2 if align == "center" else 0
        ty = max(0, (h - total_h) / 2)
        pmode = item.get("punct", "auto")
        for ch in chars:
            draw_char_cell(layer, ch, font, size, tx + size / 2, ty, fg, bg, stroke, pmode)
            ty += lh
    else:
        lines = wrap(text, font, w - 12, d)
        lh = size * gap
        total_h = len(lines) * lh
        ty = max(0, (h - total_h) / 2)
        for line in lines:
            lw = d.textlength(line, font=font)
            tx = (w - lw) / 2 if align == "center" else 6
            if stroke > 0:
                for dx in range(-stroke, stroke + 1):
                    for dy in range(-stroke, stroke + 1):
                        if dx or dy:
                            d.text((tx + dx, ty + dy), line, font=font, fill=bg)
            d.text((tx, ty), line, font=font, fill=fg)
            ty += lh

    # 字外光晕：拿文字的 alpha 做模糊，染色后垫在文字下面
    glow_r = float(item.get("glow", 0) or 0)
    if glow_r > 0:
        from PIL import ImageFilter
        alpha = layer.split()[3].filter(ImageFilter.GaussianBlur(glow_r / 2))
        ga = float(item.get("glowAlpha", 0.9))
        alpha = alpha.point(lambda v: int(v * ga))
        hexc = (item.get("glowColor") or "#ffffff").lstrip("#")
        if len(hexc) == 3:
            hexc = "".join(ch * 2 for ch in hexc)
        try:
            gr, gg, gb = int(hexc[0:2], 16), int(hexc[2:4], 16), int(hexc[4:6], 16)
        except Exception:
            gr = gg = gb = 255
        glow = Image.new("RGBA", layer.size, (gr, gg, gb, 0))
        glow.putalpha(alpha)
        layer = Image.alpha_composite(glow, layer)

    if rotate:
        layer = layer.rotate(-rotate, resample=Image.BICUBIC, expand=False)
    img.paste(layer, (x1, y1), layer)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("job", help="嵌字任务单 JSON")
    ap.add_argument("--image", default=None, help="底图；不给就用任务单里的 image 字段")
    ap.add_argument("-o", "--out", default=None, help="输出路径")
    ap.add_argument("--font-dir", default=None, help="字体目录")
    ap.add_argument("--grey", action="store_true", help="强制转灰度输出")
    args = ap.parse_args()

    job_path = pathlib.Path(args.job)
    job = json.loads(job_path.read_text(encoding="utf-8"))

    img_path = pathlib.Path(args.image or job.get("image") or "")
    if not img_path.exists():
        # 任务单里的 image 常只是文件名，按任务单目录找
        img_path = job_path.parent / (job.get("image") or "")
    if not img_path.exists():
        raise SystemExit("找不到底图：%s（用 --image 指定）" % (args.image or job.get("image")))

    font_dir = pathlib.Path(args.font_dir or job.get("fontDir") or DEFAULT_FONT_DIR)

    img = Image.open(img_path).convert("RGBA")
    boxes = job.get("boxes") or []
    print("底图 %s  %d×%d  框 %d 个" % (img_path.name, img.width, img.height, len(boxes)))

    # 气泡画在独立图层上（要支持透明度），再整体压到图上
    bubble_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    for it in boxes:
        if it.get("bubble", "none") not in ("", "none"):
            draw_bubble(bubble_layer, it["bbox"], it)
    img = Image.alpha_composite(img, bubble_layer)
    for it in boxes:
        draw_text_block(img, it["bbox"], it, font_dir)

    out = pathlib.Path(args.out or (img_path.with_name(img_path.stem + "_嵌字.png")))
    if args.grey:
        img = img.convert("L").convert("RGB")
    else:
        img = img.convert("RGB")
    img.save(out)
    print("已输出 -> %s" % out)


if __name__ == "__main__":
    main()
