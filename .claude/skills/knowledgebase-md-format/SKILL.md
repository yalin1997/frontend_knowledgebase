---
name: knowledgebase-md-format
description: Converts or authors research/survey content into the knowledge base markdown format consumed by build.py. Use when given raw notes, papers, or poorly-formatted markdown that needs to be structured for this project's build system.
---

# Knowledge Base Markdown Format

## Overview

This project's `build.py` reads `source/*.md` files and generates `index.html`. The markdown format is a strict custom dialect — standard GitHub Markdown is **not** equivalent. When given unformatted research content, this skill produces spec-compliant markdown that renders correctly and looks production-quality.

## When to Use

- Converting a research paper, notes, or dump text into a new `source/*.md` file
- Fixing an existing `.md` that is mis-formatted and breaks the build or renders badly
- Adding a new document to the knowledge base

## The Format Spec

### Frontmatter (required, always first)

```
---
title:       (required) Full document title shown in the hero header
subtitle:    (optional) One-line English/mixed subtitle under the title
icon:        (optional) Single emoji shown in sidebar nav, default 📄
color:       (optional) blue | green | amber | purple | red | cyan | pink | orange | teal | indigo
date:        (optional) Date range, e.g. 2024–2026
tags:        (optional) Comma-separated tags, e.g. AI Agent, Tool Use, LLM
description: (optional) 1–2 sentence abstract shown in the hero body paragraph
---
```

**Color meanings — pick deliberately:**

| Color | Suitable for |
|-------|-------------|
| blue | General tech / AI / engineering |
| green | Security, safety, correctness |
| amber | Warnings, trade-offs, performance |
| purple | Research, theory, academic |
| red | Critical risks, vulnerabilities |
| cyan | Protocols, standards, infrastructure |
| indigo | Multi-agent, orchestration |

If omitted, colors are auto-assigned in palette order across documents.

---

### Block Elements

#### `##` Section (h2) — main chapter

```markdown
## 一、功能導向工具使用
> 幫 AI 補足「程式庫與 API」的說明書
```

- The line immediately after `##` starting with `> ` (without `[!`) becomes the section subtitle — keep it under 30 characters.
- Use Chinese ordinal prefixes (`一、二、三、...`) for numbered documents; omit for reference docs.
- Every `##` creates an entry in the sidebar nav and an overview card.

#### `###` Subsection (h3)

```markdown
### 1.1 API 主動搜尋與對齊機制
```

- Appears indented under its parent section in the sidebar.
- Rendered as a card with a colored left border inside the section.
- Do **not** add a `>` subtitle after `###`.

#### Callout `> [!TYPE] Title`

```markdown
> [!KEY] 核心設計：不對稱的資訊封鎖
> Programmer 與 Test Designer 在**資訊隔離**的狀態下各自工作...
> 多行 body 直接繼續以 `>` 開頭。
```

Four types and their intent:

| Type | Color | Use for |
|------|-------|---------|
| `KEY` | Blue | Key insight, core mechanism, design principle |
| `NOTE` | Green | Supplemental clarification, neutral observation |
| `WARN` | Red | Risk, caveat, security concern, limitation |
| `TIP` | Amber | Practical recommendation, best practice |

- Title is optional but strongly recommended — it anchors the callout visually.
- Body supports full inline markdown (`**bold**`, `` `code` ``, `$math$`).
- Multi-line: every body line must start with `> `.

#### Pipe Table

```markdown
| 欄位標題 A | 欄位標題 B | 欄位標題 C |
|-----------|-----------|-----------|
| 內容一    | 內容二    | 內容三    |
```

**Table writing rules:**
- First column is the "key" column — keep it concise (≤ 10 characters ideally), it renders bold in the accent color.
- Header cells: do **not** use `white-space: nowrap` values — keep them short enough to read when wrapped.
- Cell content: avoid mid-sentence linebreaks; write each cell as a complete, self-contained phrase.
- For 4-column dense tables with long Chinese text, aim for ≤ 25 characters per non-key cell to prevent over-wrapping.
- Separator row (`|---|`) must be present and have the same column count.

#### Display Math Block

```markdown
$$
\text{整合開銷（無 MCP）} = N \times M \quad\Longrightarrow\quad \text{整合開銷（有 MCP）} = N + M
$$
```

- Opening and closing `$$` must be on their **own lines**.
- Rendered via MathJax; use standard LaTeX notation.
- Use `\text{}` for Chinese/mixed labels inside formulas.

#### Fenced Code Block

````markdown
```python
def example():
    return "hello"
```
````

- Language tag is shown as a badge — use lowercase: `python`, `json`, `bash`, `typescript`, etc.
- Rendered with dark background (`#1e293b`); no syntax highlighting (plain text coloring).

#### Unordered List `- item`

```markdown
- **標題（Term）：** 說明文字，可以很長，會自動折行。
- **另一項目：** 內容可以包含 `code`、**bold**、*italic*。
```

- Each item is rendered with a `▸` bullet aligned to the left.
- The content is wrapped in a single `<span>` so inline elements (`<strong>`, `<em>`) do **not** cause unexpected line breaks — write the item as a continuous sentence.
- For "term: description" patterns, bold the term: `**Term：** description`.

#### Ordered List `1. item`

```markdown
1. 第一步驟說明
2. 第二步驟說明
3. 第三步驟說明
```

- Renders with numeric bullets.
- Same inline rules as unordered lists.

#### Blockquote `> text`

```markdown
> 這是一段引用文字，以灰色左邊框樣式顯示。
```

- A plain `> ` (without `[!TYPE]`) renders as a muted blockquote.
- Use for citations, brief context notes, or secondary information.

#### Horizontal Rule

```markdown
---
```

- Renders as a thin divider line. Use sparingly — section boundaries already provide visual separation.

#### Raw HTML Passthrough

Any line starting with `<` is treated as a raw HTML block and passed through unchanged. Use this for custom components already defined in the CSS:

```html
<div class="vibe-grid">
  <div class="vibe-card">
    <span class="vibe-pct" style="color:#2563eb">42%</span>
    <div class="vibe-name">標題</div>
    <div class="vibe-desc">說明文字</div>
  </div>
</div>
```

Available raw HTML component classes: `vibe-grid`, `vibe-card`, `vibe-pct`, `vibe-name`, `vibe-desc`.

---

### Inline Syntax

| Syntax | Output |
|--------|--------|
| `**text**` | **Bold** |
| `*text*` | *Italic* |
| `` `code` `` | Inline code (pink monospace) |
| `$formula$` | Inline MathJax |
| `$$formula$$` | Display MathJax (inline variant) |
| `[text](url)` | Hyperlink (opens in new tab) |

---

## Document Structure Pattern

Every well-formed document follows this skeleton:

```
---
(frontmatter)
---

(1–2 paragraph introduction — context and motivation)

> [!KEY] 核心焦點
> (one callout summarising what this doc covers)

## 一、First Section
> short subtitle

(intro paragraph for the section)

### 1.1 First Subsection

(body paragraphs, lists, callouts, tables, code blocks as needed)

### 1.2 Second Subsection

...

## 二、Second Section
> short subtitle

...

## N、結論
> 演進總結與未來展望

(bullet-point summary of each section's takeaway)

> [!KEY] 未來展望
> (closing forward-looking callout)
```

---

## Content Quality Rules

**Hierarchy:** Never put content that belongs in a `###` subsection directly under `##` without a subsection header. Each `##` section should have 2–4 `###` subsections.

**Callout density:** One callout per subsection is ideal. Two is acceptable if both are meaningfully different types. Three or more in the same subsection creates visual noise.

**Table placement:** Tables belong at the *end* of a `##` section or `###` subsection as a comparison summary — not at the top as an introduction.

**List vs prose:** Use lists when you have 3+ parallel items of equal weight. For 1–2 items, write prose. For "term: explanation" patterns, bold-prefix lists are preferred over tables.

**First column of tables:** Keep the key column short and distinctive — it renders in the accent color and bold. Long key cells undermine the visual hierarchy.

**Inline code:** Use backtick `` `code` `` for: filenames, function names, CLI commands, technical identifiers, format markers like `<COMP>`. Do not use it for emphasis.

**Math:** Use MathJax (`$...$` or `$$...$$`) for any formula or quantitative relationship. Do not approximate with Unicode symbols (×, →, ≈) in running prose when a proper formula is cleaner.

---

## Common Mistakes to Avoid

| Mistake | Correct approach |
|---------|-----------------|
| Using `####` or deeper headings | Only `##` and `###` are supported — restructure into subsections |
| `> subtitle` after `###` | Subtitles only work after `##`; omit after `###` |
| Blank line inside a callout body | Callout ends at the first non-`>` line; keep body continuous |
| Table without separator row | Always include `\|---|` separator as second row |
| Very long first-column table cell | Keep key column ≤ 12 chars; move detail to other columns |
| Nested lists (indented `- `) | Not supported — flatten to sequential items |
| HTML blocks not starting at column 0 | Raw HTML must start at the beginning of the line (no leading spaces) |
| Frontmatter `tags` with quotes | Write as plain CSV: `tags: AI Agent, Tool Use` not `tags: "AI Agent"` |

---

## Build & Verify

After writing or editing a source file, always rebuild:

```bash
python3 build.py
```

Expected output:
```
  ◎ filename.md
✓  index.html  (XX KB, N doc)  — YYYY-MM-DD HH:MM
```

If the build exits with an error or the file size drops significantly, check for unclosed code fences (` ``` `) or malformed frontmatter.
