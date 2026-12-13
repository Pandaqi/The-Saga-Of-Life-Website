"""Compose the spine from the supplied spine template.

The template `spine-background-overlay.webp` already contains the author name,
the Saga emblem and the two soft circles. It is placed at its native size and
aspect ratio. It is never stretched. The story icons go on the two circles,
then the coloured bundle number, then the bundle title, all in the top block.
The rest of the spine stays empty until the template's own author and emblem.

The background is a row-by-row blend from the final right edge of the back
cover to the final left edge of the front cover, so both seams match.
"""

from __future__ import annotations

import html
import sys
from pathlib import Path

from PIL import Image

from . import data, front, render


def _edge_rows(image: Image.Image, x0: int, x1: int, height: int) -> list[tuple[int, int, int]]:
    """The average colour of a narrow vertical strip, one value per row."""
    rows = []
    for y in range(height):
        points = [image.getpixel((x, y)) for x in range(x0, x1)]
        rows.append(tuple(sum(point[i] for point in points) // len(points) for i in range(3)))
    return rows


def _background(front_image: Image.Image, back_image: Image.Image, config: dict, spine_px: int, height: int) -> Image.Image:
    """A horizontal blend from the back edge to the front edge, row by row."""
    dpi = config["book"]["dpi"]
    bleed = round(config["book"]["bleed_in"] * dpi)
    front_rows = _edge_rows(front_image, bleed + 2, min(bleed + 10, front_image.width), height)
    back_rows = _edge_rows(back_image, max(0, back_image.width - bleed - 10), back_image.width - bleed - 2, height)
    canvas = Image.new("RGB", (spine_px, height))
    pixels = canvas.load()
    for y in range(height):
        back = back_rows[y]
        front = front_rows[y]
        for x in range(spine_px):
            t = x / max(1, spine_px - 1)
            pixels[x, y] = tuple(round(back[i] + (front[i] - back[i]) * t) for i in range(3))
    return canvas


def _place_overlay(overlay: Image.Image, spine_px: int, height: int, opacity: float) -> Image.Image:
    """Place the template at native size, centred. Crop, never resize.

    The file is 282 pixels wide, but its visible design is about 108 pixels
    wide in the middle. A 100-pixel spine therefore crops transparent padding
    and at most a few pixels of the design. Resizing it would stretch the art.
    """
    canvas = Image.new("RGBA", (spine_px, height), (0, 0, 0, 0))
    source = overlay
    if opacity < 1:
        source = overlay.copy()
        source.putalpha(source.getchannel("A").point(lambda value: int(value * opacity)))
    ox = (spine_px - source.width) // 2
    oy = (height - source.height) // 2
    left = max(0, -ox)
    top = max(0, -oy)
    right = min(source.width, spine_px - ox)
    bottom = min(source.height, height - oy)
    if right > left and bottom > top:
        canvas.alpha_composite(source.crop((left, top, right, bottom)), (ox + left, oy + top))
    return canvas


def _circle_boxes(overlay: Image.Image) -> list[tuple[float, float, float]]:
    """Find the two soft circles at the top of the template.

    They touch, so the top alpha band is split in two. The result is a list of
    (centre x, centre y, diameter) in template pixels.
    """
    alpha = overlay.getchannel("A")
    width, height = overlay.size
    pixels = alpha.load()
    rows = []
    for y in range(0, min(height, 700)):
        xs = [x for x in range(width) if pixels[x, y] > 30]
        if xs:
            rows.append((y, min(xs), max(xs)))
    if not rows:
        return []
    # One band, from the first to the last row with alpha.
    y0, y1 = rows[0][0], rows[-1][0]
    mid = (y0 + y1) / 2
    boxes = []
    for top, bottom in ((y0, mid), (mid, y1)):
        xs = [x for y, left, right in rows if top <= y <= bottom for x in (left, right)]
        if not xs:
            continue
        cx = (min(xs) + max(xs)) / 2
        cy = (top + bottom) / 2
        diameter = min(max(xs) - min(xs), bottom - top)
        boxes.append((cx, cy, diameter))
    return boxes


def _icon_layer(source: Path, size: int, color: str, work: Path, name: str) -> Image.Image:
    target = work / f"{name}-spine.png"
    render.ink_image(source, target, size, color)
    with Image.open(target) as image:
        return image.convert("RGBA").rotate(-90, expand=True)


def build_strip_html(
    bundle: dict,
    config: dict,
    page_height: int,
    block_length: int,
    number_color: str,
) -> str:
    spine = config["spine"]
    dpi = config["book"]["dpi"]
    template = (Path(__file__).resolve().parent / "templates/spine.html").read_text(encoding="utf-8")
    first, second = front.title_parts(bundle["title"])
    first_init, first_rest = front.initial_split(first)
    second_init, second_rest = front.initial_split(second)
    number_size = round(spine["number_pt"] * dpi / 72)
    title_size = round(spine["title_pt"] * dpi / 72)
    number_x = spine["number_start"]
    title_x = number_x + round(number_size * 1.8) + spine["title_gap"]
    replacements = {
        "{{LANG}}": bundle["lang"],
        "{{TITLE}}": html.escape(bundle["title"]),
        "{{L}}": str(block_length),
        "{{S}}": str(page_height),
        "{{TEXT_COLOR}}": spine["text_color"],
        "{{TITLE_1_INIT}}": first_init,
        "{{TITLE_1_REST}}": first_rest,
        "{{TITLE_2_INIT}}": second_init,
        "{{TITLE_2_REST}}": second_rest,
        "{{NUMBER}}": f"{bundle['number']:03d}",
        "{{NUMBER_COLOR}}": number_color,
        "{{NUMBER_X}}": str(number_x),
        "{{TITLE_X}}": str(title_x),
        "{{NUMBER_SIZE}}": str(number_size),
        "{{TITLE_SIZE}}": str(title_size),
        "{{FONT_REGULAR}}": data.repo_path(config["fonts"]["regular"]).resolve().as_uri(),
        "{{FONT_BOLD}}": data.repo_path(config["fonts"]["bold"]).resolve().as_uri(),
        "{{FONT_ITALIC}}": data.repo_path(config["fonts"]["italic"]).resolve().as_uri(),
        "{{FONT_DISPLAY}}": data.repo_path(config["fonts"]["display"]).resolve().as_uri(),
    }
    for key, value in replacements.items():
        template = template.replace(key, value)
    return template


def make_spine(
    bundle: dict,
    config: dict,
    spine_px: int,
    work: Path,
    chrome: str,
    front_image: Image.Image,
    back_image: Image.Image,
    opacity: float | None = None,
) -> Image.Image:
    """Return the finished spine as one RGB image, spine_px wide."""
    height = front_image.height
    spine = config["spine"]
    canvas = _background(front_image, back_image, config, spine_px, height).convert("RGBA")

    overlay_path = data.repo_path(config["paths"]["assets"]) / spine["overlay"]["file"]
    if not overlay_path.is_file():
        render.fail(f"spine overlay not found: {overlay_path}")
    overlay = render.load_image(overlay_path)
    overlay_opacity = spine["overlay"]["opacity"] if opacity is None else opacity
    template = _place_overlay(overlay, spine_px, height, overlay_opacity)
    canvas.alpha_composite(template)

    circles = _circle_boxes(overlay)
    if len(circles) >= 2:
        icon_size = round(min(circles[0][2], circles[1][2]) * spine["icon_fill"])
        for story, (cx, cy, _diameter) in zip(bundle["stories"][:2], circles[:2]):
            if not story["icon"]:
                continue
            icon = _icon_layer(story["icon"], icon_size, spine["text_color"], work, story["uniqueID"])
            ox = (spine_px - overlay.width) // 2
            oy = (height - overlay.height) // 2
            canvas.alpha_composite(icon, (round(ox + cx - icon.width / 2), round(oy + cy - icon.height / 2)))
    else:
        print("WARNING: the spine template has no two circles; the story icons are skipped.", file=sys.stderr)

    periods = [story["period"] for story in bundle["stories"] if story.get("period")]
    number_color = config["period_tints"].get(
        str(periods[-1] if periods else 2), spine["text_color"]
    )
    block_length = spine["block_length"]
    # Chrome does not lay out a page only a few dozen pixels tall. Draw on a
    # taller page, then crop the middle strip at the real spine width.
    render_height = max(spine_px, 300)
    strip_html = build_strip_html(bundle, config, render_height, block_length, number_color)
    strip_png = render.render_html(
        strip_html, work, f"spine-{bundle['lang']}", block_length, render_height, chrome
    )
    strip = render.load_image(strip_png).convert("RGBA")
    top = (render_height - spine_px) // 2
    strip = strip.crop((0, top, block_length, top + spine_px))
    strip = strip.rotate(-90, expand=True)
    if strip.width != spine_px:
        strip = strip.crop((0, 0, spine_px, strip.height))
    canvas.alpha_composite(strip, (0, 0))
    return canvas.convert("RGB")
