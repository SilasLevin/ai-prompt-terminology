# AI 提示词全场景深度术语百科（Prompt Terminology Encyclopedia）

一份面向**精准表达想法、理解底层机理、长期系统精读**的个人 AI 提示词全场景知识库。

- **全量深度词条**：**212** 条（覆盖五大核心场景，每条均含大白话反查、模糊 vs 精准对比、底层原理、模型能力范式差异、完整多轮实战案例与避坑指南）
- **高频痛点反查表**：**90** 组日常口语到专业术语的即用映射
- **易混近义词辨析矩阵**：**30** 组易混概念横向对比与选型口诀
- **原创内联 SVG 视觉图解**：**46** 张（覆盖 UI 布局、PPT 版式、摄影构图、布光、运镜、数理几何与 C 内存模型）

---

## 快速开始

1. **在线网页版（GitHub Pages）**：直接访问 [https://silaslevin.github.io/ai-prompt-terminology/](https://silaslevin.github.io/ai-prompt-terminology/)（电脑、平板与手机浏览器均可直接查词）。
2. **本地交互式离线检索网页**：直接双击打开 [`index.html`](./index.html) —— 零联网依赖、无需启动服务器，支持暖纸亮色 / 深色护眼切换、搜大白话与中英文、一键复制提示词、展开深度详情抽屉与 SVG 图解。
3. **模块化 Markdown 知识库（适合阅读、笔记与喂给 AI）**：直接浏览 [`docs/`](./docs/) 目录。

---

## 知识库目录

| 模块 | 领域名称 | 词条数 | Markdown 文档 | 数据源文件 |
| :--- | :--- | :---: | :--- | :--- |
| **01** | 通用提示词工程与文本表达 | 45 | [01-通用提示词工程与文本表达.md](./docs/01-通用提示词工程与文本表达.md) | `data/01-prompt-engineering.json` |
| **02** | 文档总结、PPT 制作与学科辅助学习 | 45 | [02-文档总结PPT与学科辅助学习.md](./docs/02-文档总结PPT与学科辅助学习.md) | `data/02-study-docs-ppt.json` |
| **03** | AI 编程、产品需求与 UI/UX 设计 | 45 | [03-AI编程与UIUX设计.md](./docs/03-AI编程与UIUX设计.md) | `data/03-coding-ui-ux.json` |
| **04** | AI 图像与视频生成 | 45 | [04-AI图像与视频生成.md](./docs/04-AI图像与视频生成.md) | `data/04-visual-image-video.json` |
| **05** | AI Agent 与多步任务协作 | 32 | [05-AI-Agent与多步任务协作.md](./docs/05-AI-Agent与多步任务协作.md) | `data/05-ai-agents.json` |

### 专项速查文档

- **[高频痛点反查表（90 组）](./docs/高频痛点反查表.md)** — 卡壳时先按“我心里想说的话”反查
- **[易混近义词辨析矩阵（30 组）](./docs/易混近义词辨析矩阵.md)** — 彻底分清相近术语的边界与适用时机

---

## 单一数据源维护与扩充指南

本项目采用 **JSON 单一数据源（Single Source of Truth）** 架构：

1. 所有原始词条位于 `data/01-*.json` ~ `data/05-*.json`，痛点表在 `data/pain-points.json`，辨析矩阵在 `data/confusables.json`，图解在 `data/svg-diagrams.json`。
2. 随时在对应 JSON 中新增或修改词条（可手动编辑或直接让 AI 按同结构补充）。
3. 在项目根目录运行同步脚本，自动执行完整字段/引用/范式校验并重新生成全部 Markdown 与 `index.html`：

```powershell
python scripts/build.py
```

如果只想校验数据不覆写生成物，可运行：

```powershell
python scripts/build.py --validate-only
```
