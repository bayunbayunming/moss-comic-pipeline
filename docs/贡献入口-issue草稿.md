# 贡献入口：8 条 issue 草稿（直接复制到 GitHub 开 issue）

> ✅ **已完成：2026-12-04，这 8 条已全部开到仓库 Issues（#4–#11），并打好 `good first issue` / `help wanted` 标签。**
> 本文保留作模板 —— 以后要再加新的入门任务，照这个格式写。

> 用法：GitHub 仓库页 → Issues → New issue → 选对应模板或空白 → 把下面的**标题**和**正文**贴进去 → 右侧 Labels 选标明的标签 → Create。
> 标签（Labels）如果仓库里还没有，先在 Issues → Labels 里建一个，名字必须完全一致：`good first issue`、`help wanted`。

开这些 issue 的作用：新人只会搜这两个标签（社区惯例），有具体任务才有人接；光写「欢迎贡献」没人动。

---

## 1. 在 20 系显卡上跑通并记录耗时

**标签**：`good first issue` `help wanted`

**正文**

```markdown
## 要做什么
在 20 系（如 2060 / 2080）显卡上跑通一次出图，把你的实测耗时填进来，和我的 8G 卡（85–120 秒）对比。

## 为什么需要
我只在 RTX 5060 Laptop 8G 上验证过。20 系没有 fp8 相关加速，耗时可能差一倍以上——这个数字对别人判断「能不能用」很关键。

## 怎么做
1. 按 `安装与分发.md` 装好
2. 跑：
   ```bash
   python run_prompt.py ../samples/prompts/示例_雨夜街角.txt \
     --stack aio --no-screen --seed 660101 \
     --book "测试" --page "p01" --test "t01" --name "基准"
   ```
3. 把控制台打印的 `ok Ns black=… mid=…` 那行贴回来

## 算完成
贴出：显卡型号 + 显存 + 实际秒数 + 是否 OOM + ComfyUI 版本。
```

---

## 2. 把 SKILL.md 的核心章节翻成英文

**标签**：`good first issue` `help wanted`

**正文**

```markdown
## 要做什么
把 `docs/SKILL.md` 的这几节翻成英文，单独放 `docs/en/`：
- §0.1 术语表
- §0.2 能做 / 不能做什么
- §1.1 依赖清单
- 步骤 0.5 立项卡（五问）

## 为什么需要
现在全中文，英文使用者基本用不了。翻完这四节，别人就能判断这工具解决不解决他的问题。

## 要求
- 术语保留原文并加中文注释，例如 `bbox`、`caption`
- 命令、参数名**不要翻译**
- 中文原文件不要动，新建 `docs/en/`

## 算完成
`docs/en/` 下四个 md，README 里加一行指向它们。
```

---

## 3. 批量跑图脚本：一次跑 5 个 seed

**标签**：`help wanted`

**正文**

```markdown
## 要做什么
写 `scripts/run_batch.py`：读一个提示词文件，跑 N 个连续 seed，全部落进同一个测试目录，最后打印一张表（文件名 / seed / 耗时 / 黑占比 / 中灰占比）。

## 为什么不直接写个 for 循环
因为要处理三件 for 循环做不好的事：
1. 每张之间检查 ComfyUI 还活着（连着跑十几张时偶发队列卡死）
2. 命中缓存要能识别（耗时 < 60 秒就警告，见 SKILL §5.1）
3. 某张失败不能中断整批，要继续跑完再汇总

## 命令形态
```bash
python run_batch.py prompts/xxx.txt --seeds 660101 660102 660103 660104 660105 \
  --book "示例本子" --page "p01" --test "t01_批量" --no-screen
```

## 算完成
跑一次 5 个 seed，五张图入档，表打印出来，元数据里 seed 各自正确。
```

---

## 4. 分镜设计器：导出官方模型格式

**标签**：`help wanted`

**正文**

```markdown
## 要做什么
给 `tools/panel_layout_designer.html` 加一个导出选项：**模型格式**。

## 两套格式的区别
| | 现在的草稿格式 | 官方模型格式 |
|---|---|---|
| 坐标原点 | 左上角 | **画布中心** |
| 顺序 | `xyxy` | **`yxyx`**（先纵后横） |
| width/height | 有 | **无** |
| 字段 | `bbox_coord_space:"abs"` | `bbox_coord_space:"abs_centralized"` |

## 验收
1. 同一份分镜分别导出两种格式
2. 用官方 `skills/moss-image-prompt-enhancer/scripts/compile_prompt.py` 编译模型格式，不报错
3. 同 seed 各跑一张，版式位置一致（允许细节差异）
```

---

## 5. 四个 HTML 工具的浏览器兼容测试

**标签**：`good first issue`

**正文**

```markdown
## 要做什么
在以下环境各打开一次四个工具，把「哪个按钮不能用」记下来：
- Firefox 最新版
- Safari（macOS 或 iOS）
- 移动端 Chrome（安卓）

工具：`tools/大纲工具/outline_designer.html`、`tools/panel_layout_designer.html`、`tools/mask_editor.html`、`tools/嵌字工具/typeset_editor.html`

## 重点看这几处
- 大纲工具：页卡拖拽排序
- 分镜设计器：拖框画 bbox、导出文件下载
- 蒙版工具：画笔 / 套索 / 魔棒 / 反推遮罩
- 嵌字工具：竖排标点、气泡拖拽、字外光晕

## 算完成
一个表格：工具 × 浏览器 × 通过/失败/部分失败，失败项写一句现象。
不用修，报就够。
```

---

## 6. 整本质检脚本

**标签**：`help wanted`

**正文**

```markdown
## 要做什么
写 `scripts/check_book.py`：扫一个本的归档目录，输出一张体检表。

## 检查项
| 项 | 判定 |
|---|---|
| 页数是否连续 | `p01…pNN` 不缺号 |
| 每页分辨率是否一致 | 不一致列出来 |
| 每页是否都有元数据 | 缺 `元数据.json` 的标红 |
| 灰度读数汇总 | 每页 black / mid，只列表不判定（**不做「合格区间」**，那是使用者的判断） |
| 疑似重复 | 同页多个测试目录里像素完全相同的图 |

## 重要约束
**不许加「合格线」**：不要输出「这页不合格」这种结论。脚本只汇总事实，判断权在用户。

## 算完成
对一个已有本子跑一次，输出 md 表格。
```

---

## 7. 文档：把我踩过的坑补上复现步骤

**标签**：`good first issue`

**正文**

```markdown
## 要做什么
`docs/SKILL.md` 第五部分的排错表里，有几条只有结论没有复现方法。挑一条补上。

## 可以挑的
- 「遮罩区长得乱七八糟 → 遮罩面积 <3%」—— 3% 是怎么测的？
- 「版式变成规整九宫格 → 真格 ≥3」—— 2 格和 3 格的分界在哪，有没有中间态？
- 「拟声字是乱码 → 负面词补 garbled text」—— 补了之后成功率多少？

## 要求
每补一条，要说清：怎么复现、改了什么、效果如何（带 seed）。
没实测过的不要写，宁可留着空缺。

## 算完成
一行排错表变成「现象 + 复现 + 处理 + 实测数据」。
```

---

## 8. 给四个工具加统一的深色模式

**标签**：`good first issue`

**正文**

```markdown
## 要做什么
四个前端工具目前配色各自为政（有的是浅色，有的是深色）。统一成一套，并支持切换。

## 要求
- 默认跟随系统 `prefers-color-scheme`
- 手动切换的开关存 localStorage
- **不要动 canvas 上的画布底色**（画布要白，否则分镜和遮罩看不清）

## 算完成
四个工具打开后配色一致，切换后刷新仍记得。
```

---

## 附：建标签的命令（有 gh CLI 的话）

```bash
gh label create "good first issue" --color 7057ff --description "适合第一次贡献"
gh label create "help wanted" --color 008672 --description "需要人帮忙"
```
