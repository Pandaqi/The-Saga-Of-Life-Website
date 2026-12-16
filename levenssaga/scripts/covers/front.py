"""Compose the front cover.

The art already holds the bark, the tree, the two empty circles and the small
saga emblem at the bottom, sized for a 5.5 x 8.5 inch book plus a 0.125 inch
bleed. This module adds only the content (title, bundle number, story icons and
story titles) and then stamps the texture overlay over everything, so the added
elements take the same light and colour as the rest of the art.
"""

from __future__ import annotations

import html
import sys
from pathlib import Path

from PIL import Image

from . import data, render


def variant_for(periods: list[int], backgrounds: list[str]) -> str:
    """Pick the background whose two tints match the bundle's time periods.

    Every asset tints two neighbouring periods: 12, 34, 56, 78 and 910. A
    bundle whose stories sit further apart uses the pair of its first story.
    """
    first = periods[0] if periods and periods[0] else 1
    index = max(0, min(len(backgrounds) - 1, (first - 1) // 2))
    return backgrounds[index]


def title_parts(title: str) -> tuple[str, str]:
    parts = title.split(" & ", 1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return title.strip(), ""


def initial_split(text: str) -> tuple[str, str]:
    """Split off the first letter: it gets the ornamental display capital."""
    text = text.strip()
    if not text:
        return "", ""
    return html.escape(text[0]), html.escape(text[1:])


def icon_tag(icon: Path | None, left: int, top: int, size: int) -> str:
    """One absolutely placed story icon, or nothing when the icon is missing."""
    if not icon:
        return ""
    return (
        f'<img class="icon" src="{icon.resolve().as_uri()}" alt="" '
        f'style="left: {left}px; top: {top}px; width: {size}px; height: {size}px">'
    )


def story_tag(title: str, left: int, top: int, width: int, height: int) -> str:
    """One story title, centred inside the fixed box under its icon."""
    return (
        f'<div class="story-title" style="left: {left}px; top: {top}px; '
        f'width: {width}px; height: {height}px"><span>{title}</span></div>'
    )


def build_html(
    bundle: dict,
    config: dict,
    icons: list[Path | None],
    number_color: str,
) -> str:
    front = config["front"]
    layout = front["layout"]
    width, height = render.canvas_size(config)
    template = (Path(__file__).resolve().parent / "templates/front.html").read_text(encoding="utf-8")

    def by_width(key: str) -> str:
        return str(round(layout[key] * width))

    def by_height(key: str) -> str:
        return str(round(layout[key] * height))

    first, second = title_parts(bundle["title"])
    stories = bundle["stories"]
    if len(stories) < 2:
        print(f"WARNING: bundle '{bundle['slug']}' has {len(stories)} stories, the cover expects 2", file=sys.stderr)

    titles = [html.escape(story["title"]) for story in stories[:2]]
    while len(titles) < 2:
        titles.append("")
    icons = (icons + [None, None])[:2]
    circle_y = round(layout["circle_y"] * height)
    # These are the centres of the two circles in the background art.
    left_x = round(layout["circle_left_x"] * width)
    right_x = round(layout["circle_right_x"] * width)
    icon_size = round(layout["circle_size"] * width)
    story_top = round(layout["story_title_top"] * height)
    story_height = round((layout["story_title_bottom"] - layout["story_title_top"]) * height)
    story_width = round(layout["story_title_width"] * width)
    left_story_x = round(left_x - story_width / 2)
    right_story_x = round(right_x - story_width / 2)
    first_init, first_rest = initial_split(first)
    second_init, second_rest = initial_split(second)
    author_1 = config["author"]["lines"][0]
    author_2 = config["author"]["lines"][-1]

    replacements = {
        "{{LANG}}": bundle["lang"],
        "{{TITLE}}": html.escape(bundle["title"]),
        "{{TITLE_1_INIT}}": first_init,
        "{{TITLE_1_REST}}": first_rest,
        "{{TITLE_2_INIT}}": second_init,
        "{{TITLE_2_REST}}": second_rest,
        "{{TITLE_1_OFFSET}}": str(round(layout["title_1_offset_x"] * width)),
        "{{TITLE_2_OFFSET}}": str(round(layout["title_2_offset_x"] * width)),
        "{{NUMBER}}": f"{bundle['number']:03d}",
        "{{NUMBER_COLOR}}": number_color,
        "{{AUTHOR_1_INIT}}": initial_split(author_1)[0],
        "{{AUTHOR_1_REST}}": initial_split(author_1)[1],
        "{{AUTHOR_2_INIT}}": initial_split(author_2)[0],
        "{{AUTHOR_2_REST}}": initial_split(author_2)[1],
        "{{TEXT_COLOR}}": front["text_color"],
        "{{W}}": str(width),
        "{{H}}": str(height),
        "{{TITLE_TOP}}": by_height("title_top"),
        "{{TITLE_SIZE}}": by_width("title_size"),
        "{{TITLE_LINE_HEIGHT}}": str(layout["title_line_height"]),
        "{{MIDDLE_HEIGHT}}": by_height("middle_height"),
        "{{AUTHOR_SIZE}}": by_width("author_size"),
        "{{AUTHOR_LINE_HEIGHT}}": str(layout["author_line_height"]),
        "{{AMP_SIZE}}": by_width("amp_size"),
        "{{AMP_GAP}}": by_width("amp_gap"),
        "{{NUMBER_SIZE}}": by_width("number_size"),
        "{{NUMBER_GAP}}": by_width("number_gap"),
        "{{LEFT_X}}": str(left_x),
        "{{RIGHT_X}}": str(right_x),
        "{{ICON_TAG_1}}": icon_tag(icons[0], left_x, circle_y, icon_size),
        "{{ICON_TAG_2}}": icon_tag(icons[1], right_x, circle_y, icon_size),
        "{{STORY_TOP}}": str(story_top),
        "{{STORY_SIZE}}": by_width("story_title_size"),
        "{{STORY_W}}": str(story_width),
        "{{STORY_H}}": str(story_height),
        "{{STORY_LINE_HEIGHT}}": str(layout["story_title_line_height"]),
        "{{STORY_TAG_1}}": story_tag(titles[0], left_story_x, story_top, story_width, story_height),
        "{{STORY_TAG_2}}": story_tag(titles[1], right_story_x, story_top, story_width, story_height),
        "{{FONT_REGULAR}}": data.repo_path(config["fonts"]["regular"]).resolve().as_uri(),
        "{{FONT_BOLD}}": data.repo_path(config["fonts"]["bold"]).resolve().as_uri(),
        "{{FONT_ITALIC}}": data.repo_path(config["fonts"]["italic"]).resolve().as_uri(),
        "{{FONT_DISPLAY}}": data.repo_path(config["fonts"]["display"]).resolve().as_uri(),
    }
    for key, value in replacements.items():
        template = template.replace(key, value)
    return template


def title_band(config: dict) -> tuple[int, int]:
    """The top and bottom of the two title lines, in canvas pixels."""
    layout = config["front"]["layout"]
    width, height = render.canvas_size(config)
    line = layout["title_size"] * width * layout["title_line_height"]
    top = round(layout["title_top"] * height)
    bottom = top + round(2 * line + layout["middle_height"] * height)
    return top, bottom


def title_margins(content_png: Path, config: dict) -> tuple[int, int, int]:
    """Measure the free space left and right of the title, in pixels.

    The content layer has no background, so its alpha channel is exactly the
    text. The title band holds both title lines and the author line between
    them. The returned limit is the smallest margin the design allows.
    """
    width, height = render.canvas_size(config)
    top, bottom = title_band(config)
    with Image.open(content_png) as image:
        alpha = image.convert("RGBA").getchannel("A")
        box = alpha.crop((0, top, width, bottom)).getbbox()
    if not box:
        render.fail("the front cover title did not render")
    left, right = box[0], width - box[2]
    limit = round(config["front"]["layout"]["title_min_margin"] * width)
    return left, right, limit


def check_title_fit(content_png: Path, bundle: dict, config: dict) -> None:
    """Stop when a bundle title reaches the unsafe edge of the cover."""
    left, right, limit = title_margins(content_png, config)
    if min(left, right) < limit:
        render.fail(
            f"the title '{bundle['title']}' is too wide for the front cover: "
            f"{min(left, right)}px free at the closest edge, the minimum is {limit}px. "
            "Shorten the title or lower front.layout.title_size in config.json."
        )


def render_content(bundle: dict, config: dict, work: Path, chrome: str) -> Path:
    """Draw the title, author, numbers, story icons and story titles."""
    front = config["front"]
    width, height = render.canvas_size(config)
    periods = [story["period"] for story in bundle["stories"] if story.get("period")]
    icons_dir = work / "icons"
    icons_dir.mkdir(exist_ok=True)
    icon_size = round(front["layout"]["circle_size"] * width)
    icon_files: list[Path | None] = []
    for story in bundle["stories"][:2]:
        if not story["icon"]:
            print(f"WARNING: no icon for story '{story['uniqueID']}'", file=sys.stderr)
            icon_files.append(None)
            continue
        if story["icon_low_res"]:
            print(
                f"WARNING: '{story['uniqueID']}' has no print-resolution icon; "
                "the 64px website icon will look soft in print.",
                file=sys.stderr,
            )
        target = icons_dir / f"{story['uniqueID']}-white.png"
        icon_files.append(render.ink_image(story["icon"], target, icon_size, front["text_color"]))

    number_color = config["period_tints"].get(
        str(periods[-1] if periods else 2), front["text_color"]
    )
    page_html = build_html(bundle, config, icon_files, number_color)
    return render.render_html(page_html, work, "front-content", width, height, chrome)


def make_front(
    bundle: dict,
    config: dict,
    work: Path,
    chrome: str,
    opacity: float | None = None,
    variant: str | None = None,
) -> Image.Image:
    """Return the finished front cover as one RGB image."""
    front = config["front"]
    width, height = render.canvas_size(config)
    periods = [story["period"] for story in bundle["stories"] if story.get("period")]
    background_name = variant or variant_for(periods, front["backgrounds"])
    if variant is None and len(periods) == 2 and (periods[0] - 1) // 2 != (periods[1] - 1) // 2:
        print(
            f"NOTE: {bundle['slug']} spans time periods {periods[0]} and {periods[1]}; "
            f"the {background_name} background tints periods {background_name[0]}-{background_name[1]}.",
            file=sys.stderr,
        )

    background_path = data.repo_path(config["paths"]["assets"]) / f"cover-layer-1-background-{background_name}.webp"
    if not background_path.is_file():
        render.fail(f"background not found: {background_path}")

    content_png = render_content(bundle, config, work, chrome)
    check_title_fit(content_png, bundle, config)

    # The art has soft alpha at its edges, but it is already a finished dark
    # image: flattening it on itself keeps the drawn colours exactly.
    canvas = render.load_image(background_path).convert("RGB")
    canvas = canvas.convert("RGBA")
    canvas.alpha_composite(render.load_image(content_png))

    overlay = front["overlay"]
    opacity = overlay["opacity"] if opacity is None else opacity
    overlay_path = data.repo_path(config["paths"]["assets"]) / overlay["file"]
    if opacity > 0:
        canvas = render.overlay_blend(canvas, render.load_image(overlay_path), opacity)

    return canvas.convert("RGB")


def write_front(
    image: Image.Image,
    config: dict,
    target_dir: Path,
    lossless: bool = False,
) -> list[Path]:
    """Write the cover: a lean JPEG at print resolution.

    The stores and the EPUB use this file. By default there is no PNG and no
    cover PDF; the printed cover is the wraparound PDF. With lossless=True the
    old cover.png and lossless cover.pdf are written as well.
    """
    dpi = config["book"]["dpi"]
    jpg = target_dir / "cover.jpg"
    image.save(jpg, "JPEG", quality=92, optimize=True, progressive=True, dpi=(dpi, dpi))
    outputs = [jpg]
    if lossless:
        png = render.save_png(image, target_dir / "cover.png", dpi)
        pdf = render.save_pdf(image, target_dir / "cover.pdf", dpi, lossless=True)
        outputs.extend([png, pdf])
    return outputs
