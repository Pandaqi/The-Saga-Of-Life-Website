#!/usr/bin/env python3
"""Drive a store's book setup from the first page to the final review.

The assistant fills the fields, uploads the interior and the cover at the
right step, chooses the edition, language, categories and price, and clicks
Save and Continue. It stops on any page with a Publish, Release or Submit
button. It never clicks that button.

    scripts/publish/launch-chrome.sh kdp
    scripts/publish-json.sh rivers-conquerers
    python scripts/publish/assist.py rivers-conquerers --lang en --platform kdp --edition ebook
    python scripts/publish/assist.py rivers-conquerers --lang en --platform kdp --edition paperback
    python scripts/publish/assist.py rivers-conquerers --lang nl --platform kdp --edition hardcover

D2D does ebooks and paperbacks. The ebook flow creates the ebook and uploads the
EPUB and cover. The paperback flow opens that ebook, starts its print book and
uploads the interior and the D2D wraparound:

    python scripts/publish/assist.py rivers-conquerers --lang en --platform d2d --edition ebook
    python scripts/publish/assist.py rivers-conquerers --lang en --platform d2d --edition paperback

Use --all to fill every book in deliverables/*/publish.json, and --limit N for a
first test.

The selectors live in scripts/publish/selectors.json, because the stores
change their pages. Edit that file, not this script.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]  # levenssaga/
EXPORTS = BASE.parent / "deliverables"
sys.path.insert(0, str(BASE / "scripts"))
from covers import data as cover_data  # noqa: E402
DEFAULT_SELECTORS = Path(__file__).resolve().with_name("selectors.json")
D2D_BOOKS = "https://draft2digital.com/book"
KDP_BOOKS = "https://kdp.amazon.com/en_US/bookshelf"
UPLOAD_FILES = (
    "interior_pdf",
    "epub",
    "cover_jpg",
    "paperback_wraparound_pdf",
    "d2d_paperback_wraparound_pdf",
    "hardcover_wraparound_pdf",
)
EDITION_FILES = {
    "paperback": ("interior_pdf", "paperback_wraparound_pdf"),
    "hardcover": ("interior_pdf", "hardcover_wraparound_pdf"),
    "ebook": ("epub", "cover_jpg"),
}
EDITION_LABEL = {
    "kdp": {"paperback": "Paperback", "hardcover": "Hardcover", "ebook": "Kindle eBook"},
    "d2d": {"paperback": "Paperback", "ebook": "Ebook"},
}
LANGUAGE_LABEL = {"en": "English", "nl": "Dutch"}
COVER_HINTS = ("cover", "book cover", "cover image", "upload cover", "cover design")
EPUB_HINTS = ("manuscript", "epub", "digital book", "book file", "upload your book")


def edition_files(platform: str, edition: str) -> tuple[str, ...]:
    """The files for one edition on one platform.

    D2D and KDP use different paperback wraps: the spine width is an estimate
    for each store, so each store gets its own file.
    """
    if platform == "d2d" and edition == "paperback":
        return ("interior_pdf", "d2d_paperback_wraparound_pdf")
    return EDITION_FILES[edition]
FORBIDDEN = re.compile(r"\b(publish|release|submit|confirm and publish|place order)\b", re.I)
CONTINUE = re.compile(r"\b(save and continue|save & continue|continue|next)\b", re.I)
INTERIOR_HINTS = (
    "print interior",
    "manuscript",
    "interior file",
    "upload your manuscript",
    "print book details",
    "print book description",
)
WRAP_HINTS = (
    "wraparound",
    "wrap around",
    "upload custom print",
    "upload a cover",
    "cover you already have",
    "cover image",
    "print cover",
)
INTERIOR_SKIP = ("print book inside", "print book price", "print book approval")


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def page_text(page) -> str:
    try:
        return page.locator("body").inner_text(timeout=8000).lower()
    except Exception:  # noqa: BLE001
        return ""


def load_publish(slug: str) -> tuple[Path, dict]:
    bundles = cover_data.bundle_slugs(slug)
    if not bundles:
        fail(f"bundle '{slug}' not found")
    key = cover_data.canonical_slug(next(iter(bundles.values())))
    path = EXPORTS / key / "publish.json"
    if not path.is_file():
        fail(f"no publish.json for '{slug}'. Run: scripts/publish-json.sh {slug}")
    return path, json.loads(path.read_text(encoding="utf-8"))


def field_values(entry: dict) -> dict[str, str]:
    isbn = entry.get("isbn") or {}
    prices = entry.get("prices") or {}
    series = entry.get("series") or {}
    print_options = entry.get("print") or {}
    language = entry.get("language") or ""
    return {
        "title": entry.get("title") or "",
        "subtitle": entry.get("subtitle") or "",
        "author": entry.get("author") or "",
        "description": entry.get("description") or "",
        "keywords": ", ".join(entry.get("keywords") or []),
        "language": LANGUAGE_LABEL.get(language, language),
        "isbn_paperback": isbn.get("paperback") or "",
        "isbn_hardcover": isbn.get("hardcover") or "",
        "price_ebook": str(prices.get("ebook") or ""),
        "price_paperback": str(prices.get("paperback") or ""),
        "price_hardcover": str(prices.get("hardcover") or ""),
        "series_title": series.get("title") or "",
        "series_number": str(series.get("number") or ""),
        "trim_size": print_options.get("trim_size") or "",
        "bleed": print_options.get("bleed") or "",
        "paper": print_options.get("paper") or "",
        "cover_finish": print_options.get("cover_finish") or "",
    }


def file_values(bundle_dir: Path, entry: dict) -> tuple[dict[str, Path], list[str]]:
    files: dict[str, Path] = {}
    missing: list[str] = []
    for name, relative in (entry.get("files") or {}).items():
        if not relative:
            missing.append(name)
            continue
        path = bundle_dir / relative
        if path.is_file():
            files[name] = path
        else:
            missing.append(f"{name} ({relative})")
    return files, missing


def fill_field(page, selectors: list[str], value: str) -> str | None:
    for selector in selectors:
        try:
            locator = page.locator(selector)
            count = locator.count()
        except Exception:  # noqa: BLE001  (bad selector in the config)
            continue
        for index in range(min(count, 4)):
            item = locator.nth(index)
            try:
                if not item.is_visible() or not item.is_enabled():
                    continue
                tag = item.evaluate("el => el.tagName.toLowerCase()")
                if tag == "select":
                    try:
                        item.select_option(value=value)
                    except Exception:  # noqa: BLE001
                        item.select_option(label=re.compile(re.escape(value), re.I))
                else:
                    item.fill(value)
                return selector
            except Exception:  # noqa: BLE001
                continue
    return None


def click_first(page, selectors: list[str]) -> str | None:
    for selector in selectors:
        try:
            locator = page.locator(selector)
            count = locator.count()
        except Exception:  # noqa: BLE001
            continue
        for index in range(min(count, 6)):
            item = locator.nth(index)
            try:
                if not item.is_visible() or not item.is_enabled():
                    continue
                item.click()
                return selector
            except Exception:  # noqa: BLE001
                continue
    return None


def click_text(page, text: str) -> bool:
    """Click the first visible button, link or label with this text."""
    if FORBIDDEN.search(text):
        return False
    try:
        locator = page.get_by_text(text, exact=False)
        for index in range(min(locator.count(), 8)):
            item = locator.nth(index)
            if item.is_visible() and item.is_enabled():
                item.click()
                return True
    except Exception:  # noqa: BLE001
        pass
    return False


def upload_file(page, selectors: list[str], path: Path, used: set[str]) -> str | None:
    for selector in selectors:
        if selector in used:
            continue
        try:
            locator = page.locator(selector)
            if locator.count() == 0:
                continue
            locator.first.set_input_files(str(path))
            used.add(selector)
            return selector
        except Exception:  # noqa: BLE001
            continue
    return None


def visible_forbidden(page) -> str | None:
    """Return the final-action text that is on this page, if any."""
    if FORBIDDEN.search(page.title()):
        return page.title()
    try:
        buttons = page.locator("button, input[type=submit], [role=button]")
        for index in range(min(buttons.count(), 80)):
            item = buttons.nth(index)
            if not item.is_visible():
                continue
            text = (item.inner_text() or item.get_attribute("value") or "").strip()
            if text and FORBIDDEN.search(text):
                return text
    except Exception:  # noqa: BLE001
        pass
    return None


def click_continue(page, selectors: list[str], timeout: int = 60) -> str | None:
    """Click Save and Continue, but never a final Publish/Release button.

    A store may keep the button disabled while it processes an upload. Wait for
    it to become enabled instead of leaving the page half finished.
    """
    deadline = time.time() + timeout
    while True:
        for selector in selectors:
            try:
                locator = page.locator(selector)
                for index in range(min(locator.count(), 6)):
                    item = locator.nth(index)
                    if not item.is_visible() or not item.is_enabled():
                        continue
                    text = (item.inner_text() or item.get_attribute("value") or "").strip()
                    if not FORBIDDEN.search(text):
                        item.click()
                        return text
            except Exception:  # noqa: BLE001
                continue
        try:
            buttons = page.locator("button, input[type=submit], a[role=button]")
            for index in range(min(buttons.count(), 80)):
                item = buttons.nth(index)
                if not item.is_visible() or not item.is_enabled():
                    continue
                text = (item.inner_text() or item.get_attribute("value") or "").strip()
                if text and CONTINUE.search(text) and not FORBIDDEN.search(text):
                    item.click()
                    return text
        except Exception:  # noqa: BLE001
            pass
        if time.time() >= deadline:
            return None
        page.wait_for_timeout(1000)


def _has_book_form(page) -> bool:
    try:
        fields = page.locator("input#title, input[name='title'], input[name*='title']")
        for index in range(min(fields.count(), 4)):
            if fields.nth(index).is_visible():
                return True
    except Exception:  # noqa: BLE001
        pass
    return False


def _login_page(page) -> bool:
    try:
        text = (page.url + " " + page.title()).lower()
    except Exception:  # noqa: BLE001
        text = page.url.lower()
    return any(word in text for word in ("login", "signin", "sign-in", "sign in"))


def _go_to_books(page, platform: str) -> None:
    page.goto(
        D2D_BOOKS if platform == "d2d" else KDP_BOOKS,
        wait_until="domcontentloaded",
        timeout=30000,
    )
    page.wait_for_timeout(1500)
    if _login_page(page):
        fail("The store is not logged in. Log in in the Chrome window, then run again.")


def _click_book(page, title: str) -> bool:
    if not title:
        return False
    try:
        links = page.get_by_role("link", name=re.compile(re.escape(title), re.I))
        for index in range(min(links.count(), 6)):
            item = links.nth(index)
            if item.is_visible():
                item.click()
                page.wait_for_timeout(1800)
                return True
    except Exception:  # noqa: BLE001
        pass
    return click_text(page, title)


def choose_edition(
    page,
    context,
    edition: str,
    selectors: dict,
    platform: str,
    title: str = "",
    fresh: bool = False,
) -> object:
    """Open the right store page for the edition.

    ``fresh`` goes back to the bookshelf first. Batch mode uses it so every
    book starts from the same place.
    """
    if platform == "d2d":
        if _login_page(page):
            fail("Draft2Digital is not logged in. Log in in the Chrome window, then run again.")
        if fresh:
            _go_to_books(page, "d2d")

        if edition == "paperback":
            text = page_text(page)
            on_print = (
                "start your print book" in text
                or "print book details" in text
                or "print book description" in text
            )
            in_book = "/book/" in page.url and not page.url.rstrip("/").endswith("/book")
            if not on_print and (not in_book or (title and title.lower() not in text)):
                _go_to_books(page, "d2d")
                if not _click_book(page, title):
                    fail(
                        f"Could not find the D2D book '{title}'. Open it once by hand, then run again."
                    )
            text = page_text(page)
            if "start your print book" in text:
                if not (
                    click_first(page, selectors.get("start_print") or [])
                    or click_text(page, "Start Your Print Book")
                ):
                    fail(
                        "Could not start the D2D print book. Open the ebook and its Print Book tab by hand, then run again."
                    )
                page.wait_for_timeout(1800)
            elif "print book details" not in text and "print book description" not in text:
                if not (
                    click_first(page, selectors.get("print_tab") or [])
                    or click_text(page, "Print Book")
                ):
                    fail(
                        "Could not open the D2D Print Book tab. Open the ebook by hand, then run again."
                    )
                page.wait_for_timeout(1200)
                if not (
                    click_first(page, selectors.get("start_print") or [])
                    or click_text(page, "Start Your Print Book")
                ):
                    fail(
                        "Could not start the D2D print book. Click 'Start Your Print Book' by hand, then run again."
                    )
                page.wait_for_timeout(1800)
            return context.pages[-1] if context.pages else page

        # D2D ebook: use the open form, an existing book, or a new ebook.
        if _has_book_form(page):
            return page
        if fresh or "/book/" not in page.url:
            _go_to_books(page, "d2d")
        if _click_book(page, title):
            return context.pages[-1] if context.pages else page
        click_first(page, selectors.get("create") or []) or click_text(
            page, "Create New Book"
        ) or click_text(page, "Create")
        page.wait_for_timeout(1500)
        opened_ebook = click_first(page, selectors.get("ebook") or []) or click_text(
            page, "Ebook"
        )
        page.wait_for_timeout(1800)
        if not opened_ebook and not _has_book_form(page):
            fail(
                "Could not create a D2D ebook. Open the new ebook form by hand, then run again."
            )
        return context.pages[-1] if context.pages else page

    # KDP: the create menu starts every edition.
    if _has_book_form(page) and not fresh:
        return page
    if fresh or not _has_book_form(page):
        if not re.search(r"bookshelf|dashboard", page.url, re.I):
            _go_to_books(page, "kdp")
        click_first(page, selectors.get("create") or []) or click_text(page, "Create")
        page.wait_for_timeout(1200)
    label = EDITION_LABEL["kdp"][edition]
    click_first(page, selectors.get(edition) or []) or click_text(page, label)
    page.wait_for_timeout(1800)
    return context.pages[-1] if context.pages else page


def handle_rights(page, selectors: dict) -> None:
    if click_first(page, selectors.get("rights_own") or []):
        return
    for text in ("I own the copyright", "I own the rights", "I have the rights", "I own all rights"):
        if click_text(page, text):
            return


def handle_series(page, values: dict[str, str], selectors: dict) -> None:
    if not values.get("series_title"):
        return
    click_first(page, selectors.get("series_checkbox") or []) or click_text(page, "part of a series")
    page.wait_for_timeout(500)
    for key in ("series_title", "series_number"):
        if values.get(key):
            fill_field(page, selectors.get(key) or [], values[key])


def handle_isbn(page, selectors: dict) -> None:
    if click_first(page, selectors.get("isbn_free") or []):
        return
    for text in ("free KDP ISBN", "free Draft2Digital ISBN", "Give me a free", "free ISBN"):
        if click_text(page, text):
            return


def handle_cover(
    page, selectors: dict, path: Path, used: set[str], platform: str, key: str
) -> str | None:
    # D2D has no cover-choice screen: the wraparound goes straight into the
    # Browse button under "Upload Custom Print Wrap Around Cover Image".
    if platform != "d2d":
        click_first(page, selectors.get("cover_option") or []) or click_text(
            page, "Upload a cover you already have"
        )
        page.wait_for_timeout(800)
    selector_key = "paperback_wraparound_pdf" if key == "d2d_paperback_wraparound_pdf" else key
    return upload_file(page, selectors.get(selector_key) or [], path, used)


def handle_print_options(page, values: dict[str, str], selectors: dict) -> None:
    for key in ("trim_size", "bleed"):
        if values.get(key):
            fill_field(page, selectors.get(key) or [], values[key])
    for key in ("paper", "cover_finish"):
        if values.get(key):
            click_first(page, selectors.get(key) or []) or click_text(page, values[key])


def handle_categories(page, categories: list[str], selectors: dict) -> None:
    if not categories:
        return
    opened = click_first(page, selectors.get("categories_button") or [])
    if not opened:
        opened = click_text(page, "Choose categories") or click_text(page, "Add categories")
    if not opened:
        return
    page.wait_for_timeout(1000)
    dialogs = page.locator("[role=dialog]")
    scope = dialogs.last if dialogs.count() else page
    search = scope.locator("input[type=search], input[placeholder*='Search'], input[placeholder*='search']")
    if search.count() == 0:
        search = page.locator("input[type=search]:visible")
    for category in categories:
        if search.count() == 0:
            break
        try:
            search.first.fill(category)
            page.wait_for_timeout(900)
            options = scope.locator(
                "li[role=option], button[role=option], div[role=option], li"
            ).filter(has_text=category)
            if options.count():
                options.first.click()
                print(f"  category: {category}")
                page.wait_for_timeout(400)
        except Exception:  # noqa: BLE001
            continue
    saves = scope.locator("button:has-text('Save'), button:has-text('Done'), button:has-text('Apply')")
    for index in reversed(range(min(saves.count(), 10))):
        item = saves.nth(index)
        try:
            if item.is_visible() and item.is_enabled():
                item.click()
                return
        except Exception:  # noqa: BLE001
            continue
    click_first(page, selectors.get("categories_save") or [])


def upload_for_page(
    page, edition: str, files: dict[str, Path], selectors: dict, used: set[str], platform: str
) -> dict[str, str]:
    """Upload only the files that belong on this step of the store's flow.

    The generic file-input fallback is useful on a cover page, but dangerous on
    a details page: it would put the wraparound into the interior field. The
    page text tells us which step we are on.
    """
    text = page_text(page)
    wrap_page = any(hint in text for hint in WRAP_HINTS)
    skip_interior = any(hint in text for hint in INTERIOR_SKIP)
    interior_page = any(hint in text for hint in INTERIOR_HINTS) and not wrap_page and not skip_interior
    cover_page = any(hint in text for hint in COVER_HINTS)
    epub_page = any(hint in text for hint in EPUB_HINTS)
    uploaded: dict[str, str] = {}
    for key in edition_files(platform, edition):
        path = files.get(key)
        if not path:
            continue
        if key == "interior_pdf" and not interior_page:
            continue
        if key in (
            "paperback_wraparound_pdf",
            "d2d_paperback_wraparound_pdf",
            "hardcover_wraparound_pdf",
        ):
            if not wrap_page:
                continue
            where = handle_cover(page, selectors, path, used, platform, key)
        elif key == "cover_jpg":
            if not cover_page:
                continue
            if edition == "ebook":
                click_first(page, selectors.get("ebook_cover_option") or []) or click_text(
                    page, "Upload a cover"
                )
                page.wait_for_timeout(500)
            where = upload_file(page, selectors.get("cover_jpg") or [], path, used)
        elif key == "epub":
            if not epub_page:
                continue
            where = upload_file(page, selectors.get(key) or [], path, used)
        else:
            where = upload_file(page, selectors.get(key) or [], path, used)
        if where:
            uploaded[key] = where
    return uploaded


def screenshot(page, target: Path, platform: str, lang: str, label: str) -> Path:
    target.mkdir(parents=True, exist_ok=True)
    path = target / f"{platform}-{lang}-{label}.png"
    page.screenshot(path=str(path), full_page=True)
    return path


def run_flow(
    page,
    context,
    edition: str,
    lang: str,
    values: dict[str, str],
    files: dict[str, Path],
    selectors: dict,
    platform: str,
    log_dir: Path,
    max_pages: int,
) -> str:
    """Fill and advance until the store shows its final Publish button."""
    for step in range(1, max_pages + 1):
        page = context.pages[-1] if context.pages else page
        try:
            page.wait_for_load_state("domcontentloaded", timeout=15000)
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(1200)
        forbidden = visible_forbidden(page)
        if forbidden:
            path = screenshot(page, log_dir, platform, lang, f"step-{step:02d}-final")
            print(f"STOP: this page has a final action: {forbidden!r}")
            print(f"Screenshot: {path}")
            return "final"

        print(f"Step {step}: {page.title()} — {page.url}")
        handle_rights(page, selectors)
        handle_series(page, values, selectors)
        if edition != "ebook":
            handle_isbn(page, selectors)
            handle_print_options(page, values, selectors)
        handle_categories(page, values.get("categories") or [], selectors)

        filled: dict[str, str] = {}
        for key, value in values.items():
            if not value or key in ("categories", "paper", "cover_finish", "trim_size", "bleed"):
                continue
            where = fill_field(page, selectors.get(key) or [], value)
            if where:
                filled[key] = where
        if filled:
            print("  filled: " + ", ".join(filled))

        used: set[str] = set()
        uploaded = upload_for_page(page, edition, files, selectors, used, platform)
        if uploaded:
            print("  uploaded: " + ", ".join(uploaded))

        path = screenshot(page, log_dir, platform, lang, f"step-{step:02d}")
        print(f"  screenshot: {path}")
        action = click_continue(page, selectors.get("continue") or [])
        if not action:
            print("No Save and Continue button on this page; stopping for a check.")
            return "stopped"
        print(f"  clicked: {action}")
        page.wait_for_timeout(1800)
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:  # noqa: BLE001
            pass
    print(f"Stopped after {max_pages} pages without finding the final page.")
    return "limit"


def all_targets(platform: str, edition: str, lang: str) -> list[tuple[str, str]]:
    """Every bundle and language in deliverables with the files this run needs."""
    targets: list[tuple[str, str]] = []
    for path in sorted(EXPORTS.glob("*/publish.json")):
        try:
            publish = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        slug = publish.get("bundle") or path.parent.name
        for code, entry in (publish.get("languages") or {}).items():
            if lang != "all" and code != lang:
                continue
            files = entry.get("files") or {}
            if all(files.get(key) for key in edition_files(platform, edition)):
                targets.append((slug, code))
    return targets


def process_one(
    context,
    page,
    slug: str,
    lang: str,
    platform: str,
    edition: str,
    args,
    selectors: dict,
) -> str:
    publish_path, publish = load_publish(slug)
    entry = (publish.get("languages") or {}).get(lang)
    if not entry:
        fail(f"publish.json has no '{lang}' entry for '{slug}'")
    values = field_values(entry)
    values["categories"] = entry.get("categories") or []
    if edition == "ebook":
        for key in ("price_paperback", "price_hardcover", "isbn_paperback", "isbn_hardcover"):
            values.pop(key, None)
    elif edition == "paperback":
        for key in ("price_ebook", "price_hardcover", "isbn_hardcover"):
            values.pop(key, None)
    else:
        for key in ("price_ebook", "price_paperback", "isbn_paperback"):
            values.pop(key, None)
    for key in ("title", "author", "description", "language"):
        if not values[key]:
            fail(f"publish.json is missing '{key}' for {slug} ({lang})")
    bundle_dir = publish_path.parent
    available_files, missing_files = file_values(bundle_dir, entry)
    platform_selectors = selectors.get(platform) or {}

    if args.file:
        absent = sorted(set(args.file) - set(available_files))
        if absent:
            fail(f"requested file is not made: {', '.join(absent)}")
        upload_files = {key: available_files[key] for key in args.file}
    else:
        upload_files = {
            key: available_files[key]
            for key in edition_files(platform, edition)
            if key in available_files
        }

    print(f"Bundle: {publish.get('title')} ({lang}) · {publish.get('number', 0):03d}")
    print(f"Platform: {platform} · edition: {edition}")
    print(f"Fields: {', '.join(k for k, v in values.items() if v and k != 'categories')}")
    print(f"Categories: {', '.join(values['categories']) or '(none)'}")
    print(f"Files: {', '.join(upload_files) or '(none)'}")
    if missing_files:
        print(f"Not made yet: {', '.join(missing_files)}")
    if args.dry_run:
        print("Dry run: no browser connection, no changes.")
        return "dry"

    page = choose_edition(
        page,
        context,
        edition,
        platform_selectors,
        platform,
        values["title"],
        fresh=args.all,
    )
    page.bring_to_front()
    print(f"Form: {page.title()} — {page.url}")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    label = re.sub(
        r"[^a-z0-9]+", "-", (args.label or f"{slug}-{lang}-{edition}").lower()
    ).strip("-") or "run"
    log_dir = EXPORTS / publish.get("bundle", slug) / "upload-log" / f"{stamp}-{label}"
    result = run_flow(
        page, context, edition, lang, values, upload_files,
        platform_selectors, platform, log_dir, args.max_pages,
    )
    print(f"\nResult: {result}")
    print(f"Log: {log_dir}")
    if result == "final":
        print("The assistant stopped before the final Publish button. Review the page and publish yourself.")
    else:
        print("The assistant stopped early. Check the screenshots and the store page.")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="assist.py",
        description="Fill a store's book setup and stop before Publish.",
    )
    parser.add_argument("bundle", nargs="?", help="bundle slug, e.g. rivers-conquerers")
    parser.add_argument("--lang", default="en", choices=("all", "en", "nl"))
    parser.add_argument("--platform", default="kdp", choices=("kdp", "d2d"))
    parser.add_argument("--edition", default="paperback", choices=("paperback", "hardcover", "ebook"))
    parser.add_argument("--all", action="store_true",
                        help="run every bundle and language in deliverables/*/publish.json")
    parser.add_argument("--limit", type=int, default=0,
                        help="with --all, stop after this many books (0 = all)")
    parser.add_argument("--tab", type=int, default=None, help="tab number; default: first tab")
    parser.add_argument("--cdp", default="http://127.0.0.1:9222", help="Chrome debugging address")
    parser.add_argument("--selectors", default=str(DEFAULT_SELECTORS))
    parser.add_argument("--label", default="", help="name of this run in the screenshots")
    parser.add_argument("--file", action="append", choices=UPLOAD_FILES,
                        help="upload only this file (repeatable). Omit it to upload the edition's files automatically.")
    parser.add_argument("--max-pages", type=int, default=12, help="safety limit for the page loop")
    parser.add_argument("--list-tabs", action="store_true", help="list the open tabs and exit")
    parser.add_argument("--dry-run", action="store_true", help="show the plan without connecting")
    args = parser.parse_args()

    if args.all and args.bundle:
        parser.error("give one bundle or --all, not both")
    if not args.all and not args.bundle:
        parser.error("give a bundle or use --all")
    if args.all and args.file:
        parser.error("--file works with one bundle only")
    if not args.all and args.lang == "all":
        parser.error("--lang all works with --all; give en or nl for one bundle")
    if args.platform == "d2d" and args.edition == "hardcover":
        fail("Draft2Digital has no hardcover. Use --edition ebook or paperback.")

    selectors = json.loads(Path(args.selectors).read_text(encoding="utf-8"))
    targets = (
        all_targets(args.platform, args.edition, args.lang)
        if args.all
        else [(args.bundle, args.lang)]
    )
    if args.all:
        if args.limit > 0:
            targets = targets[:args.limit]
        if not targets:
            fail("No books with the needed files. Run the build steps first.")
        print(f"Books: {len(targets)}")
    if args.dry_run:
        for slug, lang in targets:
            print(f"\n=== {slug} ({lang}) ===")
            process_one(None, None, slug, lang, args.platform, args.edition, args, selectors)
        return

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        fail("Playwright is not installed. Run: python -m pip install playwright")

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.connect_over_cdp(args.cdp)
        except Exception as error:  # noqa: BLE001
            fail(f"cannot connect to Chrome at {args.cdp}. Start it with scripts/publish/launch-chrome.sh. ({error})")
        context = browser.contexts[0] if browser.contexts else None
        if context is None:
            fail("Chrome has no browser context")
        pages = context.pages
        if args.list_tabs:
            for number, page in enumerate(pages):
                print(f"[{number}] {page.title()} — {page.url}")
            return
        if not pages:
            fail("Chrome has no open tab. Open the store page first.")
        page = pages[args.tab] if args.tab is not None and 0 <= args.tab < len(pages) else pages[0]
        page.bring_to_front()
        print(f"Tab: {page.title()} — {page.url}")

        if not args.all:
            process_one(context, page, args.bundle, args.lang, args.platform, args.edition, args, selectors)
            return

        failures: list[str] = []
        for index, (slug, lang) in enumerate(targets, start=1):
            print(f"\n=== {index}/{len(targets)}: {slug} ({lang}) ===")
            try:
                process_one(context, page, slug, lang, args.platform, args.edition, args, selectors)
            except SystemExit as error:
                print(f"FAILED: {slug} ({lang}): {error}")
                failures.append(f"{slug} ({lang})")
            page = context.pages[-1] if context.pages else page
        print(f"\nDone. {len(targets) - len(failures)}/{len(targets)} reached the review page.")
        if failures:
            print("Failed: " + ", ".join(failures))


if __name__ == "__main__":
    main()
