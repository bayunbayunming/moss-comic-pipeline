# -*- coding: utf-8 -*-
"""bw_screen —— 把 MOSS 的灰阶页转成印刷级「真黑白」：只把中间调换成网点，纯黑/纯白不动。

为什么必须是后处理：
  MOSS 出图天然带体积灰。同一句 `solid black ink` 反复加强、加负面、删灰材质描述，
  触手/皮肤仍然是灰（实测中灰 17%–37% 反复出现）。要「真黑白」只能在后处理里做。

四条路实测结果：
  * 硬阈值(140)        → 细线割断、毛躁
  * Floyd-Steinberg 抖动 → 满版网点，脏
  * 边缘二值(sobel)     → 墙上全是碎线，比灰更脏
  * 中间调网点化（本脚本）→ 白纸白、黑线黑、灰变网点，最接近印刷黑白本子 ✅

用法：
  python bw_screen.py <输入png> [LO] [HI] [CELL]
    LO   低于它一律纯黑（默认 85）
    HI   高于它一律纯白（默认 168；调低会让墙面更早变白）
    CELL 网点单元（默认 4；3 更细密、5 更粗）
输出：<原名>_screen.png
"""
import pathlib
import sys

from PIL import Image, ImageOps


def screen(src, LO=85, HI=168, CELL=4):
    g = ImageOps.autocontrast(Image.open(src).convert("L"), cutoff=1)
    w, h = g.size
    sp = g.load()
    out = Image.new("L", (w, h), 255)
    op = out.load()
    cover = CELL * 0.7
    for y in range(h):
        for x in range(w):
            v = sp[x, y]
            if v < LO:
                op[x, y] = 0
                continue
            if v > HI:
                op[x, y] = 255
                continue
            cov = (HI - v) / (HI - LO)
            if cov < 0.15:
                op[x, y] = 255
                continue
            a = (x + y) % CELL
            b = (x - y) % CELL
            op[x, y] = 0 if (a < cover and b < cover) else 255
    return out


def main():
    src = pathlib.Path(sys.argv[1])
    LO = int(sys.argv[2]) if len(sys.argv) > 2 else 85
    HI = int(sys.argv[3]) if len(sys.argv) > 3 else 168
    CELL = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    out = screen(src, LO, HI, CELL)
    dst = src.with_name(src.stem + "_screen.png")
    out.save(dst)
    px = list(out.getdata())
    print("%s  black=%.1f%%  LO=%d HI=%d CELL=%d" % (dst.name, 100 * sum(1 for v in px if v == 0) / len(px), LO, HI, CELL))


if __name__ == "__main__":
    main()
