"""Render HTML with Chrome and assemble print images with Pillow.

Chrome draws every text and vector element, because the project fonts only
exist as woff2 and Pillow cannot read them. Pillow does the compositing, which
keeps blend modes, transparency and DPI under our own control.
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

CHROME_DEFAULT = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def fail(message: str) -> "NoReturn":
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def chrome_path() -> str:
    configured = os.environ.get("CHROME_PATH") or CHROME_DEFAULT
    if not Path(configured).exists():
        found = shutil.which("chrome") or shutil.which("google-chrome")
        if not found:
            fail("Chrome not found. Set CHROME_PATH to the Chrome executable.")
        return found
    return configured


def render_html(html_text: str, work: Path, name: str, width: int, height: int, chrome: str) -> Path:
    """Write the page and screenshot it at exactly width x height pixels."""
    page = work / f"{name}.html"
    page.write_text(html_text, encoding="utf-8")
    png = work / f"{name}.png"
    command = [
        chrome,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        "--run-all-compositor-stages-before-draw",
        "--default-background-color=00000000",
        f"--user-data-dir={work / 'chrome-profile'}",
        f"--window-size={width},{height}",
        f"--screenshot={png}",
        # The page is local and its fonts are local, so a short budget is
        # enough. It only stops Chrome from waiting for anything else.
        "--virtual-time-budget=1500",
        page.resolve().as_uri(),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0 or not png.exists():
        print(result.stderr[-2000:], file=sys.stderr)
        fail("Chrome could not render the cover")
    with Image.open(png) as image:
        if image.size != (width, height):
            fail(f"Chrome rendered {image.size[0]}x{image.size[1]}, expected {width}x{height}")
    return png


def overlay_blend(base: Image.Image, layer: Image.Image, opacity: float = 1.0) -> Image.Image:
    """Stamp `layer` on `base` with the Photoshop overlay blend mode.

    Pillow's ImageChops.overlay keeps no alpha and no opacity, so the result is
    mixed back through the layer's own alpha, scaled by `opacity`.
    """
    if opacity <= 0:
        return base
    base_rgb = base.convert("RGB")
    blended = ImageChops.overlay(base_rgb, layer.convert("RGB"))
    mask = layer.getchannel("A")
    if opacity < 1:
        mask = mask.point(lambda value: int(value * opacity))
    result = Image.composite(blended, base_rgb, mask)
    if base.mode == "RGBA":
        result = result.convert("RGBA")
        result.putalpha(base.getchannel("A"))
    return result


def ink_image(source: Path, target: Path, size: int, color: str) -> Path:
    """Recolour a black-on-white drawing into light ink on transparency.

    The story icons and the logo are black drawings on a white or transparent
    background. The stroke itself becomes the mask, so the white areas drop out
    and every soft edge stays soft. This is the "inverted icon" of the design.
    """
    with Image.open(source) as image:
        art = image.convert("RGBA")
        if art.size != (size, size):
            art = art.resize((size, size), Image.LANCZOS)
        ink = art.convert("L").point(lambda value: 255 - value)
        ink = ImageChops.multiply(ink, art.getchannel("A"))
        result = Image.new("RGBA", art.size, color)
        result.putalpha(ink)
        result.save(target, "PNG")
    return target


def load_image(path: Path, size: tuple[int, int] | None = None) -> Image.Image:
    with Image.open(path) as image:
        result = image.convert("RGBA")
    if size and result.size != size:
        result = result.resize(size, Image.LANCZOS)
    return result


def canvas_size(config: dict) -> tuple[int, int]:
    """The full bleed page in pixels: 5.75 x 8.75 inch at 300 DPI."""
    book = config["book"]
    dpi = book["dpi"]
    width = round((book["trim_width_in"] + 2 * book["bleed_in"]) * dpi)
    height = round((book["trim_height_in"] + 2 * book["bleed_in"]) * dpi)
    return width, height


def save_png(image: Image.Image, target: Path, dpi: int) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(target, "PNG", dpi=(dpi, dpi), optimize=True)
    return target


def save_pdf(image: Image.Image, target: Path, dpi: int, lossless: bool = False) -> Path:
    """Write a PDF at the exact physical size of the image.

    By default the page holds one high-quality JPEG at 4:4:4 colour. The
    stores accept that, and it is many times faster to encode and much smaller
    than the PNG that the PDF held before. With lossless=True the page holds
    the old lossless PNG instead.
    """
    try:
        import pymupdf
    except ImportError:
        fail("PyMuPDF is needed to write the cover PDF. Run: pip install pymupdf")

    target.parent.mkdir(parents=True, exist_ok=True)
    width, height = image.size
    rect = pymupdf.Rect(0, 0, width * 72 / dpi, height * 72 / dpi)
    buffer = io.BytesIO()
    if lossless:
        image.convert("RGB").save(buffer, "PNG")
    else:
        image.convert("RGB").save(buffer, "JPEG", quality=95, subsampling=0, optimize=True)
    document = pymupdf.open()
    page = document.new_page(width=rect.width, height=rect.height)
    page.insert_image(rect, stream=buffer.getvalue(), keep_proportion=False)
    document.save(str(target), deflate=True, garbage=4)
    document.close()
    return target


def human_size(path: Path) -> str:
    size = path.stat().st_size
    return f"{size / 1024:.0f} KB" if size < 1024 * 1024 else f"{size / (1024 * 1024):.1f} MB"
