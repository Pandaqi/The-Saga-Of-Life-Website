"""Bundle and story data for the book covers.

The covers need the same information the website shows: the bundle title and
number, its cycle, both stories with their time period and icon, and the
blurbs. Everything is read from `content/`, never copied into a config file.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent  # levenssaga/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # levenssaga/scripts/
import bundle_number  # noqa: E402  (one shared definition of the bundle number)
REPO = ROOT.parent
LANGS = ("en", "nl")
FRONTMATTER_KEYS = ("uniqueID", "bundleSlug", "translationKey")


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


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("&", "and")).strip("-")


def as_int(value: str | None, default: int = 0) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def find_bundle(lang: str, slug: str) -> Path | None:
    """Find a bundle page by folder name, bundleSlug, uniqueID or translationKey."""
    base = ROOT / "content" / lang / "bundle"
    if not base.is_dir():
        return None
    matches = sorted(base.glob(f"*/{slug}/_index.md"))
    if matches:
        return matches[0]
    for index in sorted(base.glob("*/*/_index.md")):
        meta, _body = read_page(index)
        if any(meta.get(key) == slug for key in FRONTMATTER_KEYS):
            return index
    return None


def shared_key(index: Path) -> str:
    meta, _body = read_page(index)
    return meta.get("uniqueID") or meta.get("translationKey") or index.parent.name


def bundle_slugs(slug: str) -> dict[str, Path]:
    """Every language that has this bundle, found through the shared uniqueID."""
    first = None
    for lang in LANGS:
        first = find_bundle(lang, slug)
        if first:
            break
    if not first:
        raise SystemExit(f"ERROR: bundle '{slug}' not found in content/*/bundle/")
    key = shared_key(first)
    found: dict[str, Path] = {}
    for lang in LANGS:
        index = find_bundle(lang, key) or find_bundle(lang, slug)
        if index:
            found[lang] = index
    return found


def canonical_slug(index: Path) -> str:
    """The folder name for this bundle in every language: its English slug."""
    english = find_bundle("en", shared_key(index))
    return (english or index).parent.name


def _weight(lang: str, kind: str, title: str) -> int:
    page = ROOT / "content" / lang / kind / slugify(title) / "_index.md"
    if not page.is_file():
        return 0
    meta, _body = read_page(page)
    return as_int(meta.get("weight"))


def taxonomy_icon(lang: str, kind: str, name: str) -> Path | None:
    """The icon of a cycle or time period, found through its shared uniqueID."""
    if not name:
        return None
    slug = slugify(name)
    page = ROOT / "content" / lang / kind / slug / "_index.md"
    icon_id = slug
    if page.is_file():
        meta, _body = read_page(page)
        icon_id = meta.get("uniqueID") or slug
    source = ROOT / "static/media" / f"{kind}-icons" / f"{icon_id}.webp"
    return source if source.is_file() else None


def bundle_order(lang: str) -> dict[str, int]:
    """The bundle numbers, from the one shared rule."""
    return bundle_number.bundle_numbers(lang)


def _story_icon(story_id: str) -> Path | None:
    """The print-resolution icon, or the 64px site icon as a noisy fallback."""
    print_icon = REPO / "marketing/covers/story-icons-print-resolution" / f"{story_id}.webp"
    if print_icon.is_file():
        return print_icon
    site_icon = ROOT / "static/media/story-icons" / f"{story_id}.webp"
    if site_icon.is_file():
        return site_icon
    png_icon = ROOT / "static/media/story-icons" / f"{story_id}.png"
    return png_icon if png_icon.is_file() else None


def bundle_stories(lang: str, slug: str) -> list[dict]:
    stories = []
    for index in (ROOT / "content" / lang / "books").glob("*/*/_index.md"):
        meta, _body = read_page(index)
        if meta.get("bundle") != slug:
            continue
        story_id = meta.get("uniqueID") or index.parent.name
        stories.append({
            "title": meta.get("title", "Untitled story"),
            "uniqueID": story_id,
            "date": meta.get("date", ""),
            "weight": as_int(meta.get("weight")),
            "timeperiod": meta.get("timeperiod", ""),
            "icon": _story_icon(story_id),
        })
    # Same order as the PDF and EPUB exports: earliest date first, then weight.
    stories.sort(key=lambda story: (story["date"], story["weight"], story["title"]))
    return stories


def load_bundle(lang: str, index: Path) -> dict:
    """Everything a cover needs about one bundle in one language."""
    meta, body = read_page(index)
    slug = index.parent.name
    record = bundle_number.bundle_record(lang, slug)
    stories = bundle_stories(lang, slug)
    for story in stories:
        story["period"] = _weight(lang, "timeperiod", story["timeperiod"])
        story["period_icon"] = taxonomy_icon(lang, "timeperiod", story["timeperiod"])
        story["icon_low_res"] = bool(story["icon"] and story["icon"].parent.name != "story-icons-print-resolution")
    cycle_title = meta.get("cycle", "")
    return {
        "lang": lang,
        "slug": slug,
        "key": canonical_slug(index),
        "title": meta.get("title", "Untitled bundle"),
        "number": record.get("number", 0) or as_int(meta.get("weight")),
        "pair": record.get("pair", 0),
        "weight": as_int(meta.get("weight")),
        "cycle": {
            "title": cycle_title,
            "number": _weight(lang, "cycle", cycle_title),
            "icon": taxonomy_icon(lang, "cycle", cycle_title),
        },
        "blurb": " ".join(body.split()),
        "stories": stories,
    }


def manifest_path(bundle_dir: Path) -> Path:
    return bundle_dir / "manifest.json"


def page_count(bundle_dir: Path, lang: str) -> int:
    """The interior page count from the bundle manifest, or 0."""
    path = manifest_path(bundle_dir)
    if not path.is_file():
        return 0
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0
    entry = (manifest.get("languages") or {}).get(lang) or {}
    try:
        return int(entry.get("page_count") or 0)
    except (TypeError, ValueError):
        return 0


def update_manifest(
    bundle_dir: Path,
    bundle: dict,
    lang: str,
    files: dict[str, Path],
    keep_lossless: bool = False,
) -> Path:
    """Add the cover (or wraparound) files to the bundle manifest.

    The exporter writes the same manifest. This keeps one record of every file
    in the bundle folder, whichever tool made it.
    """
    path = manifest_path(bundle_dir)
    manifest: dict = {}
    if path.is_file():
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            manifest = {}
    manifest["bundle"] = bundle_dir.name
    manifest.setdefault("title", bundle["title"])
    languages = manifest.setdefault("languages", {})
    entry = languages.setdefault(lang, {})
    entry["lang"] = lang
    entry["slug"] = bundle["slug"]
    entry["title"] = bundle["title"]
    entry["number"] = bundle["number"]
    entry["cycle"] = bundle["cycle"]["title"]
    entry["cycle_number"] = bundle["cycle"]["number"]
    entry["period_pair"] = bundle.get("pair", 0)
    entry["stories"] = [
        {"title": story["title"], "uniqueID": story["uniqueID"], "timeperiod": story["timeperiod"]}
        for story in bundle["stories"]
    ]
    entry.setdefault("files", {})
    # The default pipeline writes no lossless files, so old PNG and cover PDF
    # entries must not stay. --lossless keeps them in the manifest.
    if not keep_lossless:
        entry["files"] = {
            kind: value
            for kind, value in entry["files"].items()
            if not kind.endswith("_png") and kind != "cover_pdf"
        }
    for kind, file in files.items():
        entry["files"][kind] = f"{lang}/{file.name}"
    manifest["updated"] = datetime.now().isoformat(timespec="seconds")
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def bundles_overview() -> list[dict]:
    """One row per bundle, for `--list`."""
    rows = []
    for index in sorted((ROOT / "content/en/bundle").glob("*/*/_index.md")):
        meta, _body = read_page(index)
        if not meta.get("bundle"):
            continue
        rows.append(load_bundle("en", index))
    rows.sort(key=lambda item: item["number"])
    return rows


# ---------------------------------------------------------------------------
# Shared files
# ---------------------------------------------------------------------------

def load_config(path: Path | None = None) -> dict:
    source = path or Path(__file__).resolve().parent / "config.json"
    with source.open(encoding="utf-8") as handle:
        return json.load(handle)


def repo_path(relative: str) -> Path:
    return REPO / relative
