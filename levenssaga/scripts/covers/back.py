"""Compose the back cover.

The art already holds the frame and the texture. This module adds the three
text sections of the design: the bundle blurb, the fixed saga text and the
sentence that names the two stories and their cycle.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

from PIL import Image

from . import data, front, render


BOLD = re.compile(r"\*\*(.+?)\*\*")
ITALIC = re.compile(r"(?<!\w)_(.+?)_(?!\w)")
ABOUT_START = {
    "en": re.compile(r"^.*?\bAbout\s+(?:that|the)\s+time\b\s*", re.I | re.S),
    "nl": re.compile(
        r"^.*?\bOver\s+die\s+(?:(?:ene\s+)?keer|tijd)\b\s*(?:dat\b\s*)?",
        re.I | re.S,
    ),
}


def _rich(text: str) -> str:
    """Escape the text, then turn **word** into bold and _word_ into italic."""
    escaped = html.escape(text)
    escaped = BOLD.sub(r"<strong>\1</strong>", escaped)
    return ITALIC.sub(r"<em>\1</em>", escaped)


def _paragraphs(text: str) -> str:
    parts = [part.strip() for part in text.split("\n\n") if part.strip()]
    return "\n".join(f"<p>{_rich(' '.join(part.split()))}</p>" for part in parts)


def about_text(text: str, lang: str) -> str:
    """Continue the heading's ellipsis with the bundle blurb.

    Every blurb starts with "About that time when" or "Over die tijd waarin".
    The heading already says "About that time" / "Over die tijd". The body
    keeps "when" / "waarin" and starts at the ellipsis, so the two halves read
    "About that time … when …" and "Over die tijd … waarin …".
    """
    pattern = ABOUT_START.get(lang)
    rest = pattern.sub("", text, count=1) if pattern else text
    if rest == text:
        return text
    return "... " + rest.lstrip()


def _heading(text: str) -> tuple[str, str]:
    return front.initial_split(text)


def build_html(bundle: dict, config: dict, lang: str) -> str:
    back = config["back"]
    width, height = render.canvas_size(config)
    template = (Path(__file__).resolve().parent / "templates/back.html").read_text(encoding="utf-8")
    headings = back["headings"][lang]
    about_init, about_rest = _heading(headings["about"])
    saga_init, saga_rest = _heading(headings["saga"])
    stories_init, stories_rest = _heading(headings["stories"])
    stories = bundle["stories"]
    story_titles = [story["title"] for story in stories[:2]]
    while len(story_titles) < 2:
        story_titles.append("")
    stories_text = back["stories_text"][lang].format(
        number=bundle["number"],
        story1=story_titles[0],
        story2=story_titles[1],
        cycle_number=bundle["cycle"]["number"],
        cycle_title=bundle["cycle"]["title"],
    )
    blurb = about_text(bundle["blurb"], lang)
    text_left = round(back["text_left"] * width)
    text_width = round((back["text_right"] - back["text_left"]) * width)
    sections = back["sections"]
    replacements = {
        "{{LANG}}": lang,
        "{{TITLE}}": html.escape(bundle["title"]),
        "{{W}}": str(width),
        "{{H}}": str(height),
        "{{TEXT_COLOR}}": back["text_color"],
        "{{TEXT_LEFT}}": str(text_left),
        "{{TEXT_WIDTH}}": str(text_width),
        "{{ABOUT_TOP}}": str(round(sections[0]["top"] * height)),
        "{{ABOUT_HEIGHT}}": str(round((sections[0]["bottom"] - sections[0]["top"]) * height)),
        "{{SAGA_TOP}}": str(round(sections[1]["top"] * height)),
        "{{SAGA_HEIGHT}}": str(round((sections[1]["bottom"] - sections[1]["top"]) * height)),
        "{{STORIES_TOP}}": str(round(sections[2]["top"] * height)),
        "{{STORIES_HEIGHT}}": str(round((sections[2]["bottom"] - sections[2]["top"]) * height)),
        "{{HEADING_SIZE}}": str(round(back["heading_size"] * width)),
        "{{HEADING_GAP}}": str(round(back["heading_gap"] * height)),
        "{{BODY_SIZE}}": str(round(back["body_size"] * width)),
        "{{BODY_LINE_HEIGHT}}": str(back["body_line_height"]),
        "{{ABOUT_INIT}}": about_init,
        "{{ABOUT_REST}}": about_rest,
        "{{ABOUT_BODY}}": _paragraphs(blurb),
        "{{SAGA_INIT}}": saga_init,
        "{{SAGA_REST}}": saga_rest,
        "{{SAGA_TEXT}}": _rich(back["saga_text"][lang]),
        "{{STORIES_INIT}}": stories_init,
        "{{STORIES_REST}}": stories_rest,
        "{{STORIES_TEXT}}": _rich(stories_text),
        "{{FONT_REGULAR}}": data.repo_path(config["fonts"]["regular"]).resolve().as_uri(),
        "{{FONT_BOLD}}": data.repo_path(config["fonts"]["bold"]).resolve().as_uri(),
        "{{FONT_ITALIC}}": data.repo_path(config["fonts"]["italic"]).resolve().as_uri(),
        "{{FONT_BOLD_ITALIC}}": data.repo_path(config["fonts"]["bold_italic"]).resolve().as_uri(),
        "{{FONT_DISPLAY}}": data.repo_path(config["fonts"]["display"]).resolve().as_uri(),
    }
    for key, value in replacements.items():
        template = template.replace(key, value)
    return template


def make_back(
    bundle: dict,
    config: dict,
    work: Path,
    chrome: str,
    variant: str | None = None,
    opacity: float | None = None,
) -> Image.Image:
    """Return the finished back cover as one RGB image."""
    back = config["back"]
    width, height = render.canvas_size(config)
    periods = [story["period"] for story in bundle["stories"] if story.get("period")]
    background_name = variant or front.variant_for(periods, config["front"]["backgrounds"])
    background_path = (
        data.repo_path(config["paths"]["assets"]) / f"back-layer-1-background-{background_name}.webp"
    )
    if not background_path.is_file():
        render.fail(f"back background not found: {background_path}")

    page_html = build_html(bundle, config, bundle["lang"])
    content_png = render.render_html(page_html, work, f"back-{bundle['lang']}", width, height, chrome)

    canvas = render.load_image(background_path).convert("RGB").convert("RGBA")
    canvas.alpha_composite(render.load_image(content_png))

    overlay = back["overlay"]
    opacity = overlay["opacity"] if opacity is None else opacity
    if opacity > 0:
        overlay_path = data.repo_path(config["paths"]["assets"]) / overlay["file"]
        canvas = render.overlay_blend(canvas, render.load_image(overlay_path), opacity)
    return canvas.convert("RGB")
