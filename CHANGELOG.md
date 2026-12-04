# 更新日志

格式参照 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [未发布]

### 修复
- 许可证口径统一：代码与文档均为 MIT；`fonts/` 补 SIL OFL 1.1 全文（`fonts/OFL.txt`），
  此前 README 声称文档 CC BY 4.0 但仓库里没有对应文件
- README 的 Issues 链接改回相对路径（`../../issues/new/choose`）——开头的 `/` 在 GitHub
  的 blob 视图下会被拼成 `blob/main/issues/...` 而 404
- `scripts/settings.example.json` 增加 `_注意` 字段；安装文档加粗提示「看到 C:/ComfyUI 就是还没改」
- 贡献草稿里指向官方 `compile_prompt.py` 的路径写法纠正（原文写成仓库内 skills/ 路径）

### 计划
- 批量测试脚本（一次跑多 seed，出联系表）
- 整本质检（页数、分辨率、灰度读数汇总）
- 分镜设计器增加「官方模型格式导出」（`abs_centralized` + `yxyx`）

---

## [1.0.0] - 2026-12-04

### 新增
- **四个前端工具**（双击即用、零依赖、不联网）
  - 大纲工具：页卡列表、节拍条、拖拽排序、三种输入、自动保存
  - 分镜设计器：多页管理、画布预设与自定义、形状辅助、对齐分布、导出提示词 txt
  - 蒙版工具：七种选区、按 Layout JSON 框选、反推遮罩、扩展收缩柔化
  - 嵌字工具：11 种气泡、底色与透明度、边框色与粗细、字外光晕、竖排标点、内置字体
- **六个脚本**
  - `run_prompt.py` 出图（支持中文三层归档、元数据、PNG 标签）
  - `run_inpaint.py` 局部重绘（`VAEEncode` + `SetLatentNoiseMask`）
  - `run_img2img.py` 整图重画 / `regen_patch.py` 裁块重画贴回
  - `bw_screen.py` 网点后处理（本子线默认关闭）
  - `comfy_config.py` 配置外置（不再写死本机路径）
  - `check_update.py` 检查新版本
- **文档**
  - `docs/SKILL.md`：完整生产线（九个环节、硬规则、排错表）
  - `docs/使用指南.md`：给使用者的白话版
  - `docs/命名方案.md`：归档结构与元数据
  - `docs/templates/`：六份提示词模板（**全部来自公开资料，每条带出处**）
- **字体包**：11 个 OFL 字体 + 选字规则

### 变更
- 取输出文件改为读 ComfyUI `history.outputs` 的真实文件名，不再按文件名排序猜
- 嵌字 CLI 支持缺字自动降级（读字体 cmap，假名走日系、汉字走中文）

### 已知限制
- 一页 ≥3 个真格会塌成规整网格（模型行为）
- bbox 只能表达矩形，曲线形状靠文字描述
- 没有参考图通道，参考图只能当 img2img 起点
- 小遮罩补不出缺失肢体

### 安全
- 仓库内**不含成图、不含个人 LoRA 清单、不含本机路径**
- CI 会对提交做隐私扫描（本机路径 / 用户名）
