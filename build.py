#!/usr/bin/env python3
"""
build.py — Knowledge Base Builder
Usage: python build.py

Reads all source/*.md files → generates index.html.

── .md Convention ──────────────────────────────────────────
  Frontmatter (---...---) fields:
    title       required
    subtitle    optional, shown under hero title
    icon        optional emoji, default 📄
    color       optional: blue|green|amber|purple|red|cyan|pink|orange|teal|indigo
    date        optional, e.g. 2024–2026
    tags        optional, comma-separated or [a, b, c]
    description optional, shown in hero body

  Block elements:
    ## Section Title          ← main section (h2)
        > subtitle            ← optional subtitle on next line
    ### Subsection Title      ← subsection (h3)
    > [!KEY] Title            ← callout (types: KEY NOTE WARN TIP)
    >   body (multi-line OK)
    | col | col |             ← pipe table
    $$                        ← display math block (MathJax)
      formula
    $$
    ```lang                   ← fenced code block
      code
    ```
    <tag>...</tag>            ← raw HTML passthrough
    - item                    ← unordered list
    1. item                   ← ordered list
    ---                       ← horizontal divider

  Inline: **bold** *italic* `code`  $math$  $$display-math$$
──────────────────────────────────────────────────────────────
"""

import re, sys
from pathlib import Path
from datetime import datetime

# ── Color palette ──────────────────────────────────────────────────────────────
PALETTE = {
    'blue':   '#2563eb',
    'green':  '#059669',
    'amber':  '#d97706',
    'purple': '#7c3aed',
    'red':    '#dc2626',
    'cyan':   '#0891b2',
    'pink':   '#db2777',
    'orange': '#ea580c',
    'teal':   '#0d9488',
    'indigo': '#4f46e5',
}
AUTO_COLORS = list(PALETTE.keys())

CALLOUT_STYLES = {
    'KEY':  ('#2563eb', '#eff6ff'),
    'NOTE': ('#059669', '#ecfdf5'),
    'WARN': ('#dc2626', '#fef2f2'),
    'TIP':  ('#d97706', '#fffbeb'),
}


# ══════════════════════════════════════════════════════════════
#  PARSER
# ══════════════════════════════════════════════════════════════

def parse_frontmatter(text: str) -> tuple:
    """Return (meta_dict, body_str). Handles simple key: value YAML."""
    if not text.startswith('---'):
        return {}, text
    end = text.find('\n---', 3)
    if end == -1:
        return {}, text
    fm_raw = text[3:end].strip()
    body = text[end + 4:].strip()
    meta = {}
    for line in fm_raw.splitlines():
        if ':' in line:
            k, _, v = line.partition(':')
            k, v = k.strip(), v.strip()
            if v.startswith('[') and v.endswith(']'):
                v = [t.strip() for t in v[1:-1].split(',')]
            meta[k] = v
    return meta, body


def slugify(text: str) -> str:
    text = re.sub(r'[^\w一-鿿぀-ヿ]+', '-', text)
    return text.strip('-').lower()[:40]


def tokenize(body: str) -> list:
    """
    Convert markdown body to a flat list of block token dicts.
    Token types: h2, h3, p, ul, ol, table, math, callout, blockquote,
                 code, raw, hr
    """
    tokens = []
    lines = body.split('\n')
    i = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # ── blank ─────────────────────────────────────────────────────────
        if not stripped:
            i += 1
            continue

        # ── raw HTML block ─────────────────────────────────────────────────
        if re.match(r'^<[a-zA-Z/]', stripped):
            html_lines = [line]
            i += 1
            # Collect until blank line
            while i < len(lines) and lines[i].strip():
                html_lines.append(lines[i])
                i += 1
            tokens.append({'type': 'raw', 'html': '\n'.join(html_lines)})
            continue

        # ── math block $$ ... $$ ───────────────────────────────────────────
        if stripped == '$$':
            math_lines = []
            i += 1
            while i < len(lines) and lines[i].strip() != '$$':
                math_lines.append(lines[i])
                i += 1
            tokens.append({'type': 'math', 'text': '\n'.join(math_lines)})
            i += 1  # skip closing $$
            continue

        # ── fenced code block ──────────────────────────────────────────────
        if stripped.startswith('```'):
            lang = stripped[3:].strip()
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                code_lines.append(lines[i])
                i += 1
            tokens.append({'type': 'code', 'lang': lang,
                           'text': '\n'.join(code_lines)})
            i += 1  # skip closing ```
            continue

        # ── h2 ────────────────────────────────────────────────────────────
        if line.startswith('## '):
            title = line[3:].strip()
            sub = ''
            # Optional subtitle: next non-blank line starting with '> '
            # but NOT '> [!' (which is a callout)
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if (j < len(lines)
                    and lines[j].startswith('> ')
                    and not lines[j].startswith('> [!')):
                sub = lines[j][2:].strip()
                i = j + 1
            else:
                i += 1
            tokens.append({'type': 'h2', 'title': title, 'sub': sub,
                           'slug': slugify(title)})
            continue

        # ── h3 ────────────────────────────────────────────────────────────
        if line.startswith('### '):
            title = line[4:].strip()
            tokens.append({'type': 'h3', 'title': title,
                           'slug': slugify(title)})
            i += 1
            continue

        # ── callout > [!TYPE] ──────────────────────────────────────────────
        m = re.match(r'^> \[!(\w+)\]\s*(.*)', line)
        if m:
            kind = m.group(1).upper()
            title = m.group(2).strip()
            body_lines = []
            i += 1
            while i < len(lines) and lines[i].startswith('>'):
                body_lines.append(lines[i][1:].lstrip(' '))
                i += 1
            tokens.append({'type': 'callout', 'kind': kind, 'title': title,
                           'body': '\n'.join(body_lines)})
            continue

        # ── blockquote (generic '> ') ──────────────────────────────────────
        if line.startswith('> '):
            bq_lines = []
            while i < len(lines) and lines[i].startswith('> '):
                bq_lines.append(lines[i][2:])
                i += 1
            tokens.append({'type': 'blockquote',
                           'text': ' '.join(bq_lines)})
            continue

        # ── pipe table ────────────────────────────────────────────────────
        if '|' in line and stripped.startswith('|'):
            tbl_lines = [line]
            i += 1
            while i < len(lines) and '|' in lines[i] and lines[i].strip().startswith('|'):
                tbl_lines.append(lines[i])
                i += 1
            tokens.append({'type': 'table', 'lines': tbl_lines})
            continue

        # ── unordered list ────────────────────────────────────────────────
        if re.match(r'^[-*]\s', line):
            items = []
            while i < len(lines) and re.match(r'^[-*]\s', lines[i]):
                items.append(lines[i][2:].strip())
                # Handle continuation lines (indented)
                i += 1
                while i < len(lines) and lines[i].startswith('  '):
                    items[-1] += ' ' + lines[i].strip()
                    i += 1
            tokens.append({'type': 'ul', 'items': items})
            continue

        # ── ordered list ──────────────────────────────────────────────────
        if re.match(r'^\d+\.\s', line):
            items = []
            while i < len(lines) and re.match(r'^\d+\.\s', lines[i]):
                items.append(re.sub(r'^\d+\.\s', '', lines[i]).strip())
                i += 1
            tokens.append({'type': 'ol', 'items': items})
            continue

        # ── horizontal rule ───────────────────────────────────────────────
        if re.match(r'^-{3,}\s*$', stripped) or re.match(r'^={3,}\s*$', stripped):
            tokens.append({'type': 'hr'})
            i += 1
            continue

        # ── paragraph ─────────────────────────────────────────────────────
        para_lines = [line]
        i += 1
        while i < len(lines):
            nxt = lines[i]
            if (not nxt.strip()
                    or nxt.startswith('#')
                    or nxt.startswith('> ')
                    or nxt.startswith('|')
                    or re.match(r'^[-*]\s', nxt)
                    or re.match(r'^\d+\.\s', nxt)
                    or re.match(r'^-{3,}', nxt)
                    or nxt.strip() == '$$'
                    or nxt.strip().startswith('```')
                    or re.match(r'^<[a-zA-Z/]', nxt.strip())):
                break
            para_lines.append(nxt)
            i += 1
        tokens.append({'type': 'p', 'text': ' '.join(para_lines)})

    return tokens


# ══════════════════════════════════════════════════════════════
#  INLINE RENDERER
# ══════════════════════════════════════════════════════════════

def inline(text: str) -> str:
    """Convert inline markdown to HTML (bold, italic, code, links)."""
    # Bold
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text, flags=re.DOTALL)
    # Italic (not inside **)
    text = re.sub(r'(?<!\*)\*([^*\n]+?)\*(?!\*)', r'<em>\1</em>', text)
    # Inline code
    text = re.sub(r'`([^`\n]+?)`', r'<code>\1</code>', text)
    # Markdown links [text](url)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)',
                  r'<a href="\2" target="_blank" rel="noopener">\1</a>', text)
    return text


# ══════════════════════════════════════════════════════════════
#  BLOCK RENDERERS
# ══════════════════════════════════════════════════════════════

def render_table(lines: list, color: str) -> str:
    rows = []
    for line in lines:
        # Skip separator rows (---|---|---)
        clean = line.strip().strip('|')
        if re.match(r'^[\s|:\-]+$', clean):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        rows.append(cells)
    if not rows:
        return ''
    th = ''.join(f'<th>{inline(h)}</th>' for h in rows[0])
    tbody = ''
    for row in rows[1:]:
        tds = ''.join(f'<td>{inline(c)}</td>' for c in row)
        tbody += f'<tr>{tds}</tr>\n'
    return (f'<div class="tbl-wrap">\n'
            f'<table class="tbl">\n'
            f'<thead><tr>{th}</tr></thead>\n'
            f'<tbody>{tbody}</tbody>\n'
            f'</table>\n</div>\n')


def render_callout(tok: dict) -> str:
    kind = tok['kind']
    fg, bg = CALLOUT_STYLES.get(kind, ('#374151', '#f9fafb'))
    title_html = (f'<div class="callout-label" style="color:{fg}">'
                  f'{inline(tok["title"])}</div>' if tok['title'] else '')
    body_text = tok['body'].strip()
    body_html = f'<div class="callout-body">{inline(body_text)}</div>'
    return (f'<div class="callout" style="--cc:{fg};background:{bg};'
            f'border-left-color:{fg}">'
            f'{title_html}{body_html}</div>\n')


def render_simple_token(tok: dict, color: str) -> str:
    """Render tokens that don't affect section/subsec structure."""
    t = tok['type']

    if t == 'raw':
        return tok['html'] + '\n'

    if t == 'math':
        return f'<div class="math-block">$$\n{tok["text"]}\n$$</div>\n'

    if t == 'code':
        import html as _h
        escaped = _h.escape(tok['text'])
        lang = tok.get('lang', '')
        lang_badge = (f'<span class="code-lang">{lang}</span>' if lang else '')
        return (f'<div class="code-wrap">{lang_badge}'
                f'<pre class="code-block"><code>{escaped}</code></pre></div>\n')

    if t == 'p':
        return f'<p class="body">{inline(tok["text"])}</p>\n'

    if t == 'ul':
        items = ''.join(f'<li><span>{inline(item)}</span></li>\n' for item in tok['items'])
        return f'<ul class="feat-list">{items}</ul>\n'

    if t == 'ol':
        items = ''.join(f'<li>{inline(item)}</li>\n' for item in tok['items'])
        return f'<ol class="feat-list feat-ol">{items}</ol>\n'

    if t == 'callout':
        return render_callout(tok)

    if t == 'blockquote':
        return f'<blockquote class="bq">{inline(tok["text"])}</blockquote>\n'

    if t == 'table':
        return render_table(tok['lines'], color)

    if t == 'hr':
        return '<hr class="divider">\n'

    return ''


# ══════════════════════════════════════════════════════════════
#  DOCUMENT RENDERER
# ══════════════════════════════════════════════════════════════

def render_document(meta: dict, tokens: list, color: str, doc_idx: int) -> tuple:
    """
    Returns (sidebar_nav_html, main_content_html).
    """
    title = meta.get('title', f'Document {doc_idx + 1}')
    subtitle = meta.get('subtitle', '')
    icon = meta.get('icon', '📄')
    date_str = meta.get('date', '')
    tags_raw = meta.get('tags', [])
    tags = tags_raw if isinstance(tags_raw, list) else [t.strip() for t in str(tags_raw).split(',')]
    description = meta.get('description', subtitle)

    hex_color = PALETTE.get(color, color if color.startswith('#') else '#2563eb')
    doc_slug = slugify(title)

    # ── Collect section/subsection index ─────────────────────────────────
    sections = []       # list of (title, sub, slug)
    cur_sec = None
    cur_sec_subs = []   # list of (title, slug) within current section
    sec_subs_map = {}   # sec_slug -> [(sub_title, sub_slug)]

    for tok in tokens:
        if tok['type'] == 'h2':
            if cur_sec is not None:
                sec_subs_map[cur_sec] = cur_sec_subs
            cur_sec = tok['slug']
            cur_sec_subs = []
            sections.append((tok['title'], tok.get('sub', ''), tok['slug']))
        elif tok['type'] == 'h3' and cur_sec is not None:
            cur_sec_subs.append((tok['title'], tok['slug']))
    if cur_sec is not None:
        sec_subs_map[cur_sec] = cur_sec_subs

    # ── Sidebar nav ───────────────────────────────────────────────────────
    nav_body = ''
    for sec_title, _, sec_slug in sections:
        sec_id = f'{doc_slug}-{sec_slug}'
        nav_body += (f'<a class="nav-item" href="#{sec_id}" '
                     f'style="border-left-color:{hex_color}">\n'
                     f'  <span class="nav-dot" style="background:{hex_color}"></span>'
                     f'{inline(sec_title)}\n</a>\n')
        for sub_title, sub_slug in sec_subs_map.get(sec_slug, []):
            sub_id = f'{doc_slug}-{sub_slug}'
            nav_body += f'<a class="nav-sub" href="#{sub_id}">{inline(sub_title)}</a>\n'

    display_title = (title[:26] + '…') if len(title) > 28 else title
    sidebar_html = (f'<div class="nav-group" id="nav-doc-{doc_slug}">\n'
                    f'  <a class="nav-item nav-doc-title" href="#doc-{doc_slug}">'
                    f'<span style="font-size:15px;margin-right:4px">{icon}</span>'
                    f'{display_title}</a>\n'
                    f'  {nav_body}\n</div>\n')

    # ── Hero ──────────────────────────────────────────────────────────────
    tags_html = ''.join(f'<span class="hero-tag">{t}</span>' for t in tags if t)
    content_html = (f'<header class="hero" id="doc-{doc_slug}">\n'
                    f'  <div class="hero-eyebrow">{date_str}</div>\n'
                    f'  <h1 class="hero-title">{title}</h1>\n'
                    f'  <p class="hero-body">{description}</p>\n'
                    f'  <div class="hero-tags">{tags_html}</div>\n'
                    f'</header>\n')

    # ── Overview grid (auto-generated from sections) ──────────────────────
    if len(sections) >= 2:
        cards = ''
        for i, (sec_title, sec_sub, sec_slug) in enumerate(sections):
            sec_id = f'{doc_slug}-{sec_slug}'
            # Extract leading emoji if present, else use ordinal
            emoji_match = re.match(r'^([\U00010000-\U0010ffff☀-➿⭐⭕])', sec_title)
            card_icon = emoji_match.group(1) if emoji_match else f'{i+1}'
            card_title = sec_title
            cards += (f'<a class="ov-card" href="#{sec_id}" style="--cc:{hex_color}">\n'
                      f'  <div class="ov-icon">{card_icon}</div>\n'
                      f'  <div class="ov-label">Section {i+1}</div>\n'
                      f'  <div class="ov-title">{inline(card_title)}</div>\n'
                      f'  <div class="ov-desc">{inline(sec_sub)}</div>\n'
                      f'</a>\n')
        content_html += f'<div class="overview-grid">{cards}</div>\n'

    # ── Render content with section/subsec nesting ────────────────────────
    in_section = False
    in_subsec = False

    for tok in tokens:
        if tok['type'] == 'h2':
            if in_subsec:
                content_html += '</div>\n'
                in_subsec = False
            if in_section:
                content_html += '</section>\n'
            sec_id = f'{doc_slug}-{tok["slug"]}'
            content_html += (f'<section class="section" id="{sec_id}" '
                             f'style="--cc:{hex_color}">\n')
            sub_html = (f'<p class="sec-sub">{inline(tok["sub"])}</p>'
                        if tok.get('sub') else '')
            content_html += (f'<div class="sec-header">\n'
                             f'  <div class="sec-num" style="background:{hex_color}">§</div>\n'
                             f'  <div>\n'
                             f'    <h2 class="sec-title">{inline(tok["title"])}</h2>\n'
                             f'    {sub_html}\n'
                             f'  </div>\n'
                             f'</div>\n')
            in_section = True
            continue

        if tok['type'] == 'h3':
            if in_subsec:
                content_html += '</div>\n'
            sub_id = f'{doc_slug}-{tok["slug"]}'
            content_html += (f'<div class="subsec" id="{sub_id}">\n'
                             f'<div class="subsec-title">{inline(tok["title"])}</div>\n')
            in_subsec = True
            continue

        content_html += render_simple_token(tok, hex_color)

    if in_subsec:
        content_html += '</div>\n'
    if in_section:
        content_html += '</section>\n'

    return sidebar_html, content_html


# ══════════════════════════════════════════════════════════════
#  MAIN BUILD
# ══════════════════════════════════════════════════════════════

def build():
    src_dir = Path('source')
    md_files = sorted(src_dir.glob('*.md'))

    if not md_files:
        print('✗ No .md files found in source/')
        sys.exit(1)

    all_sidebar = ''
    all_content = ''

    for idx, md_path in enumerate(md_files):
        print(f'  ◎ {md_path.name}')
        text = md_path.read_text(encoding='utf-8')
        meta, body = parse_frontmatter(text)
        tokens = tokenize(body)
        color = meta.get('color', AUTO_COLORS[idx % len(AUTO_COLORS)])
        sidebar_item, doc_html = render_document(meta, tokens, color, idx)
        all_sidebar += sidebar_item
        all_content += f'<article class="doc-article">\n{doc_html}</article>\n'

    build_time = datetime.now().strftime('%Y-%m-%d %H:%M')
    n_docs = len(md_files)
    out = (HTML_TEMPLATE
           .replace('{{SIDEBAR_NAV}}',  all_sidebar)
           .replace('{{MAIN_CONTENT}}', all_content)
           .replace('{{BUILD_TIME}}',   build_time)
           .replace('{{DOC_COUNT}}',    str(n_docs)))

    out_path = Path('index.html')
    out_path.write_text(out, encoding='utf-8')
    size_kb = out_path.stat().st_size // 1024
    print(f'\n✓  index.html  ({size_kb} KB, {n_docs} doc{"s" if n_docs>1 else ""})  — {build_time}')


# ══════════════════════════════════════════════════════════════
#  HTML TEMPLATE
# ══════════════════════════════════════════════════════════════

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Knowledge Base</title>
<script>
window.MathJax = {
  tex: { inlineMath: [['$','$']], displayMath: [['$$','$$']] },
  svg: { fontCache: 'global' }
};
</script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js" async></script>
<style>
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
:root {
  --bg: #f4f5f7; --surface: #fff; --border: #e5e7eb;
  --text: #111827; --muted: #6b7280; --sidebar: 260px;
}
html { scroll-behavior: smooth; }
body {
  font-family: 'Noto Sans TC','PingFang TC','Microsoft JhengHei','Segoe UI',system-ui,sans-serif;
  background: var(--bg); color: var(--text); display: flex; min-height: 100vh;
}

/* ── Sidebar ── */
.sidebar {
  width: var(--sidebar); position: fixed; top: 0; left: 0; height: 100vh;
  overflow-y: auto; background: var(--surface); border-right: 1px solid var(--border);
  z-index: 200; display: flex; flex-direction: column;
}
.sidebar::-webkit-scrollbar { width: 4px; }
.sidebar::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }
.sidebar-top {
  padding: 20px 18px 14px; border-bottom: 1px solid var(--border); flex-shrink: 0;
}
.sidebar-brand { font-size: 10px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); margin-bottom: 4px; }
.sidebar-title { font-size: 13px; font-weight: 700; color: var(--text); line-height: 1.4; }
.sidebar-search { padding: 12px 12px 0; }
.sidebar-search input {
  width: 100%; padding: 7px 10px 7px 32px; font-size: 13px; font-family: inherit;
  border: 1px solid var(--border); border-radius: 6px;
  background: var(--bg) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14' fill='%239ca3af' viewBox='0 0 16 16'%3E%3Cpath d='M11.742 10.344a6.5 6.5 0 1 0-1.397 1.398l3.85 3.85a1 1 0 0 0 1.415-1.415l-3.868-3.833zm-5.242.656a5 5 0 1 1 0-10 5 5 0 0 1 0 10z'/%3E%3C/svg%3E") no-repeat 10px center;
  color: var(--text); outline: none; transition: border-color .15s, box-shadow .15s;
}
.sidebar-search input:focus { border-color: #2563eb; box-shadow: 0 0 0 2px rgba(37,99,235,.15); }
.nav-wrap { padding: 8px 0; flex: 1; }
.nav-group { margin-bottom: 2px; }
.nav-item {
  display: flex; align-items: center; gap: 9px; padding: 7px 18px;
  font-size: 12.5px; color: var(--muted); text-decoration: none;
  border-left: 3px solid transparent; cursor: pointer;
  transition: background .12s, color .12s; line-height: 1.45;
}
.nav-item:hover  { background: var(--bg); color: var(--text); }
.nav-item.active { background: var(--bg); color: var(--text); font-weight: 700; }
.nav-doc-title   { font-weight: 700; color: var(--text); font-size: 12px; }
.nav-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; opacity: .75; }
.nav-sub { display: block; padding: 4px 18px 4px 38px; font-size: 11.5px; color: var(--muted); text-decoration: none; transition: color .12s; line-height: 1.5; }
.nav-sub:hover  { color: var(--text); }
.nav-sub.active { color: var(--text); font-weight: 600; }
.sidebar-footer { padding: 12px 14px; border-top: 1px solid var(--border); flex-shrink: 0; }
.build-time { font-size: 10px; color: var(--muted); margin-bottom: 6px; }
.btn-print { width: 100%; padding: 7px; font-size: 12px; font-family: inherit; border: 1px solid var(--border); border-radius: 6px; background: var(--bg); color: var(--muted); cursor: pointer; transition: background .12s; }
.btn-print:hover { background: var(--border); color: var(--text); }

/* ── Main ── */
.main {
  margin-left: var(--sidebar); flex: 1;
  padding: 52px max(32px, calc(50% - 440px)) 100px;
}
.doc-article { margin-bottom: 96px; }

/* ── Hero ── */
.hero {
  padding: 48px 52px; background: linear-gradient(135deg, #0f2851 0%, #1e4aa8 55%, #163882 100%);
  border-radius: 16px; color: #fff; position: relative; overflow: hidden; margin-bottom: 36px;
}
.hero::before { content:''; position:absolute; width:300px; height:300px; border-radius:50%; background:rgba(255,255,255,.05); top:-100px; right:-80px; }
.hero-eyebrow { font-size: 11px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: rgba(255,255,255,.5); margin-bottom: 16px; }
.hero-title { font-size: 30px; font-weight: 900; line-height: 1.25; margin-bottom: 16px; }
.hero-body  { font-size: 15px; color: rgba(255,255,255,.75); line-height: 1.85; }
.hero-tags  { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 24px; }
.hero-tag   { padding: 5px 14px; background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.2); border-radius: 20px; font-size: 12px; font-weight: 500; }

/* ── Overview Grid ── */
.overview-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 40px; }
.ov-card { display: block; padding: 22px 20px; background: var(--surface); border: 1px solid var(--border); border-top: 3px solid var(--cc,#2563eb); border-radius: 10px; text-decoration: none; transition: transform .18s, box-shadow .18s; }
.ov-card:hover { transform: translateY(-3px); box-shadow: 0 8px 24px rgba(0,0,0,.08); }
.ov-icon  { font-size: 24px; margin-bottom: 10px; }
.ov-label { font-size: 10px; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; color: var(--cc,#2563eb); margin-bottom: 4px; }
.ov-title { font-size: 13.5px; font-weight: 800; color: var(--text); line-height: 1.45; }
.ov-desc  { font-size: 12px; color: var(--muted); margin-top: 6px; line-height: 1.55; }

/* ── Section ── */
.section { margin-bottom: 72px; }
.sec-header { display: flex; align-items: flex-start; gap: 18px; padding-bottom: 20px; border-bottom: 2px solid var(--cc,#2563eb); margin-bottom: 28px; }
.sec-num { width: 36px; height: 36px; border-radius: 9px; color: #fff; font-size: 14px; font-weight: 900; display: flex; align-items: center; justify-content: center; flex-shrink: 0; margin-top: 4px; }
.sec-title { font-size: 24px; font-weight: 900; color: var(--text); line-height: 1.3; }
.sec-sub   { font-size: 13.5px; color: var(--muted); margin-top: 5px; line-height: 1.6; }

/* ── Subsection ── */
.subsec { background: var(--surface); border: 1px solid var(--border); border-left: 4px solid var(--cc,#2563eb); border-radius: 10px; padding: 26px 32px; margin-bottom: 20px; }
.subsec-title { font-size: 16px; font-weight: 800; color: var(--text); padding-bottom: 14px; border-bottom: 1px solid var(--border); margin-bottom: 16px; }

/* ── Typography ── */
.body  { font-size: 15px; line-height: 1.9; color: #374151; margin-bottom: 16px; }
strong { font-weight: 700; }
em     { font-style: italic; }
code   { font-family: 'Cascadia Code','Fira Code',Consolas,monospace; font-size: 13px; background: #f3f4f6; padding: 2px 6px; border-radius: 4px; color: #d6336c; }
a      { color: var(--cc,#2563eb); text-decoration: underline; text-underline-offset: 2px; }
.bq    { border-left: 3px solid var(--border); padding: 10px 16px; color: var(--muted); font-size: 14px; margin: 12px 0; }

/* ── Callout ── */
.callout { padding: 16px 20px; border-radius: 8px; margin: 16px 0; border-left: 4px solid; }
.callout-label { font-size: 11.5px; font-weight: 800; text-transform: uppercase; letter-spacing: .08em; margin-bottom: 7px; }
.callout-body  { font-size: 14px; line-height: 1.8; color: var(--text); }

/* ── Lists ── */
.feat-list     { list-style: none; margin: 14px 0; }
.feat-list li  { display: flex; gap: 10px; align-items: flex-start; padding: 10px 0; border-bottom: 1px solid var(--border); font-size: 14px; line-height: 1.75; color: #374151; }
.feat-list li:last-child { border-bottom: none; }
.feat-list li::before    { content: '▸'; color: var(--cc,#2563eb); font-size: 11px; margin-top: 4px; flex-shrink: 0; }
.feat-list li > span     { flex: 1; min-width: 0; }
.feat-ol       { list-style: decimal !important; padding-left: 20px !important; }
.feat-ol li    { display: list-item !important; }
.feat-ol li::before { display: none !important; }

/* ── Table ── */
.tbl-wrap { overflow-x: auto; margin: 20px 0; border-radius: 8px; border: 1px solid var(--border); }
.tbl      { width: 100%; border-collapse: collapse; font-size: 13px; table-layout: auto; }
.tbl th   {
  padding: 11px 16px; text-align: left; font-weight: 700; background: #f9fafb;
  border-bottom: 2px solid var(--cc,#2563eb); color: var(--text);
  white-space: normal; min-width: 96px; line-height: 1.5;
}
.tbl td   {
  padding: 12px 16px; border-bottom: 1px solid var(--border); vertical-align: top;
  line-height: 1.75; color: #374151; overflow-wrap: break-word; word-break: break-word;
  min-width: 96px;
}
.tbl th:first-child, .tbl td:first-child { min-width: 130px; width: 16%; }
.tbl tr:last-child td { border-bottom: none; }
.tbl tr:hover td      { background: #f9fafb; }
.tbl td:first-child   { font-weight: 700; color: var(--cc,#2563eb); }

/* ── Math ── */
.math-block { padding: 18px 20px; background: #f9fafb; border: 1px solid var(--border); border-radius: 8px; margin: 16px 0; text-align: center; overflow-x: auto; }

/* ── Code ── */
.code-wrap  { position: relative; margin: 14px 0; }
.code-lang  { position: absolute; top: 8px; right: 10px; font-size: 10px; font-weight: 700; text-transform: uppercase; color: var(--muted); }
.code-block { background: #1e293b; color: #e2e8f0; padding: 18px 16px; border-radius: 8px; overflow-x: auto; font-family: 'Cascadia Code','Fira Code',Consolas,monospace; font-size: 12.5px; line-height: 1.7; }

/* ── Misc ── */
.divider    { border: none; border-top: 1px solid var(--border); margin: 24px 0; }
.hl         { background: #fef08a; border-radius: 2px; padding: 0 2px; }

/* ── Vibe stats (kept for raw HTML blocks in survey) ── */
.vibe-grid { display: grid; grid-template-columns: repeat(3,1fr); gap: 12px; margin: 16px 0; }
.vibe-card { padding: 18px; border-radius: 8px; border: 1px solid var(--border); background: var(--surface); text-align: center; }
.vibe-pct  { font-size: 30px; font-weight: 900; display: block; }
.vibe-name { font-size: 12px; font-weight: 700; margin: 3px 0; }
.vibe-desc { font-size: 11px; color: var(--muted); line-height: 1.5; }

/* ── Print ── */
@media print {
  .sidebar { display: none !important; }
  .main { margin-left: 0 !important; max-width: 100% !important; padding: 16px !important; }
  .hero { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .ov-card, .subsec { break-inside: avoid; }
}

/* ── Responsive ── */
@media (max-width: 1100px) {
  .main { padding: 44px max(24px, calc(50% - 380px)) 80px; }
}
@media (max-width: 960px) {
  :root { --sidebar: 220px; }
  .main { padding: 32px 28px 64px; }
  .overview-grid { grid-template-columns: 1fr 1fr; }
}
@media (max-width: 700px) {
  .sidebar { display: none; }
  .main { margin-left: 0; padding: 20px 16px 52px; }
  .overview-grid { grid-template-columns: 1fr; }
  .vibe-grid { grid-template-columns: 1fr; }
  .hero { padding: 32px 28px; }
  .hero-title { font-size: 22px; }
  .sec-title  { font-size: 20px; }
  .subsec { padding: 20px 18px; }
}
</style>
</head>
<body>

<nav class="sidebar">
  <div class="sidebar-top">
    <div class="sidebar-brand">Knowledge Base</div>
    <div class="sidebar-title">知識庫 · {{DOC_COUNT}} 份文件</div>
  </div>
  <div class="sidebar-search">
    <input type="text" id="kb-search" placeholder="搜尋關鍵字…" autocomplete="off">
  </div>
  <div class="nav-wrap" id="nav-toc">
    {{SIDEBAR_NAV}}
  </div>
  <div class="sidebar-footer">
    <div class="build-time">Built {{BUILD_TIME}}</div>
    <button class="btn-print" onclick="window.print()">🖨 列印 / 匯出 PDF</button>
  </div>
</nav>

<main class="main">
  {{MAIN_CONTENT}}
</main>

<script>
// Active nav via IntersectionObserver
const _sections = document.querySelectorAll('[id^="doc-"], .section, .subsec');
const _navLinks  = document.querySelectorAll('.nav-item, .nav-sub');
const _io = new IntersectionObserver(entries => {
  entries.forEach(e => {
    if (!e.isIntersecting) return;
    _navLinks.forEach(l => l.classList.remove('active'));
    const m = document.querySelector(
      `.nav-item[href="#${e.target.id}"], .nav-sub[href="#${e.target.id}"]`
    );
    if (m) m.classList.add('active');
  });
}, { rootMargin: '-12% 0px -68% 0px' });
_sections.forEach(s => _io.observe(s));

// Search highlight
const _inp = document.getElementById('kb-search');
function _clearHL() {
  document.querySelectorAll('.hl').forEach(el => {
    el.parentNode.replaceChild(document.createTextNode(el.textContent), el);
    el.parentNode.normalize();
  });
}
_inp.addEventListener('input', function () {
  _clearHL();
  const q = this.value.trim().toLowerCase();
  if (!q || q.length < 2) return;
  const walker = document.createTreeWalker(
    document.querySelector('.main'), NodeFilter.SHOW_TEXT
  );
  const nodes = [];
  let n;
  while ((n = walker.nextNode())) nodes.push(n);
  let first = null;
  nodes.forEach(node => {
    const txt = node.textContent;
    const idx = txt.toLowerCase().indexOf(q);
    if (idx === -1) return;
    const span = document.createElement('span');
    span.className = 'hl';
    span.textContent = txt.slice(idx, idx + q.length);
    const range = document.createRange();
    range.setStart(node, idx); range.setEnd(node, idx + q.length);
    try { range.surroundContents(span); } catch (_) { return; }
    if (!first) first = span;
  });
  if (first) first.scrollIntoView({ behavior: 'smooth', block: 'center' });
});
_inp.addEventListener('keydown', e => { if (e.key === 'Escape') { _inp.value = ''; _clearHL(); } });
</script>
</body>
</html>
"""


if __name__ == '__main__':
    build()
