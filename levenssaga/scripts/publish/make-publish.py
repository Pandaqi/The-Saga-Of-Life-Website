#!/usr/bin/env python3
"""Create or refresh the publish.json of one bundle.

The file lives next to the interior, the EPUB and the wraparounds in
`deliverables/<bundle>/publish.json`. It holds everything a store
listing needs: title, description, keywords, prices, ISBN fields and the
paths to every file. Both upload platforms and the website read this one file.

    scripts/publish-json.sh rivers-conquerers
    scripts/publish-json.sh rivers-conquerers --lang nl

Edit publish.json by hand for ISBNs, categories and the final prices. Running
the script again refreshes the generated values and keeps the file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]  # levenssaga/
sys.path.insert(0, str(BASE / "scripts"))
from covers import data as cover_data, pricing  # noqa: E402

EXPORTS = BASE.parent / "deliverables"
SERIES = {"en": "The Saga of Life", "nl": "De Levenssaga"}
# Draft2Digital takes up to five BISAC subjects. Five wide subjects reach more
# readers than three narrow ones. assist.py maps these names to BISAC codes.
CATEGORIES = ["Fantasy", "Short stories", "Mythology", "Sagas", "Action & adventure"]
EXTRA_KEYWORDS = ["short stories", "fantasy", "mythology", "saga"]
MARKETING = {
    "en": (
        "{hook}\n\n"
        "This is bundle {number} in publication order for The Saga of Life. "
        "It is part of {cycle} cycle. "
        "Like every bundle, it contains two standalone short stories from subsequent time periods. "
        "And like every bundle, it mixes exciting stories with real historical facts and educational science lessons.\n\n"
        "The Saga of Life is a collection of short stories about the origins of life and human history. "
        "Each story stands alone, but read more to discover the connections. "
        "You can get a taste by reading the free stories on the public website. "
        "Every story can be enjoyed on its own and tried in any order. "
        "But read all of it ... and discover a world full of life!\n\n"
        "Tiamo Pastoor writes and illustrates The Saga of Life. "
        "He is a Dutch/English author with over 100 books to his name. "
        "He mostly writes educational stories for The Wayward Melody now, to prove you can learn a lot "
        "by reading a tense, exciting, fantastical story ;)"
    ),
    "nl": (
        "{hook}\n\n"
        "Dit is bundel {number} in publicatievolgorde van De Levenssaga. "
        "Het is onderdeel van de cyclus {cycle}. "
        "Zoals elke bundel bevat het twee losstaande korte verhalen uit opeenvolgende tijdperken. "
        "En zoals elke bundel mengt het spannende verhalen met echte historische feiten en leerzame wetenschap.\n\n"
        "De Levenssaga is een verzameling korte verhalen over het ontstaan van het leven en de menselijke geschiedenis. "
        "Elk verhaal staat op zichzelf, maar lees er meerdere om de verbanden te ontdekken. "
        "Je kunt al proeven door de gratis verhalen op de website te lezen. "
        "Elk verhaal is los te lezen en in elke volgorde te proberen. "
        "Maar lees alles ... en ontdek een wereld vol leven!\n\n"
        "Tiamo Pastoor schrijft en illustreert De Levenssaga. "
        "Hij is een Nederlandse/Engelse auteur met meer dan 100 boeken op zijn naam. "
        "Tegenwoordig schrijft hij vooral leerzame verhalen voor The Wayward Melody, "
        "om te bewijzen dat je veel kunt leren door een spannend, meeslepend fantasyverhaal te lezen ;)"
    ),
}
# The bundle blurb opens with "The first bundle of the Saga of Life." The
# description says that in its own paragraph, so the story hook must come first.
BUNDLE_LEAD = re.compile(
    r"^(?:The\s+\w+\s+bundle\s+of\s+the\s+Saga\s+of\s+Life|"
    r"De\s+\w+\s+bundel\s+van\s+de\s+Levenssaga)\.\s+",
    re.I,
)


def hook_text(text: str) -> str:
    """The blurb without the sentence that names this bundle."""
    return BUNDLE_LEAD.sub("", text).strip()

FILE_KEYS = {
    "interior_pdf": "pdf",
    "epub": "epub",
    "cover_png": "cover_png",
    "cover_pdf": "cover_pdf",
    "cover_jpg": "cover_jpg",
    "paperback_wraparound_pdf": "paperback_wraparound_pdf",
    "d2d_paperback_wraparound_pdf": "d2d_paperback_wraparound_pdf",
    "hardcover_wraparound_pdf": "hardcover_wraparound_pdf",
}


def plain_text(text: str) -> str:
    """Remove the small Markdown marks the store description does not render."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    return re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"\1", text)


def read_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def relative_files(bundle_dir: Path, manifest: dict, lang: str) -> tuple[dict[str, str], list[str]]:
    stored = ((manifest.get("languages") or {}).get(lang) or {}).get("files") or {}
    files: dict[str, str] = {}
    missing: list[str] = []
    for name, key in FILE_KEYS.items():
        value = stored.get(key) or ""
        if value and (bundle_dir / value).is_file():
            files[name] = value
        else:
            files[name] = ""
            missing.append(f"{lang}: {name}")
    return files, missing


def prices_for(pages: int, files: dict[str, str], bundle_dir: Path, config: dict) -> tuple[dict, dict, dict]:
    preferred = config.get("pricing", {})
    prices: dict[str, float] = {}
    royalties: dict[str, float] = {}
    minimums: dict[str, float] = {}
    ebook_price = (preferred.get("kdp") or {}).get("ebook") or 4.99
    ebook_size = (bundle_dir / files["epub"]).stat().st_size if files.get("epub") else 0
    prices["ebook"] = round(float(ebook_price), 2)
    royalties["ebook"] = pricing.ebook_royalty("kdp", prices["ebook"], ebook_size / (1024 * 1024))
    minimums["ebook"] = 0.0
    if pages:
        for edition in ("paperback", "hardcover"):
            choice = (preferred.get("kdp") or {}).get(edition)
            report = pricing.report("kdp", edition, pages, preferred=choice)
            prices[edition] = report["suggested_price"]
            royalties[edition] = report["royalty"]
            minimums[edition] = report["minimum_price"]
    return prices, royalties, minimums


def build(slug: str, languages: list[str] | None = None) -> tuple[Path, dict]:
    bundles = cover_data.bundle_slugs(slug)
    if not bundles:
        raise SystemExit(f"ERROR: bundle '{slug}' not found")
    config = cover_data.load_config()
    key = cover_data.canonical_slug(next(iter(bundles.values())))
    bundle_dir = EXPORTS / key
    manifest = read_json(bundle_dir / "manifest.json")
    entries: dict[str, dict] = {}
    missing: list[str] = []
    skipped: list[tuple[str, str]] = []

    for lang in cover_data.LANGS:
        if lang not in bundles:
            continue
        if languages and lang not in languages:
            continue
        bundle = cover_data.load_bundle(lang, bundles[lang])
        stored = (manifest.get("languages") or {}).get(lang) or {}
        pages = int(stored.get("page_count") or 0)
        files, file_missing = relative_files(bundle_dir, manifest, lang)
        has_interior = bool(files.get("interior_pdf") or files.get("epub"))
        has_cover = bool(
            files.get("cover_pdf")
            or files.get("cover_png")
            or files.get("cover_jpg")
            or files.get("paperback_wraparound_pdf")
            or files.get("d2d_paperback_wraparound_pdf")
            or files.get("hardcover_wraparound_pdf")
        )
        if not has_interior or not has_cover:
            reason = "no interior" if not has_interior else "no cover"
            skipped.append((lang, reason))
            continue
        missing.extend(file_missing)
        prices, royalties, minimums = prices_for(pages, files, bundle_dir, config)
        keywords = []
        for keyword in [
            SERIES.get(lang, SERIES["en"]),
            *EXTRA_KEYWORDS,
            bundle["cycle"]["title"],
            *[story["title"] for story in bundle["stories"]],
        ]:
            if keyword and keyword not in keywords:
                keywords.append(keyword)
        entries[lang] = {
            "title": bundle["title"],
            "cycle": bundle["cycle"]["title"],
            "subtitle": "",
            "author": " ".join(config["author"]["lines"]),
            "description": MARKETING.get(lang, MARKETING["en"]).format(
                hook=hook_text(plain_text(bundle["blurb"])),
                number=bundle["number"],
                cycle=bundle["cycle"]["title"],
            ),
            "keywords": keywords,
            "categories": CATEGORIES,
            "language": lang,
            "series": {"title": SERIES.get(lang, SERIES["en"]), "number": bundle["number"]},
            "isbn": {"paperback": "", "hardcover": ""},
            "print": {
                "trim_size": "5.5 x 8.5",
                "bleed": "No bleed",
                "paper": "White",
                "cover_finish": "Matte",
            },
            "pages": pages,
            "prices": prices,
            "royalties": royalties,
            "minimum_prices": minimums,
            "files": files,
        }

    if not entries:
        raise SystemExit(f"ERROR: bundle '{slug}' has no version in the requested languages")

    first = next(iter(entries.values()))
    data = {
        "bundle": key,
        "title": first["title"],
        "author": first["author"],
        "number": first["series"]["number"],
        "cycle": first.get("cycle", ""),
        "status": "draft",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "languages": entries,
        "missing": missing,
        "skipped": [{"language": lang, "reason": reason} for lang, reason in skipped],
    }
    path = bundle_dir / "publish.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path, data


def main() -> None:
    parser = argparse.ArgumentParser(prog="publish-json.sh", description="Create publish.json for one bundle.")
    parser.add_argument("bundle", help="bundle slug, in any language")
    parser.add_argument("--lang", help="comma-separated languages (default: all that have the bundle)")
    args = parser.parse_args()
    languages = [item.strip() for item in args.lang.split(",") if item.strip()] if args.lang else None
    path, data = build(args.bundle, languages)
    print(f"Wrote {path.relative_to(BASE.parent)}")
    for lang, entry in data["languages"].items():
        print(f"{lang}: {entry['title']} — {entry['pages']} pages")
    if data.get("skipped"):
        print("Skipped languages (not exported):", flush=True)
        for item in data["skipped"]:
            print(f"  - {item['language']}: {item['reason']}")
    if data["missing"]:
        print("Missing files:", flush=True)
        for item in data["missing"]:
            print(f"  - {item}")
    print("Edit publish.json for ISBNs, categories and final prices.")


if __name__ == "__main__":
    main()
