#!/usr/bin/env python3
"""Rebuild everything the website needs: run the pipeline, then render the strategy memo and
the regulatory one-pager to HTML pages in docs/ that share the main page's design.

Needs one extra package for the Markdown step:  pip install markdown
"""
import html
import re
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/ckatsambas/T-Assets/blob/main"

PAGES = [
    {
        "src": "reports/strategy_memo.md", "dst": "docs/memo.html", "short": "Strategy memo",
        "kicker": "Strategy memo",
        "title_lines": ["Launching a first", "tokenized fund", "from Luxembourg"],
        "lede": "A launch strategy for a mid-sized Luxembourg management company, built on 39 sourced EU issuances: what to launch, through whom, and when.",
        "facts": [("Client", "Fictional, EUR 12bn AUM"), ("Data", "16 funds, 23 digital bonds"), ("Status", "December 2026")],
        "lead_match": "<strong>Answer.</strong>",
        "next": ("regulation.html", "Next: the rules behind it", "Regulatory one-pager"),
    },
    {
        "src": "reports/regulatory_onepager.md", "dst": "docs/regulation.html", "short": "Regulatory one-pager",
        "kicker": "Regulatory one-pager",
        "title_lines": ["Launching a tokenized", "fund from Luxembourg:", "the rules"],
        "lede": "Which EU and Luxembourg rules apply to a tokenized fund, where each one stands in December 2026, and what it means for the launch.",
        "facts": [("Status", "As of 11 December 2026"), ("Scope", "EU and Luxembourg"), ("Note", "Not legal advice")],
        "lead_match": "A tokenized fund unit is still a fund unit",
        "next": ("memo.html", "Next: the recommendation", "Strategy memo"),
    },
]

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{short} | EU Tokenized Funds | Christos Katsampas</title>
<meta name="description" content="{lede}">
<meta name="theme-color" content="#F5F2F2">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@400;500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css">
<link rel="stylesheet" href="assets/doc.css">
<script>document.documentElement.classList.add('js')</script>
</head>
<body>
<a class="skip" href="#doc">Skip to content</a>

<nav class="rail" aria-label="Sections">
  <a class="rail__mark" href="index.html">T-Assets</a>
  <ol class="rail__list">
    <li><a href="#top" data-label="Top">00</a></li>
{rail}
  </ol>
  <div class="rail__progress" aria-hidden="true"><i></i></div>
</nav>

<main>
<header class="sheet sheet--ink doc-hero" id="top">
  <div class="hero__meta">
    <a href="index.html">Back to EU tokenized funds</a>
    <span class="muted">Christos Katsampas, December 2026</span>
  </div>
  <div class="doc-hero__body">
    <div class="doc-hero__title">
      <p class="kicker">{kicker}</p>
      <h1 aria-label="{title_attr}">{title}</h1>
      <p class="doc-hero__lede reveal" style="--d:380ms">{lede}</p>
    </div>
    <aside class="hero__ledger reveal" style="--d:520ms" aria-label="About this document">
      <p class="hero__ledger-title">About this document</p>
      <dl class="ledger">
{facts}
      </dl>
    </aside>
  </div>
</header>

<div class="sheet sheet--sheet doc-sheet">
  <div class="doc-layout">
    <nav class="toc" aria-label="Contents">
      <p class="toc__title">Contents</p>
      <ol>
{toc}
      </ol>
      <div class="toc__actions">
        <a class="btn" href="#" onclick="print();return false">Print or save as PDF</a>
        <a class="btn btn--quiet" href="{repo_src}">View the source on GitHub</a>
      </div>
    </nav>
    <article class="doc" id="doc">
{body}
    </article>
  </div>
  <div class="doc-next"><a href="{next_href}"><div><span>{next_label}</span><b>{next_title}</b></div></a></div>
</div>
</main>

<footer class="foot">
  <span>Christos Katsampas, Athens. <a href="https://ckatsambas.github.io/">ckatsambas.github.io</a></span>
  <span>Not investment or legal advice. The client is fictional.</span>
</footer>
<script src="assets/doc.js"></script>
</body>
</html>
"""


def fix_links(md_text: str) -> str:
    md_text = md_text.replace("(regulatory_onepager.md)", "(regulation.html)").replace("(strategy_memo.md)", "(memo.html)")
    return re.sub(r"\]\(\.\./([^)]+)\)", lambda m: f"]({REPO}/{m.group(1)})", md_text)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48]


def mark_lead(content: str, needle: str) -> str:
    """Give the first paragraph that contains `needle` the lead style."""
    done = False

    def sub(m):
        nonlocal done
        if not done and needle in m.group(0):
            done = True
            return '<p class="lead">' + m.group(1) + "</p>"
        return m.group(0)
    return re.sub(r"<p>(.*?)</p>", sub, content, flags=re.S)


def render(page: dict) -> str:
    src = (ROOT / page["src"]).read_text(encoding="utf-8")
    if "\n## " not in src:
        src = re.sub(r"^\*\*(.+?)\.\*\*\s*", r"## \1\n\n", src, flags=re.M)
    body_md = "## " + src.split("\n## ", 1)[1]          # the hero replaces the title block
    raw = markdown.markdown(fix_links(body_md), extensions=["tables", "sane_lists"])
    raw = raw.replace('<a href="http', '<a rel="noopener" href="http')
    raw = raw.replace("<table>", '<div class="tablewrap-doc"><table>').replace("</table>", "</table></div>")
    raw = re.sub(r"<hr\s*/?>", "", raw)
    raw = mark_lead(raw, page["lead_match"])
    parts = re.split(r"<h2>(.*?)</h2>", raw)[1:]          # [title, content, title, content, ...]
    sections, rail, toc = [], [], []
    for i in range(0, len(parts), 2):
        title_html, content = parts[i], parts[i + 1]
        m = re.match(r"(\d+)\.\s*(.+)", title_html)
        n, title_html = (int(m.group(1)), m.group(2)) if m else (i // 2 + 1, title_html)
        plain = html.unescape(re.sub(r"<[^>]+>", "", title_html))
        sid = f"s{n}-{slug(plain)}"
        sections.append(f'<section id="{sid}" class="reveal"><h2><span class="n">{n:02d}</span><span>{title_html}</span></h2>\n{content.strip()}\n</section>')
        rail.append(f'    <li><a href="#{sid}" data-label="{html.escape(plain)}">{n:02d}</a></li>')
        toc.append(f'        <li><a href="#{sid}"><span>{n:02d}</span>{html.escape(plain)}</a></li>')
    words = len(re.sub(r"<[^>]+>", " ", raw).split())
    facts = page["facts"] + [("Reading time", f"About {max(1, round(words / 220))} minutes")]
    title = "".join(f'<span class="line"><span style="--d:{i * 90}ms">{html.escape(t)}</span></span>' for i, t in enumerate(page["title_lines"]))
    return TEMPLATE.format(
        short=page["short"], kicker=page["kicker"], lede=html.escape(page["lede"]),
        title=title, title_attr=html.escape(" ".join(page["title_lines"])),
        facts="\n".join(f"        <div><dt>{k}</dt><dd>{html.escape(v)}</dd></div>" for k, v in facts),
        rail="\n".join(rail), toc="\n".join(toc), body="\n".join(sections),
        repo_src=f"{REPO}/{page['src']}", next_href=page["next"][0], next_label=page["next"][1], next_title=page["next"][2],
    )


def main() -> None:
    subprocess.run([sys.executable, str(ROOT / "pipeline" / "tokenized_funds_pipeline.py"),
                    "--quiet", "--json", str(ROOT / "docs" / "assets" / "site_data.json")], check=True)
    for page in PAGES:
        (ROOT / page["dst"]).write_text(render(page), encoding="utf-8")
        print(f"{page['src']} -> {page['dst']}")


if __name__ == "__main__":
    main()
