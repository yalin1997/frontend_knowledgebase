# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Is

A static knowledge base builder. `build.py` reads every `source/*.md` file and generates a single `index.html` — a self-contained, client-side knowledge base with a fixed sidebar, full-text search, MathJax support, and print-to-PDF. The site is deployed to GitHub Pages on every push to `main` via `.github/workflows/static.yml`.

## Build

```bash
python3 build.py
```

Expected output:
```
  ◎ filename.md
✓  index.html  (XX KB, N doc)  — YYYY-MM-DD HH:MM
```

There are no tests, no linter, and no package manager. The only runtime dependency is Python 3 (stdlib only). If the output file size drops significantly after a build, check for unclosed code fences or malformed frontmatter in the source files.

## Adding or Editing Content

All content lives in `source/*.md`. Files are processed in alphabetical order; each produces one document in the sidebar and one `<article>` in the page.

The markdown dialect is **not** standard GitHub Markdown — `build.py` implements its own parser. Key rules:

- **Frontmatter** (`---...---`) must come first. Required field: `title`. Optional: `subtitle`, `icon` (emoji), `color` (blue|green|amber|purple|red|cyan|pink|orange|teal|indigo), `date`, `tags`, `description`.
- **Headings**: only `##` (section) and `###` (subsection) are supported. `####` and deeper are silently ignored.
- **Section subtitle**: a `> text` line immediately after `##` (not starting with `> [!`) becomes the subtitle shown under the section header in the overview card and page.
- **Callouts**: `> [!KEY]`, `> [!NOTE]`, `> [!WARN]`, `> [!TIP]` — every body line must start with `> `. A blank line ends the callout.
- **Display math**: opening and closing `$$` must each be on their own line.
- **Raw HTML passthrough**: any line starting with `<` is passed through verbatim. The CSS defines `.vibe-grid`, `.vibe-card`, `.vibe-pct`, `.vibe-name`, `.vibe-desc` for custom stat widgets.
- **Nested lists** are not supported — flatten to sequential items.
- **Frontmatter `tags`**: plain CSV (`tags: AI Agent, Tool Use`), no quotes.

The `knowledgebase-md-format` skill (`.claude/skills/knowledgebase-md-format/SKILL.md`) contains the full format spec with examples — invoke it via `/knowledgebase-md-format` when authoring new documents.

## Architecture

```
build.py          — single-file build script (no deps)
  parse_frontmatter()  — extracts YAML-like frontmatter
  tokenize()           — converts markdown body to a flat token list
  inline()             — converts inline markdown to HTML
  render_document()    — generates sidebar nav + article HTML for one doc
  build()              — orchestrates all docs → index.html
  HTML_TEMPLATE        — the entire page shell (CSS + JS) as a string constant

source/           — one .md file per knowledge base document
index.html        — generated output; committed to repo for GitHub Pages
```

`build.py` embeds the complete HTML template (styles + JS) as the `HTML_TEMPLATE` string constant at the bottom of the file. The generated page uses `IntersectionObserver` for active-nav highlighting and a `TreeWalker`-based search that highlights matches in the live DOM.

## Deployment

GitHub Pages serves `index.html` directly from the repo root on the `main` branch. To publish new content: edit or add `source/*.md`, run `python3 build.py`, commit both the `.md` and the regenerated `index.html`, and push to `main`.
