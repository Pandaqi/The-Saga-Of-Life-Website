"""Print specifications for Amazon KDP and Draft2Digital.

All sizes are in inches. The numbers come from the current help pages of both
platforms (checked December 2026):

* KDP paperback: spine = pages x 0.002252 (white), 0.0025 (cream) or
  0.00235 (groundwood), full cover = 11.25 + spine by 8.75, bleed 0.125 on
  every side. Groundwood is 45 lb (60 GSM) and comes in black-and-white
  paperbacks only, at most 812 pages.
* KDP hardcover: 5.5 x 8.5 is offered. The board is 5.697 x 8.736, the wrap is
  0.591, and the spine is the paper width plus 0.189. KDP does not publish the
  hardcover spine formula; this is the value its cover calculator produces.
* D2D print: paperback only, 5.5 x 8.5, bleed 0.125. D2D uses its own
  spine width, not KDP's: spine = pages / 450 + 0.02 in. Checked against
  the live 300 DPI templates: 115 pages -> 3458 px, 120 -> 3461,
  132 -> 3469, 138 -> 3473; height is always 2625 px. Keep this table
  separate from KDP.
"""

from __future__ import annotations

KDP = {
    "paperback": {
        "spine_per_page": {"white": 0.002252, "cream": 0.0025, "groundwood": 0.00235},
        "bleed": 0.125,
        "min_pages": 24,
        "max_pages": {"white": 828, "cream": 776, "groundwood": 812},
        "papers": ("white", "cream", "groundwood"),
        "spine_text_min_pages": 80,
        "safe": 0.25,
        "barcode": {"width": 2.0, "height": 1.2, "from_bottom": 0.25, "from_trim_right": 0.25},
    },
    "hardcover": {
        "spine_per_page": {"white": 0.002252, "cream": 0.0025},
        "spine_extra": 0.189,
        "board_width": 5.697,
        "board_height": 8.736,
        "wrap": 0.591,
        "bleed": 0.591,
        "hinge": 0.4,
        "min_pages": 75,
        "max_pages": {"white": 550, "cream": 550},
        # KDP has no groundwood hardcover.
        "papers": ("white", "cream"),
        "spine_text_min_pages": 80,
        "safe": 0.635,
        "barcode": {"width": 2.0, "height": 1.2, "from_bottom": 0.76, "from_trim_right": 0.25},
    },
}

# KDP and D2D use different spine widths and wrap sizes. Keep the two tables
# separate; never copy one platform's measurements to the other.
D2D = {
    "paperback": {
        # D2D: spine = pages / 450 + 0.02 in, for both paper colours.
        "spine_per_page": {"white": 1 / 450, "cream": 1 / 450},
        "spine_extra": 0.02,
        "bleed": 0.125,
        "min_pages": 32,
        "max_pages": {"white": 1050, "cream": 1050},
        "papers": ("white", "cream"),
        "spine_text_min_pages": 80,
        "safe": 0.25,
        "barcode": {"width": 1.75, "height": 1.0, "from_bottom": 0.25, "from_trim_right": 0.25},
    },
}


def platforms(edition: str) -> list[str]:
    return ["kdp", "d2d"] if edition == "paperback" else ["kdp"]


def _table(platform: str, edition: str) -> dict:
    if platform == "d2d":
        if edition != "paperback":
            raise ValueError("Draft2Digital does not offer hardcover")
        return D2D["paperback"]
    return KDP[edition]


# The paper of each print edition. Cream on Draft2Digital; groundwood on the
# Amazon KDP paperback, which is the climate-friendly stock there. KDP has no
# groundwood hardcover, so a hardcover keeps the paper it used before: white
# unless publish.json says otherwise.
DEFAULT_PAPER = {
    ("kdp", "paperback"): "groundwood",
    ("kdp", "hardcover"): "white",
    ("d2d", "paperback"): "cream",
}


PAPER_ALIASES = {
    "white": "white",
    "cream": "cream",
    "groundwood": "groundwood",
    "ground wood": "groundwood",
}


def default_paper(platform: str, edition: str) -> str:
    return DEFAULT_PAPER.get((platform, edition), "cream")


def paper_key(paper: str, platform: str = "kdp", edition: str = "paperback") -> str:
    """The paper name this platform offers, or its default for this edition."""
    name = PAPER_ALIASES.get(str(paper or "").strip().lower(), "")
    table = _table(platform, edition)
    if name and name in table.get("papers", ()):
        return name
    return default_paper(platform, edition)


def spine_width(platform: str, edition: str, pages: int, paper: str = "white") -> float:
    table = _table(platform, edition)
    width = pages * table["spine_per_page"][paper_key(paper)]
    width += table.get("spine_extra", 0)
    return width


def cover_size(
    platform: str,
    edition: str,
    pages: int,
    trim_width: float,
    trim_height: float,
    paper: str = "white",
) -> tuple[float, float]:
    table = _table(platform, edition)
    spine = spine_width(platform, edition, pages, paper)
    if edition == "hardcover":
        width = 2 * table["board_width"] + spine + 2 * table["wrap"]
        height = table["board_height"] + 2 * table["wrap"]
    else:
        width = 2 * trim_width + spine + 2 * table["bleed"]
        height = trim_height + 2 * table["bleed"]
    return width, height


def page_warnings(platform: str, edition: str, pages: int, paper: str = "white") -> list[str]:
    table = _table(platform, edition)
    warnings = []
    if pages < table["min_pages"]:
        warnings.append(f"{pages} pages is below the minimum of {table['min_pages']}")
    maximum = table["max_pages"][paper_key(paper)]
    if pages > maximum:
        warnings.append(f"{pages} pages is above the maximum of {maximum} for {paper_key(paper)} paper")
    if pages < table.get("spine_text_min_pages", 0):
        warnings.append(f"spine text is not allowed below {table['spine_text_min_pages']} pages")
    return warnings


def details(
    platform: str,
    edition: str,
    pages: int,
    trim_width: float,
    trim_height: float,
    paper: str = "white",
) -> dict:
    table = _table(platform, edition)
    paper = paper_key(paper, platform, edition)
    spine = spine_width(platform, edition, pages, paper)
    width, height = cover_size(platform, edition, pages, trim_width, trim_height, paper)
    return {
        "platform": platform,
        "edition": edition,
        "paper": paper,
        "pages": pages,
        "spine_in": round(spine, 4),
        "width_in": round(width, 4),
        "height_in": round(height, 4),
        "bleed_in": table["bleed"],
        "safe_in": table["safe"],
        "barcode": table["barcode"],
        "warnings": page_warnings(platform, edition, pages, paper),
    }
