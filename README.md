# 漫画生产方案（MOSS-Image）

![version](https://img.shields.io/badge/version-1.0.0-blue)
![license](https://img.shields.io/badge/license-MIT-green)
![python](https://img.shields.io/badge/python-3.10%2B-3776ab)
![platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)


> 🔧 **这是一版粗糙但真的能跑的东西 —— 欢迎一起来改。**
> 一个人从零摸出来的工具链，很多地方还很毛糙：只在我一台 8G 卡上验证过、脚本是够用级、经验是局部真理、文档只有中文。
> 换台机器踩到坑、试出更好用的写法、想翻译英文、想改脚本 —— 都欢迎，[不用会写代码也能帮上忙](#-现状粗糙但真的能跑欢迎一起改)。
>
> **如果你用这套跑出了一页，欢迎贴到 Discussions → Showcase。** 不用好看，贴出来就是给下一个人「这东西真能出页」的证据。
> **跑废了也贴** —— 那比成功案例更有用。
>
> 想动手改：先读 **[CONTRIBUTING.md](CONTRIBUTING.md)**（里面写了什么算合格、什么会被退回）。
> 想找活干：看带 `good first issue` 标签的 issue。

**一套漫画生产方案** —— 不是「输入一句话出漫画」的生成器，而是把「想画漫画」这件事拆成可执行的环节：
大纲 → 分镜 → 提示词 → 出图 → 修图 → 嵌字 → 归档，每一环都有对应的工具、规则和踩坑记录。

同人本、原创短篇、四格、条漫、插画式分镜都能走这套流程；默认输出黑白（本子线的习惯），要彩色也能改。
**它交付的是「方案 + 工具 + 经验」，不是一台自动售货机。**

**具备 NSFW 能力，但不是 NSFW 专用**：默认配置里带了成人向 LoRA，做全年龄内容时摘掉即可（见 [Q5](docs/SKILL.md)）。

> ### 这不是一键生图流水线
> 这是**需要人工配合的进阶框架**：每一步都会停下来问你（主题、角色、页数、LoRA、挑图、修哪、写什么字），
> 出图靠抽卡，一页常跑 3–5 张由你自己挑，**它不替你判断好坏**。
> 想要「一句话出一整本」的，请用别的工具 —— 用这套只会觉得慢。

把「我想画个漫画」变成一页页能用的黑白成页：**大纲 → 分镜 → 提示词 → 出图 → 修图 → 嵌字 → 归档**。
你管想要什么，它管怎么落。

---

## ⚠️ 现状：粗糙但真的能跑，欢迎一起改

这是一套**个人从零摸索出来的工具链**，不是产品。它能出页、能嵌字、能归档，但很多地方还很毛糙：

| 粗糙在哪 | 具体表现 |
|---|---|
| **只在我一台机器上验证过** | 8G 显存的 RTX 5060 + ComfyUI 0.46.4；换卡、换版本都可能遇到我没踩过的坑 |
| **脚本是够用级** | 没有错误重试、没有进度条、批量跑要自己写循环 |
| **提示词经验是局部真理** | 「≥3 真格塌成网格」这类结论只在我这套底模 + LoRA 串上验证过，换模型可能不成立 |
| **文档是中文单语** | 英文使用者基本用不了 |
| **前端工具没做过兼容测试** | 只在 Chrome / Edge 上开过，Safari 和移动端没试 |
| **没有自动化测试** | CI 只查语法、JSON 和隐私，不跑真流程（跑不起，要 13 GB 模型） |

**所以我非常希望有人一起来改。** 你不需要会写代码才能帮上忙 —— 下面任何一项都是实质贡献：

| 你能做的 | 对应目录 / 位置 |
|---|---|
| **换台机器跑一遍，把踩到的坑告诉我** | [Issues](../../issues/new/choose) → 报错模板 |
| **试出一句更好用的提示词写法** | [contrib/](contrib/README.md) → 提交一个 md |
| **把文档翻成英文** | `docs/` 下任意一份，提 PR |
| **改脚本：加重试 / 加进度 / 写批量** | `scripts/` |
| **在 Safari / Firefox / 手机上测四个工具** | `tools/` |
| **指出文档里写错的地方** | 直接开 Issue，一条也行 |

**我的承诺只有一条**：所有「有效」的结论必须以**实测**为准 —— 提交时带上环境、seed、成功率，我才敢并进主文档。反过来，只要是实测过的，哪怕结论是「这套方法不行」，也照样合并，因为它能省下别人的时间。

> 这套东西不完美，但它省了我很多时间。如果它也能省你的时间，欢迎把它改得更好。

---

<p align="center">
  <img src="docs/preview/layout.png" alt="实际成页示例：分层版式 + 气泡台词 + 手写拟声" width="640">
  <br>
  <sub>实际成页：上层无框出血被一道斜墨线切开 + 下层整幅出血 + 左下斜切纸片卡 + 底部横条压在最前；含气泡台词与手写拟声（全年龄内容）</sub>
</p>

<p align="center">
  <img src="docs/preview/sample.png" alt="实际成页（全年龄示例）" width="640">
  <br>
  <sub>实际成页示例：多格分层 + 气泡台词 + 手写拟声（全年龄内容）</sub>
</p>

<details>
<summary>18+ 示例（可选，已打码）</summary>

> 本仓库主仓库默认不放成人向成图。若维护者决定展示，用 `docs/preview/sample_censored.png`：
> 性器官区域整块涂黑或像素化到看不出形状，只保留上半身构图与网点质感；不要用半透明马赛克。

![18+ 示例（已打码）](docs/preview/sample_censored.png)

同人创作，角色版权归原权利方所有，与官方无关。
</details>

---

## 这套方案解决什么

| 你遇到的 | 它给的 |
|---|---|
| 排到第 8 页忘了第 3 页埋了什么 | 大纲工具：页卡 + 节拍条，拖着看 |
| 分镜画出来被模型排成规整九宫格 | bbox 版式控制（真格 ≤2 + 纸片层） |
| 抽了几十张都差点意思 | 修图链路：遮罩 + 原提示词回喂 + 抽卡 |
| 台词贴在图上像贴纸 | 嵌字工具：11 种气泡、竖排标点、字外光晕 |
| 一周后认不出哪张是哪轮出的 | 中文三层归档 + 元数据 + PNG 标签 |

## 需要什么

| 项 | 要求 |
|---|---|
| **ComfyUI** | 0.46.x 或更新（按 0.46.4 验证） |
| **模型** | 必需 4 件约 17 GB，见 [安装与分发 §三](安装与分发.md#三模型自己下四个文件) |
| **Python** | 3.10+，需要 `Pillow` |
| **显存** | 8 GB 可跑 1024×1536（实测 RTX 5060 Laptop 8G） |

> **要产 NSFW 内容，就别换底模和文本编码器** —— 它们带社区微调，解禁与尺度表现明显强于原版。画风 LoRA 可随便换。

## 30 秒装上

```bash
git clone https://github.com/<你的账号>/moss-comic-pipeline.git
cd moss-comic-pipeline/scripts
cp settings.example.json settings.json    # 然后改里面的三个路径
python comfy_config.py                    # 自检：能读出你填的路径就算通
```

跑通第一张：

```bash
python run_prompt.py ../samples/prompts/示例_雨夜街角.txt \
  --stack aio --no-screen --seed 660101 \
  --book "示例本子" --page "p01_测试" --test "t01_首次" --name "雨夜街角"
```

详细步骤见 **[安装与分发.md](安装与分发.md)**。

## 目录

| 目录 | 内容 |
|---|---|
| `docs/` | [SKILL.md](docs/SKILL.md)（主文档）· [使用指南.md](docs/使用指南.md)（给用户）· [命名方案.md](docs/命名方案.md) · `templates/`（六份提示词模板） |
| `tools/` | 四个**双击即用**的前端工具：大纲 / 分镜 / 蒙版 / 嵌字 |
| `scripts/` | 出图、修图、图生图、裁块重画、网点后处理、配置、更新检查 |
| `fonts/` | 11 个 OFL 字体 + 选字规则 |
| `samples/` | 一个完整示例提示词（多格 + 气泡 + 拟声） |
| `contrib/` | **别人的实战经验**，不直接改核心文档 |

## 四个工具（不用装、不联网）

| 工具 | 干什么 |
|---|---|
| `tools/大纲工具/outline_designer.html` | 页卡排大纲、节拍条、导出 outline JSON |
| `tools/panel_layout_designer.html` | 画 bbox、多页、形状辅助、导出提示词 txt |
| `tools/mask_editor.html` | 七种选区、按 JSON 框选、反推遮罩、扩展收缩 |
| `tools/嵌字工具/typeset_editor.html` | 11 种气泡、底色/透明度/边框、字外光晕、竖排标点 |

## 已知限制（不是 bug，是模型行为）

| 限制 | 绕法 |
|---|---|
| 一页 ≥3 个真格会塌成规整网格 | 1–2 真格 + 纸片层（相片卡、圆盘、横条） |
| bbox 只能表达矩形 | 形状靠 caption 文字描述 |
| 没有参考图通道 | 参考图只能当 img2img 起点 |
| 小遮罩补不出缺失肢体 | 整格重画或换 seed |

全部写在 [docs/SKILL.md §0.2](docs/SKILL.md)。

## 版本与更新

当前版本见 [`VERSION`](VERSION)，变更见 [`CHANGELOG.md`](CHANGELOG.md)。

```bash
python scripts/check_update.py <owner>/<repo>
```

## 贡献

**完整规则在 [CONTRIBUTING.md](CONTRIBUTING.md)** —— 里面写清了什么算合格、什么会被退回。速览：

| 你想做什么 | 去哪 |
|---|---|
| 报错 / 跑不通 | [Issue：报错模板](../../issues/new/choose) |
| 有实战经验 | 按 [contrib/README.md](contrib/README.md) 提交一个 md（不碰核心文档） |
| 挑错 / 翻英文 / 改脚本 | [CONTRIBUTING.md](CONTRIBUTING.md) 第三节写了各自的验收标准 |
| 找活干 | 带 `good first issue` 标签的 issue（[候选清单](docs/贡献入口-issue草稿.md)） |
| 晒成品 / 提问 / 提想法 | Discussions 的 Showcase / Q&A / Ideas（[开场帖草稿](docs/discussions-开场帖.md)） |

**两条硬要求**（CI 会拦）：
1. 不提交本机路径（形如 `C:/Users/<用户名>/…`）
2. 不提交 `scripts/settings.json`（用 `settings.example.json`）

CI 自动跑：Python 语法、JSON 校验、本机路径隐私扫描、误提交 settings.json 检查。

## 许可

| 对象 | 许可 |
|---|---|
| 代码（`.py` / `.html`） | MIT，见 [LICENSE](LICENSE) |
| 文档（`.md`） | CC BY 4.0 |
| `fonts/` 内字体 | 各自 OFL，见 [fonts/FONTS.md](fonts/FONTS.md) |
| 模型权重 | Apache-2.0（**不随仓库分发**） |

## 致谢

[OpenMOSS/MOSS-Image](https://github.com/OpenMOSS/MOSS-Image) · [Comfy-Org](https://github.com/comfyanonymous/ComfyUI) · [ltdrdata/ComfyUI-Impact-Pack](https://github.com/ltdrdata/ComfyUI-Impact-Pack) · 各字体作者（站酷 / Zen Maru Gothic / Hachi Maru Pop 等）
