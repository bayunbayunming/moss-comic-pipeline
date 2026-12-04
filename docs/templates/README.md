# 提示词模板库（templates/）

> 这一套只是**起点**。真正的价值在于你自己不断往里面加东西——见最后一节。

---

## 这里面有什么

| 文件 | 讲什么 | 什么时候翻 |
|---|---|---|
| [01_写法选择与参数.md](01_写法选择与参数.md) | 散文 / 标签 / JSON 三种写法怎么选，官方推理参数 | 开始写之前 |
| [02_布局JSON规范.md](02_布局JSON规范.md) | JSON 字段、两套坐标怎么换算、六条纪律、常见错误 | 要落位、要分格时 |
| [03_漫画每格与格序.md](03_漫画每格与格序.md) | 每格写什么、景别表、两种格序逻辑、页面级约束 | 画多格漫画时 |
| [04_文字与拟声.md](04_文字与拟声.md) | 字怎么写才不乱、中英混排、拟声的写法 | 画面里要出字时 |
| [05_负面词.md](05_负面词.md) | 官方最小集 + 按需扩充的五组 | 出图不对味时 |
| [06_自建提示词库.md](06_自建提示词库.md) | **怎么攒你自己的模板**（记录表 + 归档规则） | 每次跑完之后 |

---

## 怎么用（三步）

1. **先判断要不要 JSON**：只是氛围 → 散文；元素少 → 标签；要文字落位或多格 → JSON
2. **抄骨架，换内容**：每个文件的骨架都留了 `{花括号}` 槽位，只替换槽位，别改结构
3. **一次只改一处**：改完记下 seed 和参数，对了再往上加

> 模板给的是**形状**，不是答案。同一个骨架换个题材就能用，但「这个题材该用什么词」只能靠你自己试出来。

---

## ★ 最重要的一条：这套模板注定会过时，你的记录不会

模板是别人（包括我）从公开资料整理的**通用规则**。它告诉你「结构长什么样」，但告诉不了你：

- 你这个模型版本对哪些词特别敏感
- 你的题材在哪个 seed 区间出片率高
- 你惯用的画风锁句子到底该怎么写才稳
- 哪些组合看起来合理、实际一跑就崩

**这些只能靠你自己攒。**

所以：**每跑完一轮，花 30 秒把「有效的那一句」抄进你自己的库**（格式见 [06_自建提示词库.md](06_自建提示词库.md)）。

模板会随模型换代失效，你的记录不会——那是你真正的手艺。

---

## 来源

本目录所有规则均来自公开资料，可自行核对：

- [OpenMOSS/MOSS-Image USERGUIDE](https://github.com/OpenMOSS/MOSS-Image/blob/main/USERGUIDE.md)
- [MOSS-Image JSON Layout Guide](https://mossimage.run/guide/json-layout/)
- [MOSS Image Prompt Guide](https://mossimage.run/guide/prompt/)
- [ai-drama 多格分镜文生图提示词](https://github.com/AntonHu/ai-drama/blob/main/skills/storyboard/references/multi-panel-prompts.md)
- [agent-mangaka-forge prompt-rules](https://github.com/RemiPelloux/agent-mangaka-forge/blob/main/skills/generatemangapage/references/prompt-rules.md)
