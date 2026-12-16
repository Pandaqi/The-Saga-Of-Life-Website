"""Command line for the cover pipeline.

    scripts/make-cover.sh --list
    scripts/make-cover.sh dreamdinos-animalgods
    scripts/make-cover.sh rivers-conquerers --lang nl
    scripts/make-cover.sh rivers-conquerers --edition all --pages 150
    scripts/make-cover.sh rivers-conquerers --edition paperback --platform d2d
    scripts/make-cover.sh rivers-conquerers --opacity 0.8 --variant 34

The front is the default. A wraparound needs the page count of the interior,
which the export writes to the bundle manifest. `--pages` overrides it.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image

from . import back, data, front, render, spec, spine, wrap

EDITIONS = ("front", "paperback", "hardcover")


def list_bundles(config: dict) -> None:
    rows = data.bundles_overview()
    output = data.repo_path(config["paths"]["output"])
    print(f"{len(rows)} bundles\n")
    print(f"{'#':>3}  {'bundle':34} {'bg':>3}  {'pages':>5}  periods  title")
    for bundle in rows:
        periods = sorted({story["period"] for story in bundle["stories"] if story["period"]})
        background = front.variant_for(periods, config["front"]["backgrounds"])
        shown = ",".join(str(period) for period in periods) or "?"
        pages = data.page_count(output / bundle["key"], "en")
        print(
            f"{bundle['number']:>3}  {bundle['slug']:34} {background:>3}  "
            f"{pages if pages else '-':>5}  {shown:>7}  {bundle['title']}"
        )
        missing = [story["uniqueID"] for story in bundle["stories"] if story["icon_low_res"]]
        if missing:
            print(f"     low-resolution icon: {', '.join(missing)}")


def check_titles(config: dict, only: str | None = None) -> None:
    """Measure every bundle title and stop when one is too wide."""
    chrome = render.chrome_path()
    rows = []
    for lang in data.LANGS:
        for index in sorted((data.ROOT / "content" / lang / "bundle").glob("*/*/_index.md")):
            meta, _body = data.read_page(index)
            if meta.get("bundle") != "true":
                continue
            bundle = data.load_bundle(lang, index)
            if only and only not in (bundle["slug"], bundle["key"]):
                continue
            work = Path(tempfile.mkdtemp(prefix=f"titles-{bundle['slug']}-{lang}-"))
            try:
                content = front.render_content(bundle, config, work, chrome)
                left, right, limit = front.title_margins(content, config)
            finally:
                shutil.rmtree(work, ignore_errors=True)
            rows.append((min(left, right), left, right, limit, bundle["title"], lang, bundle["key"]))

    if not rows:
        render.fail("no bundle titles found")
    rows.sort()
    width, _height = render.canvas_size(config)
    print(f"{len(rows)} titles on a {width}px wide cover; minimum free edge {rows[0][3]}px\n")
    print(f"{'edge':>5} {'left':>5} {'right':>5}  {'lang':<3} title")
    for edge, left, right, _limit, title, lang, key in rows:
        print(f"{edge:>5} {left:>5} {right:>5}  {lang:<3} {title}  [{key}]")
    tightest = rows[0]
    if tightest[0] < tightest[3]:
        render.fail(
            f"the title '{tightest[4]}' is too wide: {tightest[0]}px free, "
            f"the minimum is {tightest[3]}px. Shorten it or lower title_size."
        )
    print(f"\nAll titles fit. Closest edge: {tightest[0]}px ({tightest[0] / width:.1%} of the width).")


def _normalise_languages(bundles: dict[str, Path], languages: list[str]) -> list[str]:
    if not languages or "all" in languages:
        return [lang for lang in data.LANGS if lang in bundles]
    return [lang for lang in data.LANGS if lang in languages and lang in bundles]


def _variant(bundle: dict, config: dict, override: str | None) -> str:
    if override:
        return override
    periods = [story["period"] for story in bundle["stories"] if story.get("period")]
    return front.variant_for(periods, config["front"]["backgrounds"])


# The publish.json keys to read for each edition, best first. The hardcover
# falls back to the one paper that older files hold for every edition.
PAPER_KEYS = {
    ("d2d", "paperback"): ("paper",),
    ("kdp", "paperback"): ("paper_kdp", "paper"),
    ("kdp", "hardcover"): ("paper_hardcover", "paper"),
}


def saved_paper(bundle_dir: Path, lang: str, platform: str = "kdp", edition: str = "paperback") -> str:
    """The paper saved in publish.json for this platform, or the platform default.

    publish.json holds one paper per platform: `paper` for Draft2Digital,
    `paper_kdp` for the Amazon paperback and `paper_hardcover` for the Amazon
    hardcover. A missing value falls back to the default of spec.py.
    """
    try:
        loaded = json.loads((bundle_dir / "publish.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return spec.default_paper(platform, edition)
    block = ((loaded.get("languages") or {}).get(lang) or {}).get("print") or {}
    for key in PAPER_KEYS.get((platform, edition), ("paper_kdp",)):
        value = block.get(key) or ""
        if value:
            return spec.paper_key(value, platform, edition)
    return spec.default_paper(platform, edition)


def generate(
    slug: str,
    languages: list[str] | None = None,
    editions: list[str] | None = None,
    platform: str = "kdp",
    paper: str | None = None,
    pages: int | None = None,
    opacity: float | None = None,
    variant: str | None = None,
    output_root: Path | None = None,
    config: dict | None = None,
    keep_work: bool = False,
    lossless: bool = False,
) -> list[Path]:
    """Build the requested files for one bundle. The web tool calls this too."""
    config = config or data.load_config()
    bundles = data.bundle_slugs(slug)
    langs = _normalise_languages(bundles, languages or ["all"])
    if not langs:
        render.fail(f"bundle '{slug}' has no version in the requested languages")
    editions = editions or ["front"]
    editions = [edition for edition in editions if edition in EDITIONS]
    if not editions:
        render.fail("give at least one edition: front, paperback or hardcover")

    output_root = output_root or data.repo_path(config["paths"]["output"])
    chrome = render.chrome_path()
    # One run can build both print platforms. The front and back art then
    # render once instead of once per platform.
    platforms = ("kdp", "d2d") if platform == "all" else (platform,)
    results: list[Path] = []

    for lang in langs:
        bundle = data.load_bundle(lang, bundles[lang])
        target = output_root / bundle["key"] / lang
        target.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix=f"cover-{bundle['slug']}-{lang}-"))
        try:
            image = front.make_front(bundle, config, work, chrome, opacity, variant)
            files = front.write_front(image, config, target, lossless=lossless)
            mapping = {"cover_jpg": files[0]}
            if lossless:
                mapping["cover_png"] = files[1]
                mapping["cover_pdf"] = files[2]
            results.extend(files)

            wrap_editions = [edition for edition in editions if edition != "front"]
            if wrap_editions:
                page_total = pages or data.page_count(target.parent, lang)
                if not page_total:
                    render.fail(
                        f"no page count for {bundle['key']} ({lang}). "
                        f"Export the interior first (bash scripts/export-bundle.sh {bundle['key']}) "
                        "or pass --pages."
                    )
                back_image = back.make_back(bundle, config, work, chrome, variant, opacity)
                pairs: list[tuple[str, str]] = []
                for candidate in platforms:
                    for edition in wrap_editions:
                        if candidate == "d2d" and edition != "paperback":
                            print("NOTE: Draft2Digital has no hardcover; skipping it.", file=sys.stderr)
                            continue
                        pairs.append((candidate, edition))
                # A spine is drawn once per spine width: the KDP paperback, the
                # D2D paperback and the hardcover each need their own.
                spines: dict[int, Image.Image] = {}
                for plat, edition in pairs:
                    paper_for_lang = paper or saved_paper(target.parent, lang, plat, edition)
                    details = spec.details(
                        plat,
                        edition,
                        page_total,
                        config["book"]["trim_width_in"],
                        config["book"]["trim_height_in"],
                        paper_for_lang,
                    )
                    for warning in details["warnings"]:
                        print(f"WARNING: {edition}: {warning}", file=sys.stderr)
                    spine_px = round(details["spine_in"] * config["book"]["dpi"])
                    spine_image = spines.get(spine_px)
                    if spine_image is None:
                        spine_image = spine.make_spine(
                            bundle, config, spine_px, work, chrome, image, back_image, opacity
                        )
                        spines[spine_px] = spine_image
                    if edition == "paperback":
                        image_wrap = wrap.paperback(image, back_image, spine_image, config)
                        if plat == "d2d":
                            name = "paperback-wraparound-d2d"
                            wrap_key = "d2d_paperback_wraparound"
                        else:
                            name = "paperback-wraparound"
                            wrap_key = "paperback_wraparound"
                    else:
                        image_wrap = wrap.hardcover(
                            image, back_image, spine_image, config, details
                        )
                        name = "hardcover-wraparound"
                        wrap_key = "hardcover_wraparound"
                    # D2D checks the exact pixel size of its own template. KDP
                    # has a different wrap size; only D2D gets this resize.
                    target_size = None
                    if plat == "d2d":
                        target_size = (
                            round(details["width_in"] * config["book"]["dpi"]),
                            round(details["height_in"] * config["book"]["dpi"]),
                        )
                    wrap_files = wrap.write(
                        image_wrap, target, name, config, target_size, lossless=lossless
                    )
                    mapping[f"{wrap_key}_pdf"] = wrap_files[0]
                    if lossless:
                        mapping[f"{wrap_key}_png"] = wrap_files[1]
                    results.extend(wrap_files)
                    print(
                        f"{edition} ({plat}, {details['paper']} paper): "
                        f"{page_total} pages, spine {details['spine_in']:.3f} in, "
                        f"cover {details['width_in']:.3f} x {details['height_in']:.3f} in"
                    )

            data.update_manifest(target.parent, bundle, lang, mapping, keep_lossless=lossless)
            for path in [item for item in results if item.parent == target]:
                try:
                    shown = path.relative_to(data.REPO)
                except ValueError:  # --out points outside the repository
                    shown = path
                print(f"{shown}  ({render.human_size(path)})")
        finally:
            if keep_work:
                print(f"Work kept: {work}")
            else:
                shutil.rmtree(work, ignore_errors=True)

    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="make-cover.sh",
        description="Make the cover and print wraparound for one bundle, in every language it exists in.",
    )
    parser.add_argument("bundle", nargs="?", help="bundle slug, in any language")
    parser.add_argument("--lang", choices=("all", "en", "nl"), default="all",
                        help="one language, or all that have this bundle (default)")
    parser.add_argument("--edition", choices=("front", "paperback", "hardcover", "all"), default="front",
                        help="front cover (default), a wraparound, or all")
    parser.add_argument("--platform", choices=("kdp", "d2d", "all"), default="kdp",
                        help="print platform for the wraparound, or all of them in one run "
                             "(default: kdp)")
    parser.add_argument("--paper", choices=("white", "cream", "groundwood"), default=None,
                        help="interior paper; default: the paper saved in publish.json for this "
                             "platform, else groundwood on KDP and cream on Draft2Digital")
    parser.add_argument("--pages", type=int, default=None,
                        help="interior page count; default comes from the bundle manifest")
    parser.add_argument("--variant", help="background variant: 12, 34, 56, 78 or 910")
    parser.add_argument("--opacity", type=float, default=None,
                        help="texture overlay opacity from 0 to 1 (default: config)")
    parser.add_argument("--out", help="output folder (default: deliverables at the repository root)")
    parser.add_argument("--keep-work", action="store_true", help="keep the temporary working folder")
    parser.add_argument("--lossless", action="store_true",
                        help="also write the old lossless PNG files and embed lossless images in the cover PDFs")
    parser.add_argument("--list", action="store_true", help="list all bundles, numbers and page counts")
    parser.add_argument("--check-titles", action="store_true",
                        help="measure every front title and flag any that is too wide")
    args = parser.parse_args()

    config = data.load_config()
    if args.opacity is not None and not 0 <= args.opacity <= 1:
        parser.error("--opacity must be between 0 and 1")
    if args.variant and args.variant not in config["front"]["backgrounds"]:
        parser.error(f"--variant must be one of: {', '.join(config['front']['backgrounds'])}")
    if args.list:
        list_bundles(config)
        return
    if args.check_titles:
        check_titles(config, args.bundle)
        return
    if not args.bundle:
        parser.error("give a bundle slug, or use --list or --check-titles")
    if args.pages is not None and args.pages <= 0:
        parser.error("--pages must be a positive number")

    editions = list(EDITIONS) if args.edition == "all" else [args.edition]
    output_root = data.repo_path(args.out) if args.out else None
    generate(
        args.bundle,
        [args.lang],
        editions,
        args.platform,
        args.paper,
        args.pages,
        args.opacity,
        args.variant,
        output_root,
        config,
        args.keep_work,
        lossless=args.lossless,
    )


if __name__ == "__main__":
    main()
