#!/usr/bin/env python3
"""Compose one bundle into a print-ready PDF and/or EPUB.

The website already holds everything this needs: bundle blurbs, story blurbs,
chapter Markdown, story icons, the logo, the decorative border, the scene
divider and the fonts. This script only assembles it. Run it through
scripts/export-bundle.sh.

The PDF is laid out with CSS paged media (page boxes, running headers, page
counters). Chrome does the pagination, and PyMuPDF reads back the chapter start
pages so the table of contents can show real page numbers.

Usage:
    scripts/export-bundle.sh rivers-conquerers
    scripts/export-bundle.sh rivers-conquerers --lang nl --size a5

Sizes: half-letter (default), letter, a4, a5.
"""

from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME_DEFAULT = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
AUTHOR = "Tiamo Pastoor"
SITE = {"en": "The Saga of Life", "nl": "De Levenssaga"}
NOTE = {"en": "A bundle of two stories", "nl": "Een bundel van twee verhalen"}
TOC_LABEL = {"en": "Table of Contents", "nl": "Inhoudsopgave"}
SAGA_TEXT = {"en": "Story #{number} of the saga", "nl": "Verhaal #{number} van de saga"}
COPYRIGHT = {
    "en": [
        "© {year} Tiamo Pastoor. All rights reserved.",
        "Text, illustrations, icons, cover art and book design by Tiamo Pastoor. "
        "First published on The Saga of Life as a free web edition.",
        "No part of this book may be reproduced in any form without written permission "
        "from the author, except short quotes in a review or article.",
        "This is a work of fiction. All characters, places and events are invented.",
    ],
    "nl": [
        "© {year} Tiamo Pastoor. Alle rechten voorbehouden.",
        "Tekst, illustraties, iconen, omslagontwerp en boekverzorging door Tiamo Pastoor. "
        "Eerder verschenen op De Levenssaga als gratis webuitgave.",
        "Niets uit deze uitgave mag worden verveelvoudigd of openbaar gemaakt zonder "
        "schriftelijke toestemming van de auteur, met uitzondering van korte citaten "
        "in een recensie of artikel.",
        "Dit is een verhaal. Alle personages, plaatsen en gebeurtenissen zijn verzonnen.",
    ],
}
META_LABEL = {
    "en": {"cycle": "Cycle", "period": "Time period"},
    "nl": {"cycle": "Cyclus", "period": "Tijdperk"},
}

FONT_REGULAR = ROOT / "themes/sagaoflife/static/css/gentium-book-plus.woff2"
FONT_BOLD = ROOT / "themes/sagaoflife/static/css/gentium-book-plus-bold.woff2"
FONT_ITALIC = ROOT / "themes/sagaoflife/static/css/gentium-book-plus-italic.woff2"
FONT_BOLD_ITALIC = ROOT / "themes/sagaoflife/static/css/gentium-book-plus-bold-italic.woff2"
FONT_DISPLAY = ROOT / "themes/sagaoflife/static/css/camelot-caps.woff2"
LOGO = ROOT / "static/media/marketing/levenssaga-logo-color-detail.webp"
BORDER = ROOT / "static/media/marketing/border-decoration.webp"
SCENE_DIVIDER = ROOT / "static/media/print/scene-divider.png"
COVER_TEMPLATE = ROOT / "scripts/export/cover.html"

# Width x height in millimetres.
PAGE_SIZES = {
    "half-letter": (139.7, 215.9),  # 5.5 x 8.5 inch, the default book trim
    "letter": (215.9, 279.4),
    "a4": (210.0, 297.0),
    "a5": (148.0, 210.0),
}

SCENE_BREAK_LINE = re.compile(r"^[ \t]*(?:___|\*\s*\*\s*\*|\*\*\*)[ \t]*$", re.MULTILINE)
# A Markdown horizontal rule is only a scene break when it stands on its own
# between blank lines; otherwise it belongs to a table or a setext heading.
SCENE_RULE_LINE = re.compile(r"(?<=\n\n)[ \t]*---[ \t]*(?=\n\n)")
SCENE_PARAGRAPH = re.compile(r'<p>\s*<img[^>]*class="scene-divider"[^>]*>\s*</p>')
SCENE_HTML = '<div class="scene-break"><img class="scene-divider" src="scene-divider.png" alt="" /></div>'


def fail(message: str) -> "NoReturn":
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    text = text.lstrip("\ufeff")
    if not text.startswith("---"):
        return {}, text
    end = re.search(r"\n---\s*\n", text[3:])
    if not end:
        return {}, text
    raw = text[3:3 + end.start()]
    body = text[3 + end.end():]
    data: dict[str, str] = {}
    for line in raw.splitlines():
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not match:
            continue
        key, value = match.group(1), match.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        data[key] = value
    return data, body


def read_page(path: Path) -> tuple[dict[str, str], str]:
    return split_frontmatter(path.read_text(encoding="utf-8"))


def find_bundle(lang: str, slug: str) -> Path:
    matches = list((ROOT / "content" / lang / "bundle").glob(f"*/{slug}/_index.md"))
    if not matches:
        fail(f"bundle '{slug}' not found for language '{lang}' in content/{lang}/bundle/")
    return matches[0]


def find_stories(lang: str, slug: str) -> list[dict]:
    stories = []
    for index in (ROOT / "content" / lang / "books").glob("*/*/_index.md"):
        meta, body = read_page(index)
        if meta.get("bundle") != slug:
            continue
        stories.append({"index": index, "meta": meta, "body": body, "dir": index.parent})
    if not stories:
        fail(f"no stories found with bundle: '{slug}' in content/{lang}/books/")

    def order(story: dict) -> tuple[str, int]:
        try:
            weight = int(story["meta"].get("weight", "0") or 0)
        except ValueError:
            weight = 0
        return story["meta"].get("date", ""), weight

    stories.sort(key=order)
    return stories


def chapter_number(path: Path) -> int:
    match = re.search(r"chapter-(\d+)\.md$", path.name)
    return int(match.group(1)) if match else 0


def chapter_parts(story: dict) -> list[dict]:
    chapters = []
    for path in sorted(story["dir"].glob("chapter-*.md"), key=chapter_number):
        meta, body = read_page(path)
        number = chapter_number(path)
        try:
            number = int(meta.get("weight", number) or number)
        except ValueError:
            pass
        chapters.append({
            "number": number,
            "title": meta.get("title", f"Chapter {number}"),
            "body": body.strip(),
        })
    if not chapters:
        fail(f"story '{story['meta'].get('title', story['dir'].name)}' has no chapter-*.md files")
    chapters.sort(key=lambda chapter: chapter["number"])
    return chapters


def story_label(chapter: dict) -> str:
    return f"{chapter['number']}. {chapter['title']}"


def image_path(story: dict) -> Path | None:
    unique = story["meta"].get("uniqueID") or story["dir"].name
    path = ROOT / "static/media/story-icons" / f"{unique}.webp"
    return path if path.exists() else None


def slugify(text: str) -> str:
    """The same slug the site uses for its icon files."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("&", "and")).strip("-")


def saga_text(number: int, lang: str) -> str:
    return SAGA_TEXT[lang].format(number=number)


def saga_numbers(lang: str) -> dict[str, tuple[int, int]]:
    """Give every story its place in the saga, the way the website counts it.

    The site walks the books and the stories by weight, from the first book to
    the last, and numbers them from one.
    """
    books = []
    for index in (ROOT / "content" / lang / "books").glob("*/_index.md"):
        meta, _body = read_page(index)
        try:
            weight = int(meta.get("weight", "0") or 0)
        except ValueError:
            weight = 0
        books.append((weight, meta.get("date", ""), meta.get("title", ""), index.parent))
    books.sort(key=lambda book: (book[0], book[1], book[2]))

    order: list[str] = []
    for _weight, _date, _title, folder in books:
        stories = []
        for index in folder.glob("*/_index.md"):
            meta, _body = read_page(index)
            try:
                weight = int(meta.get("weight", "0") or 0)
            except ValueError:
                weight = 0
            stories.append((weight, meta.get("date", ""), meta.get("title", ""), meta.get("uniqueID") or index.parent.name))
        stories.sort(key=lambda story: (story[0], story[1], story[2]))
        order.extend(story[3] for story in stories)

    return {story_id: (position + 1, len(order)) for position, story_id in enumerate(order)}


def story_export_data(story: dict, lang: str, work: Path, chrome: str, saga: dict[str, tuple[int, int]]) -> dict:
    """Cycle, time period and saga number for the story opener."""
    meta = story["meta"]
    data = {
        "cycle": meta.get("cycle", ""),
        "cycle_icon": "",
        "period": meta.get("timeperiod", ""),
        "period_icon": "",
        "number": 0,
    }
    for kind, name in (("cycle", data["cycle"]), ("timeperiod", data["period"])):
        slug = slugify(name)
        source = ROOT / f"static/media/{kind}-icons/{slug}.webp"
        if not name or not source.exists():
            continue
        target = work / "icons" / f"{kind}-{slug}.png"
        if not target.exists():
            webp_to_png(chrome, work, source, target, 256)
        data["cycle_icon" if kind == "cycle" else "period_icon"] = target.relative_to(work).as_posix()

    if data["period"]:
        page = ROOT / "content" / lang / "timeperiod" / slugify(data["period"]) / "_index.md"
        if page.exists():
            period_meta, _body = read_page(page)
            if period_meta.get("weight"):
                data["period"] = f"{period_meta['weight']}. {data['period']}"

    unique = meta.get("uniqueID") or story["dir"].name
    number, _total = saga.get(unique, (0, len(saga)))
    data["number"] = number
    return data


def chrome_path() -> str:
    configured = os.environ.get("CHROME_PATH") or CHROME_DEFAULT
    if not Path(configured).exists():
        found = shutil.which("chrome") or shutil.which("google-chrome")
        if not found:
            fail("Chrome not found. Set CHROME_PATH to the Chrome executable.")
        return found
    return configured


def chrome_run(chrome: str, work: Path, args: list[str]) -> None:
    command = [
        chrome,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--user-data-dir={work / 'chrome-profile'}",
        *args,
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr[-2000:], file=sys.stderr)
        fail("Chrome failed")


def screenshot(chrome: str, work: Path, page: Path, png: Path, width: int, height: int, transparent: bool = False) -> None:
    args = [
        f"--window-size={width},{height}",
        f"--screenshot={png}",
        "--virtual-time-budget=4000",
    ]
    if transparent:
        args.append("--default-background-color=00000000")
    args.append(page.resolve().as_uri())
    chrome_run(chrome, work, args)
    if not png.exists():
        fail(f"Chrome did not write {png}")


def webp_to_png(chrome: str, work: Path, source: Path, target: Path, size: int = 256) -> None:
    """Convert a webp icon to a PNG, four times larger when the source is small.

    The site icons are 64 pixels. A smooth upscale keeps them looking clean in
    print; Chrome cannot do that, so Pillow is used when it is available.
    """
    try:
        from PIL import Image
    except ImportError:
        pass
    else:
        with Image.open(source) as image:
            image = image.convert("RGBA")
            scale = max(1, size // max(image.width, image.height))
            if scale > 1:
                image = image.resize((image.width * scale, image.height * scale), Image.LANCZOS)
            image.save(target, "PNG")
        return

    page = work / f"{source.stem}.html"
    page.write_text(
        "<!doctype html><html><head><meta charset=\"utf-8\">"
        "<style>html,body{margin:0;background:transparent}img{width:256px;height:256px;object-fit:contain;display:block}</style>"
        f"</head><body><img src=\"{source.resolve().as_uri()}\"></body></html>",
        encoding="utf-8",
    )
    screenshot(chrome, work, page, target, 256, 256, transparent=True)


def font_uri(path: Path) -> str:
    return path.resolve().as_uri()


def make_cover(work: Path, bundle_meta: dict[str, str], blurb: str, lang: str, chrome: str) -> Path:
    template = COVER_TEMPLATE.read_text(encoding="utf-8")
    replacements = {
        "{{LANG}}": lang,
        "{{SITE}}": html.escape(SITE[lang]),
        "{{TITLE}}": html.escape(bundle_meta.get("title", "Untitled bundle")),
        "{{CYCLE}}": html.escape(bundle_meta.get("cycle", "")),
        "{{AUTHOR}}": html.escape(AUTHOR),
        "{{NOTE}}": html.escape(NOTE[lang]),
        "{{LOGO}}": LOGO.resolve().as_uri(),
        "{{BORDER}}": BORDER.resolve().as_uri(),
        "{{FONT_REGULAR}}": font_uri(FONT_REGULAR),
        "{{FONT_BOLD}}": font_uri(FONT_BOLD),
        "{{FONT_DISPLAY}}": font_uri(FONT_DISPLAY),
    }
    for key, value in replacements.items():
        template = template.replace(key, value)
    page = work / "cover.html"
    page.write_text(template, encoding="utf-8")
    cover = work / "cover.png"
    screenshot(chrome, work, page, cover, 1600, 2400)
    return cover


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def prepare_body(body: str) -> str:
    """Turn a scene break into the decorative divider used in the books."""
    body = SCENE_BREAK_LINE.sub("![](scene-divider.png){.scene-divider}", body)
    return SCENE_RULE_LINE.sub("![](scene-divider.png){.scene-divider}", body)


def md_to_html(text: str, work: Path, name: str) -> str:
    source = work / f"{name}.md"
    source.write_text(text, encoding="utf-8")
    result = subprocess.run(
        ["pandoc", source.name, "-f", "markdown-implicit_figures", "-t", "html5", "--wrap=none"],
        cwd=work, capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(result.stderr[-2000:], file=sys.stderr)
        fail("pandoc could not convert the chapter text")
    return result.stdout.strip()


def css_string(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def page_geometry(size: str) -> dict[str, float]:
    # Margins scale with the page, so A4 keeps a readable column too. The inner
    # margin is larger than the outer one to leave room for the binding.
    width, height = PAGE_SIZES[size]
    outer = round(width * 0.118, 1)
    inner = round(width * 0.172, 1)
    top = round(height * 0.092, 1)
    bottom = round(height * 0.112, 1)
    return {
        "width": width,
        "height": height,
        "outer": outer,
        "inner": inner,
        "top": top,
        "bottom": bottom,
        "text_height": round(height - top - bottom, 1),
    }


def font_faces(prefix: str) -> str:
    def face(file: str, weight: str, style: str) -> str:
        return (
            f'@font-face {{ font-family: "Gentium Book Plus"; '
            f'src: url("{prefix}{file}") format("woff2"); '
            f"font-weight: {weight}; font-style: {style}; font-display: swap; }}"
        )

    return "\n".join([
        face("gentium-book-plus.woff2", "normal", "normal"),
        face("gentium-book-plus-bold.woff2", "bold", "normal"),
        face("gentium-book-plus-italic.woff2", "normal", "italic"),
        face("gentium-book-plus-bold-italic.woff2", "bold", "italic"),
        '@font-face { font-family: "Camelot Caps"; '
        'src: url("' + prefix + 'camelot-caps.woff2") format("woff2"); '
        "font-weight: normal; font-style: normal; font-display: swap; }",
    ])


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

PDF_CSS = """
{{FONT_FACES}}

@page {
  size: {{WIDTH}}mm {{HEIGHT}}mm;
  margin: {{TOP}}mm {{OUTER}}mm {{BOTTOM}}mm {{OUTER}}mm;
  @bottom-center {
    content: counter(page);
    font-family: "Gentium Book Plus", Georgia, serif;
    font-size: 8.5pt;
    color: #555;
  }
}

@page:left {
  margin-left: {{OUTER}}mm;
  margin-right: {{INNER}}mm;
}

@page:right {
  margin-left: {{INNER}}mm;
  margin-right: {{OUTER}}mm;
}

/* Front matter and story openers carry no running header or page number. */
@page cover {
  margin: 0;
  @top-center { content: none; }
  @top-right { content: none; }
  @bottom-center { content: none; }
}

@page front {
  @top-center { content: none; }
  @top-right { content: none; }
  @bottom-center { content: none; }
}

@page toc {
  @top-center { content: none; }
  @top-right { content: none; }
}

@page storystart {
  @top-center { content: none; }
  @top-right { content: none; }
  @bottom-center { content: none; }
}

/* A blank page only exists to push a section to a right-hand page. */
@page blank {
  @top-center { content: none; }
  @top-right { content: none; }
  @bottom-center { content: none; }
}

.filler {
  page: blank;
  height: 40mm;
  break-before: page;
  break-after: page;
}

{{CHAPTER_PAGES}}

* { box-sizing: border-box; }

html, body {
  margin: 0;
  padding: 0;
  background: #ffffff;
  color: #1a1a1a;
  font-family: "Gentium Book Plus", Georgia, serif;
  font-size: 11pt;
  line-height: 1.45;
}

p {
  margin: 0;
  text-indent: 5mm;
  text-align: justify;
  hyphens: auto;
  orphans: 2;
  widows: 2;
}

a { color: inherit; text-decoration: none; }

/* Cover -------------------------------------------------------------- */
.cover {
  page: cover;
  margin: 0;
  padding: 0;
  background: #f6ecd8;
}

.cover img {
  display: block;
  width: {{WIDTH}}mm;
  height: {{HEIGHT}}mm;
  object-fit: cover;
}

/* Title page --------------------------------------------------------- */
.title-page {
  page: front;
  break-before: page;
  height: {{TEXT_HEIGHT}}mm;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
}

.title-page h1 {
  margin: 0 0 5mm;
  font-family: "Camelot Caps", Georgia, serif;
  font-size: 28pt;
  font-weight: normal;
  line-height: 1.08;
  hyphens: none;
}

/* The display face has no ampersand; keep the wordmark from jumping. */
.title-page h1 .amp {
  font-family: "Gentium Book Plus", Georgia, serif;
  font-size: 0.72em;
}

.title-page .cycle {
  margin: 0 0 14mm;
  font-size: 13pt;
  font-style: italic;
}

.title-page .site {
  margin: 0 0 2mm;
  font-size: 10.5pt;
  letter-spacing: 0.08em;
}

.title-page .author {
  margin: 0;
  font-size: 12pt;
}

.title-page .bundle-blurb {
  max-width: 96mm;
  margin: 12mm 0 0;
  font-size: 10pt;
  font-style: italic;
  line-height: 1.5;
  text-align: center;
}

.title-page .bundle-blurb p { text-indent: 0; text-align: center; }

/* Copyright page ------------------------------------------------------ */
.copyright-page {
  page: front;
  break-before: page;
  height: {{TEXT_HEIGHT}}mm;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
}

.copyright-page .copyright {
  font-size: 8.5pt;
  line-height: 1.45;
  color: #333333;
}

.copyright-page p {
  margin: 0 0 2.6mm;
  text-indent: 0;
  text-align: left;
  hyphens: none;
}

/* Table of contents -------------------------------------------------- */
.toc-page {
  page: toc;
  break-before: page;
}

.toc-heading {
  margin: 2mm 0 9mm;
  font-size: 20pt;
  font-weight: bold;
  text-align: center;
}

.toc-story { margin-bottom: 6mm; }

.toc-story-title {
  display: flex;
  align-items: center;
  gap: 3mm;
  margin: 0 0 2.5mm;
  font-size: 12.5pt;
  font-weight: bold;
  text-indent: 0;
}

.toc-icon {
  width: 6.5mm;
  height: 6.5mm;
  object-fit: contain;
  flex: none;
}

.toc-row {
  display: flex;
  align-items: baseline;
  margin: 0 0 0.8mm;
  font-size: 10.6pt;
  text-indent: 0;
}

.toc-label { white-space: nowrap; }

.toc-dots {
  flex: 1 1 auto;
  margin: 0 2mm;
  border-bottom: 1px dotted #999;
  transform: translateY(-1mm);
}

.toc-number {
  min-width: 8mm;
  text-align: right;
}

/* Story opener -------------------------------------------------------- */
.story-start {
  page: storystart;
  break-before: page;
  height: {{TEXT_HEIGHT}}mm;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
}

/* The site icons are 64 pixels, so they stay small enough to look sharp. */
.story-start .start-icon {
  width: 7.5mm;
  height: 7.5mm;
  object-fit: contain;
  margin: 0 0 7mm;
}

.story-start h2 {
  margin: 0 0 6mm;
  font-size: 25pt;
  font-weight: bold;
  line-height: 1.15;
  color: #000000;
  hyphens: none;
}

.story-start .story-blurb {
  max-width: 94mm;
  font-size: 11pt;
  font-style: italic;
  line-height: 1.5;
}

.story-start .story-blurb p { text-indent: 0; text-align: center; }

.story-start .story-meta { margin: 8mm 0 0; }

.story-start .meta-line {
  margin: 0 0 1.4mm;
  font-size: 9.5pt;
  text-indent: 0;
  text-align: center;
  color: #333333;
}

.story-start .meta-line img {
  width: 4.2mm;
  height: 4.2mm;
  object-fit: contain;
  vertical-align: -1mm;
  margin-right: 1.6mm;
}

.story-start .meta-index {
  margin: 3.5mm 0 0;
  font-size: 8.8pt;
  font-style: italic;
  text-indent: 0;
  text-align: center;
  color: #666666;
}

/* Chapters ------------------------------------------------------------ */
.chapter {
  break-before: page;
}

.chapter h2 {
  margin: 8mm 0 0;
  font-size: 22pt;
  font-weight: bold;
  line-height: 1.2;
  text-align: center;
  hyphens: none;
}

.chapter-divider {
  display: block;
  width: 44mm;
  height: auto;
  margin: 3mm auto 10mm;
}

p.chapter-first { text-indent: 0; }

p.chapter-first::first-letter {
  float: left;
  margin: 0.05em 0.04em 0 0;
  font-family: "Camelot Caps", Georgia, serif;
  font-size: 4.1em;
  line-height: 0.72;
  color: #000000;
}

.scene-break {
  margin: 8mm 0;
  text-align: center;
  break-inside: avoid;
  break-after: avoid;
}

.scene-divider {
  width: 46mm;
  height: auto;
}

blockquote {
  margin: 5mm 8mm;
  font-style: italic;
}

blockquote p { text-indent: 0; }

ul, ol { margin: 4mm 0 4mm 6mm; padding-left: 4mm; }
li { margin-bottom: 1mm; }

img { max-width: 100%; }

h3 {
  margin: 5mm 0 2mm;
  font-size: 12pt;
  break-after: avoid;
}

hr {
  border: 0;
  border-top: 1px solid #999;
  margin: 6mm 0;
}
"""


def toc_html(toc: list[dict], numbers: dict[tuple[int, int], int], lang: str) -> str:
    lines = ['<nav class="toc-page">', f'<h1 class="toc-heading">{html.escape(TOC_LABEL[lang])}</h1>']
    for story_index, entry in enumerate(toc, start=1):
        lines.append('<div class="toc-story">')
        icon = f'<img class="toc-icon" src="{entry["icon"]}" alt="" />' if entry["icon"] else ""
        lines.append(
            '<p class="toc-story-title">'
            f"{icon}"
            f'<span>{html.escape(entry["title"])}</span>'
            "</p>"
        )
        for chapter in entry["chapters"]:
            page = numbers.get((story_index, chapter["number"]), "")
            lines.append(
                '<p class="toc-row">'
                f'<span class="toc-label">{html.escape(story_label(chapter))}</span>'
                '<span class="toc-dots"></span>'
                f'<span class="toc-number">{page if page else "&nbsp;"}</span>'
                "</p>"
            )
        lines.append("</div>")
    lines.append("</nav>")
    return "\n".join(lines)


def build_pdf_html(
    bundle_meta: dict[str, str],
    blurb_html: str,
    toc: list[dict],
    numbers: dict[tuple[int, int], int],
    lang: str,
    geometry: dict[str, float],
    fillers: set[str] | None = None,
) -> str:
    fillers = fillers or set()
    css = PDF_CSS
    for key, value in {
        "{{FONT_FACES}}": font_faces("fonts/"),
        "{{WIDTH}}": f"{geometry['width']}",
        "{{HEIGHT}}": f"{geometry['height']}",
        "{{TOP}}": f"{geometry['top']}",
        "{{BOTTOM}}": f"{geometry['bottom']}",
        "{{OUTER}}": f"{geometry['outer']}",
        "{{INNER}}": f"{geometry['inner']}",
        "{{TEXT_HEIGHT}}": f"{geometry['text_height']}",
    }.items():
        css = css.replace(key, value)

    chapter_pages = []
    chapter_class_css = []
    for story_index, entry in enumerate(toc, start=1):
        for chapter in entry["chapters"]:
            page_name = f"ch{story_index}-{chapter['number']}"
            header = f"{entry['title']} · {story_label(chapter)}"
            header_face = (
                'font-family: "Gentium Book Plus", Georgia, serif; '
                "font-size: 8pt; color: #777;"
            )
            chapter_pages.append(
                f"@page {page_name} {{\n"
                f"  @top-center {{ content: none; }}\n"
                f"  @top-right {{\n"
                f"    content: {css_string(header)};\n"
                f"    {header_face}\n"
                f"  }}\n"
                f"}}\n"
                # A book runs the header to the outside edge: the right on a
                # right page, the left on a left page.
                f"@page {page_name}:left {{\n"
                f"  @top-right {{ content: none; }}\n"
                f"  @top-left {{\n"
                f"    content: {css_string(header)};\n"
                f"    {header_face}\n"
                f"  }}\n"
                f"}}"
            )
            chapter_class_css.append(f".{page_name} {{ page: {page_name}; }}")
    css = css.replace("{{CHAPTER_PAGES}}", "\n\n".join(chapter_pages + chapter_class_css))

    parts = []
    parts.append('<section class="cover"><img src="cover.png" alt="" /></section>')
    parts.append('<section class="copyright-page"><div class="copyright">')
    year = date.today().year
    for line in COPYRIGHT[lang]:
        parts.append(f"<p>{html.escape(line.format(year=year))}</p>")
    parts.append("</div></section>")

    if "title" in fillers:
        parts.append('<div class="filler"></div>')
    title = html.escape(bundle_meta.get("title", "Untitled bundle"))
    title = title.replace(" &amp; ", ' <span class="amp">&amp;</span> ')
    cycle = html.escape(bundle_meta.get("cycle", ""))
    parts.append('<section class="title-page">')
    parts.append(f"<h1>{title}</h1>")
    if cycle:
        parts.append(f'<p class="cycle">{cycle}</p>')
    parts.append(f'<p class="site">{html.escape(SITE[lang])}</p>')
    parts.append(f'<p class="author">{html.escape(AUTHOR)}</p>')
    if blurb_html:
        parts.append(f'<div class="bundle-blurb">{blurb_html}</div>')
    parts.append("</section>")

    if "toc" in fillers:
        parts.append('<div class="filler"></div>')
    parts.append(toc_html(toc, numbers, lang))

    for story_index, entry in enumerate(toc, start=1):
        if f"story-{story_index}" in fillers:
            parts.append('<div class="filler"></div>')
        parts.append('<section class="story-start">')
        if entry["icon"]:
            parts.append(f'<img class="start-icon" src="{entry["icon"]}" alt="" />')
        parts.append(f'<h2>{html.escape(entry["title"])}</h2>')
        if entry["blurb"]:
            parts.append(f'<div class="story-blurb">{entry["blurb"]}</div>')
        meta = entry.get("meta") or {}
        if meta.get("cycle") or meta.get("period") or meta.get("number"):
            parts.append('<div class="story-meta">')
            for key, label, icon in (
                ("cycle", meta.get("cycle", ""), meta.get("cycle_icon", "")),
                ("period", meta.get("period", ""), meta.get("period_icon", "")),
            ):
                if not label:
                    continue
                image = f'<img src="{icon}" alt="" />' if icon else ""
                prefix = html.escape(META_LABEL[lang][key])
                parts.append(f'<p class="meta-line">{image}{prefix}: {html.escape(label)}</p>')
            if meta.get("number"):
                parts.append(f'<p class="meta-index">{html.escape(saga_text(meta["number"], lang))}</p>')
            parts.append("</div>")
        parts.append("</section>")

        for chapter in entry["chapters"]:
            page_name = f"ch{story_index}-{chapter['number']}"
            if f"chapter-{story_index}-{chapter['number']}" in fillers:
                parts.append('<div class="filler"></div>')
            body_html = entry["html"][chapter["number"]]
            body_html = SCENE_PARAGRAPH.sub(SCENE_HTML, body_html)
            body_html = re.sub(r"<p>", '<p class="chapter-first">', body_html, count=1)
            parts.append(f'<section class="chapter {page_name}">')
            parts.append(f"<h2>{html.escape(story_label(chapter))}</h2>")
            parts.append('<img class="chapter-divider" src="scene-divider.png" alt="" />')
            parts.append(body_html)
            parts.append("</section>")

    body = "\n".join(parts)
    page_title = f"{bundle_meta.get('title', 'Untitled bundle')} — {SITE[lang]}"
    return (
        "<!doctype html>\n"
        f'<html lang="{lang}">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{html.escape(page_title)}</title>\n"
        f"<style>\n{css}\n</style>\n</head>\n<body>\n{body}\n</body>\n</html>\n"
    )


def stamp_header_icons(pdf: Path, icons: dict[str, Path], top_limit: float) -> None:
    """Draw the story icon in front of the running header on every page."""
    if not icons:
        return
    try:
        import pymupdf
    except ImportError:
        fail("PyMuPDF is needed to place the header icons. Run: pip install pymupdf")

    document = pymupdf.open(pdf)
    size = 10.5
    for page in document:
        for block in page.get_text("dict")["blocks"]:
            if block.get("type") != 0 or block["bbox"][1] > top_limit:
                continue
            text = " ".join(
                span["text"] for line in block["lines"] for span in line["spans"]
            ).strip()
            icon = next((path for title, path in icons.items() if text.startswith(title + " · ")), None)
            if not icon:
                continue
            x0, y0, _x1, y1 = block["bbox"]
            middle = (y0 + y1) / 2
            rect = pymupdf.Rect(x0 - size - 3, middle - size / 2, x0 - 3, middle + size / 2)
            page.insert_image(rect, filename=str(icon), keep_proportion=True)
            break

    stamped = pdf.with_name(pdf.stem + "-stamped.pdf")
    document.save(str(stamped))
    document.close()
    shutil.move(str(stamped), str(pdf))


def print_pdf(chrome: str, work: Path, html_path: Path, target: Path) -> None:
    chrome_run(chrome, work, [
        "--no-pdf-header-footer",
        f"--print-to-pdf={target}",
        "--virtual-time-budget=15000",
        html_path.resolve().as_uri(),
    ])
    if not target.exists():
        fail(f"Chrome did not write {target}")


def heading_pages(pdf: Path, labels: list[str], min_size: float = 13) -> list[int | None]:
    """Find the printed page of every heading, in document order.

    Two stories can both have a chapter called "10. Epilogue", so the result
    follows the order of the labels instead of using the text as a key. The
    minimum text size keeps the running header and the table of contents from
    matching a heading.
    """
    try:
        import pymupdf
    except ImportError:
        fail("PyMuPDF is needed to read the page numbers back. Run: pip install pymupdf")

    document = pymupdf.open(pdf)
    found: list[int | None] = []
    search_from = 0
    for label in labels:
        page_number = None
        for index in range(search_from, document.page_count):
            page = document[index]
            for block in page.get_text("dict")["blocks"]:
                if block.get("type") != 0:
                    continue
                text = " ".join(
                    span["text"]
                    for line in block["lines"]
                    for span in line["spans"]
                )
                text = re.sub(r"\s+", " ", text).strip()
                size = max(
                    (span["size"] for line in block["lines"] for span in line["spans"]),
                    default=0,
                )
                if size >= min_size and text == label:
                    page_number = index + 1
                    break
            if page_number:
                break
        found.append(page_number)
        if page_number:
            search_from = page_number - 1
    return found


def build_pdf(
    work: Path,
    bundle_meta: dict[str, str],
    blurb: str,
    stories: list[dict],
    lang: str,
    size: str,
    target: Path,
    chrome: str,
) -> None:
    geometry = page_geometry(size)

    blurb_html = md_to_html(blurb.strip(), work, "bundle-blurb") if blurb.strip() else ""
    toc = []
    for story in stories:
        story_id = story["meta"].get("uniqueID") or story["dir"].name
        icon = work / "icons" / f"{story_id}.png"
        icon_rel = icon.relative_to(work).as_posix()
        chapters = chapter_parts(story)
        chapter_html = {}
        for chapter in chapters:
            html_text = md_to_html(prepare_body(chapter["body"]), work, f"ch-{story_id}-{chapter['number']}")
            chapter_html[chapter["number"]] = html_text
        story_blurb = story["meta"].get("blurb", "")
        toc.append({
            "title": story["meta"].get("title", "Untitled story"),
            "icon": icon_rel if icon.exists() else "",
            "blurb": md_to_html(story_blurb, work, f"blurb-{story_id}") if story_blurb else "",
            "chapters": chapters,
            "html": chapter_html,
            "meta": story.get("export", {}),
        })

    numbers: dict[tuple[int, int], int] = {}
    fillers: set[str] = set()

    # Pass one measures the book: it reserves the page-number column and finds
    # where every part starts, so the right-hand-page plan can be made.
    first_html = build_pdf_html(bundle_meta, blurb_html, toc, numbers, lang, geometry)
    first_page = work / "book.html"
    first_page.write_text(first_html, encoding="utf-8")
    first_pdf = work / "book-pass1.pdf"
    print_pdf(chrome, work, first_page, first_pdf)
    book_title = bundle_meta.get("title", "")
    events = read_events(first_pdf, TOC_LABEL[lang], toc, book_title)
    fillers, numbers, planned = plan_recto(events, toc)
    missing = [toc[event[1] - 1]["title"] for event in events if event[0] == "story" and not event[-1]]
    if missing:
        print(f"WARNING: could not find the opener of: {', '.join(missing)}", file=sys.stderr)

    # Print and check until every part lands where it was planned. Adding one
    # blank page only moves later pages, so each pass can only add pages and
    # the plan settles within a few passes.
    for _attempt in range(3):
        final_html = build_pdf_html(bundle_meta, blurb_html, toc, numbers, lang, geometry, fillers)
        final_page = work / "book-final.html"
        final_page.write_text(final_html, encoding="utf-8")
        print_pdf(chrome, work, final_page, target)

        actual = read_events(target, TOC_LABEL[lang], toc, book_title)
        strayed = [i for i, (before, after) in enumerate(zip(planned, actual)) if before != after[-1]]
        if not strayed:
            break
        extra, numbers, planned = plan_recto(actual, toc)
        fillers |= extra
    else:
        fail("the book did not keep every section on its planned page")

    # Chrome ignores content: url() inside a named page's margin box, so the
    # story icon is stamped in front of the running header afterwards.
    icons = {entry["title"]: work / entry["icon"] for entry in toc if entry["icon"]}
    stamp_header_icons(target, icons, geometry["top"] * 72 / 25.4)


def read_events(pdf: Path, toc_label: str, toc: list[dict], book_title: str) -> list[tuple]:
    """List the title page, TOC page, story openers and chapter starts, in order."""
    titles = [entry["title"] for entry in toc]
    labels = [story_label(chapter) for entry in toc for chapter in entry["chapters"]]
    title_page = heading_pages(pdf, [book_title], 18)[0] if book_title else None
    story_pages = heading_pages(pdf, titles, 18)
    chapter_pages = heading_pages(pdf, labels)
    toc_page = heading_pages(pdf, [toc_label], 14)[0]

    events: list[tuple] = [("title", title_page), ("toc", toc_page)]
    position = 0
    for story_index, entry in enumerate(toc, start=1):
        events.append(("story", story_index, story_pages[story_index - 1]))
        for chapter in entry["chapters"]:
            events.append(("chapter", story_index, chapter["number"], chapter_pages[position]))
            position += 1
    return events


def plan_recto(events: list[tuple], toc: list[dict]) -> tuple[set[str], dict[tuple[int, int], int], list[int | None]]:
    """Place a blank page before every part that must start on a right page.

    The events are in book order, so one pass is enough: each blank page adds
    one page to everything that follows it. A right page has an odd number.
    """
    first_chapters = {
        index: entry["chapters"][0]["number"]
        for index, entry in enumerate(toc, start=1)
        if entry["chapters"]
    }
    shift = 0
    fillers: set[str] = set()
    numbers: dict[tuple[int, int], int] = {}
    planned: list[int | None] = []

    for event in events:
        kind = event[0]
        page = event[-1]
        page = page + shift if page else None
        key = None
        if kind in ("title", "toc"):
            key = kind
        elif kind == "story":
            key = f"story-{event[1]}"
        elif kind == "chapter" and event[2] == first_chapters.get(event[1]):
            key = f"chapter-{event[1]}-{event[2]}"

        if page and key and page % 2 == 0:
            fillers.add(key)
            shift += 1
            page += 1

        if kind == "chapter" and page:
            numbers[(event[1], event[2])] = page
        planned.append(page)

    return fillers, numbers, planned


# ---------------------------------------------------------------------------
# EPUB
# ---------------------------------------------------------------------------

EPUB_CSS = """
{{FONT_FACES}}

body {
  font-family: "Gentium Book Plus", Georgia, serif;
  line-height: 1.5;
  margin: 0 5%;
}

p { margin: 0 0 0.7em; text-indent: 0; }

h1, h2, h3 {
  font-family: "Gentium Book Plus", Georgia, serif;
  text-align: center;
  line-height: 1.2;
}

h1 {
  page-break-before: always;
  break-before: page;
  font-family: "Camelot Caps", Georgia, serif;
  font-weight: normal;
  margin: 0.4em 0 0.8em;
}

h2 {
  page-break-before: always;
  break-before: page;
  margin: 1.5em 0 0.3em;
  font-size: 1.35em;
}

/* The table of contents already prints its own chapter numbers, so the
   list markers would show every number twice. */
nav ol, nav ul { list-style: none; margin: 0; padding-left: 1.2em; }
nav ol ol, nav ul ul { padding-left: 1.2em; }
nav img { display: none; }
nav h1 { page-break-before: avoid; break-before: avoid; text-align: left; }

.title-page { text-align: center; margin-top: 15%; }
.title-page h1 { page-break-before: avoid; break-before: avoid; }
.title-page .cycle { font-size: 1.1em; font-style: italic; margin: 0 0 2em; }

.bundle-blurb { font-style: italic; margin: 1.2em 0; }

/* Readers that ignore flex still get a centered opener: the padding puts the
   text low on the page. Readers with flex center it exactly. */
.story-start {
  text-align: center;
  page-break-before: always;
  break-before: page;
  padding-top: 30%;
}

@supports (display: flex) {
  .story-start {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    min-height: 78vh;
    padding-top: 0;
  }
}

.story-start h1 .story-icon {
  display: block;
  float: none;
  width: 40px;
  height: 40px;
  margin: 0 auto 1em;
}

.story-start h1 {
  page-break-before: avoid;
  break-before: avoid;
  margin: 0.2em 0 0.9em;
  font-weight: bold;
  color: #000;
}

.story-start p {
  font-style: italic;
  text-align: center;
  max-width: 32em;
}

.story-meta {
  margin: 1.4em auto 0;
  font-size: 0.92em;
  color: #333;
}

.story-meta p {
  margin: 0 auto 0.3em;
  font-style: normal;
  text-align: center;
  max-width: 32em;
}

.story-meta .meta-icon {
  width: 1.1em;
  height: 1.1em;
  vertical-align: -0.18em;
  margin: 0 0.4em 0 0;
}

.story-meta .meta-index {
  margin-top: 0.9em;
  font-style: italic;
  color: #666;
}

.chapter-divider,
.scene-divider {
  display: block;
  width: 22%;
  max-width: 170px;
  height: auto;
  margin: 1.1em auto;
}

blockquote { margin: 1em 1.5em; font-style: italic; }

img { max-width: 100%; }
"""


def make_epub_markdown(bundle_meta: dict[str, str], blurb: str, stories: list[dict], lang: str, work: Path) -> str:
    lines: list[str] = []
    title = bundle_meta.get("title", "Untitled bundle")
    cycle = bundle_meta.get("cycle", "")

    lines.append("::: {.title-page}")
    lines.append(f"# {title} {{.unlisted}}")
    lines.append("")
    if cycle:
        lines.append(f'<p class="cycle">{cycle}</p>')
        lines.append("")
    lines.append(f"*{SITE[lang]}*")
    lines.append("")
    lines.append(f"**{AUTHOR}**")
    if blurb.strip():
        lines.append("")
        lines.append("::: {.bundle-blurb}")
        lines.append(blurb.strip())
        lines.append(":::")
    lines.append(":::\n")

    for story in stories:
        meta = story["meta"]
        story_id = meta.get("uniqueID") or story["dir"].name
        icon = work / "icons" / f"{story_id}.png"
        lines.append("::: {.story-start}")
        story_title = meta.get("title", "Untitled story")
        if icon.exists():
            # The icon sits inside the heading: pandoc keeps it in the same
            # chapter as the title, and the CSS shows it above the text.
            lines.append(f"# ![]({icon.relative_to(work).as_posix()}){{.story-icon width=40px}} {story_title}")
        else:
            lines.append(f"# {story_title}")
        lines.append("")
        if meta.get("blurb"):
            lines.append(f"*{meta['blurb']}*")
            lines.append("")
        export = story.get("export") or {}
        if export.get("cycle") or export.get("period") or export.get("number"):
            lines.append("::: {.story-meta}")
            lines.append("")
            for key, label, icon in (
                ("cycle", export.get("cycle", ""), export.get("cycle_icon", "")),
                ("period", export.get("period", ""), export.get("period_icon", "")),
            ):
                if not label:
                    continue
                image = f"![]({icon}){{.meta-icon}} " if icon else ""
                prefix = META_LABEL[lang][key]
                lines.append(f"{image}{prefix}: {label}")
                lines.append("")
            if export.get("number"):
                lines.append(f"*{saga_text(export['number'], lang)}*")
                lines.append("")
            lines.append(":::\n")
        lines.append(":::\n")

        for chapter in chapter_parts(story):
            lines.append(f"## {story_label(chapter)}")
            lines.append("")
            lines.append("![](scene-divider.png){.chapter-divider}")
            lines.append("")
            lines.append(prepare_body(chapter["body"]))
            lines.append("")
    return "\n".join(lines)


def run(command: list[str], cwd: Path) -> None:
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stdout[-3000:], file=sys.stderr)
        print(result.stderr[-3000:], file=sys.stderr)
        fail(f"command failed: {command[0]}")


def build_epub(
    work: Path,
    bundle_meta: dict[str, str],
    blurb: str,
    stories: list[dict],
    lang: str,
    cover: Path,
    target: Path,
) -> None:
    document = make_epub_markdown(bundle_meta, blurb, stories, lang, work)
    (work / "epub.md").write_text(document, encoding="utf-8")
    css = work / "epub.css"
    css.write_text(EPUB_CSS.replace("{{FONT_FACES}}", font_faces("../fonts/")), encoding="utf-8")
    run([
        "pandoc", "epub.md",
        "--output", str(target),
        "--standalone",
        "--toc", "--toc-depth=2",
        "--split-level=2",
        "--metadata", f"title={bundle_meta.get('title', 'Untitled bundle')}",
        "--metadata", f"toc-title={TOC_LABEL[lang]}",
        "--metadata", f"author={AUTHOR}",
        "--metadata", f"lang={lang}",
        "--metadata", f"date={date.today().isoformat()}",
        "--epub-cover-image=cover.png",
        "--epub-title-page=false",
        "--epub-embed-font", str(FONT_REGULAR.resolve()),
        "--epub-embed-font", str(FONT_BOLD.resolve()),
        "--epub-embed-font", str(FONT_ITALIC.resolve()),
        "--epub-embed-font", str(FONT_BOLD_ITALIC.resolve()),
        "--epub-embed-font", str(FONT_DISPLAY.resolve()),
        "--css", str(css),
    ], work)
    fix_epub_package(target)


def fix_epub_package(target: Path) -> None:
    """Declare the metadata prefixes that the package uses.

    Pandoc writes an EPUB 3.0 package that uses dcterms: and schema:, but
    EPUB 3.0 does not reserve those prefixes, so a strict reader can refuse
    the whole book. Declaring them costs nothing and keeps every reader happy.
    """
    import zipfile

    with zipfile.ZipFile(target) as source:
        entries = [(info, source.read(info.filename)) for info in source.infolist()]

    missing = "dcterms: http://purl.org/dc/terms/"
    changed = False
    patched = []
    for info, data in entries:
        if info.filename.endswith(".opf"):
            text = data.decode("utf-8")
            if missing not in text:
                text = re.sub(
                    r'(<package\b[^>]*?\bprefix=")([^"]*)"',
                    lambda match: match.group(1)
                    + "dcterms: http://purl.org/dc/terms/ schema: http://schema.org/ "
                    + match.group(2) + '"',
                    text,
                    count=1,
                )
                changed = True
            data = text.encode("utf-8")
        patched.append((info, data))

    if not changed:
        return
    temp = target.with_name(target.name + ".fix")
    with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as out:
        for info, data in patched:
            # The mimetype entry must stay first and uncompressed.
            if info.filename == "mimetype":
                info.compress_type = zipfile.ZIP_STORED
            out.writestr(info, data)
    shutil.move(str(temp), str(target))


def human_size(path: Path) -> str:
    size = path.stat().st_size
    return f"{size / 1024:.1f} KB" if size < 1024 * 1024 else f"{size / (1024 * 1024):.2f} MB"


def main() -> None:
    parser = argparse.ArgumentParser(description="Export one Saga of Life bundle to PDF and/or EPUB.")
    parser.add_argument("bundle", help="bundle slug, e.g. rivers-conquerers")
    parser.add_argument("--lang", choices=("en", "nl"), default="en")
    parser.add_argument("--format", choices=("epub", "pdf", "both"), default="both")
    parser.add_argument("--size", choices=tuple(PAGE_SIZES), default="half-letter",
                        help="PDF page size: half-letter (5.5x8.5in, default), letter, a4, a5")
    parser.add_argument("--out", default="exports", help="output directory (default: exports/)")
    parser.add_argument("--cover", help="use this image as the cover instead of generating one")
    parser.add_argument("--keep-work", action="store_true", help="keep the temporary working directory")
    args = parser.parse_args()

    if not shutil.which("pandoc"):
        fail("pandoc not found on PATH")

    bundle_index = find_bundle(args.lang, args.bundle)
    bundle_meta, bundle_body = read_page(bundle_index)
    if not bundle_meta.get("title"):
        fail(f"bundle page has no title: {bundle_index}")
    stories = find_stories(args.lang, args.bundle)
    if len(stories) != 2:
        print(f"WARNING: bundle '{args.bundle}' has {len(stories)} stories, not 2.", file=sys.stderr)

    out_dir = (ROOT / args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    base = f"{args.bundle}-{args.lang}"

    chrome = chrome_path()
    work = Path(tempfile.mkdtemp(prefix="saga-export-"))
    try:
        (work / "icons").mkdir()
        for story in stories:
            icon = image_path(story)
            if icon:
                target = work / "icons" / f"{story['meta'].get('uniqueID') or story['dir'].name}.png"
                webp_to_png(chrome, work, icon, target)
        saga = saga_numbers(args.lang)
        for story in stories:
            story["export"] = story_export_data(story, args.lang, work, chrome, saga)
        shutil.copy2(SCENE_DIVIDER, work / "scene-divider.png")
        (work / "fonts").mkdir(exist_ok=True)
        for font in (FONT_REGULAR, FONT_BOLD, FONT_ITALIC, FONT_BOLD_ITALIC, FONT_DISPLAY):
            shutil.copy2(font, work / "fonts" / font.name)

        if args.cover:
            cover_source = Path(args.cover).resolve()
            if not cover_source.exists():
                fail(f"cover image not found: {cover_source}")
            cover = work / "cover.png"
            shutil.copy2(cover_source, cover)
        else:
            cover = make_cover(work, bundle_meta, bundle_body, args.lang, chrome)

        print(f"Bundle: {bundle_meta['title']} ({args.lang})")
        print("Stories: " + ", ".join(s["meta"].get("title", "?") for s in stories))

        if args.format in ("epub", "both"):
            target = out_dir / f"{base}.epub"
            build_epub(work, bundle_meta, bundle_body, stories, args.lang, cover, target)
            print(f"EPUB: {target} ({human_size(target)})")
        if args.format in ("pdf", "both"):
            target = out_dir / f"{base}.pdf"
            build_pdf(work, bundle_meta, bundle_body, stories, args.lang, args.size, target, chrome)
            print(f"PDF:  {target} ({human_size(target)}) [{args.size}]")
    finally:
        if args.keep_work:
            print(f"Work directory kept: {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
