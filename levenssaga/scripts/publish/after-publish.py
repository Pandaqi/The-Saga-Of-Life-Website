#!/usr/bin/env python3
"""After you publish a bundle: write the store link and make a web cover.

    scripts/publish/after-publish.sh rivers-conquerers --url "https://..."
    scripts/publish/after-publish.sh rivers-conquerers --url "https://..." --lang en --no-build

The script updates `purchaseURL` on the bundle page of every language, copies
the front cover to static/media/covers/ as a small WebP for the website, and
prints what changed. The shell wrapper rebuilds the site unless --no-build is
given. This script does not upload or publish anything.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]  # levenssaga/
EXPORTS = BASE.parent / "deliverables"
WEB_COVERS = BASE / "static" / "media" / "covers"
sys.path.insert(0, str(BASE / "scripts"))
from covers import data as cover_data  # noqa: E402


def update_purchase_url(index: Path, url: str) -> bool:
    text = index.read_text(encoding="utf-8")
    newline = "\r\n" if "\r\n" in text else "\n"
    pattern = re.compile(r"^purchaseURL:.*?(\r?\n)", re.MULTILINE)
    replacement = f'purchaseURL: "{url}"' + (pattern.search(text).group(1) if pattern.search(text) else newline)
    if pattern.search(text):
        text = pattern.sub(replacement, text, count=1)
    elif text.startswith("---"):
        end = re.search(r"\r?\n---\s*\r?\n", text[3:])
        if not end:
            return False
        cut = 3 + end.start()
        text = text[:cut] + newline + f'purchaseURL: "{url}"' + text[cut:]
    else:
        return False
    index.write_text(text, encoding="utf-8", newline="")
    return True


def make_web_cover(cover: Path, target: Path, width: int = 900) -> bool:
    if not cover.is_file():
        print(f"WARNING: cover not found: {cover}", file=sys.stderr)
        return False
    try:
        from PIL import Image
    except ImportError:
        print("WARNING: Pillow is not installed; the web cover is skipped.", file=sys.stderr)
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(cover) as image:
        image = image.convert("RGB")
        height = round(image.height * width / image.width)
        image = image.resize((width, height), Image.LANCZOS)
        image.save(target, "WEBP", quality=86, method=6)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(prog="after-publish.sh", description="Record a published bundle.")
    parser.add_argument("bundle", help="bundle slug, in any language")
    parser.add_argument("--url", required=True, help="the product page or store URL")
    parser.add_argument("--lang", help="comma-separated languages (default: all that have the bundle)")
    parser.add_argument("--no-cover", action="store_true", help="do not write a web cover")
    parser.add_argument("--no-build", action="store_true", help="do not rebuild the website")
    args = parser.parse_args()

    languages = [item.strip() for item in args.lang.split(",") if item.strip()] if args.lang else None
    bundles = cover_data.bundle_slugs(args.bundle)
    key = cover_data.canonical_slug(next(iter(bundles.values())))
    changed = 0
    for lang, index in bundles.items():
        if languages and lang not in languages:
            continue
        if update_purchase_url(index, args.url):
            print(f"{lang}: purchaseURL -> {args.url} ({index.relative_to(BASE.parent)})")
            changed += 1
        else:
            print(f"WARNING: could not find the frontmatter of {index}", file=sys.stderr)
        if not args.no_cover:
            cover = EXPORTS / key / lang / "cover.png"
            target = WEB_COVERS / f"{key}-{lang}.webp"
            if make_web_cover(cover, target):
                print(f"{lang}: web cover -> {target.relative_to(BASE.parent)}")
    if not changed:
        print("Nothing changed.")


if __name__ == "__main__":
    main()
