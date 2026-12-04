# 02 · 布局 JSON 规范

## 最小可用结构

```json
{
  "summary": {
    "meta": ["comic"],
    "canvas": "single",
    "caption": "整张图的场景与风格"
  },
  "items": [
    { "label": "text",   "caption": "标题的样子", "text": "EXPLORE", "bbox": [-416,-384,-288,384] },
    { "label": "object", "caption": "物件的样子",                  "bbox": [-192,-288, 384,288] }
  ],
  "bbox_coord_space": "abs_centralized",
  "bbox_format": "yxyx"
}
```

## 字段表

| 字段 | 取值 | 说明 |
|---|---|---|
| `summary.caption` | 字符串 | 整体场景、媒介、调色、元素之间的关系 |
| `summary.meta` | 数组 | 类别标签，如 `["poster"]` |
| `summary.canvas` | 字符串 | `single` / `multi_panel` 等 |
| `items[].label` | **`text` 或 `object`** | 官方只定义这两类 |
| `items[].caption` | 字符串 | 这一项长什么样、要放哪 |
| `items[].text` | 字符串 | **仅 `label:"text"`**，写要显示的原文 |
| `items[].bbox` | 4 个数字 | 按下面两个键读取 |
| `bbox_format` | **`yxyx`** | `[y_min, x_min, y_max, x_max]` |
| `bbox_coord_space` | **`abs_centralized`** | 原点在画布中心，y 向下为正 |

> 你在别处会看到 `character` / `panel` / `comic_panel` 之类的 label，那是**未文档化的试验**。要给别人复用，按官方两类写最稳。

---

## 两套坐标（最容易翻车的地方）

| 格式 | 坐标 | 顺序 | 宽高 | 谁用 |
|---|---|---|---|---|
| 编辑草稿 | `abs`（左上原点） | `xyxy` | **要** `width`/`height` | 人画框 |
| 模型提示词 | `abs_centralized`（中心原点） | `yxyx` | **不要** | 喂模型 |

换算（画布 W×H）：

```
x' = x − W/2
y' = y − H/2
再把 [x1,y1,x2,y2] 写成 [y1',x1',y2',x2']
```

官方例子：1536×1024 上草稿 `[176,224,800,864]` → 模型格式 `[-288,-592,352,32]`。

官方仓库带编译器：

```bash
python3 skills/moss-image-prompt-enhancer/scripts/compile_prompt.py draft.json --output prompt.txt
```

> **改画布不会自动缩放草稿坐标**，换尺寸必须重算。

---

## 坐标范围

| 画布 | x 范围 | y 范围 |
|---|---|---|
| 1024×1024 | −512 ~ +512 | −512 ~ +512 |
| 1024×1536 | −512 ~ +512 | −768 ~ +768 |
| 1536×1024 | −768 ~ +768 | −512 ~ +512 |

负 x 往左，正 x 往右；负 y 往上，正 y 往下。

---

## 六条写作纪律

1. 先放两三个大块，别一上来十几个小框
2. 区域之间留空隙，不要挤压
3. 要落的字越短越好，一行一句
4. 一次只改一个框
5. 不要随便让框重叠，除非确实要压着
6. 不需要精确落位就别用 JSON

---

## 常见错误

| 错误 | 后果 |
|---|---|
| 用左上坐标但写了 `abs_centralized` | 整页错位 |
| 写 `[left, top, right, bottom]` 但声明 `yxyx` | 框变横的竖的 |
| `label:"text"` 却没给 `text` | 该处空白或出现抽象字形 |
| 框超出画布范围 | 报错或被裁 |
| 文字框太小 | 字被压扁、断行错乱 |
| 指望它像排版软件一样精确 | 永远不满意 |

---

## 骨架（多区域）

```json
{
  "summary": { "canvas": "multi_panel", "caption": "{整页一句话}" },
  "items": [
    { "label": "object", "caption": "{区域1：是什么 + 在哪 + 什么光}", "bbox": [y1,x1,y2,x2] },
    { "label": "object", "caption": "{区域2：…}", "bbox": [y1,x1,y2,x2] },
    { "label": "text",   "caption": "{气泡/标题的形状与位置}", "text": "{原文}", "bbox": [y1,x1,y2,x2] }
  ],
  "bbox_coord_space": "abs_centralized",
  "bbox_format": "yxyx"
}
```

---

来源：[USERGUIDE](https://github.com/OpenMOSS/MOSS-Image/blob/main/USERGUIDE.md)、[JSON Layout Guide](https://mossimage.run/guide/json-layout/)
