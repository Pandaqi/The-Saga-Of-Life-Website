#!/usr/bin/env python3
"""Compose one bundle into a print-ready PDF and/or EPUB.

The website already holds everything this needs: bundle blurbs, story blurbs,
chapter Markdown, story icons, the logo, the decorative border and the fonts.
This script only assembles it. Run it through scripts/export-bundle.sh.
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

FONT_REGULAR = ROOT / "themes/sagaoflife/static/css/gentium-book-plus.woff2"
FONT_BOLD = ROOT / "themes/sagaoflife/static/css/gentium-book-plus-bold.woff2"
FONT_ITALIC = ROOT / "themes/sagaoflife/static/css/gentium-book-plus-italic.woff2"
FONT_DISPLAY = ROOT / "themes/sagaoflife/static/css/camelot-caps.woff2"
LOGO = ROOT / "static/media/marketing/levenssaga-logo-color-detail.webp"
BORDER = ROOT / "static/media/marketing/border-decoration.webp"
COVER_TEMPLATE = ROOT / "scripts/export/cover.html"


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


def chapter_parts(story: dict) -> list[tuple[int, str, str]]:
    chapters = []
    for path in sorted(story["dir"].glob("chapter-*.md"), key=chapter_number):
        meta, body = read_page(path)
        chapters.append((chapter_number(path), meta.get("title", f"Chapter {chapter_number(path)}"), body.strip()))
    if not chapters:
        fail(f"story '{story['meta'].get('title', story['dir'].name)}' has no chapter-*.md files")
    return chapters


def image_path(story: dict) -> Path | None:
    unique = story["meta"].get("uniqueID") or story["dir"].name
    path = ROOT / "static/media/story-icons" / f"{unique}.webp"
    return path if path.exists() else None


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


def webp_to_png(chrome: str, work: Path, source: Path, target: Path) -> None:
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


def make_document(bundle_meta: dict[str, str], blurb: str, stories: list[dict], lang: str, work: Path, for_pdf: bool, title_page: bool = True) -> str:
    lines: list[str] = []
    if for_pdf:
        lines.append("::: {.cover}\n![](cover.png)\n:::\n")

    title = bundle_meta.get("title", "Untitled bundle")
    cycle = bundle_meta.get("cycle", "")
    if title_page:
        lines.append("::: {.title-page}")
        lines.append(f"# {title} {{.unlisted}}")
        if cycle:
            lines.append(f"## {cycle} {{.unlisted}}")
        lines.append(f"*{SITE[lang]}*")
        lines.append("")
        lines.append(f"**{AUTHOR}**")
        lines.append(":::\n")

    if blurb:
        lines.append("::: {.bundle-blurb}")
        lines.append(blurb.strip())
        lines.append(":::\n")

    for story in stories:
        meta = story["meta"]
        lines.append(f"# {meta.get('title', 'Untitled story')} {{.story-title}}")
        icon = image_path(story)
        if icon:
            target = work / "icons" / f"{meta.get('uniqueID') or story['dir'].name}.png"
            lines.append(f"![]({target.relative_to(work).as_posix()}){{.story-icon width=64px}}\n")
        if meta.get("blurb"):
            lines.append(f"*{meta['blurb']}*\n")
        for number, chapter_title, body in chapter_parts(story):
            lines.append(f"## {number}. {chapter_title}")
            lines.append("")
            lines.append(body)
            lines.append("")
    return "\n".join(lines)


PDF_CSS = """
@page { size: 148mm 210mm; margin: 17mm 15mm 20mm; }
@page :first { margin: 0; }
@font-face { font-family: "Gentium Book Plus"; src: url("fonts/gentium-book-plus.woff2") format("woff2"); font-weight: normal; font-style: normal; }
@font-face { font-family: "Gentium Book Plus"; src: url("fonts/gentium-book-plus-bold.woff2") format("woff2"); font-weight: bold; font-style: normal; }
@font-face { font-family: "Gentium Book Plus"; src: url("fonts/gentium-book-plus-italic.woff2") format("woff2"); font-weight: normal; font-style: italic; }
@font-face { font-family: "Camelot Caps"; src: url("fonts/camelot-caps.woff2") format("woff2"); font-weight: normal; font-style: normal; }
html, body { margin: 0; padding: 0; }
body { font-family: "Gentium Book Plus", Georgia, serif; font-size: 10.5pt; line-height: 1.48; color: #1a1a1a; }
a { color: #1a1a1a; text-decoration: none; }
.cover { margin: 0; padding: 0; break-after: page; background: #f6ecd8; }
.cover img { display: block; width: 140mm; height: 210mm; margin: 0 auto; object-fit: contain; }
.title-page { text-align: center; margin-top: 55mm; break-after: page; }
.title-page h1 { font-family: "Camelot Caps", Georgia, serif; font-size: 30pt; font-weight: normal; line-height: 1.05; }
.title-page h2 { font-size: 15pt; font-style: italic; margin-top: 6mm; }
.bundle-blurb { font-size: 11pt; font-style: italic; margin: 8mm 6mm 0; }
nav#TOC { break-before: page; break-after: page; }
nav#TOC ul { list-style: none; padding-left: 0; }
nav#TOC > ul > li { margin-top: 3mm; font-weight: bold; }
nav#TOC ul ul { padding-left: 6mm; font-weight: normal; }
h1 { break-before: page; font-size: 24pt; font-weight: normal; margin: 0 0 4mm; }
.title-page h1 { break-before: avoid; }
.title-page h2 { break-before: avoid; }
h2 { break-before: page; font-size: 15pt; margin: 0 0 5mm; }
h3 { break-after: avoid; }
p { margin: 0; text-indent: 5mm; }
p:first-of-type, .bundle-blurb p, .title-page p { text-indent: 0; }
.story-icon { float: right; width: 18mm; height: 18mm; object-fit: contain; margin: 0 0 3mm 5mm; }
img { max-width: 100%; }
blockquote { margin: 5mm; font-style: italic; }
hr { border: 0; border-top: 1px solid #777; margin: 8mm 0; }
"""

EPUB_CSS = """
@font-face { font-family: "Gentium Book Plus"; src: url("../fonts/gentium-book-plus.woff2") format("woff2"); font-weight: normal; font-style: normal; }
@font-face { font-family: "Gentium Book Plus"; src: url("../fonts/gentium-book-plus-bold.woff2") format("woff2"); font-weight: bold; font-style: normal; }
@font-face { font-family: "Gentium Book Plus"; src: url("../fonts/gentium-book-plus-italic.woff2") format("woff2"); font-weight: normal; font-style: italic; }
@font-face { font-family: "Camelot Caps"; src: url("../fonts/camelot-caps.woff2") format("woff2"); font-weight: normal; font-style: normal; }
body { font-family: "Gentium Book Plus", Georgia, serif; line-height: 1.5; }
.title-page { text-align: center; margin-top: 15%; }
.title-page h1 { font-family: "Camelot Caps", Georgia, serif; font-weight: normal; page-break-before: avoid; }
.bundle-blurb { font-style: italic; margin: 1.5em 0; }
h1 { page-break-before: always; }
.story-icon { float: right; width: 64px; height: 64px; margin: 0 0 0.4em 0.8em; }
p { text-indent: 1.2em; margin: 0; }
p:first-of-type { text-indent: 0; }
"""


def write_css(path: Path, css: str) -> None:
    path.write_text(css, encoding="utf-8")


def run(command: list[str], cwd: Path) -> None:
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stdout[-3000:], file=sys.stderr)
        print(result.stderr[-3000:], file=sys.stderr)
        fail(f"command failed: {command[0]}")


def build_epub(work: Path, document: str, cover: Path, bundle_meta: dict[str, str], lang: str, target: Path) -> None:
    (work / "document.md").write_text(document, encoding="utf-8")
    css = work / "epub.css"
    css.write_text(EPUB_CSS, encoding="utf-8")
    run([
        "pandoc", "document.md",
        "--output", str(target),
        "--standalone",
        "--toc", "--toc-depth=2",
        "--metadata", f"title={bundle_meta.get('title', 'Untitled bundle')}",
        "--metadata", f"author={AUTHOR}",
        "--metadata", f"lang={lang}",
        "--metadata", f"date={date.today().isoformat()}",
        "--epub-cover-image=cover.png",
        "--epub-title-page=false",
        "--epub-embed-font", str(FONT_REGULAR.resolve()),
        "--epub-embed-font", str(FONT_BOLD.resolve()),
        "--epub-embed-font", str(FONT_ITALIC.resolve()),
        "--epub-embed-font", str(FONT_DISPLAY.resolve()),
        "--css", str(css),
    ], work)


def move_pdf_blocks(html_path: Path) -> None:
    """Put the cover first and the TOC after the bundle blurb."""
    html_text = html_path.read_text(encoding="utf-8")

    cover = re.search(r'<div class="cover">.*?</div>\s*', html_text, re.S)
    if cover:
        html_text = html_text.replace(cover.group(0), "", 1)
        html_text = html_text.replace("<body>", "<body>\n" + cover.group(0), 1)

    toc = re.search(r'<nav id="TOC" role="doc-toc">.*?</nav>\s*', html_text, re.S)
    if toc:
        html_text = html_text.replace(toc.group(0), "", 1)
        anchor = re.search(r'<h1 class="story-title"', html_text)
        if anchor:
            html_text = html_text[:anchor.start()] + toc.group(0) + html_text[anchor.start():]

    html_path.write_text(html_text, encoding="utf-8")


def build_pdf(work: Path, document: str, bundle_meta: dict[str, str], lang: str, target: Path, chrome: str) -> None:
    (work / "document-pdf.md").write_text(document, encoding="utf-8")
    (work / "fonts").mkdir(exist_ok=True)
    for font in (FONT_REGULAR, FONT_BOLD, FONT_ITALIC, FONT_DISPLAY):
        shutil.copy2(font, work / "fonts" / font.name)
    css = work / "print.css"
    write_css(css, PDF_CSS)
    html_path = work / "document.html"
    run([
        "pandoc", "document-pdf.md",
        "--output", str(html_path),
        "--standalone",
        "--toc", "--toc-depth=2",
        "--metadata", f"pagetitle={bundle_meta.get('title', 'Untitled bundle')}",
        "--metadata", f"author={AUTHOR}",
        "--metadata", f"lang={lang}",
        "--css", str(css),
        "--embed-resources",
    ], work)
    move_pdf_blocks(html_path)
    chrome_run(chrome, work, [
        "--no-pdf-header-footer",
        f"--print-to-pdf={target}",
        "--virtual-time-budget=10000",
        html_path.resolve().as_uri(),
    ])


def human_size(path: Path) -> str:
    size = path.stat().st_size
    return f"{size / 1024:.1f} KB" if size < 1024 * 1024 else f"{size / (1024 * 1024):.2f} MB"


def main() -> None:
    parser = argparse.ArgumentParser(description="Export one Saga of Life bundle to PDF and/or EPUB.")
    parser.add_argument("bundle", help="bundle slug, e.g. rivers-conquerers")
    parser.add_argument("--lang", choices=("en", "nl"), default="en")
    parser.add_argument("--format", choices=("epub", "pdf", "both"), default="both")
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
    targets = []
    if args.format in ("epub", "both"):
        targets.append(out_dir / f"{base}.epub")
    if args.format in ("pdf", "both"):
        targets.append(out_dir / f"{base}.pdf")

    chrome = chrome_path()
    work = Path(tempfile.mkdtemp(prefix="saga-export-"))
    try:
        (work / "icons").mkdir()
        for story in stories:
            icon = image_path(story)
            if icon:
                target = work / "icons" / f"{story['meta'].get('uniqueID') or story['dir'].name}.png"
                webp_to_png(chrome, work, icon, target)

        if args.cover:
            cover_source = Path(args.cover).resolve()
            if not cover_source.exists():
                fail(f"cover image not found: {cover_source}")
            cover = work / "cover.png"
            shutil.copy2(cover_source, cover)
        else:
            cover = make_cover(work, bundle_meta, bundle_body, args.lang, chrome)
        document = make_document(bundle_meta, bundle_body, stories, args.lang, work, for_pdf=False, title_page=True)
        document_pdf = make_document(bundle_meta, bundle_body, stories, args.lang, work, for_pdf=True, title_page=True)

        print(f"Bundle: {bundle_meta['title']} ({args.lang})")
        print(f"Stories: " + ", ".join(s["meta"].get("title", "?") for s in stories))
        if args.format in ("epub", "both"):
            target = out_dir / f"{base}.epub"
            build_epub(work, document, cover, bundle_meta, args.lang, target)
            targets.append(target)
            print(f"EPUB: {target} ({human_size(target)})")
        if args.format in ("pdf", "both"):
            target = out_dir / f"{base}.pdf"
            build_pdf(work, document_pdf, bundle_meta, args.lang, target, chrome)
            targets.append(target)
            print(f"PDF:  {target} ({human_size(target)})")
    finally:
        if args.keep_work:
            print(f"Work directory kept: {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
