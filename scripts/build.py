#!/usr/bin/env python3
"""
AI Prompt Terminology Encyclopedia — Single-Source Validator & Builder
Zero external dependencies (Python 3 stdlib only).

Usage:
  python scripts/build.py                               # Full validation + generate README.md, docs/*.md, index.html
  python scripts/build.py --validate-only               # Validate all files in data/ without writing outputs
  python scripts/build.py --validate-part <json_path>   # Validate a partial terms batch against schema & manifest
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"
SCRIPTS_DIR = ROOT / "scripts"
TEMPLATE_PATH = SCRIPTS_DIR / "template.html"

DOMAIN_FILES = [
    ("01-prompt-engineering.json", "01-通用提示词工程与文本表达.md"),
    ("02-study-docs-ppt.json", "02-文档总结PPT与学科辅助学习.md"),
    ("03-coding-ui-ux.json", "03-AI编程与UIUX设计.md"),
    ("04-visual-image-video.json", "04-AI图像与视频生成.md"),
    ("05-ai-agents.json", "05-AI-Agent与多步任务协作.md"),
]

# Abstract model capability paradigms (no specific product names!)
BANNED_PRODUCT_PATTERNS = [
    re.compile(r"\b(?:ChatGPT|GPT-?\d[\w.-]*|OpenAI|Claude|Anthropic|Gemini|DeepSeek|Llama|Qwen|Kimi|Midjourney|Sora|Veo|DALL[·-]?E|Stable\s+Diffusion|Runway|Kling|Cursor|Copilot|Antigravity|Nano\s+Banana|o1|o3|o4-mini)\b", re.IGNORECASE),
    re.compile(r"(?:可灵|即梦|豆包|通义千问|文心一言|智谱清言|海螺AI)"),
]

PLACEHOLDER_PATTERNS = [
    re.compile(r"TODO|TBD|待补充|占位符|Lorem ipsum", re.IGNORECASE),
]

ALLOWED_PARADIGM_KEYWORDS = (
    "深度推理",
    "推理型",
    "常规",
    "通用对话",
    "长上下文",
    "轻量",
    "高速",
    "Agent",
    "工具执行",
    "代码",
    "图像生成",
    "文本到图像",
    "视频",
    "多模态",
    "视觉",
)


def check_no_banned_products(text: str, ctx: str, errors: list[str]) -> None:
    for pat in BANNED_PRODUCT_PATTERNS:
        m = pat.search(text)
        if m:
            errors.append(f"[{ctx}] 包含具体产品/品牌名 '{m.group(0)}'，请改为抽象模型能力范式表述")


def check_no_placeholders(text: str, ctx: str, errors: list[str]) -> None:
    for pat in PLACEHOLDER_PATTERNS:
        m = pat.search(text)
        if m:
            errors.append(f"[{ctx}] 包含未完成占位文本 '{m.group(0)}'")


def validate_term(
    term: dict[str, Any],
    all_term_ids: set[str] | None,
    all_svg_ids: set[str] | None,
    errors: list[str],
) -> None:
    tid = term.get("id", "<missing-id>")
    ctx = f"term:{tid}"

    required_str = ["id", "domain", "subcategory", "zh", "en", "summary", "definition", "mechanism"]
    for field in required_str:
        val = term.get(field)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"[{ctx}] 缺少或为空字段: {field}")
        else:
            check_no_placeholders(val, f"{ctx}.{field}", errors)

    if isinstance(term.get("definition"), str) and len(term["definition"].strip()) < 30:
        errors.append(f"[{ctx}] definition 过短（<30字），深度不足")
    if isinstance(term.get("mechanism"), str) and len(term["mechanism"].strip()) < 50:
        errors.append(f"[{ctx}] mechanism 底层原理过短（<50字），深度不足")

    # tags & plainIntents
    tags = term.get("tags")
    if not isinstance(tags, list) or len(tags) < 2:
        errors.append(f"[{ctx}] tags 至少需要 2 个搜索标签")
    intents = term.get("plainIntents")
    if not isinstance(intents, list) or len(intents) < 2:
        errors.append(f"[{ctx}] plainIntents 至少需要 2 句大白话意图")
    else:
        for i, s in enumerate(intents):
            if not isinstance(s, str) or len(s.strip()) < 6:
                errors.append(f"[{ctx}] plainIntents[{i}] 过短或无效")

    # comparison
    comp = term.get("comparison")
    if not isinstance(comp, dict):
        errors.append(f"[{ctx}] comparison 必须为对象")
    else:
        for cf in ["vague", "precise", "whyBetter"]:
            v = comp.get(cf)
            if not isinstance(v, str) or len(v.strip()) < 8:
                errors.append(f"[{ctx}] comparison.{cf} 缺失或过短")
            else:
                check_no_placeholders(v, f"{ctx}.comparison.{cf}", errors)
        if term.get("domain") == "visual-image-video":
            pe = comp.get("preciseEn")
            if not isinstance(pe, str) or len(pe.strip()) < 15:
                errors.append(f"[{ctx}] 视觉/视频类词条必须提供英文提示词 comparison.preciseEn")

    # modelDifferences
    mds = term.get("modelDifferences")
    if not isinstance(mds, list) or len(mds) < 2:
        errors.append(f"[{ctx}] modelDifferences 至少需要 2 条能力范式对比")
    else:
        for i, md in enumerate(mds):
            if not isinstance(md, dict):
                errors.append(f"[{ctx}] modelDifferences[{i}] 必须为对象")
                continue
            p = md.get("paradigm", "")
            b = md.get("behavior", "")
            if not isinstance(p, str) or not p.strip():
                errors.append(f"[{ctx}] modelDifferences[{i}].paradigm 为空")
            elif not any(k in p for k in ALLOWED_PARADIGM_KEYWORDS):
                errors.append(f"[{ctx}] modelDifferences[{i}].paradigm '{p}' 未采用标准模型能力范式命名")
            if not isinstance(b, str) or len(b.strip()) < 22:
                errors.append(f"[{ctx}] modelDifferences[{i}].behavior 过短（<22字）")
            check_no_banned_products(f"{p} {b}", f"{ctx}.modelDifferences[{i}]", errors)
            check_no_placeholders(f"{p} {b}", f"{ctx}.modelDifferences[{i}]", errors)

    # Check mechanism too for banned products
    if isinstance(term.get("mechanism"), str):
        check_no_banned_products(term["mechanism"], f"{ctx}.mechanism", errors)

    # workedExample
    ex = term.get("workedExample")
    if not isinstance(ex, dict):
        errors.append(f"[{ctx}] workedExample 必须为对象")
    else:
        if not isinstance(ex.get("scenario"), str) or len(ex["scenario"].strip()) < 10:
            errors.append(f"[{ctx}] workedExample.scenario 缺失或过短")
        turns = ex.get("turns")
        if not isinstance(turns, list) or len(turns) < 2:
            errors.append(f"[{ctx}] workedExample.turns 至少需要 2 轮对话（User/Assistant）")
        else:
            for i, t in enumerate(turns):
                if not isinstance(t, dict) or t.get("role") not in ("user", "assistant"):
                    errors.append(f"[{ctx}] workedExample.turns[{i}].role 必须为 user 或 assistant")
                elif not isinstance(t.get("content"), str) or len(t["content"].strip()) < 15:
                    errors.append(f"[{ctx}] workedExample.turns[{i}].content 过短")
                else:
                    check_no_placeholders(t["content"], f"{ctx}.workedExample.turns[{i}]", errors)
                    check_no_banned_products(t["content"], f"{ctx}.workedExample.turns[{i}]", errors)
        if not isinstance(ex.get("takeaway"), str) or len(ex["takeaway"].strip()) < 15:
            errors.append(f"[{ctx}] workedExample.takeaway 缺失或过短")

    # pitfalls
    pitfalls = term.get("pitfalls")
    if not isinstance(pitfalls, list) or len(pitfalls) < 2:
        errors.append(f"[{ctx}] pitfalls 至少需要 2 条避坑说明")
    else:
        for i, pf in enumerate(pitfalls):
            if not isinstance(pf, str) or len(pf.strip()) < 12:
                errors.append(f"[{ctx}] pitfalls[{i}] 过短")
            else:
                check_no_placeholders(pf, f"{ctx}.pitfalls[{i}]", errors)

    # related
    related = term.get("related")
    if not isinstance(related, list) or len(related) < 1:
        errors.append(f"[{ctx}] related 至少需要 1 个关联词条")
    else:
        for i, rel in enumerate(related):
            if not isinstance(rel, dict) or not rel.get("id") or not rel.get("relation"):
                errors.append(f"[{ctx}] related[{i}] 需包含 id 与 relation")
            elif rel["id"] == tid:
                errors.append(f"[{ctx}] related[{i}] 不应指向自身")
            elif all_term_ids is not None and rel["id"] not in all_term_ids:
                errors.append(f"[{ctx}] related[{i}].id '{rel['id']}' 不在全量词库 ID 中")

    # svgId
    svg_id = term.get("svgId")
    if svg_id is not None:
        if not isinstance(svg_id, str) or not svg_id.startswith("svg-"):
            errors.append(f"[{ctx}] svgId '{svg_id}' 格式无效")
        elif all_svg_ids is not None and svg_id not in all_svg_ids:
            errors.append(f"[{ctx}] svgId '{svg_id}' 在 svg-diagrams.json 中未定义")


def validate_part_file(part_path: Path, manifest_path: Path | None) -> int:
    data = json.loads(part_path.read_text(encoding="utf-8"))
    terms = data["terms"] if isinstance(data, dict) and "terms" in data else data
    if not isinstance(terms, list):
        print(f"ERROR: {part_path} 必须是术语数组或包含 terms 数组的对象", file=sys.stderr)
        return 1

    all_term_ids: set[str] | None = None
    all_svg_ids: set[str] | None = None
    if manifest_path and manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        all_term_ids = set(manifest.get("allTermIds", []))
        all_svg_ids = {s["svgId"] for s in manifest.get("svgs", [])}

    errors: list[str] = []
    seen: set[str] = set()
    for term in terms:
        tid = term.get("id")
        if tid in seen:
            errors.append(f"重复 term id: {tid}")
        seen.add(tid)
        validate_term(term, all_term_ids, all_svg_ids, errors)

    if errors:
        print(f"VALIDATION FAILED for {part_path} ({len(errors)} errors):", file=sys.stderr)
        for e in errors[:40]:
            print(f"  - {e}", file=sys.stderr)
        if len(errors) > 40:
            print(f"  ... and {len(errors) - 40} more errors", file=sys.stderr)
        return 1

    print(f"OK: {part_path} passed validation ({len(terms)} terms)")
    return 0


def load_and_validate_all() -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any], dict[str, Any]]:
    errors: list[str] = []

    domains_data: list[dict[str, Any]] = []
    all_term_ids: set[str] = set()
    term_map: dict[str, dict[str, Any]] = {}

    for filename, doc_file in DOMAIN_FILES:
        fpath = DATA_DIR / filename
        if not fpath.exists():
            errors.append(f"缺少领域数据文件: {fpath}")
            continue
        payload = json.loads(fpath.read_text(encoding="utf-8"))
        payload["_docFile"] = doc_file
        payload["_dataFile"] = filename
        domains_data.append(payload)
        for t in payload.get("terms", []):
            tid = t.get("id")
            if tid in all_term_ids:
                errors.append(f"全局重复词条 ID: {tid}")
            all_term_ids.add(tid)
            term_map[tid] = t

    svg_path = DATA_DIR / "svg-diagrams.json"
    pain_path = DATA_DIR / "pain-points.json"
    conf_path = DATA_DIR / "confusables.json"

    svgs_data = json.loads(svg_path.read_text(encoding="utf-8")) if svg_path.exists() else {"diagrams": {}}
    pain_data = json.loads(pain_path.read_text(encoding="utf-8")) if pain_path.exists() else {"groups": []}
    conf_data = json.loads(conf_path.read_text(encoding="utf-8")) if conf_path.exists() else {"matrices": []}

    if not svg_path.exists():
        errors.append(f"缺少 SVG 图解库: {svg_path}")
    if not pain_path.exists():
        errors.append(f"缺少痛点反查数据: {pain_path}")
    if not conf_path.exists():
        errors.append(f"缺少易混词辨析数据: {conf_path}")

    all_svg_ids = set(svgs_data.get("diagrams", {}).keys())

    # Validate SVGs
    for sid, sobj in svgs_data.get("diagrams", {}).items():
        if not sobj.get("title") or not sobj.get("caption"):
            errors.append(f"[svg:{sid}] 缺少 title 或 caption")
        svg_str = sobj.get("svg", "")
        if "<svg" not in svg_str or "</svg>" not in svg_str:
            errors.append(f"[svg:{sid}] svg 内容格式不合法")

    # Validate all terms with cross-link checks
    for d in domains_data:
        for t in d.get("terms", []):
            validate_term(t, all_term_ids, all_svg_ids, errors)

    # Validate pain-points
    total_pains = 0
    for g in pain_data.get("groups", []):
        for item in g.get("items", []):
            total_pains += 1
            pid = item.get("id", "<missing>")
            for f in ("pain", "sayInstead", "why"):
                if not item.get(f) or len(str(item[f]).strip()) < 6:
                    errors.append(f"[pain:{pid}] 字段 {f} 缺失或过短")
            tids = item.get("termIds", [])
            if not tids:
                errors.append(f"[pain:{pid}] 至少需要引用 1 个 termId")
            for tid in tids:
                if tid not in all_term_ids:
                    errors.append(f"[pain:{pid}] 引用的 termId '{tid}' 不存在")

    # Validate confusables
    total_conf = 0
    for m in conf_data.get("matrices", []):
        total_conf += 1
        mid = m.get("id", "<missing>")
        for f in ("title", "summary", "quickRule"):
            if not m.get(f) or len(str(m[f]).strip()) < 8:
                errors.append(f"[confusable:{mid}] 字段 {f} 缺失或过短")
        cols = m.get("columns", [])
        rows = m.get("rows", [])
        if len(cols) < 3 or len(rows) < 2:
            errors.append(f"[confusable:{mid}] 至少需要 3 列和 2 行对比数据")
        for r_idx, row in enumerate(rows):
            if len(row) != len(cols):
                errors.append(f"[confusable:{mid}] row[{r_idx}] 列数({len(row)})与 columns({len(cols)})不一致")
        for tid in m.get("termIds", []):
            if tid not in all_term_ids:
                errors.append(f"[confusable:{mid}] 引用的 termId '{tid}' 不存在")

    if errors:
        print(f"\nFULL VALIDATION FAILED ({len(errors)} errors):", file=sys.stderr)
        for e in errors[:60]:
            print(f"  - {e}", file=sys.stderr)
        if len(errors) > 60:
            print(f"  ... and {len(errors) - 60} more errors", file=sys.stderr)
        sys.exit(1)

    print(
        f"Validation PASSED: {len(all_term_ids)} terms, {len(all_svg_ids)} SVGs, "
        f"{total_pains} pain-points, {total_conf} confusable matrices."
    )
    return domains_data, svgs_data, pain_data, conf_data


def md_escape_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", "<br>")


def render_domain_markdown(
    domain_payload: dict[str, Any],
    term_lookup: dict[str, dict[str, Any]],
    svg_diagrams: dict[str, Any],
) -> str:
    meta = domain_payload["domain"]
    terms = domain_payload["terms"]

    # Group by subcategory preserving order
    subcats: list[str] = []
    grouped: dict[str, list[dict[str, Any]]] = {}
    for t in terms:
        sc = t["subcategory"]
        if sc not in grouped:
            subcats.append(sc)
            grouped[sc] = []
        grouped[sc].append(t)

    lines: list[str] = [
        f"# 模块 {meta['code']}：{meta['name']}",
        "",
        f"> **{meta['enName']}** — {meta['description']}",
        f"> 本模块共收录 **{len(terms)}** 条全量深度术语。如需即时搜索、交互式对比与 SVG 图解，请双击打开根目录的 [`index.html`](../index.html)。",
        "",
        "## 本章目录",
        "",
    ]
    for idx, sc in enumerate(subcats, 1):
        lines.append(f"### {meta['code']}.{idx} {sc}（{len(grouped[sc])} 词）")
        lines.append("")
        for t in grouped[sc]:
            badge = " `[含SVG图解]`" if t.get("svgId") else ""
            lines.append(f"- **{t['zh']}**（{t['en']}）{badge} — {t['summary']}")
        lines.append("")

    lines.append("---")
    lines.append("")

    for idx, sc in enumerate(subcats, 1):
        lines.append(f"## {meta['code']}.{idx} {sc}")
        lines.append("")
        for t in grouped[sc]:
            lines.append(f"### {t['zh']}（{t['en']}）")
            lines.append("")
            lines.append(f"- **词条 ID**：`{t['id']}` | **检索标签**：{'、'.join(f'`{tg}`' for tg in t['tags'])}")
            lines.append(f"- **一句话定位**：{t['summary']}")
            lines.append("")
            lines.append("#### 1. 当你脑子里想说（大白话反查）")
            for intent in t["plainIntents"]:
                lines.append(f"- “{intent}”")
            lines.append("")
            lines.append("#### 2. 核心定义与生效边界")
            lines.append(t["definition"])
            lines.append("")

            if t.get("svgId") and t["svgId"] in svg_diagrams:
                sd = svg_diagrams[t["svgId"]]
                lines.append(f"> **视觉图解说明（{sd['title']}）**：{sd['caption']}（可在 `index.html` 中查看完整矢量示意图）")
                lines.append("")

            comp = t["comparison"]
            lines.append("#### 3. 模糊写法 vs 精准写法")
            lines.append(f"- **❌ 模糊写法**：{comp['vague']}")
            lines.append(f"- **✅ 精准写法（中文）**：")
            lines.append("```text")
            lines.append(comp["precise"])
            lines.append("```")
            if comp.get("preciseEn"):
                lines.append(f"- **✅ 精准写法（英文 Prompt 片段）**：")
                lines.append("```text")
                lines.append(comp["preciseEn"])
                lines.append("```")
            lines.append(f"- **为什么更有效**：{comp['whyBetter']}")
            lines.append("")

            lines.append("#### 4. 底层作用原理")
            lines.append(t["mechanism"])
            lines.append("")

            lines.append("#### 5. 不同能力范式模型的响应差异")
            lines.append("")
            lines.append("| 模型能力范式 | 响应特征与提示词微调建议 |")
            lines.append("| :--- | :--- |")
            for md in t["modelDifferences"]:
                lines.append(f"| **{md_escape_cell(md['paradigm'])}** | {md_escape_cell(md['behavior'])} |")
            lines.append("")

            ex = t["workedExample"]
            lines.append("#### 6. 完整实战案例")
            lines.append(f"**场景**：{ex['scenario']}")
            lines.append("")
            for turn in ex["turns"]:
                role_label = "👤 用户" if turn["role"] == "user" else "🤖 AI"
                lines.append(f"> **{role_label}**：{turn['content'].replace(chr(10), chr(10) + '> ')}")
                lines.append(">")
            if lines[-1] == ">":
                lines.pop()
            lines.append("")
            lines.append(f"**案例要点**：{ex['takeaway']}")
            lines.append("")

            lines.append("#### 7. 常见踩坑与反效果边界")
            for pf in t["pitfalls"]:
                lines.append(f"- ⚠️ {pf}")
            lines.append("")

            rel_parts = []
            for r in t["related"]:
                target = term_lookup.get(r["id"])
                label = f"{target['zh']}（`{r['id']}`）" if target else f"`{r['id']}`"
                rel_parts.append(f"**{r['relation']}**：{label}")
            lines.append(f"**关联与延伸**：{' · '.join(rel_parts)}")
            lines.append("")
            lines.append("---")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_pain_points_markdown(
    pain_data: dict[str, Any],
    term_lookup: dict[str, dict[str, Any]],
) -> str:
    total = sum(len(g["items"]) for g in pain_data["groups"])
    lines = [
        "# 高频痛点反查表（大白话 → 精准术语）",
        "",
        f"> 共收录 **{total}** 组高频表达痛点。写提示词卡壳时，直接按你脑海里的日常想法检索对应的专业术语与即用句式。",
        "",
    ]
    for g in pain_data["groups"]:
        lines.append(f"## {g['title']}（{len(g['items'])} 组）")
        lines.append("")
        lines.append("| 当你心里想说（大白话痛点） | 精准术语组合 | 直接可抄的提示词写法 | 提效关键 |")
        lines.append("| :--- | :--- | :--- | :--- |")
        for item in g["items"]:
            terms_str = " / ".join(
                f"**{term_lookup[tid]['zh']}**（{term_lookup[tid]['en']}）"
                for tid in item["termIds"]
                if tid in term_lookup
            )
            lines.append(
                f"| {md_escape_cell(item['pain'])} | {md_escape_cell(terms_str)} | "
                f"`{md_escape_cell(item['sayInstead'])}` | {md_escape_cell(item['why'])} |"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_confusables_markdown(
    conf_data: dict[str, Any],
    term_lookup: dict[str, dict[str, Any]],
) -> str:
    matrices = conf_data["matrices"]
    lines = [
        "# 易混近义词辨析矩阵",
        "",
        f"> 共收录 **{len(matrices)}** 组在写 AI 提示词时最容易混用的近义/关联概念，厘清边界、避开误用。",
        "",
    ]
    for idx, m in enumerate(matrices, 1):
        lines.append(f"## {idx}. {m['title']}")
        lines.append("")
        lines.append(f"> {m['summary']}")
        lines.append("")
        cols = m["columns"]
        lines.append("| " + " | ".join(md_escape_cell(c) for c in cols) + " |")
        lines.append("| " + " | ".join(":---" for _ in cols) + " |")
        for row in m["rows"]:
            lines.append("| " + " | ".join(md_escape_cell(cell) for cell in row) + " |")
        lines.append("")
        lines.append(f"**一句话选型口诀**：{m['quickRule']}")
        ref_str = " · ".join(
            f"**{term_lookup[tid]['zh']}**（`{tid}`）"
            for tid in m["termIds"]
            if tid in term_lookup
        )
        lines.append(f"**涉及词条**：{ref_str}")
        lines.append("")
        lines.append("---")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_readme(
    domains_data: list[dict[str, Any]],
    svgs_data: dict[str, Any],
    pain_data: dict[str, Any],
    conf_data: dict[str, Any],
) -> str:
    total_terms = sum(len(d["terms"]) for d in domains_data)
    total_svgs = len(svgs_data.get("diagrams", {}))
    total_pains = sum(len(g["items"]) for g in pain_data.get("groups", []))
    total_conf = len(conf_data.get("matrices", []))

    lines = [
        "# AI 提示词全场景深度术语百科（Prompt Terminology Encyclopedia）",
        "",
        "一份面向**精准表达想法、理解底层机理、长期系统精读**的个人 AI 提示词全场景知识库。",
        "",
        f"- **全量深度词条**：**{total_terms}** 条（覆盖五大核心场景，每条均含大白话反查、模糊 vs 精准对比、底层原理、模型能力范式差异、完整多轮实战案例与避坑指南）",
        f"- **高频痛点反查表**：**{total_pains}** 组日常口语到专业术语的即用映射",
        f"- **易混近义词辨析矩阵**：**{total_conf}** 组易混概念横向对比与选型口诀",
        f"- **原创内联 SVG 视觉图解**：**{total_svgs}** 张（覆盖 UI 布局、PPT 版式、摄影构图、布光、运镜、数理几何与 C 内存模型）",
        "",
        "---",
        "",
        "## 快速开始",
        "",
        "1. **在线网页版（GitHub Pages）**：直接访问 [https://silaslevin.github.io/ai-prompt-terminology/](https://silaslevin.github.io/ai-prompt-terminology/)（电脑、平板与手机浏览器均可直接查词）。",
        "2. **本地交互式离线检索网页**：直接双击打开 [`index.html`](./index.html) —— 零联网依赖、无需启动服务器，支持暖纸亮色 / 深色护眼切换、搜大白话与中英文、一键复制提示词、展开深度详情抽屉与 SVG 图解。",
        "3. **模块化 Markdown 知识库（适合阅读、笔记与喂给 AI）**：直接浏览 [`docs/`](./docs/) 目录。",
        "",
        "---",
        "",
        "## 知识库目录",
        "",
        "| 模块 | 领域名称 | 词条数 | Markdown 文档 | 数据源文件 |",
        "| :--- | :--- | :---: | :--- | :--- |",
    ]
    for d in domains_data:
        m = d["domain"]
        lines.append(
            f"| **{m['code']}** | {m['name']} | {len(d['terms'])} | "
            f"[{d['_docFile']}](./docs/{d['_docFile']}) | `data/{d['_dataFile']}` |"
        )
    lines.extend([
        "",
        "### 专项速查文档",
        "",
        f"- **[高频痛点反查表（{total_pains} 组）](./docs/高频痛点反查表.md)** — 卡壳时先按“我心里想说的话”反查",
        f"- **[易混近义词辨析矩阵（{total_conf} 组）](./docs/易混近义词辨析矩阵.md)** — 彻底分清相近术语的边界与适用时机",
        "",
        "---",
        "",
        "## 单一数据源维护与扩充指南",
        "",
        "本项目采用 **JSON 单一数据源（Single Source of Truth）** 架构：",
        "",
        "1. 所有原始词条位于 `data/01-*.json` ~ `data/05-*.json`，痛点表在 `data/pain-points.json`，辨析矩阵在 `data/confusables.json`，图解在 `data/svg-diagrams.json`。",
        "2. 随时在对应 JSON 中新增或修改词条（可手动编辑或直接让 AI 按同结构补充）。",
        "3. 在项目根目录运行同步脚本，自动执行完整字段/引用/范式校验并重新生成全部 Markdown 与 `index.html`：",
        "",
        "```powershell",
        "python scripts/build.py",
        "```",
        "",
        "如果只想校验数据不覆写生成物，可运行：",
        "",
        "```powershell",
        "python scripts/build.py --validate-only",
        "```",
        "",
    ])
    return "\n".join(lines)


def build_html(
    domains_data: list[dict[str, Any]],
    svgs_data: dict[str, Any],
    pain_data: dict[str, Any],
    conf_data: dict[str, Any],
) -> str:
    if not TEMPLATE_PATH.exists():
        print(f"ERROR: 缺少 HTML 模板文件: {TEMPLATE_PATH}", file=sys.stderr)
        sys.exit(1)

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    bundle = {
        "domains": [
            {
                **d["domain"],
                "docFile": d["_docFile"],
                "count": len(d["terms"]),
            }
            for d in domains_data
        ],
        "terms": [t for d in domains_data for t in d["terms"]],
        "svgs": svgs_data.get("diagrams", {}),
        "painGroups": pain_data.get("groups", []),
        "confusables": conf_data.get("matrices", []),
    }
    # Prevent closing </script> injection inside inline JSON
    json_payload = json.dumps(bundle, ensure_ascii=False).replace("</", "<\\/")
    if "__ENC_DATA_PAYLOAD__" not in template:
        print("ERROR: template.html 缺少 __ENC_DATA_PAYLOAD__ 占位标记", file=sys.stderr)
        sys.exit(1)
    return template.replace("__ENC_DATA_PAYLOAD__", json_payload)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and build AI Prompt Terminology Encyclopedia")
    parser.add_argument("--validate-only", action="store_true", help="Validate data/ without generating outputs")
    parser.add_argument("--validate-part", type=str, help="Validate a single partial JSON file")
    parser.add_argument("--manifest", type=str, help="Optional manifest.json path for cross-link checks in --validate-part")
    args = parser.parse_args()

    if args.validate_part:
        mp = Path(args.manifest) if args.manifest else None
        return validate_part_file(Path(args.validate_part), mp)

    domains_data, svgs_data, pain_data, conf_data = load_and_validate_all()
    if args.validate_only:
        return 0

    term_lookup = {t["id"]: t for d in domains_data for t in d["terms"]}
    svg_diagrams = svgs_data.get("diagrams", {})

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    for d in domains_data:
        md = render_domain_markdown(d, term_lookup, svg_diagrams)
        (DOCS_DIR / d["_docFile"]).write_text(md, encoding="utf-8")

    (DOCS_DIR / "高频痛点反查表.md").write_text(
        render_pain_points_markdown(pain_data, term_lookup), encoding="utf-8"
    )
    (DOCS_DIR / "易混近义词辨析矩阵.md").write_text(
        render_confusables_markdown(conf_data, term_lookup), encoding="utf-8"
    )
    (ROOT / "README.md").write_text(
        render_readme(domains_data, svgs_data, pain_data, conf_data), encoding="utf-8"
    )

    html = build_html(domains_data, svgs_data, pain_data, conf_data)
    (ROOT / "index.html").write_text(html, encoding="utf-8")

    print(f"Build COMPLETE:")
    print(f"  - README.md")
    print(f"  - docs/ ({len(domains_data) + 2} markdown files)")
    print(f"  - index.html ({len(html.encode('utf-8')) / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
