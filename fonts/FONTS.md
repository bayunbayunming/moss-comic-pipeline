# 萌系嵌字字体包（本机已装）

目录：本包的 `fonts/`（与 `scripts/` 同级）
来源：`@fontsource/*`（npm）→ jsDelivr → woff2 转 ttf（fontTools）。全部 **OFL / 免费商用**。

## 中文（简体）

| 文件 | 名称 | 汉字数 | 适合 | 许可 |
|---|---|---|---|---|
| `ZCOOLKuaiLe-Regular.ttf` | 站酷快乐体 | 5719 | **台词首选**，圆润活泼不呆 | 免费商用 |
| `ZCOOLQingKeHuangYou-Regular.ttf` | 站酷庆科黄油体 | 6730 | 拟声、标题，粗圆厚 | 免费商用 |
| `ZCOOLXiaoWei-Regular.ttf` | 站酷小薇 | 5717 | 心声/旁白，清瘦手写 | OFL |
| `MaShanZheng-Regular.ttf` | 马善政毛笔 | 5717 | 拟声（毛笔感） | OFL |
| `ZhiMangXing-Regular.ttf` | 志莽行书 | 5717 | 拟声（草写有力） | OFL |
| `LongCang-Regular.ttf` | 龙藏体 | 5717 | 旁白、细长手写 | OFL |

## 日系（拟声 / 台词）

| 文件 | 名称 | 适合 | 许可 |
|---|---|---|---|
| `HachiMaruPop-Regular.ttf` | Hachi Maru Pop | **超萌圆体，拟声首选** | OFL |
| `MochiyPopOne-Regular.ttf` | Mochiy Pop One | 粗圆 POP，标题/拟声 | OFL |
| `YuseiMagic-Regular.ttf` | Yusei Magic | 马克笔手写 | OFL |
| `DotGothic16-Regular.ttf` | DotGothic16 | 点阵/复古 | OFL |
| `ZenMaruGothic-Regular.ttf` | Zen Maru Gothic | 圆体正文，台词可读性最好 | OFL |

## 本机系统自带（不用下）

| 路径 | 名称 | 用途 |
|---|---|---|
| `C:\Windows\Fonts\STHUPO.TTF` | 华文琥珀 | 标题、粗圆，中文萌系天花板之一 |
| `C:\Windows\Fonts\FZYTK.TTF` | 方正姚体 | 清秀正文 |
| `C:\Windows\Fonts\simkai.ttf` | 楷体 | 旁白 |
| `C:\Windows\Fonts\STXINGKA.TTF` | 华文行楷 | 手写旁白 |

## 选字规则（本子）

| 用途 | 中文 | 日文拟声 |
|---|---|---|
| 台词气泡 | 站酷快乐体 | — |
| 心声方框 | 站酷小薇 / 龙藏 | — |
| 标题、表纸 | 站酷庆科黄油体 / 华文琥珀 | Mochiy Pop One |
| 拟声 | 马善政毛笔 / 志莽行书 | Hachi Maru Pop / Yusei Magic |
| 旁白 caption | 龙藏体 | Zen Maru Gothic |

**注意**：日系字体不含简体汉字（写中文会出方框），中文页只能混用——中文用前 6 个，拟声用日系。

## 嵌字代码（竖排 + 黑白描边）

```python
from PIL import Image, ImageDraw, ImageFont

F = "fonts/ZCOOLKuaiLe-Regular.ttf"   # 相对脚本所在目录

def vtext(d, chars, font, x, y, size, thick=2):
    for i, ch in enumerate(chars):
        yy = y + i * int(size * 1.08)
        for dx in range(-thick, thick + 1):
            for dy in range(-thick, thick + 1):
                if dx or dy:
                    d.text((x + dx, yy + dy), ch, font=font, fill=0)   # 黑描边
        d.text((x, yy), ch, font=font, fill=255)                       # 白字

img = Image.open("页.png").convert("L")
d = ImageDraw.Draw(img)
vtext(d, "别看那里", ImageFont.truetype(F, 46), 120, 200, 46)
img.save("页_嵌字.png")
```

## 重出样张

```powershell
python make_font_sheet.py   # 若你保留了该脚本     # → font_sheet.png
```
